# Funciones propias de macOS para HocicoOS.
# app.py solo usa este archivo cuando funciona en un Mac (sys.platform == "darwin").
# Raton y teclado: Quartz (pide permiso de Accesibilidad).
# Captura de pantalla: la hace app.py con Pillow (pide permiso de Grabacion de pantalla).
# Volumen, apagado y similares: osascript y pmset (vienen con macOS).
# Temperatura de la CPU y ventiladores: smc_mac.py (sin permisos de administrador, Mac con Intel).
# Velocidad de internet: networkQuality (viene con macOS 12 o mas nuevo).

import json
import base64
import os
import plistlib
import platform
import subprocess
import tempfile
import time

ENV_UTF8 = dict(os.environ, LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8")

_MODS = {}
_MEDIA_COVER_CACHE = {"key": None, "portada": ""}


def _q():
    if "q" not in _MODS:
        import Quartz
        _MODS["q"] = Quartz
    return _MODS["q"]


def _correr(args, timeout=15, entrada=None):
    return subprocess.run(args, capture_output=True, timeout=timeout, input=entrada, env=ENV_UTF8)


def osa(*lineas, timeout=10):
    args = ["osascript"]
    for l in lineas:
        args += ["-e", l]
    try:
        r = _correr(args, timeout)
        return r.returncode == 0, (r.stdout or b"").decode("utf-8", "replace").strip()
    except Exception:
        return False, ""


def _media_artwork_music():
    ruta = ""
    try:
        fd, ruta = tempfile.mkstemp(prefix="hocico-media-", suffix=".jpg")
        os.close(fd)
        p = ruta.replace("\\", "\\\\").replace('"', '\\"')
        script = (
            'tell application "Music"\n'
            'if player state is stopped then return ""\n'
            'try\n'
            'set artData to data of artwork 1 of current track\n'
            'set f to open for access POSIX file "' + p + '" with write permission\n'
            'set eof f to 0\n'
            'write artData to f\n'
            'close access f\n'
            'return "ok"\n'
            'on error\n'
            'try\n'
            'close access f\n'
            'end try\n'
            'return ""\n'
            'end try\n'
            'end tell'
        )
        ok, _ = osa(script, timeout=8)
        if ok and os.path.isfile(ruta):
            with open(ruta, "rb") as f:
                data = f.read(2_000_000)
            if data:
                import base64
                mime = "image/png" if data.startswith(b"\x89PNG") else "image/jpeg"
                return "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii")
    except Exception:
        pass
    finally:
        if ruta:
            try:
                os.remove(ruta)
            except Exception:
                pass
    return ""


def media_nowplaying():
    """Metadatos de Spotify o Música, si alguno está reproduciendo."""
    for app_name in ("Spotify", "Music"):
        ok_running, running = osa('tell application "System Events" to return (name of processes) contains "' +
                                  app_name + '"', timeout=4)
        if not ok_running or running.strip().lower() != "true":
            continue
        script = (
            'tell application "' + app_name + '"\n'
            'if player state is stopped then return ""\n'
            'set t to current track\n'
            'set artUrl to ""\n'
            'try\n'
            'set artUrl to artwork url of t as text\n'
            'end try\n'
            'return (name of t as text) & tab & (artist of t as text) & tab & '
            '(album of t as text) & tab & (duration of t as text) & tab & '
            '(player position as text) & tab & (player state as text) & tab & artUrl\n'
            'end tell'
        )
        ok, salida = osa(script, timeout=4)
        if not ok or not salida:
            continue
        campos = salida.split("\t")
        if len(campos) < 6:
            continue
        try:
            duracion = float(campos[3] or 0)
            if app_name == "Spotify":  # Spotify devuelve la duración en milisegundos.
                duracion /= 1000.0
            posicion = float(campos[4] or 0)
        except (TypeError, ValueError):
            duracion, posicion = 0.0, 0.0
        portada = campos[6] if len(campos) > 6 else ""
        if app_name == "Music" and not portada:
            clave = (app_name, campos[0], campos[1], campos[2])
            if _MEDIA_COVER_CACHE["key"] != clave:
                _MEDIA_COVER_CACHE["key"] = clave
                _MEDIA_COVER_CACHE["portada"] = _media_artwork_music()
            portada = _MEDIA_COVER_CACHE["portada"]
        return dict(disponible=True, app=app_name, titulo=campos[0], artista=campos[1],
                    album=campos[2], duracion=max(0, duracion), posicion=max(0, posicion),
                    estado=campos[5].lower(), portada=portada)
    return dict(disponible=False)


def media_control(app_name, accion):
    if app_name not in ("Spotify", "Music") or accion not in ("toggle", "previous", "next", "play", "pause"):
        return False
    ok_running, running = osa('tell application "System Events" to return (name of processes) contains "' +
                              app_name + '"', timeout=4)
    if not ok_running or running.strip().lower() != "true":
        return False
    ordenes = {
        "toggle": "playpause", "previous": "previous track", "next": "next track",
        "play": "play", "pause": "pause",
    }
    ok, _ = osa('tell application "' + app_name + '" to ' + ordenes[accion], timeout=4)
    return ok


# ================= INFORMACION DEL EQUIPO =================
def nombre_cpu():
    try:
        r = _correr(["sysctl", "-n", "machdep.cpu.brand_string"], 5)
        t = (r.stdout or b"").decode("utf-8", "replace").strip()
        if t:
            return " ".join(t.split())
    except Exception:
        pass
    return platform.processor() or "CPU"


def nombre_sistema():
    v = platform.mac_ver()[0]
    return ("macOS " + v) if v else "macOS"


# El disco de datos de macOS (en "/" solo esta el sistema, de solo lectura)
DISCO = "/System/Volumes/Data" if os.path.isdir("/System/Volumes/Data") else "/"


def discos_texto(psutil):
    out = []
    for p in psutil.disk_partitions(all=False):
        m = p.mountpoint
        if m == DISCO:
            nombre = "Disco del Mac"
        elif m.startswith("/Volumes/"):
            nombre = m[len("/Volumes/"):]
        else:
            continue
        try:
            u = psutil.disk_usage(m)
            out.append("%s  %d%%  (%.0f GB libres de %.0f GB)" % (nombre, u.percent, u.free / 1e9, u.total / 1e9))
        except Exception:
            pass
    return "\n".join(out)


# ================= RATON =================
ESTADO = {"izq": False}


def pos_puntos():
    q = _q()
    p = q.CGEventGetLocation(q.CGEventCreate(None))
    return p.x, p.y


def _limites():
    q = _q()
    try:
        err, ids, n = q.CGGetActiveDisplayList(16, None, None)
        rects = [q.CGDisplayBounds(i) for i in ids[:n]]
    except Exception:
        rects = []
    if not rects:
        rects = [q.CGDisplayBounds(q.CGMainDisplayID())]
    x0 = min(r.origin.x for r in rects)
    y0 = min(r.origin.y for r in rects)
    x1 = max(r.origin.x + r.size.width for r in rects)
    y1 = max(r.origin.y + r.size.height for r in rects)
    return x0, y0, x1, y1


def _post(ev):
    q = _q()
    q.CGEventPost(q.kCGHIDEventTap, ev)


def raton_mover(dx, dy):
    q = _q()
    x, y = pos_puntos()
    x0, y0, x1, y1 = _limites()
    nx = min(max(x + dx, x0), x1 - 1)
    ny = min(max(y + dy, y0), y1 - 1)
    if ESTADO["izq"]:
        tipo = q.kCGEventLeftMouseDragged
    else:
        tipo = q.kCGEventMouseMoved
    ev = q.CGEventCreateMouseEvent(None, tipo, (nx, ny), q.kCGMouseButtonLeft)
    q.CGEventSetIntegerValueField(ev, q.kCGMouseEventDeltaX, int(dx))
    q.CGEventSetIntegerValueField(ev, q.kCGMouseEventDeltaY, int(dy))
    _post(ev)


def raton_pos(x, y):
    """Coloca el puntero en una coordenada normalizada de la pantalla principal."""
    q = _q()
    b = q.CGDisplayBounds(q.CGMainDisplayID())
    nx = min(max(float(x), 0.0), 1.0)
    ny = min(max(float(y), 0.0), 1.0)
    px = b.origin.x + min(max(nx * b.size.width, 0), b.size.width - 1)
    py = b.origin.y + min(max(ny * b.size.height, 0), b.size.height - 1)
    ev = q.CGEventCreateMouseEvent(None, q.kCGEventMouseMoved, (px, py), q.kCGMouseButtonLeft)
    _post(ev)


def raton_pos_pixel(x, y):
    q = _q()
    ev = q.CGEventCreateMouseEvent(None, q.kCGEventMouseMoved, (float(x), float(y)), q.kCGMouseButtonLeft)
    _post(ev)


def _botones():
    q = _q()
    return {
        "izq": (q.kCGEventLeftMouseDown, q.kCGEventLeftMouseUp, q.kCGMouseButtonLeft),
        "der": (q.kCGEventRightMouseDown, q.kCGEventRightMouseUp, q.kCGMouseButtonRight),
        "medio": (q.kCGEventOtherMouseDown, q.kCGEventOtherMouseUp, q.kCGMouseButtonCenter),
    }


def _evento_boton(tipo, boton, clics=1):
    q = _q()
    ev = q.CGEventCreateMouseEvent(None, tipo, pos_puntos(), boton)
    q.CGEventSetIntegerValueField(ev, q.kCGMouseEventClickState, clics)
    _post(ev)


def raton_clic(nombre, veces=1):
    abajo, arriba, boton = _botones()[nombre]
    for i in range(veces):
        _evento_boton(abajo, boton, i + 1)
        _evento_boton(arriba, boton, i + 1)
        if veces > 1:
            time.sleep(0.05)


def raton_izq(pulsado):
    abajo, arriba, boton = _botones()["izq"]
    _evento_boton(abajo if pulsado else arriba, boton)
    ESTADO["izq"] = bool(pulsado)


def raton_scroll(pasos):
    q = _q()
    ev = q.CGEventCreateScrollWheelEvent(None, q.kCGScrollEventUnitLine, 1, int(pasos) * 3)
    _post(ev)


def pos_cursor_px(ancho_img):
    # Posicion del cursor en pixeles de la captura (las pantallas Retina tienen 2 pixeles por punto)
    try:
        q = _q()
        x, y = pos_puntos()
        b = q.CGDisplayBounds(q.CGMainDisplayID())
        esc = float(ancho_img) / b.size.width if b.size.width else 1.0
        return (x - b.origin.x) * esc, (y - b.origin.y) * esc
    except Exception:
        return None


def capturar_pantalla():
    """Captura la pantalla en proceso con Quartz, sin lanzar 'screencapture'.

    PIL.ImageGrab en macOS crea un PNG de varios MB en disco por cada fotograma,
    y eso es lo que hacia que la transmision fuera lenta e inestable. Esto lee el
    buffer de la pantalla directamente: bastante mas rapido y sin archivos temporales.

    Se pide a resolucion "nominal" (1x): en una pantalla Retina son 1440x900 en vez
    de 2880x1800. Son 4 veces menos pixeles y, como al movil se le manda a ~760 px,
    no se pierde nada visible. Y se lee en BGRX, que descarta el alfa de una pasada
    (con BGRA + convert("RGB") se copiaban 15 MB por fotograma para nada).

    Devuelve una imagen PIL en RGB, o None si no se puede.
    """
    q = _q()
    ref = None
    try:
        ref = q.CGWindowListCreateImage(q.CGRectInfinite, q.kCGWindowListOptionOnScreenOnly,
                                        q.kCGNullWindowID, q.kCGWindowImageNominalResolution)
    except Exception:
        ref = None
    if ref is None:                      # por si esa funcion no estuviera disponible
        try:
            ref = q.CGDisplayCreateImage(q.CGMainDisplayID())
        except Exception:
            return None
    if ref is None:
        return None
    try:
        ancho = q.CGImageGetWidth(ref)
        alto = q.CGImageGetHeight(ref)
        por_fila = q.CGImageGetBytesPerRow(ref)
        datos = q.CGDataProviderCopyData(q.CGImageGetDataProvider(ref))
        if datos is None or not ancho or not alto:
            return None
        from PIL import Image
        return Image.frombuffer("RGB", (ancho, alto), bytes(datos), "raw", "BGRX", por_fila, 1)
    except Exception:
        return None


def _ventanas_quartz():
    q = _q()
    try:
        opciones = q.kCGWindowListOptionOnScreenOnly | getattr(q, "kCGWindowListExcludeDesktopElements", 0)
        items = q.CGWindowListCopyWindowInfo(opciones, q.kCGNullWindowID) or []
    except Exception:
        return []
    res = []
    for w in items:
        try:
            if int(w.get(q.kCGWindowLayer, 0) or 0) != 0:
                continue
            wid = int(w.get(q.kCGWindowNumber, 0) or 0)
            pid = int(w.get(q.kCGWindowOwnerPID, 0) or 0)
            nombre = str(w.get(q.kCGWindowOwnerName, "") or "").strip()
            titulo = str(w.get(q.kCGWindowName, "") or "").strip()
            b = w.get(q.kCGWindowBounds) or {}
            x, y = float(b.get("X", 0)), float(b.get("Y", 0))
            ancho, alto = float(b.get("Width", 0)), float(b.get("Height", 0))
            if not wid or not pid or ancho < 80 or alto < 60 or not (nombre or titulo):
                continue
            res.append(dict(id=str(wid), pid=pid, app=nombre or titulo, nombre=titulo or nombre,
                            left=x, top=y, right=x + ancho, bottom=y + alto,
                            width=ancho, height=alto))
        except Exception:
            continue
    return res


_ICONOS_VENTANA = {}


def _icono_ventana(pid):
    ahora = time.time()
    guardado = _ICONOS_VENTANA.get(int(pid))
    if guardado and ahora - guardado[0] < 300:
        return guardado[1]
    icono = ""
    try:
        import AppKit
        app = AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(int(pid))
        if app:
            url = app.executableURL()
            if url:
                nsimg = AppKit.NSWorkspace.sharedWorkspace().iconForFile_(url.path())
                rep = AppKit.NSBitmapImageRep.alloc().initWithData_(nsimg.TIFFRepresentation())
                data = rep.representationUsingType_properties_(AppKit.NSPNGFileType, {})
                if data:
                    icono = "data:image/png;base64," + base64.b64encode(bytes(data)).decode("ascii")
    except Exception:
        pass
    _ICONOS_VENTANA[int(pid)] = (ahora, icono)
    return icono


def ventanas_abiertas():
    """Ventanas normales visibles, con ID, límites e icono si macOS lo facilita."""
    salida = []
    for v in _ventanas_quartz():
        item = dict(v)
        item["icono"] = _icono_ventana(v["pid"])
        salida.append(item)
    return salida


def ventana_info(window_id):
    try:
        ident = str(int(window_id))
    except Exception:
        return None
    for v in _ventanas_quartz():
        if v["id"] == ident:
            return v
    return None


def ventana_frente(window_id):
    v = ventana_info(window_id)
    if not v:
        return False
    try:
        import AppKit
        app = AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(v["pid"])
        if not app:
            return False
        app.activateWithOptions_(AppKit.NSApplicationActivateIgnoringOtherApps)
        return True
    except Exception:
        return False


def capturar_ventana(window_id):
    """Captura únicamente una ventana Quartz, sin incluir el resto del escritorio."""
    q = _q()
    try:
        ident = int(window_id)
        opcion = getattr(q, "kCGWindowListOptionIncludingWindow", q.kCGWindowListOptionOnScreenOnly)
        flags = getattr(q, "kCGWindowImageBoundsIgnoreFraming", 0)
        ref = q.CGWindowListCreateImage(q.CGRectNull, opcion, ident, flags)
        if ref is None:
            return None
        ancho, alto = q.CGImageGetWidth(ref), q.CGImageGetHeight(ref)
        por_fila = q.CGImageGetBytesPerRow(ref)
        datos = q.CGDataProviderCopyData(q.CGImageGetDataProvider(ref))
        if not datos or not ancho or not alto:
            return None
        from PIL import Image
        return Image.frombuffer("RGB", (ancho, alto), bytes(datos), "raw", "BGRX", por_fila, 1)
    except Exception:
        return None


def accesibilidad_ok():
    """True si el proceso tiene permiso de Accesibilidad (sin mostrar ningun aviso)."""
    ahora = time.time()
    if ESTADO.get("acc_ok") is not None and ahora - ESTADO.get("acc_visto", 0) < 2:
        return ESTADO["acc_ok"]
    ok = False
    try:
        import HIServices
        ok = bool(HIServices.AXIsProcessTrusted())
    except Exception:
        ok = True
    ESTADO["acc_ok"] = ok
    ESTADO["acc_visto"] = ahora
    return ok


# ================= TECLADO =================
# Codigos de tecla de macOS
TECLAS = {
    "enter": 36, "backspace": 51, "esc": 53, "tab": 48, "delete": 117, "space": 49,
    "up": 126, "down": 125, "left": 123, "right": 124,
}
TECLA_CMD = 55
TECLA_CTRL = 59
TECLA_F11 = 103
TECLA_Q = 12
TECLAS_MOD = {"ctrl": 59, "alt": 58, "shift": 56, "cmd": 55}


def pulsar(codigo, flags=0):
    q = _q()
    for abajo in (True, False):
        ev = q.CGEventCreateKeyboardEvent(None, codigo, abajo)
        if flags:
            q.CGEventSetFlags(ev, flags)
        _post(ev)


def _mod(codigo, abajo, flags):
    q = _q()
    ev = q.CGEventCreateKeyboardEvent(None, codigo, abajo)
    q.CGEventSetFlags(ev, flags if abajo else 0)
    _post(ev)


def modificador(nombre, abajo, activos=()):
    """Mantiene o suelta una tecla modificadora con los flags actuales de Quartz."""
    q = _q()
    codigo = TECLAS_MOD[nombre]
    flags = flags_modificadores(activos)
    ev = q.CGEventCreateKeyboardEvent(None, codigo, bool(abajo))
    q.CGEventSetFlags(ev, flags)
    _post(ev)


def flags_modificadores(activos=()):
    q = _q()
    mascaras = {
        "ctrl": q.kCGEventFlagMaskControl,
        "alt": q.kCGEventFlagMaskAlternate,
        "shift": q.kCGEventFlagMaskShift,
        "cmd": q.kCGEventFlagMaskCommand,
    }
    flags = 0
    for nombre in activos:
        flags |= mascaras.get(nombre, 0)
    return flags


def combo(nombre):
    q = _q()
    if nombre == "alt_tab":
        # En Mac es Cmd + Tab (cambiar a la aplicacion anterior)
        f = q.kCGEventFlagMaskCommand
        _mod(TECLA_CMD, True, f)
        time.sleep(0.05)
        pulsar(TECLAS["tab"], f)
        time.sleep(0.05)
        _mod(TECLA_CMD, False, 0)
        return True
    if nombre == "win_d":
        # "Mostrar escritorio" (F11 en macOS)
        pulsar(TECLA_F11, q.kCGEventFlagMaskSecondaryFn)
        return True
    return False


def escribir(texto):
    q = _q()
    for i, linea in enumerate(texto.replace("\r", "").split("\n")):
        if i > 0:
            pulsar(TECLAS["enter"])
        for c in linea:
            n = len(c.encode("utf-16-le")) // 2
            for abajo in (True, False):
                ev = q.CGEventCreateKeyboardEvent(None, 0, abajo)
                q.CGEventKeyboardSetUnicodeString(ev, n, c)
                _post(ev)
            time.sleep(0.004)


# ================= TECLAS MULTIMEDIA =================
MULTIMEDIA = {"play": 16, "next": 17, "prev": 18}


def tecla_multimedia(nombre):
    from AppKit import NSEvent
    codigo = MULTIMEDIA[nombre]
    for estado in (0xA, 0xB):
        ev = NSEvent.otherEventWithType_location_modifierFlags_timestamp_windowNumber_context_subtype_data1_data2_(
            14, (0, 0), estado << 8, 0, 0, None, 8, (codigo << 16) | (estado << 8), -1)
        _post(ev.CGEvent())
        time.sleep(0.02)


# ================= VOLUMEN =================
def vol_leer():
    ok, out = osa("set s to get volume settings",
                  'return ((output volume of s) as text) & "," & ((output muted of s) as text)')
    try:
        a, b = out.split(",")
        return dict(real=True, nivel=int(round(float(a))), mute=(b.strip() == "true"))
    except Exception:
        return dict(real=False)


def vol_operar(nivel=None, mute=None):
    try:
        if nivel is not None:
            n = max(0, min(100, int(nivel)))
            osa("set volume output volume %d" % n)
            if mute is None and n > 0:
                osa("set volume output muted false")
        if mute is not None:
            if mute == "toggle":
                est = vol_leer()
                if not est.get("real"):
                    return dict(real=False)
                mute = not est["mute"]
            osa("set volume output muted %s" % ("true" if mute else "false"))
        return vol_leer()
    except Exception:
        return dict(real=False)


def vol_pasos(n):
    # Una pulsacion de volumen en Windows sube o baja un 2 %; aqui igual.
    est = vol_leer()
    if not est.get("real"):
        return False
    vol_operar(nivel=max(0, min(100, est["nivel"] + 2 * n)))
    return True


def tecla(accion, veces=1):
    if accion == "vol_up":
        return vol_pasos(veces)
    if accion == "vol_down":
        return vol_pasos(-veces)
    if accion == "mute":
        return vol_operar(mute="toggle").get("real", False)
    if accion in MULTIMEDIA:
        for _ in range(veces):
            tecla_multimedia(accion)
            time.sleep(0.05)
        return True
    return False


# ================= ENERGIA =================
def bloquear():
    q = _q()
    try:
        pulsar(TECLA_Q, q.kCGEventFlagMaskCommand | q.kCGEventFlagMaskControl)
    except Exception:
        _correr(["pmset", "displaysleepnow"], 10)


APAGAR = ["osascript", "-e", 'tell application "System Events" to shut down']
REINICIAR = ["osascript", "-e", 'tell application "System Events" to restart']
SUSPENDER = ["pmset", "sleepnow"]


# ================= PORTAPAPELES =================
def clip_leer():
    r = _correr(["pbpaste"], 10)
    return (r.stdout or b"").decode("utf-8", "replace")[:20000]


def clip_escribir(texto):
    r = _correr(["pbcopy"], 10, entrada=texto.encode("utf-8"))
    return r.returncode == 0


# ================= ABRIR PROGRAMAS Y CARPETAS =================
def abrir(destino):
    try:
        r = _correr(["open", destino], 20)
        return r.returncode == 0
    except Exception:
        return False


CARPETAS_APPS = [
    "/Applications",
    "/Applications/Utilities",
    "/System/Applications",
    "/System/Applications/Utilities",
    os.path.join(os.path.expanduser("~"), "Applications"),
]


def escanear_apps():
    res = []
    for base in CARPETAS_APPS:
        try:
            nombres = sorted(os.listdir(base))
        except Exception:
            continue
        for f in nombres:
            if f.lower().endswith(".app") and not f.startswith("."):
                res.append((f[:-4], os.path.join(base, f)))
    return res


# Procesos de macOS que no se pueden cerrar desde el movil (en minusculas)
PROTEGIDOS = {
    "kernel_task", "launchd", "windowserver", "loginwindow", "finder", "dock", "systemuiserver",
    "controlcenter", "coreaudiod", "mds", "mds_stores", "mdworker", "mdworker_shared", "cfprefsd",
    "distnoted", "securityd", "trustd", "opendirectoryd", "logd", "syslogd", "notifyd", "configd",
    "powerd", "coreservicesd", "sharingd", "bluetoothd", "airportd", "hidd", "usernoted",
    "python", "python3", "python3.12", "panelpc", "terminal", "tailscale", "tailscaled",
    "io.tailscale.ipn.macsys.network-extension", "io.tailscale.ipn.macos.network-extension",
}


# ================= PERMISOS =================
def permisos(pedir=True):
    """Devuelve (accesibilidad, grabacion_pantalla). Si pedir, macOS muestra su aviso."""
    acc = None
    pant = None
    try:
        import HIServices
        if pedir:
            acc = bool(HIServices.AXIsProcessTrustedWithOptions({"AXTrustedCheckOptionPrompt": True}))
        else:
            acc = bool(HIServices.AXIsProcessTrusted())
    except Exception:
        pass
    try:
        q = _q()
        pant = bool(q.CGPreflightScreenCaptureAccess())
        if not pant and pedir:
            q.CGRequestScreenCaptureAccess()
    except Exception:
        pass
    return acc, pant


# ---- Sensores y velocidad de internet ----

def sensores_cpu():
    """(temperatura, vatios) de la CPU; None en lo que este Mac no permita leer."""
    try:
        import smc_mac
        return smc_mac.cpu()
    except Exception:
        return None, None


def consumo_total():
    try:
        import smc_mac
        return smc_mac.consumo_total()
    except Exception:
        return None


def ventiladores():
    try:
        import smc_mac
        return smc_mac.ventiladores()
    except Exception:
        return []


def _mbps(bits):
    return ("%.1f" % (bits / 1e6)).replace(".", ",") + " Mbps"


def velocidad_internet():
    """Mide bajada, subida y latencia con la herramienta de macOS. None si no esta disponible."""
    try:
        r = _correr(["networkQuality", "-c"], timeout=90)
        texto = r.stdout.decode("utf-8", "replace")
        d = json.loads(texto[texto.index("{"):])
    except Exception:
        return None
    lineas = []
    if d.get("dl_throughput"):
        lineas.append("Bajada: " + _mbps(d["dl_throughput"]))
    if d.get("ul_throughput"):
        lineas.append("Subida: " + _mbps(d["ul_throughput"]))
    if d.get("base_rtt"):
        lineas.append("Latencia: %d ms" % round(d["base_rtt"]))
    rpm = d.get("responsiveness") or d.get("dl_responsiveness")
    if rpm:
        calidad = "alta" if rpm >= 1000 else ("media" if rpm >= 300 else "baja")
        lineas.append("Respuesta de la red: %s (%d RPM)" % (calidad, round(rpm)))
    if d.get("interface_name"):
        lineas.append("Conexion: " + d["interface_name"])
    return "\n".join(lineas) or None


# ---- Bateria (ioreg, sin permisos especiales) ----
_BAT = {"t": 0.0, "d": None}


def bateria():
    """Datos de la bateria interna del Mac, o None si no tiene (cache de 10 s)."""
    ahora = time.time()
    if ahora - _BAT["t"] < 10:
        return _BAT["d"]
    d = None
    try:
        r = _correr(["ioreg", "-rn", "AppleSmartBattery", "-a"], timeout=5)
        lista = plistlib.loads(r.stdout) if r.stdout.strip() else []
        b = lista[0] if lista else None
        if b and b.get("BatteryInstalled", True):
            v = (b.get("Voltage") or 0) / 1000.0
            a = (b.get("InstantAmperage") or b.get("Amperage") or 0) / 1000.0
            maxima = b.get("AppleRawMaxCapacity") or b.get("MaxCapacity")
            diseno = b.get("DesignCapacity") or (b.get("BatteryData") or {}).get("DesignCapacity")
            temp = b.get("Temperature")
            d = dict(
                ciclos=b.get("CycleCount"),
                ciclos_diseno=b.get("DesignCycleCount9C"),
                cap_max=maxima, cap_diseno=diseno,
                salud=round(100.0 * maxima / diseno) if maxima and diseno else None,
                temp=round(temp / 100.0, 1) if temp else None,
                voltios=round(v, 2) if v else None,
                amperios=round(a, 2),
                vatios=round(abs(v * a), 1) if v and a else 0.0,
                cargando=bool(b.get("IsCharging")),
                enchufado=bool(b.get("ExternalConnected")),
                completa=bool(b.get("FullyCharged")),
                fabricante=b.get("Manufacturer") or "",
            )
    except Exception:
        d = None
    _BAT["t"], _BAT["d"] = ahora, d
    return d
