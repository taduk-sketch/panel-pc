# Control de ventiladores y modo "Turbo enfriar" de HocicoOS (Mac con Intel y Windows).
#
# Modos:  auto      -> el ordenador decide (como siempre)
#         manual    -> ventiladores a un tanto por ciento fijo
#         max       -> ventiladores al maximo
#         turbo     -> ventiladores al maximo + la CPU gasta menos (se calienta menos)
# Guardian termico: si la CPU pasa del limite un rato, se activa el turbo solo,
# y cuando se enfria vuelve a automatico. Todo vuelve a automatico al cumplirse el
# tiempo elegido, al cerrar el panel y al arrancar (por si se cerro de golpe).
#
# Mac: los ventiladores solo se pueden mover como administrador, asi que se instala
# una vez un pequeno ayudante (pide la contrasena del Mac en el propio Mac).
# Windows: usa los controles de LibreHardwareMonitor (si la placa los permite) y el
# modo de energia de Windows para bajar el consumo.
import atexit
import collections
import ctypes
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request

ES_MAC = sys.platform == "darwin"
ES_WIN = os.name == "nt"

AYUDANTE = "/Library/PrivilegedHelperTools/es.panelpc.ventiladores"
SUDOERS = "/etc/sudoers.d/hocicoos"
LHM_BASE = "http://127.0.0.1:8085"
# Modo de energia "Maxima eficiencia" de Windows 10/11.
OVERLAY_EFICIENCIA = "961cc777-2547-4f9d-8174-7d86181b8a7a"
TOPE_CPU_TURBO = 70          # % maximo de procesador en turbo (Windows sin overlay)
DURACIONES = (0, 10, 30, 60)  # minutos; 0 = hasta que lo quites

_cerrojo = threading.RLock()
_hist = collections.deque(maxlen=240)   # (t, temperatura, rpm medias) cada 5 s = 20 min
_est = {
    "modo": "auto", "porcentaje": 60, "hasta": 0, "por_guardian": False,
    "guardian": False, "umbral": 90, "aviso": "", "aviso_t": 0,
    "potencia_guardada": None,
}
_aux = {"sobre": 0, "bajo": 0, "leer_temp": None, "registrar": None, "archivo": None, "hilo": None}


# ------------------------------------------------------------------ utilidades
def _registrar(evento, detalle=""):
    f = _aux["registrar"]
    if f:
        try:
            f(evento, detalle)
        except Exception:
            pass


def _guardar():
    if not _aux["archivo"]:
        return
    try:
        datos = {k: _est[k] for k in ("modo", "porcentaje", "hasta", "guardian", "umbral", "potencia_guardada")}
        tmp = _aux["archivo"] + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(datos, f)
        os.replace(tmp, _aux["archivo"])
    except Exception:
        pass


def _correr(cmd, timeout=15):
    kw = {}
    if ES_WIN:
        kw["creationflags"] = 0x08000000  # sin ventana
    return subprocess.run(cmd, capture_output=True, timeout=timeout, **kw)


# ------------------------------------------------------------------ Mac
def _mac_ayudante(*args):
    try:
        r = _correr(["/usr/bin/sudo", "-n", AYUDANTE] + list(args), timeout=20)
        return r.returncode == 0, r.stdout.decode("utf-8", "replace")
    except Exception:
        return False, ""


def _mac_listo():
    if not os.path.exists(AYUDANTE):
        return False
    ok, salida = _mac_ayudante("estado")
    try:
        return ok and json.loads(salida).get("root") is True
    except Exception:
        return False


def _mac_ventiladores():
    try:
        import smc_mac
        return smc_mac.info_ventiladores()
    except Exception:
        return []


def _origen_ayudante():
    """Ruta del ayudante que va dentro de HocicoOS.app (o junto al codigo al probar)."""
    candidatos = []
    if getattr(sys, "frozen", False):
        candidatos.append(os.path.join(os.path.dirname(sys.executable), "..", "Resources",
                                       "es.panelpc.ventiladores"))
    candidatos.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist", "es.panelpc.ventiladores"))
    for c in candidatos:
        if os.path.isfile(c):
            return os.path.abspath(c)
    return None


def instalar_ayudante_mac():
    """Instala el ayudante. macOS pide la contrasena del administrador en el propio Mac.
    Devuelve (ok, mensaje)."""
    if not ES_MAC:
        return False, "Solo hace falta en Mac."
    origen = _origen_ayudante()
    if not origen:
        return False, "No encuentro el ayudante dentro de HocicoOS.app. Reinstala HocicoOS."
    usuario = os.environ.get("USER") or ""
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", usuario):
        import getpass
        usuario = getpass.getuser()
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", usuario):
        return False, "Nombre de usuario no valido."
    regla = "%s ALL=(root) NOPASSWD: %s\\n" % (usuario, AYUDANTE)
    guion = (
        "set -e; mkdir -p /Library/PrivilegedHelperTools; "
        "install -m 755 -o root -g wheel '{o}' '{a}'; "
        "t=$(mktemp); printf '{r}' > \"$t\"; /usr/sbin/visudo -cf \"$t\"; "
        "install -m 440 -o root -g wheel \"$t\" '{s}'; rm -f \"$t\""
    ).format(o=origen.replace("'", ""), a=AYUDANTE, r=regla, s=SUDOERS)
    apple = 'do shell script "%s" with administrator privileges with prompt "HocicoOS necesita permiso para controlar los ventiladores."' % (
        guion.replace("\\", "\\\\").replace('"', '\\"'))
    try:
        r = _correr(["/usr/bin/osascript", "-e", apple], timeout=300)
    except Exception as e:
        return False, "No se pudo instalar: %s" % e
    if r.returncode != 0:
        return False, "Instalacion cancelada."
    _registrar("VENTILADORES", "ayudante instalado")
    _CAP["d"] = None
    return (True, "Listo: ya puedes controlar los ventiladores.") if _mac_listo() else (
        False, "Se instalo pero no responde. Prueba a reiniciar HocicoOS.")


def desinstalar_ayudante_mac_guion():
    """Lineas de shell (como root) para quitar el ayudante al desinstalar."""
    return "rm -f '%s' '%s'" % (AYUDANTE, SUDOERS)


# ------------------------------------------------------------------ Windows
def _lhm_controles(arbol):
    res = []

    def visitar(n, ruta):
        hijos = n.get("Children") or []
        if hijos:
            for h in hijos:
                visitar(h, ruta + [str(n.get("Text") or "")])
            return
        sid = str(n.get("SensorId") or "")
        if "/control/" in sid.lower():
            m = re.search(r"[-+]?\d+(?:[.,]\d+)?", str(n.get("Value") or ""))
            res.append(dict(id=sid, nombre=str(n.get("Text") or ""),
                            equipo=ruta[-2] if len(ruta) >= 2 else "",
                            valor=float(m.group().replace(",", ".")) if m else None))

    if arbol:
        visitar(arbol, [])
    return res


def _lhm_arbol():
    try:
        with urllib.request.urlopen(LHM_BASE + "/data.json", timeout=2) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None


def _lhm_fijar(sid, valor):
    v = "null" if valor is None else str(int(valor))
    url = LHM_BASE + "/Sensor?" + urllib.parse.urlencode({"action": "Set", "id": sid, "value": v})
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            return 200 <= r.status < 300
    except Exception:
        return False


def _win_ventiladores(arbol=None):
    arbol = arbol if arbol is not None else _lhm_arbol()
    res = []

    def visitar(n):
        hijos = n.get("Children") or []
        if hijos:
            for h in hijos:
                visitar(h)
            return
        sid = str(n.get("SensorId") or "").lower()
        if "/fan/" in sid:
            m = re.search(r"\d+(?:[.,]\d+)?", str(n.get("Value") or ""))
            if m:
                res.append(dict(rpm=round(float(m.group().replace(",", "."))), min=None, max=None,
                                nombre=str(n.get("Text") or "")))

    if arbol:
        visitar(arbol)
    return res


_GUID_RE = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"


class _GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]


def _guid_txt(g):
    d = bytes(g.d)
    return "%08x-%04x-%04x-%s-%s" % (g.a, g.b, g.c, d[:2].hex(), d[2:].hex())


def _guid(txt):
    import uuid
    u = uuid.UUID(txt)
    g = _GUID()
    g.a, g.b, g.c = u.fields[0], u.fields[1], u.fields[2]
    for i, x in enumerate(u.bytes[8:]):
        g.d[i] = x
    return g


def _win_overlay_leer():
    try:
        g = _GUID()
        f = ctypes.windll.powrprof.PowerGetEffectiveOverlayScheme
        f.argtypes = [ctypes.POINTER(_GUID)]
        f.restype = ctypes.c_uint32
        if f(ctypes.byref(g)) == 0:
            return _guid_txt(g)
    except Exception:
        pass
    return None


def _win_overlay_poner(txt):
    try:
        f = ctypes.windll.powrprof.PowerSetActiveOverlayScheme
        f.argtypes = [_GUID]
        f.restype = ctypes.c_uint32
        return f(_guid(txt)) == 0
    except Exception:
        return False


def _win_tope_leer():
    try:
        r = _correr(["powercfg", "/q", "SCHEME_CURRENT", "SUB_PROCESSOR", "PROCTHROTTLEMAX"])
        valores = re.findall(r":\s*0x([0-9a-fA-F]{8})\s*$", r.stdout.decode("cp850", "replace"), re.M)
        if len(valores) >= 2:
            return int(valores[-2], 16), int(valores[-1], 16)
    except Exception:
        pass
    return None


def _win_tope_poner(ac, dc):
    try:
        _correr(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PROCTHROTTLEMAX", str(int(ac))])
        _correr(["powercfg", "/setdcvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PROCTHROTTLEMAX", str(int(dc))])
        _correr(["powercfg", "/setactive", "SCHEME_CURRENT"])
        return _win_tope_leer() == (int(ac), int(dc))
    except Exception:
        return False


# ------------------------------------------------------------------ comun
_CAP = {"t": 0.0, "d": None}


def capacidades(fresco=False):
    """Que se puede hacer en este ordenador (cache de 30 s)."""
    if not fresco and _CAP["d"] is not None and time.time() - _CAP["t"] < 30:
        return _CAP["d"]
    _CAP["d"], _CAP["t"] = _capacidades(), time.time()
    return _CAP["d"]


def _capacidades():
    if ES_MAC:
        vents = _mac_ventiladores()
        return dict(sistema="mac", ventiladores=bool(vents), control=_mac_listo(),
                    necesita_ayudante=bool(vents) and not _mac_listo(), bajo_consumo=True)
    if ES_WIN:
        arbol = _lhm_arbol()
        return dict(sistema="windows", ventiladores=bool(_win_ventiladores(arbol)),
                    control=bool(_lhm_controles(arbol)), lhm=arbol is not None,
                    necesita_ayudante=False, bajo_consumo=True)
    return dict(sistema="otro", ventiladores=False, control=False, necesita_ayudante=False, bajo_consumo=False)


def _ventiladores_a(porcentaje):
    """porcentaje None = automatico. Devuelve True si al menos un ventilador obedecio."""
    if ES_MAC:
        if porcentaje is None:
            return _mac_ayudante("auto")[0]
        return _mac_ayudante("porcentaje", str(int(max(0, min(100, porcentaje)))))[0]
    if ES_WIN:
        ok = False
        for c in _lhm_controles(_lhm_arbol()):
            ok = _lhm_fijar(c["id"], porcentaje) or ok
        return ok
    return False


def _bajar_potencia(si):
    """Modo de bajo consumo durante el turbo; guarda lo que habia para devolverlo."""
    if ES_MAC:
        if si:
            if _est["potencia_guardada"] is None:
                try:
                    antes = json.loads(_mac_ayudante("estado")[1]).get("bajo_consumo")
                except Exception:
                    antes = None
                _est["potencia_guardada"] = {"mac_bajo": bool(antes)}
            return _mac_ayudante("bajo_consumo", "si")[0]
        g = _est["potencia_guardada"] or {}
        _est["potencia_guardada"] = None
        return _mac_ayudante("bajo_consumo", "si" if g.get("mac_bajo") else "no")[0]
    if ES_WIN:
        if si:
            if _est["potencia_guardada"] is None:
                _est["potencia_guardada"] = {"overlay": _win_overlay_leer(), "tope": _win_tope_leer()}
                _guardar()
            if _win_overlay_poner(OVERLAY_EFICIENCIA):
                _est["potencia_guardada"]["overlay_puesto"] = True
                _guardar()
                return True
            t = _est["potencia_guardada"].get("tope")
            return bool(t) and _win_tope_poner(min(t[0], TOPE_CPU_TURBO), min(t[1], TOPE_CPU_TURBO))
        g = _est["potencia_guardada"] or {}
        _est["potencia_guardada"] = None
        ok = True
        if g.get("overlay_puesto"):
            antes = g.get("overlay") if g.get("overlay") and re.fullmatch(_GUID_RE, g["overlay"]) else \
                "00000000-0000-0000-0000-000000000000"
            ok = _win_overlay_poner(antes) and ok
        if g.get("tope") and not g.get("overlay_puesto"):
            ok = _win_tope_poner(*g["tope"]) and ok
        return ok
    return False


def _aviso(txt):
    _est["aviso"], _est["aviso_t"] = txt, time.time()


def poner_modo(modo, porcentaje=None, minutos=0, por_guardian=False):
    """Cambia el modo. Devuelve (ok, mensaje)."""
    if modo not in ("auto", "manual", "max", "turbo"):
        return False, "Modo no valido."
    with _cerrojo:
        anterior = _est["modo"]
        if modo == "auto":
            ok_v = _ventiladores_a(None)
            if anterior == "turbo" or _est["potencia_guardada"] is not None:
                _bajar_potencia(False)
            _est.update(modo="auto", hasta=0, por_guardian=False)
            _guardar()
            _registrar("VENTILADORES", "automatico")
            return True, "Ventiladores en automatico." if ok_v else "Vuelto a automatico."
        if porcentaje is not None:
            _est["porcentaje"] = int(max(0, min(100, porcentaje)))
        objetivo = _est["porcentaje"] if modo == "manual" else 100
        ok_v = _ventiladores_a(objetivo)
        ok_p = True
        if modo == "turbo":
            ok_p = _bajar_potencia(True)
        elif anterior == "turbo":
            _bajar_potencia(False)
        if not ok_v and not (modo == "turbo" and ok_p):
            return False, "Este ordenador no deja mover los ventiladores."
        minutos = int(minutos or 0)
        _est.update(modo=modo, por_guardian=bool(por_guardian),
                    hasta=(time.time() + minutos * 60) if minutos > 0 else 0)
        _guardar()
        _registrar("VENTILADORES", modo + (" %d%%" % objetivo if modo == "manual" else "")
                   + (" (guardian)" if por_guardian else ""))
        if modo == "turbo":
            partes = []
            partes.append("ventiladores al maximo" if ok_v else "sin control de ventiladores")
            partes.append("CPU en bajo consumo" if ok_p else "sin poder bajar el consumo")
            return True, "Turbo enfriar activado: " + ", ".join(partes) + "."
        return True, "Hecho."


def poner_guardian(activo, umbral=None):
    with _cerrojo:
        _est["guardian"] = bool(activo)
        if umbral is not None:
            _est["umbral"] = int(max(60, min(100, umbral)))
        _guardar()
    return True


def estado():
    with _cerrojo:
        if ES_MAC:
            vents = _mac_ventiladores()
        elif ES_WIN:
            vents = _win_ventiladores()
        else:
            vents = []
        quedan = max(0, int(_est["hasta"] - time.time())) if _est["hasta"] else 0
        aviso = _est["aviso"] if time.time() - _est["aviso_t"] < 120 else ""
        return dict(ok=True, modo=_est["modo"], porcentaje=_est["porcentaje"], quedan=quedan,
                    por_guardian=_est["por_guardian"], guardian=_est["guardian"], umbral=_est["umbral"],
                    ventiladores=vents, historial=list(_hist)[-120:], aviso=aviso,
                    duraciones=list(DURACIONES), capacidades=capacidades())


def resumen():
    """Datos ligeros para /api/metrics (sin leer los sensores)."""
    disponible = ES_MAC or ES_WIN
    ult = _hist[-1] if _hist else None
    quedan = max(0, int(_est["hasta"] - time.time())) if _est["hasta"] else 0
    aviso = _est["aviso"] if time.time() - _est["aviso_t"] < 120 else ""
    return dict(disponible=disponible, modo=_est["modo"], quedan=quedan, guardian=_est["guardian"],
                umbral=_est["umbral"], rpm=ult[2] if ult else None, aviso=aviso)


def _paso():
    """Una vuelta de vigilancia (cada 5 s)."""
    try:
        t = _aux["leer_temp"]() if _aux["leer_temp"] else None
    except Exception:
        t = None
    try:
        vents = _mac_ventiladores() if ES_MAC else (_win_ventiladores() if ES_WIN else [])
    except Exception:
        vents = []
    rpm = round(sum(v["rpm"] for v in vents) / len(vents)) if vents else None
    _hist.append((int(time.time()), None if t is None else round(t, 1), rpm))
    with _cerrojo:
        modo = _est["modo"]
        if _est["hasta"] and time.time() >= _est["hasta"] and modo != "auto":
            poner_modo("auto")
            _aviso("Se acabo el tiempo: ventiladores en automatico.")
            return
        if t is None:
            return
        umbral = _est["umbral"]
        # Seguridad: en manual bajo y la CPU ardiendo -> al maximo.
        if modo == "manual" and _est["porcentaje"] < 100 and t >= 95:
            poner_modo("max", minutos=10)
            _aviso("CPU a %d grados: ventiladores al maximo por seguridad." % t)
            return
        if _est["guardian"] and modo == "auto":
            _aux["sobre"] = _aux["sobre"] + 1 if t >= umbral else 0
            if _aux["sobre"] >= 3:
                _aux["sobre"] = 0
                ok, _m = poner_modo("turbo", minutos=15, por_guardian=True)
                if ok:
                    _aviso("CPU a %d grados: Turbo enfriar activado solo." % t)
        elif modo == "turbo" and _est["por_guardian"]:
            _aux["bajo"] = _aux["bajo"] + 1 if t <= umbral - 12 else 0
            if _aux["bajo"] >= 24:
                _aux["bajo"] = 0
                poner_modo("auto")
                _aviso("CPU ya fresca: ventiladores en automatico.")


def _vigilar():
    while True:
        time.sleep(5)
        try:
            _paso()
        except Exception:
            pass


def _al_salir():
    try:
        if _est["modo"] != "auto" or _est["potencia_guardada"] is not None:
            poner_modo("auto")
    except Exception:
        pass


def iniciar(carpeta_datos, leer_temp, registrar=None):
    """Llamar una vez al arrancar el servidor."""
    if _aux["hilo"]:
        return
    _aux["leer_temp"], _aux["registrar"] = leer_temp, registrar
    _aux["archivo"] = os.path.join(carpeta_datos, "refrigeracion.json")
    try:
        with open(_aux["archivo"], encoding="utf-8") as f:
            g = json.load(f)
        _est["guardian"] = bool(g.get("guardian"))
        _est["umbral"] = int(g.get("umbral") or 90)
        _est["porcentaje"] = int(g.get("porcentaje") or 60)
        _est["potencia_guardada"] = g.get("potencia_guardada")
        if g.get("modo") not in (None, "auto") or _est["potencia_guardada"] is not None:
            _est["modo"] = g.get("modo") or "auto"
            threading.Thread(target=poner_modo, args=("auto",), daemon=True).start()
    except Exception:
        pass
    atexit.register(_al_salir)
    try:
        import signal
        anterior = signal.getsignal(signal.SIGTERM)

        def _terminar(n, f):
            _al_salir()
            if callable(anterior):
                anterior(n, f)
            else:
                os._exit(0)

        signal.signal(signal.SIGTERM, _terminar)
    except Exception:
        pass
    _aux["hilo"] = threading.Thread(target=_vigilar, daemon=True)
    _aux["hilo"].start()
