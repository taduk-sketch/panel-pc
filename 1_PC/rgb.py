# Iluminacion RGB de HocicoOS a traves de OpenRGB.
#
# OpenRGB tiene que estar abierto con su servidor encendido (en OpenRGB 1.0 va
# encendido de serie, Settings > Server; en versiones anteriores, pestana
# "SDK Server" > Start Server). Por defecto en 127.0.0.1:6742. HocicoOS habla
# con el directamente por su protocolo, sin librerias extra.
#
# Que se puede hacer:
#   - ver los dispositivos (placa, RAM, grafica, ventiladores, teclado...)
#   - poner un color a todo o a un solo dispositivo
#   - brillo (en color fijo se aplica bajando el color; en efectos, si el
#     dispositivo lo permite)
#   - efectos del propio dispositivo (arcoiris, respiracion, ciclo...)
#   - perfiles guardados en OpenRGB (cargar y guardar)
#   - apagar y volver a encender las luces
#   - "luces segun la temperatura": azul en frio, verde, amarillo, naranja y
#     rojo cuando la CPU se calienta
#   - ordenes de voz ("luces en rojo", "apaga las luces", "luces arcoiris"...)
import json
import os
import socket
import struct
import threading
import time

HOST = "127.0.0.1"
PUERTO = 6742
VERSION_CLIENTE = 3          # protocolo que sabemos leer (OpenRGB 0.9+ usa 3 o mas)
NOMBRE_CLIENTE = "HocicoOS"

# Identificadores de paquete del protocolo de OpenRGB
P_NUM_CONTROLADORES = 0
P_DATOS_CONTROLADOR = 1
P_VERSION = 40
P_NOMBRE_CLIENTE = 50
P_LISTA_CAMBIADA = 100
P_LISTA_PERFILES = 150
P_GUARDAR_PERFIL = 151
P_CARGAR_PERFIL = 152
P_ACTUALIZAR_LEDS = 1050
P_MODO_PERSONAL = 1100
P_ACTUALIZAR_MODO = 1101

F_BRILLO = 1 << 4
F_COLOR_POR_LED = 1 << 5
F_COLOR_DEL_MODO = 1 << 6
COLOR_NINGUNO, COLOR_POR_LED, COLOR_DEL_MODO, COLOR_ALEATORIO = 0, 1, 2, 3

TIPOS = {
    0: "Placa base", 1: "Memoria RAM", 2: "Tarjeta grafica", 3: "Refrigeracion",
    4: "Tira LED", 5: "Teclado", 6: "Raton", 7: "Alfombrilla", 8: "Auriculares",
    9: "Soporte de auriculares", 10: "Mando", 11: "Bombilla", 12: "Altavoz",
    13: "Virtual", 14: "Almacenamiento", 15: "Caja", 16: "Microfono",
    17: "Accesorio", 18: "Teclado numerico", 19: "Portatil", 20: "Monitor",
}

# Colores con nombre (para la voz y los botones rapidos)
COLORES = {
    "rojo": (255, 0, 0), "verde": (0, 255, 0), "azul": (0, 0, 255),
    "blanco": (255, 255, 255), "amarillo": (255, 200, 0), "naranja": (255, 90, 0),
    "morado": (150, 0, 255), "violeta": (150, 0, 255), "lila": (200, 120, 255),
    "rosa": (255, 40, 150), "cian": (0, 220, 255), "celeste": (0, 220, 255),
    "turquesa": (0, 255, 180), "magenta": (255, 0, 255),
}

# Rampa de "luces segun la temperatura" (grados CPU -> color)
RAMPA_TEMP = [(40, (0, 90, 255)), (55, (0, 255, 120)), (68, (255, 210, 0)),
              (78, (255, 90, 0)), (88, (255, 0, 0))]

_cerrojo = threading.RLock()
_con = {"sock": None, "version": 0, "cache": None, "cache_t": 0.0, "error": ""}
_est = {"color": [0, 120, 255], "brillo": 100, "efecto": "", "encendido": True,
        "temperatura": False, "dispositivo": None}
_aux = {"archivo": None, "leer_temp": None, "registrar": None, "hilo": None,
        "ult_temp_color": None}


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
        tmp = _aux["archivo"] + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_est, f)
        os.replace(tmp, _aux["archivo"])
    except Exception:
        pass


def _cargar():
    try:
        with open(_aux["archivo"], encoding="utf-8") as f:
            d = json.load(f)
        for k in _est:
            if k in d:
                _est[k] = d[k]
    except Exception:
        pass


def hex_a_rgb(txt):
    t = str(txt or "").strip().lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    if len(t) != 6:
        raise ValueError("color")
    return [int(t[0:2], 16), int(t[2:4], 16), int(t[4:6], 16)]


def rgb_a_hex(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v))) for v in c[:3])


def _con_brillo(c, brillo):
    b = max(0, min(100, int(brillo))) / 100.0
    return [int(round(v * b)) for v in c[:3]]


# ------------------------------------------------------------------ protocolo
def _cerrar():
    s = _con["sock"]
    _con["sock"] = None
    _con["cache"] = None
    if s:
        try:
            s.close()
        except Exception:
            pass


def _enviar(pid, datos=b"", disp=0):
    _con["sock"].sendall(struct.pack("<4sIII", b"ORGB", disp, pid, len(datos)) + datos)


def _leer_n(n):
    s = _con["sock"]
    trozos = []
    while n > 0:
        b = s.recv(n)
        if not b:
            raise ConnectionError("OpenRGB cerro la conexion")
        trozos.append(b)
        n -= len(b)
    return b"".join(trozos)


def _recibir(pid_esperado):
    # Lee paquetes hasta el que esperamos. Los avisos de "lista cambiada" que
    # OpenRGB manda por su cuenta se apuntan y se saltan.
    while True:
        magia, _disp, pid, tam = struct.unpack("<4sIII", _leer_n(16))
        if magia != b"ORGB":
            raise ConnectionError("Respuesta rara de OpenRGB")
        datos = _leer_n(tam) if tam else b""
        if pid == P_LISTA_CAMBIADA:
            _con["cache"] = None
            continue
        if pid == pid_esperado:
            return datos


def _conectar():
    if _con["sock"]:
        return
    s = socket.create_connection((HOST, PUERTO), timeout=3)
    s.settimeout(5)
    _con["sock"] = s
    try:
        _enviar(P_NOMBRE_CLIENTE, NOMBRE_CLIENTE.encode() + b"\0")
        _enviar(P_VERSION, struct.pack("<I", VERSION_CLIENTE))
        try:
            srv = struct.unpack("<I", _recibir(P_VERSION)[:4])[0]
        except socket.timeout:
            srv = 0   # OpenRGB muy antiguo: no contesta a la version
        _con["version"] = min(VERSION_CLIENTE, srv)
        _con["error"] = ""
    except Exception:
        _cerrar()
        raise


def _peticion(fn):
    # Ejecuta fn() con conexion; si se corto, reconecta una vez.
    with _cerrojo:
        for intento in (1, 2):
            try:
                _conectar()
                return fn()
            except (OSError, ConnectionError, struct.error) as e:
                _cerrar()
                _con["error"] = str(e)
                if intento == 2:
                    raise


class _Lector:
    def __init__(self, b):
        self.b, self.i = b, 0

    def u16(self):
        v = struct.unpack_from("<H", self.b, self.i)[0]
        self.i += 2
        return v

    def u32(self):
        v = struct.unpack_from("<I", self.b, self.i)[0]
        self.i += 4
        return v

    def i32(self):
        v = struct.unpack_from("<i", self.b, self.i)[0]
        self.i += 4
        return v

    def txt(self):
        n = self.u16()
        v = self.b[self.i:self.i + n]
        self.i += n
        return v.rstrip(b"\0").decode("utf-8", "replace")

    def color(self):
        r, g, b, _ = struct.unpack_from("<BBBB", self.b, self.i)
        self.i += 4
        return [r, g, b]


def _leer_controlador(datos, ver):
    L = _Lector(datos)
    L.u32()  # tamano total
    c = {"tipo": L.i32(), "nombre": L.txt()}
    c["fabricante"] = L.txt() if ver >= 1 else ""
    c["descripcion"] = L.txt()
    L.txt()  # version
    L.txt()  # serie
    L.txt()  # ubicacion
    n_modos = L.u16()
    c["modo_activo"] = L.i32()
    modos = []
    for _ in range(n_modos):
        m = {"nombre": L.txt(), "valor": L.i32(), "flags": L.u32(),
             "vel_min": L.u32(), "vel_max": L.u32()}
        if ver >= 3:
            m["bri_min"], m["bri_max"] = L.u32(), L.u32()
        else:
            m["bri_min"] = m["bri_max"] = 0
        m["col_min"], m["col_max"], m["vel"] = L.u32(), L.u32(), L.u32()
        m["bri"] = L.u32() if ver >= 3 else 0
        m["dir"], m["modo_color"] = L.u32(), L.u32()
        m["colores"] = [L.color() for _ in range(L.u16())]
        modos.append(m)
    c["modos"] = modos
    zonas = []
    for _ in range(L.u16()):
        z = {"nombre": L.txt(), "tipo": L.i32(), "min": L.u32(), "max": L.u32(), "leds": L.u32()}
        tam_matriz = L.u16()
        L.i += tam_matriz
        zonas.append(z)
    c["zonas"] = zonas
    n_leds = L.u16()
    for _ in range(n_leds):
        L.txt()
        L.u32()
    c["num_leds"] = n_leds
    c["colores"] = [L.color() for _ in range(L.u16())]
    return c


def _modo_a_bytes(m, ver):
    b = bytearray()
    nombre = m["nombre"].encode("utf-8") + b"\0"
    b += struct.pack("<H", len(nombre)) + nombre
    b += struct.pack("<iIII", m["valor"], m["flags"], m["vel_min"], m["vel_max"])
    if ver >= 3:
        b += struct.pack("<II", m["bri_min"], m["bri_max"])
    b += struct.pack("<III", m["col_min"], m["col_max"], m["vel"])
    if ver >= 3:
        b += struct.pack("<I", m["bri"])
    b += struct.pack("<II", m["dir"], m["modo_color"])
    b += struct.pack("<H", len(m["colores"]))
    for c in m["colores"]:
        b += struct.pack("<BBBB", c[0], c[1], c[2], 0)
    return bytes(b)


def _dispositivos(fresco=False):
    if not fresco and _con["cache"] is not None and time.time() - _con["cache_t"] < 30:
        return _con["cache"]

    def hacer():
        _enviar(P_NUM_CONTROLADORES)
        n = struct.unpack("<I", _recibir(P_NUM_CONTROLADORES)[:4])[0]
        ver = _con["version"]
        lista = []
        for i in range(n):
            _enviar(P_DATOS_CONTROLADOR, struct.pack("<I", ver) if ver else b"", i)
            c = _leer_controlador(_recibir(P_DATOS_CONTROLADOR), ver)
            c["id"] = i
            lista.append(c)
        return lista

    lista = _peticion(hacer)
    _con["cache"], _con["cache_t"] = lista, time.time()
    return lista


def _elegir(disp):
    lista = _dispositivos()
    if disp is None or disp == "":
        return lista
    return [c for c in lista if c["id"] == int(disp)]


def _poner_color_dispositivo(c, color):
    if not c["num_leds"]:
        return

    def hacer():
        _enviar(P_MODO_PERSONAL, b"", c["id"])
        cuerpo = struct.pack("<H", c["num_leds"]) + struct.pack("<BBBB", color[0], color[1], color[2], 0) * c["num_leds"]
        _enviar(P_ACTUALIZAR_LEDS, struct.pack("<I", len(cuerpo) + 4) + cuerpo, c["id"])

    _peticion(hacer)


def _poner_modo_dispositivo(c, idx, color=None, brillo=None):
    m = dict(c["modos"][idx])
    if color is not None and m["flags"] & F_COLOR_DEL_MODO and m["col_max"] > 0:
        m["modo_color"] = COLOR_DEL_MODO
        m["colores"] = [list(color)] * max(1, m["col_min"])
    if brillo is not None and m["flags"] & F_BRILLO and m["bri_max"] != m["bri_min"]:
        lo, hi = m["bri_min"], m["bri_max"]
        m["bri"] = int(round(lo + (hi - lo) * max(0, min(100, brillo)) / 100.0))
    cuerpo = struct.pack("<i", idx) + _modo_a_bytes(m, _con["version"])

    def hacer():
        _enviar(P_ACTUALIZAR_MODO, struct.pack("<I", len(cuerpo) + 4) + cuerpo, c["id"])

    _peticion(hacer)


def _buscar_modo(c, nombre):
    n = str(nombre or "").strip().lower()
    for i, m in enumerate(c["modos"]):
        if m["nombre"].lower() == n:
            return i
    return -1


# ------------------------------------------------------------------ acciones
def _aplicar_color(color, disp=None):
    final = _con_brillo(color, _est["brillo"])
    for c in _elegir(disp):
        _poner_color_dispositivo(c, final)
    _con["cache"] = None   # que la lista muestre ya el color nuevo


def poner_color(txt_color, disp=None):
    try:
        color = hex_a_rgb(txt_color) if not isinstance(txt_color, (list, tuple)) else list(txt_color)[:3]
    except ValueError:
        return False, "Color no valido."
    try:
        _aplicar_color(color, disp)
    except Exception as e:
        return False, _msg_error(e)
    with _cerrojo:
        _est.update(color=color, efecto="", encendido=True, dispositivo=disp)
        if disp in (None, ""):
            _est["temperatura"] = False
    _guardar()
    _registrar("RGB_COLOR", rgb_a_hex(color))
    return True, "Luces en " + rgb_a_hex(color) + "."


def poner_brillo(brillo):
    try:
        brillo = max(0, min(100, int(brillo)))
    except Exception:
        return False, "Brillo no valido."
    _est["brillo"] = brillo
    try:
        if _est["encendido"] and not _est["temperatura"]:
            if _est["efecto"]:
                for c in _elegir(_est["dispositivo"]):
                    i = _buscar_modo(c, _est["efecto"])
                    if i >= 0:
                        _poner_modo_dispositivo(c, i, brillo=brillo)
            else:
                _aplicar_color(_est["color"], _est["dispositivo"])
        elif _est["temperatura"]:
            _aux["ult_temp_color"] = None   # que el vigilante lo repinte ya
    except Exception as e:
        return False, _msg_error(e)
    _guardar()
    return True, "Brillo al %d %%." % brillo


def poner_efecto(nombre, disp=None):
    hechos = 0
    try:
        for c in _elegir(disp):
            i = _buscar_modo(c, nombre)
            if i >= 0:
                _poner_modo_dispositivo(c, i, color=_est["color"], brillo=_est["brillo"])
                hechos += 1
    except Exception as e:
        return False, _msg_error(e)
    if not hechos:
        return False, "Ningun dispositivo tiene el efecto " + str(nombre) + "."
    with _cerrojo:
        _est.update(efecto=str(nombre), encendido=True, dispositivo=disp)
        if disp in (None, ""):
            _est["temperatura"] = False
    _con["cache"] = None
    _guardar()
    _registrar("RGB_EFECTO", str(nombre))
    return True, "Efecto %s en %d dispositivo%s." % (nombre, hechos, "" if hechos == 1 else "s")


def apagar():
    try:
        for c in _elegir(None):
            i = _buscar_modo(c, "Off")
            if i >= 0:
                _poner_modo_dispositivo(c, i)
            else:
                _poner_color_dispositivo(c, [0, 0, 0])
    except Exception as e:
        return False, _msg_error(e)
    _est["encendido"] = False
    _con["cache"] = None
    _guardar()
    _registrar("RGB_APAGAR")
    return True, "Luces apagadas."


def encender():
    _est["encendido"] = True
    if _est["temperatura"]:
        _aux["ult_temp_color"] = None
        _guardar()
        return True, "Luces encendidas (segun la temperatura)."
    if _est["efecto"]:
        return poner_efecto(_est["efecto"], _est["dispositivo"])
    return poner_color(_est["color"], _est["dispositivo"])


def poner_temperatura(activo):
    _est["temperatura"] = bool(activo)
    _est["encendido"] = True
    _aux["ult_temp_color"] = None
    _guardar()
    if activo:
        _paso_temperatura()
        return True, "Luces segun la temperatura de la CPU."
    return encender()


def perfiles():
    if _con["version"] < 2:
        return []

    def hacer():
        _enviar(P_LISTA_PERFILES)
        L = _Lector(_recibir(P_LISTA_PERFILES))
        L.u32()
        return [L.txt() for _ in range(L.u16())]

    return _peticion(hacer)


def cargar_perfil(nombre):
    nombre = str(nombre or "").strip()
    if not nombre:
        return False, "Falta el nombre del perfil."
    try:
        _peticion(lambda: _enviar(P_CARGAR_PERFIL, nombre.encode("utf-8") + b"\0"))
    except Exception as e:
        return False, _msg_error(e)
    _est.update(temperatura=False, encendido=True, efecto="")
    _con["cache"] = None
    _guardar()
    _registrar("RGB_PERFIL", nombre)
    return True, "Perfil " + nombre + " cargado."


def guardar_perfil(nombre):
    nombre = "".join(ch for ch in str(nombre or "").strip() if ch.isalnum() or ch in " _-")[:40]
    if not nombre:
        return False, "Falta el nombre del perfil."
    try:
        _conectar_si_puedes()
        if _con["version"] < 2:
            return False, "Tu OpenRGB es antiguo: actualizalo para guardar perfiles."
        _peticion(lambda: _enviar(P_GUARDAR_PERFIL, nombre.encode("utf-8") + b"\0"))
    except Exception as e:
        return False, _msg_error(e)
    return True, "Perfil " + nombre + " guardado en OpenRGB."


def _conectar_si_puedes():
    with _cerrojo:
        _conectar()


def _msg_error(e):
    if isinstance(e, (ConnectionRefusedError, socket.timeout)) or "refused" in str(e).lower() or "10061" in str(e):
        return ("No se puede hablar con OpenRGB. Abrelo: en OpenRGB 1.0 el servidor ya va "
                "encendido (Settings > Server, puerto %d); en versiones anteriores, pestana "
                "'SDK Server' > 'Start Server'." % PUERTO)
    return "Error con OpenRGB: " + str(e)


# ------------------------------------------------------------------ estado
def estado():
    d = {"ok": True, "conectado": False, "msg": "", "dispositivos": [], "perfiles": [],
         "efectos": [], "puerto": PUERTO,
         "estado": {"color": rgb_a_hex(_est["color"]), "brillo": _est["brillo"],
                    "efecto": _est["efecto"], "encendido": _est["encendido"],
                    "temperatura": _est["temperatura"], "dispositivo": _est["dispositivo"]}}
    try:
        lista = _dispositivos()
        d["conectado"] = True
        try:
            d["perfiles"] = perfiles()
        except Exception:
            d["perfiles"] = []
        vistos = []
        for c in lista:
            modos = []
            for m in c["modos"]:
                modos.append({"nombre": m["nombre"], "brillo": bool(m["flags"] & F_BRILLO),
                              "color": bool(m["flags"] & F_COLOR_DEL_MODO)})
                if m["nombre"] not in vistos and m["nombre"].lower() not in ("direct", "static", "off", "custom"):
                    vistos.append(m["nombre"])
            act = c["modos"][c["modo_activo"]]["nombre"] if 0 <= c["modo_activo"] < len(c["modos"]) else ""
            muestra = c["colores"][0] if c["colores"] else [0, 0, 0]
            d["dispositivos"].append({
                "id": c["id"], "nombre": c["nombre"], "fabricante": c["fabricante"],
                "tipo": TIPOS.get(c["tipo"], "Otro"), "leds": c["num_leds"],
                "zonas": [z["nombre"] for z in c["zonas"]], "modos": modos,
                "modo_activo": act, "color": rgb_a_hex(muestra)})
        d["efectos"] = vistos
    except Exception as e:
        d["msg"] = _msg_error(e)
    return d


def resumen():
    # Para la tarjeta del Monitor (sin bloquear si OpenRGB no esta)
    return {"conectado": _con["sock"] is not None and _con["cache"] is not None,
            "dispositivos": len(_con["cache"] or []),
            "color": rgb_a_hex(_est["color"]), "efecto": _est["efecto"],
            "encendido": _est["encendido"], "temperatura": _est["temperatura"]}


# ------------------------------------------------------------------ temperatura
def color_por_temp(t):
    if t is None:
        return None
    if t <= RAMPA_TEMP[0][0]:
        return list(RAMPA_TEMP[0][1])
    for (t1, c1), (t2, c2) in zip(RAMPA_TEMP, RAMPA_TEMP[1:]):
        if t <= t2:
            f = (t - t1) / float(t2 - t1)
            return [int(round(a + (b - a) * f)) for a, b in zip(c1, c2)]
    return list(RAMPA_TEMP[-1][1])


def _paso_temperatura():
    if not (_est["temperatura"] and _est["encendido"]) or not _aux["leer_temp"]:
        return
    try:
        t = _aux["leer_temp"]()
    except Exception:
        t = None
    color = color_por_temp(t)
    if color is None:
        return
    ult = _aux["ult_temp_color"]
    if ult and max(abs(a - b) for a, b in zip(ult, color)) < 12:
        return   # no repintar por cambios minimos
    try:
        _aplicar_color(color, None)
        _aux["ult_temp_color"] = color
    except Exception:
        pass


def _vigilar():
    while True:
        time.sleep(5)
        try:
            _paso_temperatura()
        except Exception:
            pass


def iniciar(carpeta_datos, leer_temp=None, registrar=None):
    _aux["archivo"] = os.path.join(carpeta_datos, "rgb.json")
    _aux["leer_temp"] = leer_temp
    _aux["registrar"] = registrar
    _cargar()
    if not _aux["hilo"]:
        h = threading.Thread(target=_vigilar, daemon=True)
        h.start()
        _aux["hilo"] = h


# ------------------------------------------------------------------ voz
_EFECTOS_VOZ = {
    "arcoiris": ["rainbow wave", "rainbow", "spectrum cycle", "color cycle"],
    "respiracion": ["breathing", "breathing spectrum"],
    "ciclo": ["spectrum cycle", "color cycle", "rainbow"],
    "ola": ["color wave", "wave", "rainbow wave"],
    "parpadeo": ["flashing", "strobe", "blink"],
}


def _efecto_por_voz(clave, candidatos):
    # Cada dispositivo usa su propia variante del efecto (Rainbow, Rainbow Wave...).
    hechos = []
    try:
        for c in _elegir(None):
            for nombre in candidatos:
                i = _buscar_modo(c, nombre)
                if i >= 0:
                    _poner_modo_dispositivo(c, i, color=_est["color"], brillo=_est["brillo"])
                    hechos.append(c["modos"][i]["nombre"])
                    break
    except Exception as e:
        return _msg_error(e)
    if not hechos:
        return "Tus dispositivos no tienen ese efecto."
    with _cerrojo:
        _est.update(efecto=hechos[0], encendido=True, dispositivo=None, temperatura=False)
    _con["cache"] = None
    _guardar()
    _registrar("RGB_EFECTO", clave)
    n = len(hechos)
    return "Luces en %s en %d dispositivo%s." % (clave, n, "" if n == 1 else "s")


def voz(S):
    # S: conjunto de palabras ya normalizadas (sin tildes, en minusculas).
    # Devuelve un texto para decir, o None si la frase no va de luces.
    if not S & {"luz", "luces", "rgb", "led", "leds", "iluminacion"}:
        return None
    if S & {"apaga", "apagar", "apagalas", "quita", "quitar", "off"}:
        return apagar()[1]
    if S & {"temperatura", "temperaturas", "calor", "grados"}:
        return poner_temperatura(not S & {"desactiva", "no", "sin"})[1]
    for clave, candidatos in _EFECTOS_VOZ.items():
        if clave in S or (clave == "arcoiris" and {"arco", "iris"} <= S):
            return _efecto_por_voz(clave, candidatos)
    for nombre, c in COLORES.items():
        if nombre in S:
            ok, msg = poner_color(c)
            return ("Luces en " + nombre + ".") if ok else msg
    for palabra in S:
        if palabra.isdigit() and S & {"brillo", "intensidad", "por", "ciento"}:
            return poner_brillo(int(palabra))[1]
    if S & {"enciende", "encender", "pon", "activa", "on"}:
        return encender()[1]
    return None
