import os
import sys
import time
import hmac
import ctypes
import json
import threading
import hashlib
import re
import io
import struct
import secrets
import unicodedata
import socket
import ipaddress
from collections import deque
import platform
import subprocess
import xml.etree.ElementTree as ET
import urllib.request
import psutil
from flask import Flask, jsonify, request, Response, send_from_directory

# Carpeta de datos (PIN, botones, registro). Con el .exe se fija desde fuera;
# con "py app.py" es la carpeta donde esta este archivo.
DATOS_DIR = os.environ.get("PANELPC_DATOS") or os.path.dirname(os.path.abspath(__file__))
os.makedirs(DATOS_DIR, exist_ok=True)

# En un Mac se usan las funciones de sistema_mac.py; en Windows todo sigue igual.
ES_MAC = sys.platform == "darwin"
if ES_MAC:
    import sistema_mac as mac
else:
    mac = None

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

try:
    from PIL import ImageGrab, ImageDraw, Image
except Exception:
    ImageGrab = None
    ImageDraw = None
    Image = None

# Programas que se pueden abrir desde el movil. Formato: "id": ("Nombre", "que abrir")
LANZADORES = {
    "steam": ("Steam", "steam://open/main"),
    "epic": ("Epic Games", "com.epicgames.launcher://apps"),
    "discord": ("Discord", "discord://"),
    "spotify": ("Spotify", "spotify:"),
    "chrome": ("Chrome", "chrome.exe"),
}
if ES_MAC:
    LANZADORES = {
        "steam": ("Steam", "steam://open/main"),
        "discord": ("Discord", "discord://"),
        "spotify": ("Spotify", "spotify:"),
        "chrome": ("Chrome", "/Applications/Google Chrome.app"),
        "safari": ("Safari", "/Applications/Safari.app"),
    }

# Extension de los accesos que se pueden anadir (accesos directos en Windows, apps en Mac)
EXT_ACCESO = ".app" if ES_MAC else ".lnk"

def abrir_destino(destino):
    if ES_MAC:
        return mac.abrir(destino)
    os.startfile(destino)
    return True

ARCHIVO = os.path.join(DATOS_DIR, "accesos.json")
CARPETAS_INICIO = [
    os.path.join(os.environ.get("ProgramData", ""), "Microsoft", "Windows", "Start Menu", "Programs"),
    os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs"),
]

def cargar_custom():
    try:
        with open(ARCHIVO, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}

def guardar_custom(d):
    with open(ARCHIVO, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)

ARCHIVO_OC = os.path.join(DATOS_DIR, "ocultos.json")

def cargar_ocultos():
    try:
        with open(ARCHIVO_OC, encoding="utf-8") as f:
            d = json.load(f)
        return [x for x in d if isinstance(x, str)] if isinstance(d, list) else []
    except Exception:
        return []

def guardar_ocultos(d):
    with open(ARCHIVO_OC, "w", encoding="utf-8") as f:
        json.dump(d, f)

def escanear():
    res = {}
    vistos = set()
    if ES_MAC:
        for nombre, ruta in mac.escanear_apps():
            bajo = nombre.lower()
            if "uninstall" in bajo or "desinstal" in bajo or bajo in vistos:
                continue
            vistos.add(bajo)
            ident = hashlib.md5(ruta.lower().encode("utf-8", "ignore")).hexdigest()[:10]
            res[ident] = (nombre, ruta)
        return res
    for base in CARPETAS_INICIO:
        if not base or not os.path.isdir(base):
            continue
        for raiz, _, archivos in os.walk(base):
            for f in archivos:
                if not f.lower().endswith(".lnk"):
                    continue
                nombre = f[:-4]
                bajo = nombre.lower()
                if "uninstall" in bajo or "desinstal" in bajo or bajo in vistos:
                    continue
                vistos.add(bajo)
                ruta = os.path.join(raiz, f)
                ident = hashlib.md5(ruta.lower().encode("utf-8", "ignore")).hexdigest()[:10]
                res[ident] = (nombre, ruta)
    return res

ARCHIVO_LOG = os.path.join(DATOS_DIR, "registro.log")
LOG_LOCK = threading.Lock()
LOG_POCO = {}

def ip_cliente():
    try:
        return request.remote_addr or "?"
    except Exception:
        return "-"

def registrar(evento, detalle=""):
    try:
        det = re.sub(r"[\r\n|]+", " ", str(detalle))[:120]
        linea = "%s | %s | %s | %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), ip_cliente(), evento, det)
        with LOG_LOCK:
            with open(ARCHIVO_LOG, "a", encoding="utf-8") as f:
                f.write(linea)
            if os.path.getsize(ARCHIVO_LOG) > 200000:
                with open(ARCHIVO_LOG, encoding="utf-8") as f:
                    ult = f.readlines()[-1000:]
                with open(ARCHIVO_LOG, "w", encoding="utf-8") as f:
                    f.writelines(ult)
    except Exception:
        pass

def registrar_poco(evento, detalle="", seg=60):
    ahora = time.time()
    if ahora - LOG_POCO.get(evento, 0) >= seg:
        LOG_POCO[evento] = ahora
        registrar(evento, detalle)

def leer_registro(n=80):
    try:
        with LOG_LOCK:
            with open(ARCHIVO_LOG, encoding="utf-8") as f:
                lineas = f.readlines()[-n:]
    except Exception:
        return []
    res = []
    for l in reversed(lineas):
        p = [x.strip() for x in l.rstrip("\n").split(" | ", 3)]
        if len(p) == 4:
            res.append(dict(fecha=p[0], ip=p[1], evento=p[2], detalle=p[3]))
    return res

ARCHIVO_PIN = os.path.join(DATOS_DIR, "pin.json")
FALLOS = {"n": 0, "hasta": 0.0}

def pin_guardado():
    try:
        with open(ARCHIVO_PIN, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and "salt" in d and "hash" in d:
            return d
    except Exception:
        pass
    return None

def hash_pin(pin, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt_hex), 100000).hex()

def guardar_pin(pin):
    salt = os.urandom(16).hex()
    with open(ARCHIVO_PIN, "w", encoding="utf-8") as f:
        json.dump({"salt": salt, "hash": hash_pin(pin, salt)}, f)

def formato_pin_ok(p):
    return isinstance(p, str) and p.isascii() and p.isdigit() and 4 <= len(p) <= 12

def comprobar_pin(datos):
    g = pin_guardado()
    if not g:
        return jsonify(ok=False, msg="Primero crea el codigo de seguridad"), 403
    ahora = time.time()
    if ahora < FALLOS["hasta"]:
        espera = int(FALLOS["hasta"] - ahora) + 1
        registrar_poco("PIN_BLOQUEADO", "intento durante el bloqueo", 30)
        return jsonify(ok=False, msg="Demasiados intentos. Espera " + str(espera) + " s"), 403
    recibido = str(datos.get("pin", ""))
    if hmac.compare_digest(hash_pin(recibido, g["salt"]), g["hash"]):
        FALLOS["n"] = 0
        return None
    FALLOS["n"] += 1
    registrar("PIN_FALLIDO", "intento " + str(FALLOS["n"]) + " de 5")
    if FALLOS["n"] >= 5:
        FALLOS["n"] = 0
        FALLOS["hasta"] = ahora + 60
        registrar("BLOQUEO", "5 fallos, bloqueado 60 s")
    time.sleep(1)
    return jsonify(ok=False, msg="PIN incorrecto"), 403

TOKENS = {}

def nuevo_token(minutos=30):
    t = secrets.token_hex(16)
    TOKENS[t] = [time.time() + minutos * 60, minutos * 60]
    return t

def token_valido():
    ahora = time.time()
    for k in [k for k, v in TOKENS.items() if v[0] < ahora]:
        del TOKENS[k]
    t = request.headers.get("X-Token", "") or request.args.get("t", "")
    if t in TOKENS:
        TOKENS[t][0] = ahora + TOKENS[t][1]
        return True
    return False

def sin_token():
    return jsonify(ok=False, msg="Sesion caducada"), 401

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_int32), ("dy", ctypes.c_int32), ("mouseData", ctypes.c_uint32),
                ("dwFlags", ctypes.c_uint32), ("time", ctypes.c_uint32), ("dwExtraInfo", ctypes.c_size_t)]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_uint16), ("wScan", ctypes.c_uint16), ("dwFlags", ctypes.c_uint32),
                ("time", ctypes.c_uint32), ("dwExtraInfo", ctypes.c_size_t)]

class UNION_INPUT(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]

class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_uint32), ("u", UNION_INPUT)]

def u32():
    return ctypes.windll.user32

class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int32), ("y", ctypes.c_int32)]

def pos_cursor(ancho_img=None):
    if ES_MAC:
        return mac.pos_cursor_px(ancho_img or 1)
    try:
        p = POINT()
        u32().GetCursorPos(ctypes.byref(p))
        return p.x, p.y
    except Exception:
        return None

def dibujar_cursor(img, ratio, pos):
    if not pos or ImageDraw is None:
        return
    x, y = pos[0] * ratio, pos[1] * ratio
    if not (0 <= x < img.width and 0 <= y < img.height):
        return
    d = ImageDraw.Draw(img)
    d.ellipse((x - 14, y - 14, x + 14, y + 14), outline=(255, 40, 40), width=3)
    flecha = [(0, 0), (0, 17), (4, 13), (8, 21), (11, 19.5), (7, 12), (12, 12)]
    d.polygon([(x + a * 1.3, y + b * 1.3) for a, b in flecha], fill=(255, 255, 255), outline=(0, 0, 0))

CLICS = {"izq": (0x0002, 0x0004), "der": (0x0008, 0x0010), "medio": (0x0020, 0x0040)}

TECLAS_VK = {
    "enter": 0x0D, "backspace": 0x08, "esc": 0x1B, "tab": 0x09, "delete": 0x2E, "space": 0x20,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
}
COMBOS = {"alt_tab": [0x12, 0x09], "win_d": [0x5B, 0x44]}
if ES_MAC:
    TECLAS_VK = dict(mac.TECLAS)

def pulsar_vk(vk):
    if ES_MAC:
        mac.pulsar(vk)
        return
    u = u32()
    u.keybd_event(vk, 0, 0, 0)
    u.keybd_event(vk, 0, 2, 0)

def presionar_combo(vks):
    u = u32()
    for v in vks:
        u.keybd_event(v, 0, 0, 0)
    for v in reversed(vks):
        u.keybd_event(v, 0, 2, 0)

def escribir_texto(texto):
    if ES_MAC:
        mac.escribir(texto)
        return
    u = u32()
    for i, linea in enumerate(texto.replace("\r", "").split("\n")):
        if i > 0:
            pulsar_vk(0x0D)
        datos = linea.encode("utf-16-le")
        if not datos:
            continue
        unidades = struct.unpack("<%dH" % (len(datos) // 2), datos)
        arr = (INPUT * (len(unidades) * 2))()
        for j, cu in enumerate(unidades):
            for k, flags in enumerate((0x0004, 0x0004 | 0x0002)):
                item = arr[j * 2 + k]
                item.type = 1
                item.u.ki = KEYBDINPUT(0, cu, flags, 0, 0)
        u.SendInput(len(arr), arr, ctypes.sizeof(INPUT))

_c = psutil.net_io_counters()
NET = {"t": time.time(), "tx": _c.bytes_sent, "rx": _c.bytes_recv, "up": 0.0, "down": 0.0}

def red_actual():
    c = psutil.net_io_counters()
    ahora = time.time()
    dt = ahora - NET["t"]
    if dt >= 0.8:
        NET["up"] = max(0.0, (c.bytes_sent - NET["tx"]) / dt)
        NET["down"] = max(0.0, (c.bytes_recv - NET["rx"]) / dt)
        NET["t"], NET["tx"], NET["rx"] = ahora, c.bytes_sent, c.bytes_recv
    return NET["up"], NET["down"]

LHM_URL = "http://127.0.0.1:8085/data.json"
LHM_CACHE = {"t": 0.0, "ttl": 0.0, "arbol": None}
RE_CPU = re.compile(r"ryzen|intel|core i|xeon|threadripper|epyc|athlon|pentium|celeron", re.I)
RE_NO_CPU = re.compile(r"graphics|uhd|arc|radeon|geforce|nvidia|iris", re.I)
RE_GPU = re.compile(r"nvidia|geforce|radeon|rtx|gtx|\barc\b|uhd|iris", re.I)

TITULOS_LHM = {
    "Temperatures": "Temperaturas", "Clocks": "Relojes (MHz)", "Powers": "Potencia", "Power": "Potencia",
    "Voltages": "Voltajes", "Load": "Carga", "Loads": "Carga", "Fans": "Ventiladores", "Data": "Datos",
    "SmallData": "Datos", "Throughput": "Transferencia", "Controls": "Controles", "Factors": "Factores",
    "Levels": "Niveles", "Energies": "Energia",
}

def numero(txt):
    m = re.search(r"[-+]?\d+(?:[.,]\d+)?", str(txt))
    return float(m.group().replace(",", ".")) if m else None

def lhm_arbol():
    ahora = time.time()
    if ahora - LHM_CACHE["t"] < LHM_CACHE["ttl"]:
        return LHM_CACHE["arbol"]
    try:
        with urllib.request.urlopen(LHM_URL, timeout=1.5) as r:
            arbol = json.loads(r.read().decode("utf-8", "replace"))
        ttl = 1.0
    except Exception:
        arbol = None
        ttl = 5.0
    LHM_CACHE["t"], LHM_CACHE["ttl"], LHM_CACHE["arbol"] = ahora, ttl, arbol
    return arbol

def sensores_hw(raiz, tipo_hw):
    res = []

    def visitar(n, textos, imgs):
        hijos = n.get("Children") or []
        texto = str(n.get("Text") or "")
        img = str(n.get("ImageURL") or "")
        if hijos:
            for h in hijos:
                visitar(h, textos + [texto], imgs + [img])
            return
        valor_txt = str(n.get("Value") or "").strip()
        num = numero(valor_txt)
        if num is None:
            return
        sid = str(n.get("SensorId") or "").lower()
        es_hw = False
        tipo = ""
        if sid:
            partes = sid.split("/")
            if len(partes) > 3:
                es_hw = tipo_hw in partes[1]
                tipo = partes[3]
        elif len(textos) >= 2:
            hw_texto, hw_img = textos[-2], imgs[-2]
            if tipo_hw == "cpu":
                es_hw = "cpu" in hw_img.lower() or bool(RE_CPU.search(hw_texto) and not RE_NO_CPU.search(hw_texto))
            else:
                es_hw = "gpu" in hw_img.lower() or bool(RE_GPU.search(hw_texto))
            tipo = textos[-1].lower().rstrip("s")
        if not es_hw:
            return
        res.append(dict(grupo=textos[-1] if textos else "", nombre=texto, valor=valor_txt,
                        min=str(n.get("Min") or "").strip(), max=str(n.get("Max") or "").strip(),
                        tipo=tipo, num=num))

    visitar(raiz, [], [])
    return res

def extraer_cpu(raiz):
    sens = sensores_hw(raiz, "cpu")
    temps = [(x["nombre"], x["num"]) for x in sens if x["tipo"].startswith("temperature")]
    pots = [(x["nombre"], x["num"]) for x in sens if x["tipo"].startswith("power")]

    def elegir(lista, prioridad):
        for p in prioridad:
            for t, v in lista:
                if t.lower() == p:
                    return v
        return None

    ct = elegir(temps, ["cpu package", "package", "core (tctl/tdie)", "cpu (tctl/tdie)", "tctl/tdie", "core max", "cpu total"])
    if ct is None and temps:
        ct = max(v for _, v in temps)
    cw = elegir(pots, ["cpu package", "package"])
    return {"cpu_temp": None if ct is None else round(ct, 1),
            "cpu_watts": None if cw is None else round(cw, 1)}

def lhm_data():
    if ES_MAC:
        t, w = mac.sensores_cpu()
        return {"cpu_temp": None if t is None else round(t, 1),
                "cpu_watts": None if w is None else round(w, 1)}
    arbol = lhm_arbol()
    if not arbol:
        return {"cpu_temp": None, "cpu_watts": None}
    return extraer_cpu(arbol)

def grupos_lhm(arbol, tipo_hw, prefijo=""):
    grupos = {}
    orden = []
    for x in sensores_hw(arbol, tipo_hw):
        g = x["grupo"]
        if g not in grupos:
            grupos[g] = []
            orden.append(g)
        extra = ("min %s / max %s" % (x["min"], x["max"])) if (x["min"] and x["max"]) else ""
        grupos[g].append([x["nombre"], x["valor"], extra])
    return [dict(titulo=prefijo + TITULOS_LHM.get(g, g), filas=grupos[g]) for g in orden]

def nombre_cpu():
    if ES_MAC:
        return mac.nombre_cpu()
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            return str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).strip()
    except Exception:
        return platform.processor() or "CPU"

GPU_EXCLUIR = {"supported_clocks", "processes", "accounted_processes", "ecc_errors", "retired_pages",
               "remapped_rows", "mig_devices", "clock_policy"}
GPU_EXCLUIR_HOJAS = {"uuid", "minor_number", "serial", "board_id", "gpu_part_number", "gpu_module_id",
                     "pci_device_id", "pci_sub_system_id"}
GPU_TITULOS = {
    "utilization": "Utilizacion", "temperature": "Temperatura", "power_readings": "Potencia",
    "clocks": "Frecuencias actuales", "max_clocks": "Frecuencias maximas", "default_applications_clocks": "Frecuencias por defecto",
    "fb_memory_usage": "Memoria de video (VRAM)", "bar1_memory_usage": "Memoria BAR1", "pci": "PCIe",
    "clocks_throttle_reasons": "Limitadores (throttling)", "clocks_event_reasons": "Limitadores (throttling)",
    "voltage": "Voltaje", "encoder_stats": "Codificador", "fbc_stats": "Captura de framebuffer",
}

def etiqueta(tag):
    return tag.replace("_", " ").capitalize()

def hojas_xml(el, ruta=()):
    for h in el:
        if len(h):
            for x in hojas_xml(h, ruta + (h.tag,)):
                yield x
        else:
            nombre = " / ".join(etiqueta(t) for t in (ruta + (h.tag,))[-2:])
            for pre in ("Clocks throttle reason ", "Clocks event reason "):
                nombre = nombre.replace(pre, "").capitalize() if nombre.startswith(pre) else nombre
            yield (nombre, (h.text or "").strip())

def util_valor(v):
    return bool(v) and v.upper() not in ("N/A", "NONE", "[N/A]")

def gpu_detalle_xml():
    out = subprocess.check_output(["nvidia-smi", "-q", "-x"], encoding="utf-8", errors="replace", timeout=8,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    raiz = ET.fromstring(out)
    gpu = raiz.find("gpu")
    if gpu is None:
        raise ValueError("sin gpu")
    general = []
    for tag in ("driver_version", "cuda_version"):
        v = (raiz.findtext(tag) or "").strip()
        if util_valor(v):
            general.append([etiqueta(tag), v])
    grupos = []
    for h in gpu:
        if h.tag in GPU_EXCLUIR:
            continue
        if len(h):
            filas = [[a, b] for a, b in hojas_xml(h) if util_valor(b)]
            if filas:
                grupos.append(dict(titulo=GPU_TITULOS.get(h.tag, etiqueta(h.tag)), filas=filas))
        elif h.tag not in GPU_EXCLUIR_HOJAS:
            v = (h.text or "").strip()
            if util_valor(v):
                general.append([etiqueta(h.tag), v])
    procesos = []
    pr = gpu.find("processes")
    if pr is not None:
        for pi in pr:
            nombre = (pi.findtext("process_name") or "?").strip()
            procesos.append(dict(pid=(pi.findtext("pid") or "?").strip(),
                                 nombre=re.split(r"[\\/]", nombre)[-1],
                                 memoria=(pi.findtext("used_memory") or "N/A").strip()))
    return dict(nombre=(gpu.findtext("product_name") or "GPU").strip(),
                grupos=[dict(titulo="General", filas=general)] + grupos, procesos=procesos)

COMANDOS = {
    "ip": "Ver IP",
    "ping": "Test internet",
    "dns": "Vaciar DNS",
    "discos": "Espacio en discos",
    "uptime": "Tiempo encendido",
    "tareas": "Admin. de tareas",
}
if ES_MAC:
    COMANDOS["ping"] = "Test de velocidad"
    COMANDOS["tareas"] = "Monitor de actividad"

def codificacion_consola():
    if ES_MAC:
        return "utf-8"
    try:
        return "cp" + str(ctypes.windll.kernel32.GetOEMCP())
    except Exception:
        return "utf-8"

def correr(args, timeout=15):
    r = subprocess.run(args, capture_output=True, timeout=timeout,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.decode(codificacion_consola(), "replace").strip()

def hacer_comando_mac(clave):
    if clave == "ip":
        lineas = []
        for nombre, dirs in psutil.net_if_addrs().items():
            for d in dirs:
                if d.family == socket.AF_INET and not d.address.startswith("127."):
                    lineas.append("%s: %s" % (nombre, d.address))
        return "\n".join(lineas) or "No encontrada"
    if clave == "ping":
        res = mac.velocidad_internet()
        if res:
            return res
        return "\n".join(correr(["ping", "-c", "3", "8.8.8.8"], 20).splitlines()[-4:])
    if clave == "dns":
        correr(["dscacheutil", "-flushcache"])
        return "Cache DNS vaciada"
    if clave == "discos":
        return mac.discos_texto(psutil) or "Sin datos"
    if clave == "tareas":
        mac.abrir("/System/Applications/Utilities/Activity Monitor.app")
        return "Abierto en el Mac"
    return None

def hacer_comando(clave):
    if ES_MAC and clave != "uptime":
        return hacer_comando_mac(clave)
    if clave == "ip":
        lineas = [l.strip() for l in correr(["ipconfig"]).splitlines() if "IPv4" in l]
        return "\n".join(lineas) or "No encontrada"
    if clave == "ping":
        return "\n".join(correr(["ping", "-n", "3", "8.8.8.8"]).splitlines()[-6:])
    if clave == "dns":
        return correr(["ipconfig", "/flushdns"]) or "Hecho"
    if clave == "discos":
        out = []
        for p in psutil.disk_partitions(all=False):
            try:
                u = psutil.disk_usage(p.mountpoint)
                out.append("%s  %d%%  (%.0f GB libres de %.0f GB)" % (p.mountpoint, u.percent, u.free / 1e9, u.total / 1e9))
            except Exception:
                pass
        return "\n".join(out) or "Sin datos"
    if clave == "uptime":
        seg = int(time.time() - psutil.boot_time())
        d, r = divmod(seg, 86400)
        h, r = divmod(r, 3600)
        return "%d dias, %d horas, %d minutos" % (d, h, r // 60)
    if clave == "tareas":
        subprocess.Popen(["taskmgr.exe"])
        return "Abierto en el PC"
    return None

ENERGIA = {
    "apagar": (["shutdown", "/s", "/t", "20"], "El PC se apagara en 20 segundos"),
    "reiniciar": (["shutdown", "/r", "/t", "20"], "El PC se reiniciara en 20 segundos"),
    "suspender": (["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], "Suspendiendo..."),
    "bloquear": (["rundll32.exe", "user32.dll,LockWorkStation"], "Bloqueando..."),
}
if ES_MAC:
    ENERGIA = {
        "apagar": (mac.APAGAR, "El Mac se apagara en 20 segundos"),
        "reiniciar": (mac.REINICIAR, "El Mac se reiniciara en 20 segundos"),
        "suspender": (mac.SUSPENDER, "Suspendiendo..."),
        "bloquear": (mac.bloquear, "Bloqueando..."),
    }

def ejecutar(args):
    if callable(args):
        try:
            args()
        except Exception:
            pass
        return
    try:
        subprocess.run(args, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception:
        pass

TECLAS = {
    "vol_up": 0xAF, "vol_down": 0xAE, "mute": 0xAD,
    "play": 0xB3, "next": 0xB0, "prev": 0xB1,
}

PROTEGIDOS = {
    "system", "registry", "memory compression", "smss.exe", "csrss.exe",
    "wininit.exe", "winlogon.exe", "services.exe", "lsass.exe", "svchost.exe",
    "dwm.exe", "explorer.exe", "fontdrvhost.exe", "audiodg.exe", "conhost.exe",
    "python.exe", "pythonw.exe", "py.exe", "cmd.exe", "nvidia-smi.exe",
}
if ES_MAC:
    PROTEGIDOS = set(mac.PROTEGIDOS)

app = Flask(__name__)

RUTAS_LIBRES = {"/api/pin_estado", "/api/sesion", "/api/pin_crear", "/api/emparejar"}

# Solo se atiende a este PC, a Tailscale y a la red local. Si alguien abriera el
# puerto en el router por error, las conexiones desde Internet se rechazan igual.
RED_TAILSCALE = ipaddress.ip_network("100.64.0.0/10")

def _ip(texto):
    try:
        ip = ipaddress.ip_address(str(texto or "").split("%")[0])
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        return ip
    except Exception:
        return None

# En Mac no hay regla de cortafuegos por red como en Windows: el propio panel
# deja entrar solo a este equipo y a Tailscale. PANELPC_RED_LOCAL=1 permite la red de casa.
SOLO_TAILSCALE = ES_MAC and os.environ.get("PANELPC_RED_LOCAL") != "1"

def ip_permitida(texto):
    ip = _ip(texto)
    if ip is None:
        return False
    if SOLO_TAILSCALE:
        return ip.is_loopback or ip in RED_TAILSCALE
    return ip.is_loopback or ip.is_private or ip.is_link_local or ip in RED_TAILSCALE

def es_local():
    ip = _ip(request.remote_addr)
    return ip is not None and ip.is_loopback

# Para crear el PRIMER codigo desde el movil hace falta este numero, que solo
# se ve en el PC (ventana de PanelPC.exe o consola). Asi nadie se te adelanta.
CODIGO_EMPAREJAR = "%06d" % secrets.randbelow(1000000)
FALLOS_COD = {"n": 0, "hasta": 0}

@app.before_request
def exigir_token():
    if not ip_permitida(request.remote_addr):
        registrar_poco("IP_RECHAZADA", str(request.remote_addr), 60)
        return Response("Acceso no permitido", status=403)
    if request.path.startswith("/api/") and request.path not in RUTAS_LIBRES and not token_valido():
        return sin_token()

app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024 * 1024
NCPU = psutil.cpu_count() or 1
MI_PID = os.getpid()

PAGE = """
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Panel PC</title>
<style>
  body { background:#0b0b12; color:#eee; font-family:sans-serif; margin:0; padding:12px; }
  h1 { font-size:18px; color:#00ffaa; letter-spacing:2px; margin:4px 0 12px 0; }
  .tabs { display:flex; gap:6px; margin-bottom:12px; }
  .tab { flex:1; background:#14141f; color:#8888aa; border:1px solid #23233a; border-radius:10px; padding:10px 2px; font-size:12px; letter-spacing:1px; }
  .tab.on { color:#00ffaa; border-color:#00ffaa; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-bottom:10px; }
  .tile { background:#14141f; border:1px solid #23233a; border-radius:12px; padding:10px 12px; }
  .label { font-size:12px; color:#8888aa; letter-spacing:1px; }
  .value { font-size:28px; font-weight:bold; }
  .small { font-size:12px; color:#777799; }
  .chart { background:#14141f; border:1px solid #23233a; border-radius:12px; padding:10px 12px; margin-bottom:10px; }
  .chart .top { display:flex; justify-content:space-between; align-items:baseline; }
  canvas { width:100%; height:90px; display:block; margin-top:6px; }
  #buscar { width:100%; box-sizing:border-box; background:#14141f; color:#fff; border:1px solid #00ffaa; border-radius:10px; padding:12px; font-size:16px; margin-bottom:10px; outline:none; }
  .orden { display:flex; gap:8px; margin-bottom:10px; }
  .orden button { flex:1; background:#14141f; color:#8888aa; border:1px solid #23233a; border-radius:8px; padding:8px; font-size:13px; }
  .orden button.on { color:#ffd740; border-color:#ffd740; }
  .fila { display:flex; align-items:center; gap:8px; background:#14141f; border:1px solid #23233a; border-radius:10px; padding:8px 10px; margin-bottom:6px; }
  .info { flex:1; min-width:0; }
  .nom { font-size:14px; font-weight:bold; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .num { width:62px; text-align:right; font-size:13px; color:#b0b0d0; }
  .x { width:40px; height:36px; background:#3a1218; color:#ff5252; border:1px solid #ff5252; border-radius:8px; font-size:16px; }
  .x0 { width:40px; }
  .titulo { font-size:12px; color:#8888aa; letter-spacing:1px; margin:14px 0 8px 0; }
  .botones { display:flex; gap:8px; margin-bottom:8px; }
  .btn { flex:1; background:#14141f; color:#fff; border:1px solid #23233a; border-radius:12px; padding:18px 4px; font-size:20px; }
  .btn:active { background:#23233a; border-color:#00ffaa; }
  .lanz { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
  .lanz .btn { font-size:15px; letter-spacing:1px; color:#00ffaa; }
  .cab { display:flex; justify-content:space-between; align-items:center; margin:14px 0 8px 0; }
  .cab .titulo { margin:0; }
  .ed { background:#14141f; color:#8888aa; border:1px solid #23233a; border-radius:8px; padding:6px 12px; font-size:12px; letter-spacing:1px; }
  .ed.on { color:#ff5252; border-color:#ff5252; }
  .btn.rojo { border-color:#ff5252; color:#ff8a8a; }
  .btn.mas { color:#ffd740; font-size:24px; }
  #panel_add { display:none; background:#14141f; border:1px solid #ffd740; border-radius:12px; padding:10px; margin-top:10px; }
  #panel_add input { width:100%; box-sizing:border-box; background:#0b0b12; color:#fff; border:1px solid #23233a; border-radius:8px; padding:10px; font-size:16px; margin-bottom:8px; outline:none; }
  #lista_add { max-height:300px; overflow-y:auto; }
  .item { padding:12px 8px; border-bottom:1px solid #23233a; font-size:15px; }
  .item:active { background:#23233a; }
  .en { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
  .en .btn { font-size:14px; letter-spacing:1px; padding:16px 4px; }
  .en .peli { border-color:#ff5252; color:#ff8a8a; }
  #cuenta { display:none; position:fixed; top:10px; left:12px; right:12px; background:#3a1218; border:2px solid #ff5252; border-radius:12px; padding:14px; z-index:14; text-align:center; }
  #cuenta_txt { font-size:18px; font-weight:bold; color:#fff; margin-bottom:10px; }
  #cuenta button { background:#ff5252; color:#fff; border:none; border-radius:8px; padding:12px 24px; font-size:16px; font-weight:bold; }
  #setup { display:none; position:fixed; top:0; left:0; right:0; bottom:0; background:#0b0b12; z-index:20; align-items:center; justify-content:center; padding:20px; }
  #setup .caja { width:100%; max-width:360px; text-align:center; }
  #setup h2 { color:#00ffaa; font-size:18px; letter-spacing:2px; }
  #setup p { color:#8888aa; font-size:14px; }
  #setup input { width:100%; box-sizing:border-box; background:#14141f; color:#fff; border:1px solid #00ffaa; border-radius:10px; padding:14px; font-size:20px; text-align:center; margin-bottom:10px; outline:none; letter-spacing:6px; }
  #setup button { width:100%; background:#00ffaa; color:#0b0b12; border:none; border-radius:10px; padding:14px; font-size:16px; font-weight:bold; letter-spacing:2px; }
  #setup_err { color:#ff5252; min-height:20px; font-size:14px; margin-bottom:8px; }
  .dlg { display:none; position:fixed; top:0; left:0; right:0; bottom:0; background:rgba(0,0,0,0.7); z-index:100; align-items:center; justify-content:center; padding:20px; }
  .dlg .caja { background:var(--card); border:1px solid var(--bord); border-radius:var(--r); padding:18px; width:100%; max-width:340px; }
  .dlg h3 { margin:0 0 10px 0; color:var(--tx); font-size:15px; }
  .dlg p { margin:0 0 14px 0; color:var(--mu); font-size:14px; }
  .dlg input { width:100%; box-sizing:border-box; padding:12px; border-radius:var(--rs); border:1px solid var(--bord); background:var(--card2); color:var(--tx); font-size:16px; margin-bottom:12px; }
  .dlg .bfila { display:flex; gap:8px; }
  .dlg .bfila button { flex:1; padding:12px; border-radius:var(--rs); border:1px solid var(--bord); background:var(--card2); color:var(--tx); font-size:14px; }
  .dlg .bfila button.ok { background:var(--ac); color:#000000; font-weight:bold; }
  #bloqueo { display:none; position:fixed; top:0; left:0; right:0; bottom:0; background:#0b0b12; z-index:25; align-items:center; justify-content:center; padding:20px; }
  #bloqueo .caja { width:100%; max-width:360px; text-align:center; }
  #bloqueo h2 { color:#00ffaa; font-size:18px; letter-spacing:2px; text-transform:uppercase; }
  #bloqueo p { color:#8888aa; font-size:14px; }
  #bloqueo input { width:100%; box-sizing:border-box; background:#14141f; color:#fff; border:1px solid #00ffaa; border-radius:10px; padding:14px; font-size:20px; text-align:center; margin-bottom:10px; outline:none; letter-spacing:6px; }
  #bloqueo button { width:100%; background:#00ffaa; color:#0b0b12; border:none; border-radius:10px; padding:14px; font-size:16px; font-weight:bold; letter-spacing:2px; text-transform:uppercase; }
  #bloqueo button.sec { background:transparent; color:#00ffaa; border:1px solid #00ffaa; margin-top:10px; }
  #bloqueo_err { color:#ff5252; min-height:20px; font-size:14px; margin-bottom:8px; }
  .tap { cursor:pointer; }
  .tap:active { border-color:#00ffaa; }
  .mas { float:right; color:#00ffaa; font-size:10px; letter-spacing:1px; }
  .sub { font-size:14px; color:#aab0c8; margin-top:2px; }
  canvas.mini { height:44px; margin-top:8px; }
  .grupo { background:#14141f; border:1px solid #23233a; border-radius:12px; padding:8px 12px; margin-bottom:10px; }
  .gt { font-size:12px; color:#00ffaa; letter-spacing:1px; margin:4px 0 6px 0; }
  .dato { display:flex; justify-content:space-between; gap:10px; padding:6px 0; border-top:1px solid #1d1d2e; font-size:13px; }
  .dato .n { color:#8888aa; flex:1; min-width:0; }
  .dato .v { color:#fff; text-align:right; font-weight:bold; }
  .dato .extra { display:block; font-size:11px; color:#666688; font-weight:normal; }
  .nuc { display:flex; align-items:center; gap:8px; margin-bottom:4px; font-size:12px; }
  .nuc .barra { flex:1; height:10px; background:#23233a; border-radius:5px; overflow:hidden; }
  .nuc .relleno { height:100%; background:#00ffaa; }
  .nuc .pct { width:42px; text-align:right; color:#b0b0d0; }
  .nuc .id { width:30px; color:#777799; }
  .aviso { background:#14141f; border:1px solid #ffd740; border-radius:10px; padding:10px; font-size:13px; color:#ffd740; margin-bottom:10px; }
  .btn.peq { font-size:13px; padding:14px 2px; letter-spacing:0; }
  .btn.on { border-color:#ff5252; color:#ff8a8a; }
  #pad { position:relative; overflow:hidden; height:240px; background:#14141f center/contain no-repeat; border:1px solid #00ffaa; border-radius:12px; touch-action:none; user-select:none; -webkit-user-select:none; display:flex; align-items:center; justify-content:center; color:#555577; font-size:13px; text-align:center; padding:10px; box-sizing:border-box; }
  #vim, #vim2 { display:none; position:absolute; left:0; top:0; width:100%; height:100%; object-fit:contain; pointer-events:none; border-radius:11px; }
  .entrada { width:100%; box-sizing:border-box; background:#14141f; color:#fff; border:1px solid #23233a; border-radius:10px; padding:12px; font-size:16px; margin-bottom:8px; outline:none; }
  #salida { display:none; background:#0b0b12; border:1px solid #23233a; border-radius:8px; padding:10px; margin-top:8px; font-size:12px; white-space:pre-wrap; max-height:200px; overflow:auto; color:#cfd8dc; }
  #alerta { display:none; position:fixed; top:10px; left:12px; right:12px; background:#5a1a00; border:2px solid #ff9100; border-radius:12px; padding:12px; z-index:12; text-align:center; font-weight:bold; font-size:14px; }
  .c1 { color:#ffd740 !important; }
  .c2 { color:#ff9100 !important; }
  .c3 { color:#ff5252 !important; font-weight:bold; }
  .rfila { display:flex; justify-content:space-between; gap:10px; padding:7px 0; border-bottom:1px solid #1d1d30; font-size:13px; }
  .rfila:last-child { border-bottom:none; }
  .rfila .k { color:#8888aa; white-space:nowrap; }
  .rfila .v { color:#eeeeee; text-align:right; }
  #voz_tuto { display:none; background:#0b0b12; border:1px solid #23233a; border-radius:10px; padding:10px; margin-bottom:8px; font-size:13px; line-height:1.5; }
  #voz_tuto b { color:#00ffaa; }
  #prog_barra { display:none; justify-content:space-between; align-items:center; gap:8px; background:#2a1a00; border:1px solid #ff9100; color:#ffd740; border-radius:10px; padding:8px 12px; margin-bottom:8px; font-size:13px; }
  select.entrada { appearance:auto; }
  #fab { position:fixed; right:16px; bottom:76px; width:58px; height:58px; border-radius:50%; background:#00ffaa; color:#0b0b12; border:none; font-size:26px; z-index:15; box-shadow:0 2px 12px rgba(0,255,170,0.45); }
  #fab.esc { background:#ff5252; box-shadow:0 2px 14px rgba(255,82,82,0.6); animation:lat 1s infinite; }
  @keyframes lat { 0% { transform:scale(1); } 50% { transform:scale(1.14); } 100% { transform:scale(1); } }
  #voz { display:none; position:fixed; left:12px; right:12px; bottom:144px; background:#14141f; border:1px solid #00ffaa; border-radius:14px; padding:12px; z-index:16; max-height:55vh; overflow-y:auto; }
  .vcab { display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; }
  .vfila { display:flex; gap:8px; margin-bottom:8px; }
  #voz_oyendo { color:#8888aa; font-style:italic; font-size:13px; min-height:18px; }
  #voz_resp { font-size:15px; min-height:20px; margin:6px 0 10px 0; }
  #toast { position:fixed; left:12px; right:12px; bottom:16px; background:#222238; color:#fff; border:1px solid #00ffaa; border-radius:10px; padding:12px; text-align:center; display:none; z-index:100; }
  .btn, .ed, .tab, .orden button, h1, .lanz .btn, #setup button, #setup h2, .label, .titulo, .gt { text-transform:uppercase; }

  :root { --bg:#0b0b12; --card:#14141f; --card2:#23233a; --tx:#eeeeee; --mu:#8888aa; --ac:#00ffaa; --sp:#23233a; --bord:1px solid #23233a; --rb:12px; --glow:none; }
  .cabecera { display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; }
  .cabecera h1 { margin:0; }
  .menu_btn { width:42px; height:42px; background:var(--card); border:var(--bord); border-radius:12px; color:var(--ac); font-size:22px; line-height:1; padding:0; }
  #menu_fondo { display:none; position:fixed; top:0; left:0; right:0; bottom:0; background:rgba(0,0,0,0.55); z-index:40; }
  #menu { position:fixed; top:0; right:0; bottom:0; width:84%; max-width:340px; background:var(--bg); color:var(--tx); z-index:41; padding:16px 14px; overflow-y:auto; transform:translateX(105%); transition:transform 0.25s ease; box-shadow:-8px 0 30px rgba(0,0,0,0.4); box-sizing:border-box; }
  #menu.abierto { transform:translateX(0); }
  #menu .mcab { display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; }
  #menu .mtit { font-size:22px; font-weight:700; }
  #menu .msec { font-size:12px; letter-spacing:0.5px; color:var(--mu); margin:18px 4px 8px 4px; text-transform:uppercase; }
  #demo_banda { position:fixed; left:12px; bottom:14px; z-index:60; background:#ffd740; color:#1a1a1a; font-size:11px; font-weight:800; letter-spacing:0.6px; padding:7px 12px; border-radius:20px; box-shadow:0 4px 14px rgba(0,0,0,0.45); }
  #menu .mcopy { text-align:center; font-size:11px; line-height:1.5; color:var(--mu); margin:26px 0 4px 0; opacity:0.8; }
  #menu .mcaja { background:var(--card); border:var(--bord); border-radius:16px; padding:4px 14px; }
  #menu .mrow { display:flex; justify-content:space-between; gap:10px; padding:9px 0; border-bottom:1px solid var(--sp); font-size:13px; }
  #menu .mrow:last-child { border-bottom:none; }
  #menu .mrow .k { color:var(--mu); white-space:nowrap; }
  #menu .mrow .v { color:var(--tx); text-align:right; word-break:break-all; }
  #menu .tema { display:flex; align-items:center; gap:12px; background:var(--card); border:var(--bord); border-radius:16px; padding:12px 14px; margin-bottom:8px; width:100%; color:var(--tx); text-align:left; }
  #menu .tema.sel { border-color:var(--ac); }
  #menu .sw { display:flex; }
  #menu .sw i { width:18px; height:18px; border-radius:50%; margin-right:-6px; border:2px solid var(--card); display:block; }
  #menu .tn { flex:1; }
  #menu .tn b { display:block; font-size:14px; }
  #menu .tn span { font-size:12px; color:var(--mu); }
  #menu .tick { color:var(--ac); font-size:18px; }
  #menu .mswitch { display:flex; align-items:center; justify-content:space-between; gap:12px; width:100%; background:var(--card); border:var(--bord); border-radius:16px; padding:12px 14px; color:var(--tx); text-align:left; }
  #menu .mswitch .mt b { display:block; font-size:14px; }
  #menu .mswitch .mt span { font-size:12px; color:var(--mu); }
  #menu .mswitch i { flex:none; width:50px; height:30px; border-radius:15px; background:var(--card2); position:relative; display:block; transition:background 0.2s; border:1px solid var(--sp); box-sizing:border-box; }
  #menu .mswitch i::after { content:""; position:absolute; top:2px; left:2px; width:24px; height:24px; border-radius:50%; background:#fff; transition:left 0.2s; box-shadow:0 1px 3px rgba(0,0,0,0.4); }
  #menu .mswitch.on i { background:var(--ac); border-color:var(--ac); }
  #menu .mswitch.on i::after { left:22px; }
  #menu .mbtn { width:100%; background:var(--card); border:var(--bord); border-radius:16px; color:var(--ac); padding:14px; font-size:14px; font-weight:600; margin-top:8px; }

  body.t { background:var(--bg); color:var(--tx); font-family:var(--font); padding:14px; -webkit-font-smoothing:antialiased; }
  body.t h1 { font-size:var(--h1s); font-weight:700; letter-spacing:var(--h1ls); color:var(--h1c); text-transform:var(--up); }
  body.t .btn, body.t .ed, body.t .tab, body.t .orden button, body.t .lanz .btn, body.t #setup button { text-transform:var(--up); letter-spacing:var(--ls); }
  body.t .label, body.t .titulo { text-transform:var(--upl); }
  body.t .tabs { background:var(--segbg); border-radius:var(--rb); padding:3px; gap:2px; border:var(--bord); }
  body.t .tab { background:transparent; border:none; border-radius:var(--rs); color:var(--mu); font-size:13px; font-weight:600; padding:9px 2px; }
  body.t .tab.on { background:var(--seg); color:var(--segtx); box-shadow:var(--glow); }
  body.t .grid { gap:12px; margin-bottom:12px; }
  body.t .tile, body.t .chart, body.t .grupo, body.t .fila, body.t #panel_add, body.t .aviso { background:var(--card); border:var(--bord); border-radius:var(--r); box-shadow:var(--sh); }
  body.t .tile, body.t .chart, body.t .grupo { padding:14px 16px; }
  body.t .fila { border-radius:var(--rs); padding:10px 12px; }
  body.t .label, body.t .titulo { color:var(--mu); font-size:12px; font-weight:500; letter-spacing:0.4px; }
  body.t .titulo { margin:22px 4px 8px 4px; }
  body.t .value { font-size:32px; font-weight:700; letter-spacing:-0.5px; }
  body.t .small, body.t .sub { color:var(--mu); }
  body.t .nom { font-size:15px; font-weight:600; }
  body.t .num { color:var(--mu2); }
  body.t .btn { background:var(--card); border:var(--bord); border-radius:var(--rb); color:var(--btx); font-weight:600; font-size:15px; padding:17px 4px; box-shadow:var(--sh); }
  body.t .btn:active { background:var(--card2); }
  body.t .lanz .btn { color:var(--lanz); font-size:15px; }
  body.t .en .btn { font-size:15px; }
  body.t .btn.peli, body.t .btn.rojo, body.t .btn.on { color:var(--bad); }
  body.t .btn.mas { color:var(--ac); }
  body.t .ed { background:var(--card2); border:none; border-radius:999px; color:var(--ac); font-weight:600; padding:7px 14px; font-size:13px; }
  body.t .ed.on { color:var(--bad); }
  body.t .orden button { background:var(--card); border:var(--bord); border-radius:var(--rs); color:var(--mu); font-weight:600; }
  body.t .orden button.on { background:var(--seg); color:var(--segtx); }
  body.t .x { background:rgba(255,69,58,0.15); color:var(--bad); border:none; border-radius:var(--rs); }
  body.t #buscar, body.t .entrada, body.t #panel_add input { background:var(--card); border:var(--bord); border-radius:var(--rb); color:var(--tx); }
  body.t #panel_add input { background:var(--card2); }
  body.t .dato { border-top:1px solid var(--sp); }
  body.t .dato .v { color:var(--tx); }
  body.t .gt, body.t .mas { color:var(--ac); }
  body.t .nuc .barra { background:var(--card2); }
  body.t .nuc .relleno { background:var(--ok); }
  body.t .aviso { color:var(--warn); }
  body.t .rfila { border-bottom:1px solid var(--sp); }
  body.t .rfila .k { color:var(--mu); }
  body.t .rfila .v { color:var(--tx); }
  body.t .item { border-bottom:1px solid var(--sp); }
  body.t .tap:active { background:var(--card2); }
  body.t #salida { background:var(--card); border:var(--bord); border-radius:12px; color:var(--tx); }
  body.t #alerta { background:var(--alertbg); border:1px solid var(--bad); border-radius:18px; color:var(--tx); }
  body.t #prog_barra { background:var(--card2); border:none; color:var(--warn); border-radius:14px; }
  body.t #cuenta { background:var(--alertbg); border:1px solid var(--bad); border-radius:18px; }
  body.t #cuenta_txt { color:var(--tx); }
  body.t #cuenta button { background:var(--bad); color:#fff; border-radius:12px; }
  body.t #fab { background:var(--ac); color:var(--act); box-shadow:var(--fabsh); }
  body.t #fab.esc { background:var(--bad); }
  body.t #voz { background:var(--over); border:var(--bord); border-radius:24px; -webkit-backdrop-filter:blur(20px); backdrop-filter:blur(20px); color:var(--tx); }
  body.t #voz_tuto { background:var(--card2); border:none; border-radius:16px; color:var(--tx); }
  body.t #voz_tuto b { color:var(--ac); }
  body.t #voz_oyendo { color:var(--mu); }
  body.t #toast { background:var(--over); border:var(--bord); color:var(--tx); border-radius:16px; -webkit-backdrop-filter:blur(20px); backdrop-filter:blur(20px); }
  body.t #setup { background:var(--bg); }
  body.t #bloqueo { background:var(--bg); }
  body.t #setup h2 { color:var(--tx); letter-spacing:0; }
  body.t #setup p { color:var(--mu); }
  body.t #setup input { background:var(--card); border:var(--bord); border-radius:var(--rb); color:var(--tx); }
  body.t #setup button { background:var(--ac); color:var(--act); border-radius:var(--rb); }
  body.t #bloqueo h2 { color:var(--tx); letter-spacing:0; }
  body.t #bloqueo p { color:var(--mu); }
  body.t #bloqueo button.sec { background:transparent; color:var(--ac); border:1px solid var(--ac); }
  body.t #bloqueo input { background:var(--card); border:var(--bord); border-radius:var(--rb); color:var(--tx); }
  body.t #bloqueo button { background:var(--ac); color:var(--act); border-radius:var(--rb); }
  body.t #pad { background-color:var(--card); border:var(--bord); border-radius:18px; }
  body.t .c1 { color:var(--c-yellow) !important; }
  body.t .c2 { color:var(--c-orange) !important; }
  body.t .c3 { color:var(--bad) !important; }
  body.t [style*="color:#00ffaa"] { color:var(--c-green) !important; }
  body.t [style*="color:#76ff03"] { color:var(--c-lime) !important; }
  body.t [style*="color:#b388ff"] { color:var(--c-purple) !important; }
  body.t [style*="color:#40c4ff"] { color:var(--c-blue) !important; }
  body.t [style*="color:#eeeeee"] { color:var(--c-white) !important; }
  body.t [style*="color:#ff9100"] { color:var(--c-orange) !important; }
  body.t [style*="color:#ff5252"] { color:var(--bad) !important; }
  body.t [style*="color:#ffd740"] { color:var(--c-yellow) !important; }

  body.cristal-oscuro { --bg:#000; --card:#1c1c1e; --card2:#2c2c2e; --tx:#fff; --mu:#8e8e93; --mu2:#aeaeb2; --ac:#0a84ff; --act:#fff; --sp:#2c2c2e; --seg:#636366; --segtx:#fff; --segbg:#1c1c1e; --bad:#ff453a; --warn:#ff9f0a; --ok:#30d158; --r:20px; --rb:16px; --rs:10px; --bord:none; --up:none; --upl:uppercase; --ls:0; --font:system-ui,Roboto,sans-serif; --h1s:34px; --h1ls:-0.5px; --h1c:#fff; --sh:none; --glow:0 1px 3px rgba(0,0,0,0.4); --btx:#0a84ff; --lanz:#fff; --fabsh:0 6px 18px rgba(10,132,255,0.45); --over:rgba(28,28,30,0.94); --alertbg:#3a1d1a; --c-green:#30d158; --c-lime:#9be34a; --c-purple:#bf5af2; --c-blue:#64d2ff; --c-orange:#ff9f0a; --c-yellow:#ffd60a; --c-white:#fff; }
  body.cristal-claro { --bg:#f2f2f7; --card:#fff; --card2:#e5e5ea; --tx:#000; --mu:#6c6c70; --mu2:#3c3c43; --ac:#007aff; --act:#fff; --sp:#e5e5ea; --seg:#fff; --segtx:#000; --segbg:#e3e3e8; --bad:#ff3b30; --warn:#e08600; --ok:#34c759; --r:20px; --rb:16px; --rs:10px; --bord:none; --up:none; --upl:uppercase; --ls:0; --font:system-ui,Roboto,sans-serif; --h1s:34px; --h1ls:-0.5px; --h1c:#000; --sh:0 1px 2px rgba(0,0,0,0.06); --glow:0 1px 3px rgba(0,0,0,0.18); --btx:#007aff; --lanz:#000; --fabsh:0 6px 18px rgba(0,122,255,0.35); --over:rgba(255,255,255,0.93); --alertbg:#ffe5e2; --c-green:#2db34f; --c-lime:#6fbf2a; --c-purple:#af52de; --c-blue:#1e9bd6; --c-orange:#ff9500; --c-yellow:#c98a00; --c-white:#000; }
  body.game-purple { --bg:#0c0714; --card:#15101f; --card2:#221a35; --tx:#f1e9ff; --mu:#9a8bbd; --mu2:#c4b5e8; --ac:#b967ff; --act:#0c0714; --sp:#2a2040; --seg:rgba(185,103,255,0.2); --segtx:#e0b3ff; --segbg:#15101f; --bad:#ff4d6d; --warn:#ffb347; --ok:#b967ff; --r:12px; --rb:12px; --rs:8px; --bord:1px solid #2e2347; --up:uppercase; --upl:uppercase; --ls:1px; --font:sans-serif; --h1s:20px; --h1ls:2px; --h1c:#b967ff; --sh:none; --glow:0 0 12px rgba(185,103,255,0.55); --btx:#f1e9ff; --lanz:#d9a8ff; --fabsh:0 0 18px rgba(185,103,255,0.65); --over:rgba(21,16,31,0.95); --alertbg:#3a0f2a; --c-green:#b967ff; --c-lime:#ff6ec7; --c-purple:#8b7bff; --c-blue:#5ce1ff; --c-orange:#ffb347; --c-yellow:#ffe066; --c-white:#f1e9ff; }
  body.sobrio { --bg:#000; --card:#1c1c1c; --card2:#2b2b2b; --tx:#fff; --mu:#9e9e9e; --mu2:#bdbdbd; --ac:#fff; --act:#000; --sp:#2b2b2b; --seg:#fff; --segtx:#000; --segbg:#1c1c1c; --bad:#ff6b6b; --warn:#ffcc80; --ok:#fff; --r:28px; --rb:28px; --rs:16px; --bord:none; --up:none; --upl:none; --ls:0; --font:Roboto,system-ui,sans-serif; --h1s:30px; --h1ls:0; --h1c:#fff; --sh:none; --glow:none; --btx:#fff; --lanz:#fff; --fabsh:0 4px 14px rgba(255,255,255,0.25); --over:rgba(32,32,32,0.96); --alertbg:#2b1a1a; --c-green:#ffffff; --c-lime:#e0e0e0; --c-purple:#bdbdbd; --c-blue:#9e9e9e; --c-orange:#cfcfcf; --c-yellow:#e0e0e0; --c-white:#fff; }
  body.terminal { --bg:#000; --card:#030f03; --card2:#0a1f0a; --tx:#33ff33; --mu:#1f9d1f; --mu2:#66ff66; --ac:#33ff33; --act:#000; --sp:#0f3d0f; --seg:#33ff33; --segtx:#000; --segbg:#030f03; --bad:#ff3333; --warn:#ccff00; --ok:#33ff33; --r:2px; --rb:2px; --rs:2px; --bord:1px solid #0f5a0f; --up:none; --upl:uppercase; --ls:0.5px; --font:"Courier New",ui-monospace,monospace; --h1s:20px; --h1ls:1px; --h1c:#33ff33; --sh:none; --glow:0 0 8px rgba(51,255,51,0.6); --btx:#33ff33; --lanz:#33ff33; --fabsh:0 0 14px rgba(51,255,51,0.6); --over:rgba(3,15,3,0.96); --alertbg:#1f0000; --c-green:#33ff33; --c-lime:#99ff66; --c-purple:#00cc66; --c-blue:#66ffcc; --c-orange:#ccff33; --c-yellow:#eeff41; --c-white:#b8ffb8; }
  body.terminal h1::before { content:"> "; }
  body.oled-negro { --bg:#000000; --card:#000000; --card2:#111111; --tx:#dcdcdc; --mu:#7a7a7a; --mu2:#a6a6a6; --ac:#7ab0ff; --act:#000000; --sp:#1c1c1c; --seg:#1f1f1f; --segtx:#ffffff; --segbg:#000000; --bad:#ff6b6b; --warn:#e0a84a; --ok:#5fc98a; --r:18px; --rb:14px; --rs:10px; --bord:1px solid #1f1f1f; --up:none; --upl:uppercase; --ls:0; --font:system-ui,Roboto,sans-serif; --h1s:26px; --h1ls:0; --h1c:#dcdcdc; --sh:none; --glow:none; --btx:#dcdcdc; --lanz:#dcdcdc; --fabsh:none; --over:rgba(8,8,8,0.97); --alertbg:#1a0c0c; --c-green:#5fc98a; --c-lime:#9ccf6a; --c-purple:#a58bf0; --c-blue:#7ab0ff; --c-orange:#e0a84a; --c-yellow:#d9c35a; --c-white:#dcdcdc; }
  body.oled-antracita { --bg:#17191c; --card:#1f2226; --card2:#2a2e33; --tx:#e3e6ea; --mu:#8a9099; --mu2:#b1b7bf; --ac:#6cc4b8; --act:#10211f; --sp:#2d3136; --seg:#3a3f46; --segtx:#ffffff; --segbg:#1f2226; --bad:#f07178; --warn:#e5b45c; --ok:#6cc4b8; --r:18px; --rb:14px; --rs:10px; --bord:none; --up:none; --upl:uppercase; --ls:0; --font:system-ui,Roboto,sans-serif; --h1s:26px; --h1ls:0; --h1c:#e3e6ea; --sh:none; --glow:none; --btx:#e3e6ea; --lanz:#e3e6ea; --fabsh:none; --over:rgba(31,34,38,0.97); --alertbg:#2e1f21; --c-green:#6cc4b8; --c-lime:#a3cf7a; --c-purple:#b19cf0; --c-blue:#7fb4f0; --c-orange:#e5b45c; --c-yellow:#dccb6a; --c-white:#e3e6ea; }
  body.dragon { --bg:#0a0a0b; --card:#141012; --card2:#241619; --tx:#f2eaea; --mu:#9b8082; --mu2:#c9aeb0; --ac:#ff2d2d; --act:#fff; --sp:#2a1a1c; --seg:#ff2d2d; --segtx:#fff; --segbg:#141012; --bad:#ffb300; --warn:#ffd54f; --ok:#ff3b3b; --r:16px 3px 16px 3px; --rb:12px 2px 12px 2px; --rs:8px 2px 8px 2px; --bord:1px solid #3b1619; --up:uppercase; --upl:uppercase; --ls:1.5px; --font:"Arial Narrow",Roboto,sans-serif; --h1s:22px; --h1ls:3px; --h1c:#ff2d2d; --sh:none; --glow:0 0 14px rgba(255,45,45,0.6); --btx:#f2eaea; --lanz:#ff8a8a; --fabsh:0 0 18px rgba(255,45,45,0.7); --over:rgba(20,16,18,0.95); --alertbg:#3a0d10; --c-green:#ff4d4d; --c-lime:#ff8a3d; --c-purple:#ff5c8a; --c-blue:#ffb3b3; --c-orange:#ff9f1a; --c-yellow:#ffd24a; --c-white:#f2eaea; }
  body.halcon { --bg:#0b0907; --card:#15110d; --card2:#261c12; --tx:#f6ede2; --mu:#a08a72; --mu2:#d1b99c; --ac:#ff7a00; --act:#0b0907; --sp:#2c2014; --seg:#ff7a00; --segtx:#0b0907; --segbg:#15110d; --bad:#ff4545; --warn:#ffc247; --ok:#ff9a2e; --r:4px 22px 4px 22px; --rb:4px 16px 4px 16px; --rs:3px 10px 3px 10px; --bord:2px solid #3a2712; --up:uppercase; --upl:uppercase; --ls:1px; --font:"Trebuchet MS",Roboto,sans-serif; --h1s:22px; --h1ls:2px; --h1c:#ff7a00; --sh:none; --glow:0 0 12px rgba(255,122,0,0.55); --btx:#f6ede2; --lanz:#ffb366; --fabsh:0 0 16px rgba(255,122,0,0.65); --over:rgba(21,17,13,0.95); --alertbg:#3a1a0a; --c-green:#ff9a2e; --c-lime:#ffc247; --c-purple:#ff6a3d; --c-blue:#ffd199; --c-orange:#ff7a00; --c-yellow:#ffd23f; --c-white:#f6ede2; }
  body.militar { --bg:#11120e; --card:#1a1b15; --card2:#2a2b20; --tx:#f3f1e0; --mu:#9a9878; --mu2:#c9c6a0; --ac:#ffc400; --act:#11120e; --sp:#34351f; --seg:#ffc400; --segtx:#11120e; --segbg:#1a1b15; --bad:#ff5a36; --warn:#ffc400; --ok:#b5d334; --r:3px; --rb:3px; --rs:2px; --bord:2px solid #3b3c24; --up:uppercase; --upl:uppercase; --ls:2px; --font:"Arial Black",Roboto,sans-serif; --h1s:22px; --h1ls:3px; --h1c:#ffc400; --sh:none; --glow:none; --btx:#f3f1e0; --lanz:#ffd84d; --fabsh:0 4px 14px rgba(255,196,0,0.45); --over:rgba(26,27,21,0.96); --alertbg:#3a1d10; --c-green:#b5d334; --c-lime:#d6e65a; --c-purple:#e0a030; --c-blue:#9fc9a0; --c-orange:#ff9a1a; --c-yellow:#ffc400; --c-white:#f3f1e0; }
  body.aura { --bg:#07070d; --card:#0f0f1a; --card2:#1a1a2e; --tx:#eef2ff; --mu:#8a90b8; --mu2:#b9c0ea; --ac:#00e5ff; --act:#07070d; --sp:#1f2038; --seg:rgba(0,229,255,0.2); --segtx:#8af3ff; --segbg:#0f0f1a; --bad:#ff4d8d; --warn:#ffd166; --ok:#00e5ff; --r:0; --rb:0; --rs:0; --bord:1px solid #2a2b4a; --up:uppercase; --upl:uppercase; --ls:2px; --font:Roboto,system-ui,sans-serif; --h1s:22px; --h1ls:4px; --h1c:#00e5ff; --sh:none; --glow:0 0 14px rgba(122,92,255,0.6); --btx:#eef2ff; --lanz:#8af3ff; --fabsh:0 0 20px rgba(122,92,255,0.7); --over:rgba(15,15,26,0.95); --alertbg:#3a0f26; --c-green:#00e5ff; --c-lime:#7affc0; --c-purple:#7a5cff; --c-blue:#5cc8ff; --c-orange:#ff9d5c; --c-yellow:#ffe066; --c-white:#eef2ff; }
  body.titanio { --bg:#d9dde3; --card:#eef0f4; --card2:#cfd4dc; --tx:#14181f; --mu:#5a6270; --mu2:#3a414d; --ac:#0077c8; --act:#fff; --sp:#bfc5cf; --seg:#14181f; --segtx:#fff; --segbg:#cfd4dc; --bad:#d62839; --warn:#b86e00; --ok:#0077c8; --r:10px; --rb:8px; --rs:6px; --bord:1px solid #a9b0bc; --up:uppercase; --upl:uppercase; --ls:1px; --font:Roboto,system-ui,sans-serif; --h1s:22px; --h1ls:2px; --h1c:#14181f; --sh:0 2px 0 #aab1bd, 0 6px 14px rgba(20,24,31,0.18); --glow:inset 0 1px 0 rgba(255,255,255,0.6); --btx:#14181f; --lanz:#0077c8; --fabsh:0 6px 16px rgba(0,119,200,0.4); --over:rgba(238,240,244,0.96); --alertbg:#fde4e7; --c-green:#0a8f5a; --c-lime:#5a9a1a; --c-purple:#6a4fc4; --c-blue:#0077c8; --c-orange:#d9730d; --c-yellow:#a87900; --c-white:#14181f; }
  body.dragon .tile, body.dragon .chart, body.dragon .grupo { border-left:4px solid var(--ac); }
  body.dragon h1 { border-left:5px solid var(--ac); padding-left:10px; }
  body.halcon .tile, body.halcon .chart, body.halcon .grupo { border-top:4px solid var(--ac); }
  body.halcon h1 { border-bottom:3px solid var(--ac); padding-bottom:4px; display:inline-block; }
  body.militar h1 { padding-bottom:6px; border-bottom:6px solid; border-image:repeating-linear-gradient(135deg,#ffc400 0 10px,#11120e 10px 20px) 6; }
  body.militar .tile, body.militar .chart, body.militar .grupo { border-style:dashed; }
  body.aura .tile, body.aura .chart, body.aura .grupo, body.aura .btn { border:2px solid; border-image:linear-gradient(135deg,#ff2bd6,#7a5cff,#00e5ff) 1; }
  body.aura h1 { background:linear-gradient(90deg,#ff2bd6,#7a5cff,#00e5ff); -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; color:transparent; }
  body.titanio .tile, body.titanio .chart, body.titanio .grupo, body.titanio .btn { background-image:linear-gradient(180deg,#f8f9fb,#dfe3e9); }

  @keyframes par { 0% { opacity:1; } 50% { opacity:0; } 100% { opacity:1; } }
  #punto { display:inline-block; width:10px; height:10px; border-radius:50%; background:#44d17a; margin-left:10px; vertical-align:middle; box-shadow:0 0 6px rgba(68,209,122,0.8); transition:background 0.3s; }
  #punto.off { background:#ff5a5a; box-shadow:0 0 6px rgba(255,90,90,0.8); }
  body.t .cab { margin:22px 0 8px 0; }
  body.t .cab .titulo { margin:0 4px; }
  #menu .msub { font-size:12px; color:var(--mu); margin:14px 4px 0 4px; }
  #menu .opc { display:flex; gap:6px; margin-top:8px; }
  #menu .opc button { flex:1; background:var(--card); border:var(--bord); border-radius:12px; color:var(--mu); padding:10px 2px; font-size:13px; font-weight:600; }
  #menu .opc button.on { background:var(--seg, var(--ac)); color:var(--segtx, #000000); }
  #menu .acentos { display:flex; flex-wrap:wrap; gap:10px; margin-top:8px; align-items:center; }
  #menu .acentos button { width:34px; height:34px; border-radius:50%; border:3px solid var(--card); padding:0; box-sizing:border-box; }
  #menu .acentos button.on { border-color:var(--tx); }
  #menu .acentos button.auto { background:var(--card); color:var(--tx); font-size:12px; width:auto; border-radius:17px; padding:0 14px; border:var(--bord); }
  #menu .acentos button.auto.on { border-color:var(--tx); }
</style>
</head>
<body>
  <script>(function () { var t = 'cristal-oscuro'; try { var g = localStorage.getItem('tema'); if (g) { t = g; } else if (localStorage.getItem('estilo') === 'neon') { t = 'game-green'; } } catch (e) {} document.body.className = (t === 'game-green') ? '' : ('t ' + t); })();</script>
  <div class="cabecera">
    <h1><span id="titulo_pc">Panel PC</span><i id="punto" title="Conexion con el PC"></i></h1>
    <button class="menu_btn" onclick="menuAbrir()">&#9776;</button>
  </div>

  <div class="tabs">
    <button class="tab on" id="b_rend" onclick="mostrar('rend')">Monitor</button>
    <button class="tab" id="b_proc" onclick="mostrar('proc')">Procesos</button>
    <button class="tab" id="b_ctrl" onclick="mostrar('ctrl')">Control</button>
    <button class="tab" id="b_rem" onclick="mostrar('rem')">Remoto</button>
  </div>

  <div id="v_rend">
    <div id="vista_home">
      <div class="grid">
        <div class="tile tap" onclick="verDetalle('cpu')">
          <div class="label">CPU <span class="mas">Detalle &#8250;</span></div>
          <div class="value" id="cpu" style="color:#00ffaa">..</div>
          <div class="sub"><span id="ctemp">..</span> &middot; <span id="cwatts">..</span></div>
          <canvas id="c_cpu" class="mini"></canvas>
        </div>
        <div class="tile tap" id="t_gpu" onclick="verDetalle('gpu')">
          <div class="label">GPU <span class="mas">Detalle &#8250;</span></div>
          <div class="value" id="gpu" style="color:#76ff03">..</div>
          <div class="sub"><span id="temp">..</span> &middot; <span id="watts">..</span></div>
          <canvas id="c_gpu" class="mini"></canvas>
        </div>
        <div class="tile"><div class="label">RAM</div><div class="value" id="ram" style="color:#b388ff">..</div><div class="small" id="ramdet"></div></div>
        <div class="tile" id="t_vram"><div class="label">VRAM</div><div class="value" id="vram" style="color:#40c4ff">..</div><div class="small" id="vramdet"></div></div>
        <div class="tile"><div class="label" id="disk_lbl">Disco C:</div><div class="value" id="disk" style="color:#eeeeee">..</div></div>
        <div class="tile"><div class="label">Red</div><div class="sub" style="color:#40c4ff">&#9660; <span id="down">..</span></div><div class="sub" style="color:#b388ff">&#9650; <span id="up">..</span></div></div>
        <div class="tile tap" id="t_bat" style="display:none;grid-column:1/-1" onclick="verDetalle('bat')">
          <div class="label">Bateria <span class="mas">Detalle &#8250;</span></div>
          <div class="value" id="bat" style="color:#69f0ae">..</div>
          <div class="sub" id="bat_sub">..</div>
          <canvas id="c_bat" class="mini"></canvas>
        </div>
      </div>
      <div class="tile" style="margin-bottom:10px">
        <div class="label">Tu PC</div>
        <div id="resumen"><div class="small">Cargando...</div></div>
      </div>
      <div class="tile" style="margin-bottom:10px">
        <div class="label">Lo que mas memoria usa</div>
        <div id="resumen_top"><div class="small">Cargando...</div></div>
      </div>
      <div class="tile" style="margin-bottom:10px">
        <div class="label">Historial <span class="small" id="hist_cubre"></span></div>
        <div class="orden" style="margin:6px 0">
          <button id="hr_15" onclick="histRango(15)">15 Min</button>
          <button id="hr_60" class="on" onclick="histRango(60)">1 Hora</button>
          <button id="hr_360" onclick="histRango(360)">6 Horas</button>
        </div>
        <div id="h_gpu_caja">
        <div class="small">GPU temperatura</div><canvas id="h_gt" class="mini" style="height:60px"></canvas>
        <div class="small" style="margin-top:6px">GPU uso</div><canvas id="h_gu" class="mini" style="height:60px"></canvas>
        </div>
        <div class="small" style="margin-top:6px">CPU uso</div><canvas id="h_cu" class="mini" style="height:60px"></canvas>
        <div class="small" id="hist_max" style="margin-top:6px"></div>
      </div>
    </div>

    <div id="d_cpu" style="display:none">
      <div class="cab">
        <button class="ed" onclick="volver()">&#8249; Volver</button>
        <div class="titulo" id="cpu_nombre">CPU</div>
      </div>
      <div class="grid">
        <div class="tile"><div class="label">Uso</div><div class="value" id="dcpu_uso" style="color:#00ffaa">..</div></div>
        <div class="tile"><div class="label">Temperatura</div><div class="value" id="dcpu_temp" style="color:#ff9100">..</div></div>
        <div class="tile"><div class="label">Potencia</div><div class="value" id="dcpu_pot" style="color:#ff5252">..</div></div>
        <div class="tile"><div class="label">Frecuencia</div><div class="value" id="dcpu_freq" style="color:#ffd740;font-size:22px">..</div></div>
      </div>
      <div class="chart"><div class="top"><span class="label">Uso</span></div><canvas id="dc_uso"></canvas></div>
      <div class="chart"><div class="top"><span class="label">Temperatura</span></div><canvas id="dc_temp"></canvas></div>
      <div class="chart"><div class="top"><span class="label">Potencia (W)</span></div><canvas id="dc_pot"></canvas></div>
      <div class="titulo">Uso por hilo</div>
      <div class="grupo" id="cpu_nucleos"></div>
      <div class="aviso" id="cpu_aviso" style="display:none">Para ver temperaturas por nucleo, relojes reales, voltajes y potencia abre LibreHardwareMonitor como administrador con Options &gt; Remote Web Server &gt; Run.</div>
      <div id="cpu_datos"></div>
    </div>

    <div id="d_bat" style="display:none">
      <div class="cab">
        <button class="ed" onclick="volver()">&#8249; Volver</button>
        <div class="titulo">Bateria</div>
      </div>
      <div class="grid">
        <div class="tile"><div class="label">Carga</div><div class="value" id="dbat_pct" style="color:#69f0ae">..</div></div>
        <div class="tile"><div class="label">Estado</div><div class="value" id="dbat_est" style="color:#ffd740;font-size:20px">..</div></div>
        <div class="tile"><div class="label">Tiempo restante</div><div class="value" id="dbat_t" style="color:#40c4ff;font-size:20px">..</div></div>
        <div class="tile"><div class="label">Vatios</div><div class="value" id="dbat_w" style="color:#ff5252">..</div></div>
      </div>
      <div class="chart"><div class="top"><span class="label">Carga (%)</span></div><canvas id="db_pct"></canvas></div>
      <div class="chart" id="db_w_caja"><div class="top"><span class="label">Vatios</span></div><canvas id="db_w"></canvas></div>
      <div class="aviso" id="bat_msg" style="display:none"></div>
      <div id="bat_datos"></div>
    </div>

    <div id="d_gpu" style="display:none">
      <div class="cab">
        <button class="ed" onclick="volver()">&#8249; Volver</button>
        <div class="titulo" id="gpu_nombre">GPU</div>
      </div>
      <div class="grid">
        <div class="tile"><div class="label">Uso</div><div class="value" id="dgpu_uso" style="color:#76ff03">..</div></div>
        <div class="tile"><div class="label">Temperatura</div><div class="value" id="dgpu_temp" style="color:#ff9100">..</div></div>
        <div class="tile"><div class="label">Potencia</div><div class="value" id="dgpu_pot" style="color:#ff5252">..</div></div>
        <div class="tile"><div class="label">VRAM</div><div class="value" id="dgpu_vram" style="color:#40c4ff;font-size:20px">..</div></div>
      </div>
      <div class="chart"><div class="top"><span class="label">Uso</span></div><canvas id="dg_uso"></canvas></div>
      <div class="chart"><div class="top"><span class="label">Temperatura</span></div><canvas id="dg_temp"></canvas></div>
      <div class="chart"><div class="top"><span class="label">Potencia (W)</span></div><canvas id="dg_pot"></canvas></div>
      <div class="chart"><div class="top"><span class="label">VRAM (GB)</span></div><canvas id="dg_vram"></canvas></div>
      <div class="aviso" id="gpu_msg" style="display:none"></div>
      <div id="gpu_grupos"></div>
      <div id="gpu_procs"></div>
      <div id="gpu_lhm"></div>
    </div>
  </div>

  <div id="v_proc" style="display:none">
    <input id="buscar" type="text" placeholder="Buscar programa (ej: steam, epic, chrome)" autocomplete="off" autocapitalize="off" spellcheck="false" oninput="pintar()">
    <div class="orden">
      <button id="o_nombre" class="on" onclick="ordenar('nombre')">A-z</button>
      <button id="o_ram" onclick="ordenar('ram')">RAM</button>
      <button id="o_cpu" onclick="ordenar('cpu')">CPU</button>
    </div>
    <div id="lista"></div>
  </div>

  <div id="v_ctrl" style="display:none">
    <div class="titulo">Volumen</div>
    <div id="vol_caja" style="display:none;margin-bottom:10px">
      <div class="rfila" style="border:none"><span class="k">Nivel</span><span class="v" id="vol_txt">..</span></div>
      <input type="range" id="vol_rng" min="0" max="100" value="50" style="width:100%" oninput="volMover(this.value)" onchange="volFijar(this.value)">
    </div>
    <div class="botones">
      <button class="btn" onclick="tecla('vol_down', 3)"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle"><path d="M5 12h14"/></svg></button>
      <button class="btn" id="b_mute" onclick="tecla('mute', 1)"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle"><path d="M4 9v6h4l5 4V5L8 9H4z" fill="currentColor"/><path d="M16.5 8.5a5 5 0 0 1 0 7"/><path d="M19 6a8.5 8.5 0 0 1 0 12"/></svg></button>
      <button class="btn" onclick="tecla('vol_up', 3)"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle"><path d="M5 12h14M12 5v14"/></svg></button>
    </div>
    <div class="titulo">Multimedia</div>
    <div class="botones">
      <button class="btn" onclick="tecla('prev', 1)"><svg viewBox="0 0 24 24" width="28" height="28" fill="currentColor" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle"><path d="M6 5h2.4v14H6z" stroke="none"/><path d="M19 5.5v13L9.5 12z" stroke="none"/></svg></button>
      <button class="btn" onclick="tecla('play', 1)"><svg viewBox="0 0 24 24" width="28" height="28" fill="currentColor" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle"><path d="M4 5.5l9 6.5-9 6.5z" stroke="none"/><rect x="15" y="5" width="3" height="14" rx="1" stroke="none"/><rect x="20" y="5" width="3" height="14" rx="1" stroke="none"/></svg></button>
      <button class="btn" onclick="tecla('next', 1)"><svg viewBox="0 0 24 24" width="28" height="28" fill="currentColor" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle"><path d="M15.6 5h2.4v14h-2.4z" stroke="none"/><path d="M5 5.5v13l9.5-6.5z" stroke="none"/></svg></button>
    </div>
    <div class="cab">
      <div class="titulo">Abrir programa</div>
      <button class="ed" id="b_ed" onclick="editar()">Editar</button>
    </div>
    <div class="lanz" id="lanz"></div>
    <div id="panel_add">
      <input id="buscar_add" type="text" placeholder="Buscar programa instalado" autocomplete="off" autocapitalize="off" spellcheck="false" oninput="pintarAdd()">
      <div id="lista_add"></div>
      <button class="ed" style="margin-top:8px" onclick="cerrarAdd()">Cancelar</button>
    </div>
    <div class="cab">
      <div class="titulo">Mis botones</div>
      <button class="ed" id="b_edmac" onclick="editarMacros()">Editar</button>
    </div>
    <div class="lanz" id="macros"></div>
    <div class="tile" id="macro_ed" style="display:none;margin-top:8px">
      <input class="entrada" id="mac_nombre" type="text" maxlength="30" placeholder="Nombre (ej: Modo juego)" autocomplete="off">
      <div id="mac_pasos"></div>
      <select class="entrada" id="mac_tipo" onchange="macTipo()">
        <option value="abrir">Abrir programa</option>
        <option value="cerrar">Cerrar programa</option>
        <option value="volumen">Poner volumen</option>
        <option value="silencio">Silencio</option>
        <option value="tecla">Multimedia</option>
        <option value="esperar">Esperar</option>
      </select>
      <div id="mac_param"></div>
      <datalist id="mac_procs"></datalist>
      <button class="ed" onclick="macAnadir()">+ Añadir paso</button>
      <div style="display:flex;gap:8px;margin-top:10px">
        <button class="btn peq" onclick="macGuardar()">Guardar</button>
        <button class="ed" onclick="macCerrarEd()">Cancelar</button>
      </div>
      <button class="btn peq rojo" id="mac_borrar" style="width:100%;margin-top:8px" onclick="macBorrar()">Borrar este boton</button>
    </div>
    <div class="titulo">Energia</div>
    <div class="en">
      <button class="btn" onclick="energia('bloquear', 'Bloquear')">Bloquear</button>
      <button class="btn mas" id="b_enmas" data-t="" onclick="toggleDesp('en_mas', 'b_enmas')">+</button>
    </div>
    <div class="en" id="en_mas" style="display:none;margin-top:8px">
      <button class="btn" onclick="energia('suspender', 'Suspender')">Suspender</button>
      <button class="btn peli" onclick="energia('reiniciar', 'Reiniciar')">Reiniciar</button>
      <button class="btn peli" onclick="energia('apagar', 'Apagar')">Apagar</button>
      <button class="btn" onclick="progAbrir()">Programar</button>
    </div>
    <div class="tile" id="prog_caja" style="display:none;margin-top:8px">
      <div class="label">Programar en X minutos</div>
      <div class="orden" style="margin:8px 0">
        <button id="pa_apagar" class="on" onclick="progAccion('apagar')">Apagar</button>
        <button id="pa_reiniciar" onclick="progAccion('reiniciar')">Reiniciar</button>
        <button id="pa_suspender" onclick="progAccion('suspender')">Suspender</button>
      </div>
      <div class="orden">
        <button onclick="progMin(15)">15 Min</button>
        <button onclick="progMin(30)">30 Min</button>
        <button onclick="progMin(60)">1 H</button>
        <button onclick="progMin(120)">2 H</button>
      </div>
      <input class="entrada" id="prog_min" type="number" placeholder="Minutos (1 a 720)">
      <button class="btn peq" style="width:100%" onclick="programarClick()">Programar</button>
    </div>
    <button class="btn" id="b_herr" data-t="Herramientas" style="width:100%;font-size:14px;padding:14px 4px;margin-top:16px" onclick="toggleDesp('herr', 'b_herr'); herrAbierta()">Herramientas +</button>
    <div id="herr" style="display:none">
      <div class="titulo">Portapapeles</div>
      <textarea class="entrada" id="clip_txt" rows="4" placeholder="Escribe o pega aqui el texto" autocapitalize="off"></textarea>
      <div class="en">
        <button class="btn peq" onclick="clipEnviar()">Enviar al PC</button>
        <button class="btn peq" onclick="clipTraer()">Traer del PC</button>
      </div>
      <div class="titulo">Archivos</div>
      <input type="file" id="arch_in" multiple style="display:none" onchange="archSubidos()">
      <div class="en">
        <button class="btn peq" onclick="archSubir()">Subir al PC</button>
        <button class="btn peq" onclick="archListar()">Actualizar</button>
      </div>
      <div class="small" id="arch_prog" style="margin:6px 0"></div>
      <div id="arch_lista"></div>
      <button class="ed" style="margin-top:8px" onclick="archCarpeta()">Abrir carpeta en el PC</button>
    </div>
    <button class="btn" id="b_masop" data-t="Mas opciones" style="width:100%;font-size:14px;padding:14px 4px;margin-top:16px" onclick="toggleDesp('masop', 'b_masop')">Mas opciones +</button>
    <div id="masop" style="display:none">
      <div class="titulo">Comandos</div>
      <div class="en" id="cmds"></div>
      <pre id="salida"></pre>
      <div class="titulo">Alertas (avisa si se supera)</div>
      <div class="rfila"><span class="k">GPU grados</span><input class="entrada" id="u_gpu" type="number" style="width:90px;margin:0" onchange="guardarUmbrales()"></div>
      <div class="rfila"><span class="k">CPU grados</span><input class="entrada" id="u_cpu" type="number" style="width:90px;margin:0" onchange="guardarUmbrales()"></div>
      <div class="rfila"><span class="k">RAM %</span><input class="entrada" id="u_ram" type="number" style="width:90px;margin:0" onchange="guardarUmbrales()"></div>
    </div>
  </div>

  <div id="v_rem" style="display:none">
    <div class="cab">
      <div class="titulo">Pantalla y raton</div>
      <button class="ed" id="b_pant" onclick="togglePantalla()">Ver pantalla</button>
    </div>
    <div id="pad"><img id="vim" alt=""><img id="vim2" alt=""><span id="pad_txt">Desliza para mover el raton. Toca para clic. Dos dedos: scroll (y toque con dos dedos = clic derecho).</span></div>
    <div class="botones" style="margin-top:8px">
      <button class="btn peq" onclick="raton('izq')">Clic</button>
      <button class="btn peq" onclick="raton('doble')">Doble</button>
      <button class="btn peq" onclick="raton('der')">Derecho</button>
      <button class="btn peq" id="b_arr" onclick="arrastrar()">Arrastrar</button>
    </div>
    <div class="titulo">Teclado</div>
    <input class="entrada" id="txt" type="text" placeholder="Escribe aqui y pulsa ENVIAR" autocomplete="off" autocapitalize="off" spellcheck="false">
    <div class="botones">
      <button class="btn peq" onclick="enviarTexto()">Enviar</button>
      <button class="btn peq" onclick="tecladoTecla('enter')">Enter</button>
      <button class="btn peq" onclick="tecladoTecla('backspace')">Borrar</button>
      <button class="btn peq" onclick="tecladoTecla('space')">Espacio</button>
    </div>
    <div class="botones">
      <button class="btn peq" onclick="tecladoTecla('esc')">Esc</button>
      <button class="btn peq" onclick="tecladoTecla('tab')">Tab</button>
      <button class="btn peq" onclick="tecladoCombo('alt_tab')">Alt+tab</button>
      <button class="btn peq" onclick="tecladoCombo('win_d')">Escritorio</button>
    </div>
    <div class="botones">
      <button class="btn peq" onclick="tecladoTecla('left')">&#9664;</button>
      <button class="btn peq" onclick="tecladoTecla('up')">&#9650;</button>
      <button class="btn peq" onclick="tecladoTecla('down')">&#9660;</button>
      <button class="btn peq" onclick="tecladoTecla('right')">&#9654;</button>
    </div>
    <div class="small" style="margin-top:6px">Algunos juegos con antitrampas pueden ignorar el raton y el teclado remotos.</div>
  </div>

  <div id="alerta" onclick="silenciar()"></div>
  <div id="prog_barra"><span id="prog_txt"></span><button class="ed" onclick="cancelarProg()">Cancelar</button></div>

  <div id="cuenta">
    <div id="cuenta_txt"></div>
    <button onclick="cancelarEnergia()">Cancelar</button>
  </div>

  <div id="relleno" style="height:96px"></div>

  <div id="setup">
    <div class="caja">
      <h2>Crea tu codigo de seguridad</h2>
      <p>Te lo pediremos para cerrar programas, abrir accesos y apagar el PC. Entre 4 y 12 numeros.</p>
      <p id="cod_txt" style="display:none">Primero escribe el <b>codigo de emparejamiento</b>: lo ves en la ventana de PanelPC del PC.</p>
      <input id="pin_cod" type="text" inputmode="numeric" maxlength="6" placeholder="Codigo de emparejamiento" autocomplete="off" style="display:none; font-size:16px; letter-spacing:2px">
      <input id="pin1" type="password" inputmode="numeric" maxlength="12" placeholder="Codigo" autocomplete="off">
      <input id="pin2" type="password" inputmode="numeric" maxlength="12" placeholder="Repite el codigo" autocomplete="off">
      <div id="setup_err"></div>
      <button onclick="crearPin()">Guardar</button>
    </div>
  </div>

  <div id="dlgnom" class="dlg"><div class="caja"><h3>Nombre del panel</h3><input id="nom_in" type="text" inputmode="text" maxlength="20" autocomplete="off" placeholder="Maximo 20 letras" onkeydown="if(event.key==='Enter')guardarNombre()"><div class="bfila"><button onclick="cerrarNombre()">Cancelar</button><button class="ok" onclick="guardarNombre()">Guardar</button></div></div></div>
  <div id="dlghuella" class="dlg"><div class="caja"><h3>Entrar con la huella</h3><p>Usa la huella del movil en lugar de escribir el codigo. Si falla, podras usar el codigo como siempre.</p><div class="bfila"><button onclick="huellaAhoraNo()">Ahora no</button><button class="ok" onclick="huellaSi()">Activar</button></div></div></div>
  <div id="bloqueo">
    <div class="caja">
      <h2>Panel bloqueado</h2>
      <p>Escribe tu codigo de seguridad para entrar.</p>
      <input id="pin_b" type="password" inputmode="numeric" maxlength="12" placeholder="Codigo" autocomplete="off" onkeydown="if(event.key==='Enter')entrar()">
      <div id="bloqueo_err"></div>
      <button onclick="entrar()">Entrar</button>
      <button class="sec" id="bl_huella" style="display:none" onclick="usarHuella()">Usar huella</button>
    </div>
  </div>

  <button id="fab">&#127908;</button>
  <div id="voz">
    <div class="vcab">
      <span class="label">Asistente de voz</span>
      <span><button class="ed" onclick="mostrarTuto()">?</button> <button class="ed" id="voz_son" onclick="toggleSonido()">Voz: si</button> <button class="ed" onclick="cerrarVoz()">&#10005;</button></span>
    </div>
    <div id="voz_tuto">
      <b>Como usar la voz</b><br>
      Pulsa el boton verde, habla y espera. Pulsa otra vez para parar.<br><br>
      <b>Volumen y musica</b><br>
      "sube el volumen", "baja un poco", "volumen al 30", "silencia", "pausa la musica", "siguiente cancion"<br><br>
      <b>Programas</b><br>
      "abre Steam", "abre Chrome", "cierra Chrome", "cierra lo que mas gasta" (pide tu codigo)<br><br>
      <b>Estado del PC</b><br>
      "como esta la GPU", "que temperatura tiene la CPU", "que consume mas", "como va el PC"<br><br>
      <b>Pantallas</b><br>
      "ver pantalla", "ve a procesos", "muestra los datos de la GPU"<br><br>
      <b>Energia</b><br>
      "apaga el PC", "reinicia el PC", "apaga el PC en 30 minutos", "bloquea el PC" (confirmacion y codigo). Di "cancela" para anular.<br><br>
      <b>Tus botones</b><br>
      "activa modo juego" (el nombre de un boton tuyo)<br><br>
      Puedes ver esto otra vez con el boton ?<br>
      <button class="btn peq" style="width:100%;margin-top:8px" onclick="cerrarTuto()">Entendido</button>
    </div>
    <div id="voz_oyendo"></div>
    <div id="voz_resp"></div>
    <div class="vfila">
      <input class="entrada" id="voz_txt" type="text" placeholder="Escribe o dicta una orden" autocomplete="off" autocapitalize="off" spellcheck="false" style="flex:1;margin:0" onkeydown="if (event.key === 'Enter') enviarManual()">
      <button class="ed" onclick="enviarManual()">Enviar</button>
    </div>
    <button class="btn peq" id="voz_hablar" style="width:100%;margin-bottom:6px" onclick="fabClick()">Hablar</button>
    <div class="small" id="voz_ayuda"></div>
  </div>

  <div id="menu_fondo" onclick="menuCerrar()"></div>
  <div id="menu">
    <div class="mcab"><span class="mtit">Panel PC</span><button class="ed" onclick="menuCerrar()">Cerrar</button></div>
    <div class="msec">Informacion de la app</div>
    <div class="mcaja" id="menu_info"><div class="small" style="padding:10px 0">Cargando...</div></div>
    <div class="msec">Personalizar</div>
    <button class="mbtn" id="mbtn_nombre" style="margin-top:0" onclick="cambiarNombre()">Cambiar nombre del panel</button>
    <div class="msub">Color de acento</div>
    <div class="acentos" id="menu_acentos"></div>
    <div class="msub">Tamano del texto</div>
    <div class="opc" id="opc_zoom"></div>
    <div class="msub">Actualizacion de datos</div>
    <div class="opc" id="opc_ritmo"></div>
    <button class="mswitch on" id="msw_vibra" style="margin-top:12px" onclick="toggleVibra()">
      <span class="mt"><b>Vibracion al tocar</b><span>Un toque suave al pulsar los botones</span></span>
      <i></i>
    </button>
    <div class="msub" id="vib_txt">Intensidad de la vibracion</div>
    <input type="range" id="vib_rng" min="5" max="60" step="5" value="15" style="width:100%; accent-color:var(--ac)" oninput="vibMover(this.value)" onchange="vibFijar(this.value)">
    <div class="msec">Asistente de voz</div>
    <button class="mswitch on" id="msw_voz" onclick="toggleAsistente()">
      <span class="mt"><b>Asistente de voz</b><span>Muestra el boton del microfono y deja dar ordenes con la voz</span></span>
      <i></i>
    </button>
    <button class="mbtn" id="mbtn_ayuda" onclick="menuCerrar(); abrirVoz(); mostrarTuto()">Ver ayuda de voz</button>
    <div class="msec">Seguridad</div>
    <button class="mbtn" id="mbtn_pin" style="margin-top:0" onclick="menuPin()">Cambiar codigo de seguridad</button>
    <button class="mbtn" id="mbtn_reg" onclick="verRegistro()">Ver registro de actividad</button>
    <div class="mcaja" id="reg_lista" style="display:none;margin-top:8px"></div>
    <div class="msub">Bloqueo automatico</div>
    <div class="opc" id="opc_bloqueo"></div>
    <div id="blq_huella" style="display:none">
      <button class="mswitch" id="msw_huella" style="margin-top:12px" onclick="toggleHuella()">
        <span class="mt"><b>Entrar con la huella</b><span>Usa la huella del movil en lugar del codigo</span></span>
        <i></i>
      </button>
      <div class="msub">Pedir el codigo cada</div>
      <div class="opc" id="opc_huellaDias"></div>
    </div>
    <button class="mbtn" onclick="bloquearAhora()">Bloquear ahora</button>
    <div class="msec" id="msec_con" style="display:none">Conexion</div>
    <button class="mbtn" id="mbtn_pc" style="display:none;margin-top:0" onclick="menuCerrar(); PanelAndroid.cambiarPC()">Cambiar PC conectado</button>
    <div class="msec">Modo demo</div>
    <button class="mbtn" id="mbtn_demo" style="margin-top:0" onclick="alternarDemo()">Probar el modo demo</button>
    <div class="msub">Ensena la app con datos inventados, sin tocar ningun PC. Tambien funciona sin conexion desde la app del movil.</div>
    <button class="mbtn" id="mbtn_temas" style="margin-top:18px;display:flex;justify-content:space-between" onclick="toggleTemas()"><span id="temas_nombre">Temas</span><span id="temas_flecha">&#9662;</span></button>
    <div id="menu_temas" style="display:none;margin-top:8px"></div>
    <div class="mcopy">&copy; 2026 Tadas Gaska &middot; Panel PC<br>Licencia PolyForm Noncommercial 1.0.0</div>
  </div>
  <div id="toast"></div>

<script>
// ==DEMO_INI==
// Modo demo: el panel funciona sin PC. Todas las llamadas a /api/ las contesta este
// simulador con datos inventados que se mueven como los reales. No se toca ningun ordenador.
(function () {
  let demo = false;
  try { demo = /[?&]demo=1/.test(location.search) || window.__PANEL_DEMO === true; } catch (e) {}
  window.PANEL_DEMO = demo;
  if (!demo) return;

  const NL = String.fromCharCode(10);
  const T0 = Date.now();
  const S = {
    vol: 45, mute: false, bat: 78, cur: [0.5, 0.5], prog: null,
    clip: 'Texto copiado en el PC (demo)',
    procesos: [
      ['chrome.exe', 14, 3.2, 1850], ['Spotify.exe', 6, 0.8, 420], ['Discord.exe', 5, 0.6, 390],
      ['steam.exe', 3, 0.4, 310], ['Code.exe', 9, 1.5, 760], ['explorer.exe', 1, 0.3, 140, true],
      ['svchost.exe', 52, 0.9, 610, true], ['dwm.exe', 1, 1.1, 95, true], ['OneDrive.exe', 1, 0.1, 85],
      ['Teams.exe', 4, 0.7, 520], ['obs64.exe', 1, 2.1, 330], ['vlc.exe', 1, 0.5, 70],
      ['WhatsApp.exe', 2, 0.2, 260], ['Tailscale.exe', 2, 0.1, 40], ['PanelPC.exe', 1, 0.4, 60],
      ['RuntimeBroker.exe', 6, 0.1, 75, true], ['SearchHost.exe', 1, 0.2, 120, true],
      ['NVIDIA Overlay.exe', 2, 0.3, 110], ['Epic Games Launcher.exe', 2, 0.6, 280],
      ['Notepad.exe', 1, 0.0, 25], ['Photoshop.exe', 1, 1.8, 1240], ['Zoom.exe', 3, 0.9, 340]
    ].map(function (p) { return { nombre: p[0], n: p[1], cpu: p[2], ram: p[3], protegido: !!p[4] }; }),
    lanz: [['chrome', 'Chrome'], ['steam', 'Steam'], ['spotify', 'Spotify'], ['discord', 'Discord'],
      ['explorer', 'Explorador'], ['calc', 'Calculadora'], ['obs', 'OBS Studio'], ['vscode', 'Visual Studio Code']]
      .map(function (l) { return { id: l[0], nombre: l[1] }; }),
    instalados: [['epic', 'Epic Games'], ['photoshop', 'Photoshop'], ['vlc', 'VLC'], ['word', 'Word'],
      ['excel', 'Excel'], ['zoom', 'Zoom'], ['whatsapp', 'WhatsApp'], ['notepad', 'Bloc de notas']]
      .map(function (l) { return { id: l[0], nombre: l[1] }; }),
    macros: [
      { id: 'm1', nombre: 'Modo juego', pasos: [{ tipo: 'cerrar', nombre: 'chrome.exe' }, { tipo: 'abrir', id: 'steam' }, { tipo: 'volumen', nivel: 70 }] },
      { id: 'm2', nombre: 'Musica', pasos: [{ tipo: 'abrir', id: 'spotify' }, { tipo: 'esperar', seg: 3 }, { tipo: 'tecla', accion: 'play' }] }
    ],
    archivos: [['Fotos_vacaciones.zip', 48234111, 2], ['Factura_luz.pdf', 182334, 26], ['Presentacion.pptx', 5233190, 50],
      ['Cancion_nueva.mp3', 7311200, 75]].map(function (a) {
      return { nombre: a[0], size: a[1], mtime: Math.floor(T0 / 1000) - a[2] * 3600 };
    })
  };

  function seg() { return (Date.now() - T0) / 1000; }
  function ola(per, fase) { return Math.sin((seg() + fase) * 2 * Math.PI / per); }
  function ruido(a) { return (Math.random() - 0.5) * a; }
  function lim(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function r1(v) { return Math.round(v * 10) / 10; }
  function bateria() {
    const p = Math.max(5, Math.round(S.bat - seg() / 150));
    return { pct: p, estado: 'Con bateria', enchufado: false, cargando: false, mins: Math.round(p * 3.1), w: r1(lim(24 + ola(23, 4) * 6 + ruido(3), 12, 45)) };
  }
  function metricas() {
    const cpu = Math.round(lim(22 + ola(37, 0) * 12 + ola(9, 2) * 6 + ruido(8) + (Math.random() < 0.07 ? 30 : 0), 3, 99));
    const gpu = Math.round(lim(48 + ola(53, 5) * 25 + ruido(10), 2, 99));
    return {
      cpu: cpu, ram: Math.round(lim(46 + ola(120, 1) * 6 + ruido(2), 10, 95)), ram_used: r1(14.6 + ola(120, 1) * 1.8), ram_total: 31.9,
      disk: 61, gpu: gpu, gpu_temp: Math.round(52 + gpu * 0.22 + ruido(2)), gpu_watts: r1(35 + gpu * 0.9 + ruido(6)),
      vram_used: r1(3.1 + gpu * 0.03), vram_total: 8.0, fan: Math.round(30 + gpu * 0.35), gpu_ok: true,
      cpu_temp: Math.round(48 + cpu * 0.35 + ruido(2)), cpu_watts: r1(9 + cpu * 0.45 + ruido(2)),
      net_down: Math.round(lim(1.8e6 + ola(17, 3) * 1.5e6 + ruido(6e5), 2e4, 9e6)), net_up: Math.round(lim(1.2e5 + ruido(8e4), 5e3, 9e5)),
      bateria: bateria()
    };
  }
  function serie(base, amp, n) {
    const a = [];
    for (let i = 0; i < n; i++) a.push(Math.round(lim(base + Math.sin(i / 4) * amp + ruido(amp), 1, 99)));
    return a;
  }
  function hora(minAtras) {
    const d = new Date(Date.now() - minAtras * 60000);
    return ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2);
  }
  function fecha(minAtras) {
    const d = new Date(Date.now() - minAtras * 60000);
    return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2) + ' ' + hora(minAtras) + ':' + ('0' + d.getSeconds()).slice(-2);
  }
  function quitarTildes(t) { return t.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase(); }

  function escritorio() {
    return new Promise(function (ok) {
      const w = 1280, h = 720, c = document.createElement('canvas');
      c.width = w; c.height = h;
      const x = c.getContext('2d');
      const g = x.createLinearGradient(0, 0, w, h);
      g.addColorStop(0, '#1d2b64'); g.addColorStop(1, '#7a2d6b');
      x.fillStyle = g; x.fillRect(0, 0, w, h);
      const iconos = ['Papelera', 'Steam', 'Chrome', 'Spotify', 'Discord', 'Archivos'];
      iconos.forEach(function (n, i) {
        x.fillStyle = 'rgba(255,255,255,0.18)'; x.fillRect(28, 26 + i * 92, 52, 52);
        x.fillStyle = '#fff'; x.font = '14px sans-serif'; x.textAlign = 'center'; x.fillText(n, 54, 98 + i * 92);
      });
      x.fillStyle = 'rgba(20,20,28,0.92)'; x.fillRect(300, 120, 680, 400);
      x.fillStyle = '#2b2b3a'; x.fillRect(300, 120, 680, 36);
      x.fillStyle = '#fff'; x.font = 'bold 16px sans-serif'; x.textAlign = 'left'; x.fillText('Panel PC  -  modo demo', 316, 144);
      x.font = '22px sans-serif'; x.fillStyle = '#69f0ae'; x.fillText('Esta es una pantalla simulada.', 330, 220);
      x.fillStyle = '#ddd'; x.font = '18px sans-serif';
      x.fillText('Con un PC conectado verias aqui su pantalla real', 330, 262);
      x.fillText('y podrias moverte con el raton y el teclado.', 330, 290);
      x.fillStyle = '#ffd740'; x.fillText('Mueve el dedo por el recuadro: el raton se mueve.', 330, 350);
      x.fillStyle = 'rgba(10,10,16,0.95)'; x.fillRect(0, h - 48, w, 48);
      x.fillStyle = '#fff'; x.font = '16px sans-serif'; x.textAlign = 'right'; x.fillText(hora(0), w - 18, h - 18);
      const cx = S.cur[0] * w, cy = S.cur[1] * h;
      x.fillStyle = '#fff'; x.strokeStyle = '#000'; x.lineWidth = 1.5;
      x.beginPath(); x.moveTo(cx, cy); x.lineTo(cx, cy + 24); x.lineTo(cx + 7, cy + 18); x.lineTo(cx + 17, cy + 18); x.closePath();
      x.fill(); x.stroke();
      c.toBlob(function (b) { ok(b); }, 'image/jpeg', 0.8);
    });
  }

  function voz(texto) {
    const t = quitarTildes(texto || '');
    const m = metricas();
    const num = (t.match(/[0-9]+/) || [])[0];
    if (t.indexOf('volumen') >= 0 && num) return { tipo: 'volumen', nivel: lim(parseInt(num, 10), 0, 100), texto: 'Volumen al ' + num + ' por ciento.' };
    if (/sube/.test(t) && /volumen|musica|sonido/.test(t)) return { tipo: 'tecla', accion: 'vol_up', veces: 5, texto: 'Subiendo el volumen.' };
    if (/baja/.test(t) && /volumen|musica|sonido/.test(t)) return { tipo: 'tecla', accion: 'vol_down', veces: 5, texto: 'Bajando el volumen.' };
    if (/bateria|autonomia/.test(t)) { const b = m.bateria; return { tipo: 'hablar', texto: 'La batería está al ' + b.pct + ' por ciento. Quedan unas ' + Math.floor(b.mins / 60) + ' horas y ' + (b.mins % 60) + ' minutos.' }; }
    if (/temperatura|grados|calor/.test(t)) return { tipo: 'hablar', texto: 'Ahora mismo la CPU a ' + m.cpu_temp + ' grados y la GPU a ' + m.gpu_temp + ' grados.' };
    if (/apaga/.test(t)) return { tipo: 'energia', accion: 'apagar', nombre: 'Apagar', texto: 'Vale, te pido confirmación para apagar.' };
    if (/reinicia/.test(t)) return { tipo: 'energia', accion: 'reiniciar', nombre: 'Reiniciar', texto: 'Vale, te pido confirmación para reiniciar.' };
    if (/pausa|play|reproduce/.test(t)) return { tipo: 'tecla', accion: 'play', veces: 1, texto: 'Play o pausa.' };
    if (/siguiente/.test(t)) return { tipo: 'tecla', accion: 'next', veces: 1, texto: 'Siguiente.' };
    if (/pantalla/.test(t)) return { tipo: 'pantalla', texto: 'Te enseño la pantalla.' };
    if (/proceso|programas abiertos/.test(t)) return { tipo: 'nav', destino: 'proc', texto: 'Estos son los programas abiertos.' };
    if (/abre|abrir|lanza/.test(t)) {
      const l = S.lanz.find(function (x) { return t.indexOf(quitarTildes(x.nombre)) >= 0 || t.indexOf(x.id) >= 0; });
      if (l) return { tipo: 'abrir', id: l.id, texto: 'Abriendo ' + l.nombre + '.' };
    }
    if (/cpu|procesador/.test(t)) return { tipo: 'hablar', texto: 'La CPU está al ' + m.cpu + ' por ciento y a ' + m.cpu_temp + ' grados.' };
    if (/memoria|ram/.test(t)) return { tipo: 'hablar', texto: 'La memoria RAM está al ' + m.ram + ' por ciento.' };
    return { tipo: 'hablar', texto: 'Esto es el modo demo. Con tu PC conectado haría: ' + texto + '.' };
  }

  function json(obj, status) {
    return new Promise(function (ok) {
      setTimeout(function () {
        ok(new Response(JSON.stringify(obj), { status: status || 200, headers: { 'Content-Type': 'application/json' } }));
      }, 60 + Math.random() * 140);
    });
  }
  function cuerpo(o) { try { return JSON.parse((o && o.body) || '{}'); } catch (e) { return {}; } }

  const RUTAS = {
    '/api/metrics': function () { return metricas(); },
    '/api/procesos': function () {
      return S.procesos.map(function (p) { return Object.assign({}, p, { cpu: r1(lim(p.cpu + ruido(p.cpu + 0.4), 0, 60)) }); });
    },
    '/api/matar': function (b) {
      const p = S.procesos.find(function (x) { return x.nombre === b.nombre; });
      if (p && p.protegido) return [{ ok: false, msg: 'Proceso protegido' }, 400];
      S.procesos = S.procesos.filter(function (x) { return x.nombre !== b.nombre; });
      return { ok: true, msg: 'Cerrado: ' + b.nombre + ' (demo)' };
    },
    '/api/tecla': function () { return { ok: true, msg: 'OK' }; },
    '/api/energia': function (b) {
      if (b.accion === 'cancelar') { S.prog = null; return { ok: true, msg: 'Cancelado' }; }
      const msg = { apagar: 'Demo: el PC se apagaría en 20 segundos', reiniciar: 'Demo: el PC se reiniciaría en 20 segundos', suspender: 'Demo: el PC se suspendería', bloquear: 'Demo: el PC se bloquearía' }[b.accion] || 'Demo: hecho';
      return { ok: true, msg: msg, cuenta: b.accion === 'apagar' || b.accion === 'reiniciar' };
    },
    '/api/cpu_detalle': function () {
      const nuc = []; for (let i = 0; i < 16; i++) nuc.push(Math.round(lim(15 + ruido(40), 0, 100)));
      return {
        ok: true, nombre: 'AMD Ryzen 7 5800H (demo)', freq: Math.round(3200 + ruido(600)), lhm: true, aviso: '', por_nucleo: nuc,
        datos: [['Procesador', 'AMD Ryzen 7 5800H'], ['Nucleos fisicos', '8'], ['Hilos logicos', '16'], ['Frecuencia maxima (sistema)', '4400 MHz'],
          ['Procesos', '214'], ['Hilos en ejecucion', '3120'], ['Tiempo encendido', '0 dias, 3 h, 12 min']], grupos: []
      };
    },
    '/api/gpu_detalle': function () {
      const m = metricas();
      return {
        ok: true, nombre: 'NVIDIA GeForce RTX 3070 Laptop GPU (demo)',
        grupos: [{ titulo: 'General', filas: [['Uso', m.gpu + ' %'], ['Temperatura', m.gpu_temp + ' C'], ['Consumo', m.gpu_watts + ' W'], ['Ventilador', m.fan + ' %'], ['Memoria de video', m.vram_used + ' / 8 GB'], ['Driver', '566.36']] }],
        procesos: [{ nombre: 'chrome.exe', pid: '10432', memoria: '412 MiB' }, { nombre: 'obs64.exe', pid: '8812', memoria: '268 MiB' }, { nombre: 'Discord.exe', pid: '7720', memoria: '96 MiB' }],
        lhm_grupos: []
      };
    },
    '/api/bat_detalle': function () {
      const b = bateria();
      return {
        ok: true, bat: b, grupos: [
          { titulo: 'Ahora', filas: [['Carga', b.pct + ' %'], ['Estado', b.estado], ['Tiempo restante', Math.floor(b.mins / 60) + ' h ' + (b.mins % 60) + ' min'], ['Consumo', String(b.w).replace('.', ',') + ' W'], ['Voltaje', '15,32 V'], ['Temperatura', '31,4 °C']] },
          { titulo: 'Estado de la bateria', filas: [['Salud', '91 %', '  buen estado'], ['Capacidad', '4370 de 4800 mAh'], ['Ciclos de carga', '212', '  de 1000 previstos']] }
        ]
      };
    },
    '/api/voz': function (b) { return voz(b.texto); },
    '/api/resumen': function () {
      return {
        equipo: 'Windows 11 Home (demo)', cpu_nombre: 'AMD Ryzen 7 5800H', nucleos: 8, hilos: 16, gpu_nombre: 'NVIDIA GeForce RTX 3070 Laptop GPU',
        ram_total: 32, disco_libre: 362, disco_total: 931, disco_nombre: 'Disco C:', arranque: 11520 + Math.round(seg()), ip: '192.168.1.50',
        top: [{ nombre: 'chrome.exe', ram: 1850 }, { nombre: 'Photoshop.exe', ram: 1240 }, { nombre: 'Code.exe', ram: 760 }]
      };
    },
    '/api/historial': function () {
      const n = 60, gpu = serie(50, 22, n);
      return { ok: true, n: n, cubre: 60, cpu: serie(25, 12, n), gpu: gpu, gpu_temp: gpu.map(function (v) { return Math.round(52 + v * 0.22); }), ram: serie(46, 4, n), max_gpu_temp: 74, max_gpu_temp_h: hora(23), max_cpu: 88, max_gpu: 97 };
    },
    '/api/volumen': function (b, metodo) {
      if (metodo === 'POST') {
        if (b.nivel !== undefined) S.vol = lim(parseInt(b.nivel, 10) || 0, 0, 100);
        if (b.mute !== undefined) S.mute = b.mute === 'toggle' ? !S.mute : !!b.mute;
      }
      return { ok: true, real: true, nivel: S.vol, mute: S.mute };
    },
    '/api/programar': function (b) {
      S.prog = { accion: b.accion, t: Date.now() + (parseInt(b.minutos, 10) || 30) * 60000 };
      return { ok: true, msg: 'Demo: programado ' + b.accion + ' en ' + b.minutos + ' min' };
    },
    '/api/programado': function () {
      if (!S.prog) return { activo: false };
      return { activo: true, accion: S.prog.accion, restante: Math.max(0, Math.round((S.prog.t - Date.now()) / 1000)) };
    },
    '/api/portapapeles': function (b, metodo) {
      if (metodo === 'POST') { S.clip = b.texto || ''; return { ok: true, msg: 'Copiado en el portapapeles del PC (demo)' }; }
      return { ok: true, texto: S.clip };
    },
    '/api/macros': function () {
      return S.macros.map(function (m) { return Object.assign({}, m, { cerrar: m.pasos.some(function (p) { return p.tipo === 'cerrar'; }) }); });
    },
    '/api/macro_guardar': function (b) {
      let m = S.macros.find(function (x) { return x.id === b.id; });
      if (!m) { m = { id: 'm' + Date.now() }; S.macros.push(m); }
      m.nombre = b.nombre; m.pasos = b.pasos || [];
      return { ok: true, msg: 'Guardado: ' + b.nombre, id: m.id };
    },
    '/api/macro_borrar': function (b) {
      S.macros = S.macros.filter(function (x) { return x.id !== b.id; });
      return { ok: true, msg: 'Borrado' };
    },
    '/api/macro_ejecutar': function (b) {
      const m = S.macros.find(function (x) { return x.id === b.id; });
      return { ok: true, msg: 'Ejecutando ' + (m ? m.nombre : '?') + ' (demo)' };
    },
    '/api/archivos': function () { return { ok: true, archivos: S.archivos, carpeta: 'C:/Users/Demo/PanelPC_Archivos' }; },
    '/api/borrar_archivo': function (b) {
      S.archivos = S.archivos.filter(function (a) { return a.nombre !== b.nombre; });
      return { ok: true, msg: 'Borrado: ' + b.nombre };
    },
    '/api/abrir_carpeta': function () { return { ok: true, msg: 'Demo: se abriría la carpeta en el PC' }; },
    '/api/info': function () {
      return { version: '1.9 (modo demo)', equipo: 'Windows 11 Home (demo)', pc: 'PC-DEMO', ip: '192.168.1.50', tailscale: '100.64.0.7', python: '3.12', activo: Math.round(seg()) + 600, pin: true, macros: S.macros.length, carpeta: 'C:/Users/Demo/PanelPC_Archivos' };
    },
    '/api/sesion': function () { return { ok: true, token: 'demo' }; },
    '/api/salir': function () { return { ok: true }; },
    '/api/raton': function (b) {
      if (b.accion === 'mover') { S.cur[0] = lim(S.cur[0] + (b.dx || 0) / 1280, 0, 0.98); S.cur[1] = lim(S.cur[1] + (b.dy || 0) / 720, 0, 0.95); }
      return { ok: true, msg: 'OK' };
    },
    '/api/teclado': function () { return { ok: true, msg: 'OK' }; },
    '/api/comandos': function () {
      return [['ip', 'Ver IP'], ['ping', 'Test de velocidad'], ['dns', 'Vaciar DNS'], ['discos', 'Espacio en discos'], ['uptime', 'Tiempo encendido'], ['tareas', 'Admin. de tareas']]
        .map(function (c) { return { id: c[0], nombre: c[1] }; });
    },
    '/api/comando': function (b) {
      const r = {
        ip: 'Ethernet: 192.168.1.50' + NL + 'Tailscale: 100.64.0.7',
        ping: 'Bajada: ' + (280 + Math.round(ruido(60))) + ',4 Mbps' + NL + 'Subida: ' + (48 + Math.round(ruido(10))) + ',2 Mbps' + NL + 'Latencia: 14 ms' + NL + 'Respuesta de la red: alta (1450 RPM)',
        dns: 'Cache DNS vaciada (demo)', discos: 'C:  61%  (362 GB libres de 931 GB)' + NL + 'D:  40%  (1200 GB libres de 2000 GB)',
        uptime: '0 dias, 3 horas, ' + (12 + Math.floor(seg() / 60)) + ' minutos', tareas: 'Demo: se abriría el administrador de tareas'
      }[b.id] || 'Hecho (demo)';
      return { ok: true, msg: r };
    },
    '/api/registro': function () {
      return { ok: true, items: [[2, 'ENTRADA', 'sesion iniciada (30 min)'], [9, 'PANTALLA', 'viendo la pantalla del PC'], [15, 'COMANDO', 'ping'], [40, 'ARCHIVO_SUBIDO', '1 archivo(s)'], [95, 'PIN_FALLIDO', 'intento 1 de 5'], [180, 'PANEL_INICIADO', 'version 1.9']]
        .map(function (x) { return { fecha: fecha(x[0]), ip: x[1] === 'PANEL_INICIADO' ? '-' : '100.64.0.9', evento: x[1], detalle: x[2] }; }) };
    },
    '/api/pin_estado': function () { return { configurado: true, pide_codigo: true }; },
    '/api/emparejar': function () { return { ok: true, codigo: '123456' }; },
    '/api/pin_crear': function () { return { ok: true, msg: 'Codigo guardado (demo)' }; },
    '/api/pin_cambiar': function () { return { ok: true, msg: 'Codigo cambiado (demo)' }; },
    '/api/lanzadores': function () { return S.lanz; },
    '/api/instalados': function () { return S.instalados; },
    '/api/anadir': function (b) {
      const p = S.instalados.find(function (x) { return x.id === b.id; });
      if (p && !S.lanz.find(function (x) { return x.id === p.id; })) S.lanz.push(p);
      return { ok: true, msg: 'Anadido: ' + (p ? p.nombre : '?') };
    },
    '/api/quitar': function (b) {
      S.lanz = S.lanz.filter(function (x) { return x.id !== b.id; });
      return { ok: true, msg: 'Quitado' };
    },
    '/api/restaurar': function () { return { ok: true, msg: 'Accesos originales restaurados (demo)' }; },
    '/api/abrir': function (b) {
      const l = S.lanz.find(function (x) { return x.id === b.id; });
      return { ok: true, msg: 'Abriendo ' + (l ? l.nombre : b.id) + ' (demo)' };
    }
  };

  window.fetch = function (u, o) {
    const url = (typeof u === 'string') ? u : ((u && u.url) || '');
    const ruta = url.split('?')[0];
    if (ruta.indexOf('/api/') !== 0) return Promise.reject(new Error('demo sin red'));
    const metodo = ((o && o.method) || 'GET').toUpperCase();
    if (ruta === '/api/captura') {
      return escritorio().then(function (b) { return new Response(b, { status: 200, headers: { 'Content-Type': 'image/jpeg' } }); });
    }
    const f = RUTAS[ruta];
    if (!f) return json({ ok: true, msg: 'Hecho (demo)' });
    const res = f(cuerpo(o), metodo);
    if (Array.isArray(res) && res.length === 2 && typeof res[1] === 'number') return json(res[0], res[1]);
    if (ruta === '/api/comando' && cuerpo(o).id === 'ping') {
      return new Promise(function (ok) { setTimeout(function () { json(res).then(ok); }, 2600); });
    }
    return json(res);
  };

  // Subida de archivos (usa XMLHttpRequest): se simula el progreso.
  const XO = window.XMLHttpRequest;
  window.XMLHttpRequest = function () {
    const real = new XO();
    const falso = { upload: {}, status: 200, responseText: '', _url: '' };
    falso.open = function (m, u) { falso._url = u; if (u.indexOf('/api/') !== 0) real.open(m, u); };
    falso.setRequestHeader = function () {};
    falso.send = function (fd) {
      let nombres = [];
      try { fd.getAll('archivo').forEach(function (f) { nombres.push(f.name); }); } catch (e) {}
      let p = 0;
      const t = setInterval(function () {
        p += 20;
        if (falso.upload.onprogress) falso.upload.onprogress({ lengthComputable: true, loaded: p, total: 100 });
        if (p >= 100) {
          clearInterval(t);
          nombres.forEach(function (n) { S.archivos.unshift({ nombre: n, size: 1048576, mtime: Math.floor(Date.now() / 1000) }); });
          falso.responseText = JSON.stringify({ ok: true, msg: 'Subidos: ' + nombres.length + ' (demo)' });
          if (falso.onload) falso.onload();
        }
      }, 180);
    };
    return falso;
  };
})();
// ==DEMO_FIN==

const H = { cpu: [], gpu: [], temp: [], watts: [], ctemp: [], cwatts: [], vram: [], bat: [], batw: [] };
let vista = 'home';
let vramTotal = 10;
let detOcupado = false;
let tab = 'rend';
let orden = 'nombre';
let pin = '';
let ultimaLista = [];

function push(a, v) { a.push(v); if (a.length > 60) a.shift(); }

function draw(id, arr, rgb, max) {
  const tm = TEMAS[temaActual] || TEMAS['cristal-oscuro'];
  if (tm.map[rgb]) rgb = tm.map[rgb];
  const c = document.getElementById(id);
  const dpr = window.devicePixelRatio || 1;
  const w = c.clientWidth, h = c.clientHeight;
  if (!w) return;
  c.width = w * dpr; c.height = h * dpr;
  const x = c.getContext('2d');
  x.scale(dpr, dpr);
  x.clearRect(0, 0, w, h);
  x.strokeStyle = (getComputedStyle(document.body).getPropertyValue('--sp') || '#23233a').trim(); x.lineWidth = 1;
  for (let i = 1; i < 4; i++) {
    const y = h * i / 4;
    x.beginPath(); x.moveTo(0, y); x.lineTo(w, y); x.stroke();
  }
  if (arr.length < 2) return;
  const step = w / 59;
  const off = (60 - arr.length) * step;
  const pts = arr.map((v, i) => [off + i * step, h - (Math.min(v, max) / max) * (h - 6) - 3]);
  const g = x.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, 'rgba(' + rgb + ',0.35)');
  g.addColorStop(1, 'rgba(' + rgb + ',0)');
  x.beginPath();
  x.moveTo(pts[0][0], h);
  pts.forEach(p => x.lineTo(p[0], p[1]));
  x.lineTo(pts[pts.length - 1][0], h);
  x.closePath();
  x.fillStyle = g; x.fill();
  x.beginPath();
  pts.forEach((p, i) => { if (i === 0) x.moveTo(p[0], p[1]); else x.lineTo(p[0], p[1]); });
  x.strokeStyle = 'rgb(' + rgb + ')';
  x.lineWidth = 2;
  x.shadowColor = 'rgb(' + rgb + ')';
  x.shadowBlur = tm.glow ? 8 : 0;
  x.stroke();
  x.shadowBlur = 0;
}

function set(id, text) { document.getElementById(id).textContent = text; }

function aviso(texto) {
  const t = document.getElementById('toast');
  t.textContent = texto;
  t.style.display = 'block';
  clearTimeout(window._tt); window._tt = setTimeout(() => { t.style.display = 'none'; }, 4000);
}

function mostrar(t) {
  tab = t;
  ['rend', 'proc', 'ctrl', 'rem'].forEach(n => {
    document.getElementById('v_' + n).style.display = (n === t) ? 'block' : 'none';
    document.getElementById('b_' + n).className = (n === t) ? 'tab on' : 'tab';
  });
  if (t === 'proc') cargarProcesos();
  if (t === 'ctrl') { cargarLanzadores(); cargarComandos(); cargarVolumen(true); pintarUmbrales(); cargarMacros(); }
  if (t === 'rend') { cargarDetalle(); cargarResumen(); cargarHistorial(); }
  if (t === 'rem') {
    if (pantallaOn) iniciarFotos();
  } else if (pantallaOn) {
    pausarVista();
  }
}

function ordenar(o) {
  orden = o;
  document.getElementById('o_nombre').className = (o === 'nombre') ? 'on' : '';
  document.getElementById('o_ram').className = (o === 'ram') ? 'on' : '';
  document.getElementById('o_cpu').className = (o === 'cpu') ? 'on' : '';
  pintar();
}

// ==EXTRA_INI==
let progAcc = 'apagar';

function progAccion(a) {
  progAcc = a;
  ['apagar', 'reiniciar', 'suspender'].forEach(x => {
    document.getElementById('pa_' + x).className = (x === a) ? 'on' : '';
  });
}

function progAbrir() {
  const e = document.getElementById('prog_caja');
  e.style.display = (e.style.display === 'none') ? 'block' : 'none';
}

function progMin(n) { document.getElementById('prog_min').value = n; }

async function programarPC(accion, minutos) {
  if (!confirm('Programar ' + accion + ' el PC en ' + minutos + ' min ?')) return;
  if (!pedirPin()) return;
  try {
    const r = await fetch('/api/programar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ accion: accion, minutos: minutos, pin: pin })
    });
    const d = await r.json();
    if (r.status === 403) pin = '';
    aviso(d.msg);
  } catch (e) {
    aviso('Error de conexion');
  }
  cargarProgramado();
}

function programarClick() {
  const n = parseInt(document.getElementById('prog_min').value);
  if (!(n >= 1 && n <= 720)) { aviso('Pon entre 1 y 720 minutos'); return; }
  programarPC(progAcc, n);
}

async function cargarProgramado() {
  try {
    const r = await fetch('/api/programado');
    const d = await r.json();
    const b = document.getElementById('prog_barra');
    if (!d.activo) { b.style.display = 'none'; return; }
    const m = Math.ceil(d.restante / 60);
    set('prog_txt', d.accion.charAt(0).toUpperCase() + d.accion.slice(1) + ' programado: quedan ' + m + ' min');
    b.style.display = 'flex';
  } catch (e) {}
}

async function cancelarProg() {
  await cancelarEnergia();
  cargarProgramado();
}

// ---- portapapeles ----
async function clipTraer() {
  if (!(await asegurarToken())) return;
  try {
    const r = await fetch('/api/portapapeles', { headers: { 'X-Token': token } });
    if (r.status === 401) { token = ''; aviso('Sesion caducada, repite la accion'); return; }
    const d = await r.json();
    const t = document.getElementById('clip_txt');
    t.value = d.texto || '';
    if (!d.texto) { aviso('El portapapeles del PC esta vacio'); return; }
    t.focus();
    t.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch (e) {}
    aviso(ok ? 'Traido y copiado en el movil' : 'Traido. Mantén pulsado para copiar');
  } catch (e) {
    aviso('Error de conexion');
  }
}

async function clipEnviar() {
  const t = document.getElementById('clip_txt').value;
  if (!t.trim()) { aviso('Escribe o pega algo primero'); return; }
  const d = await apiAuth('/api/portapapeles', { texto: t });
  if (d) aviso(d.msg);
}

// ---- botones personalizados ----
let macrosCache = [];
let modoEdMac = false;
let macPasos = [];
let macId = '';
let macLanz = [];

function describirPaso(p) {
  if (p.tipo === 'abrir') {
    const l = macLanz.find(x => x.id === p.id);
    return 'Abrir ' + (l ? l.nombre : p.id);
  }
  if (p.tipo === 'cerrar') return 'Cerrar ' + p.nombre;
  if (p.tipo === 'volumen') return 'Volumen al ' + p.nivel + ' %';
  if (p.tipo === 'silencio') return p.valor === 'toggle' ? 'Alternar silencio' : (p.valor ? 'Silenciar' : 'Quitar silencio');
  if (p.tipo === 'tecla') return { play: 'Play / pausa', next: 'Siguiente', prev: 'Anterior' }[p.accion];
  if (p.tipo === 'esperar') return 'Esperar ' + p.seg + ' s';
  return '?';
}

async function cargarMacros() {
  try {
    const r = await fetch('/api/macros');
    macrosCache = await r.json();
    const rl = await fetch('/api/lanzadores');
    macLanz = await rl.json();
  } catch (e) { return; }
  const cont = document.getElementById('macros');
  cont.textContent = '';
  macrosCache.forEach(m => {
    const b = document.createElement('button');
    if (modoEdMac) {
      b.className = 'btn rojo';
      b.textContent = 'Editar ' + m.nombre;
      b.onclick = () => macAbrir(m);
    } else {
      b.className = 'btn';
      b.textContent = m.nombre;
      b.onclick = () => ejecutarMacro(m.id, m.cerrar);
    }
    cont.appendChild(b);
  });
  const mas = document.createElement('button');
  mas.className = 'btn mas';
  mas.textContent = '+';
  mas.onclick = () => macAbrir(null);
  cont.appendChild(mas);
}

function editarMacros() {
  modoEdMac = !modoEdMac;
  document.getElementById('b_edmac').className = modoEdMac ? 'ed on' : 'ed';
  document.getElementById('b_edmac').textContent = modoEdMac ? 'Listo' : 'Editar';
  cargarMacros();
}

async function ejecutarMacro(id, cerrar) {
  const cuerpo = { id: id };
  if (cerrar) {
    if (!pedirPin()) return;
    cuerpo.pin = pin;
  }
  try {
    const r = await fetch('/api/macro_ejecutar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(cuerpo)
    });
    const d = await r.json();
    if (r.status === 403) pin = '';
    aviso(d.msg);
  } catch (e) {
    aviso('Error de conexion');
  }
}

function macAbrir(m) {
  macId = m ? m.id : '';
  macPasos = m ? JSON.parse(JSON.stringify(m.pasos)) : [];
  document.getElementById('mac_nombre').value = m ? m.nombre : '';
  document.getElementById('macro_ed').style.display = 'block';
  document.getElementById('mac_borrar').style.display = m ? 'block' : 'none';
  macTipo();
  macPintar();
  fetch('/api/procesos').then(r => r.json()).then(l => {
    const dl = document.getElementById('mac_procs');
    dl.textContent = '';
    l.forEach(p => {
      const o = document.createElement('option');
      o.value = p.nombre;
      dl.appendChild(o);
    });
  }).catch(() => {});
}

function macCerrarEd() {
  document.getElementById('macro_ed').style.display = 'none';
}

function macTipo() {
  const t = document.getElementById('mac_tipo').value;
  const c = document.getElementById('mac_param');
  c.textContent = '';
  let el = null;
  if (t === 'abrir' || t === 'silencio' || t === 'tecla') {
    el = document.createElement('select');
    let ops = [];
    if (t === 'abrir') ops = macLanz.map(l => [l.id, l.nombre]);
    if (t === 'silencio') ops = [['true', 'Silenciar'], ['false', 'Quitar silencio'], ['toggle', 'Alternar']];
    if (t === 'tecla') ops = [['play', 'Play / pausa'], ['next', 'Siguiente'], ['prev', 'Anterior']];
    ops.forEach(o => {
      const op = document.createElement('option');
      op.value = o[0];
      op.textContent = o[1];
      el.appendChild(op);
    });
  } else {
    el = document.createElement('input');
    if (t === 'cerrar') {
      el.type = 'text';
      el.placeholder = 'Nombre del programa (ej: chrome.exe)';
      el.setAttribute('list', 'mac_procs');
      el.autocapitalize = 'off';
    } else {
      el.type = 'number';
      el.placeholder = (t === 'volumen') ? 'Volumen de 0 a 100' : 'Segundos (1 a 60)';
    }
  }
  el.id = 'mac_p';
  el.className = 'entrada';
  c.appendChild(el);
}

function macAnadir() {
  const t = document.getElementById('mac_tipo').value;
  const v = document.getElementById('mac_p').value.trim();
  let p = null;
  if (t === 'abrir' && v) p = { tipo: 'abrir', id: v };
  if (t === 'cerrar' && v) p = { tipo: 'cerrar', nombre: v };
  if (t === 'volumen' && v !== '' && +v >= 0 && +v <= 100) p = { tipo: 'volumen', nivel: parseInt(v) };
  if (t === 'silencio') p = { tipo: 'silencio', valor: (v === 'toggle') ? 'toggle' : (v === 'true') };
  if (t === 'tecla') p = { tipo: 'tecla', accion: v };
  if (t === 'esperar' && v !== '' && +v >= 1 && +v <= 60) p = { tipo: 'esperar', seg: parseInt(v) };
  if (!p) { aviso('Revisa el valor del paso'); return; }
  if (macPasos.length >= 20) { aviso('Maximo 20 pasos'); return; }
  macPasos.push(p);
  macPintar();
  macTipo();
}

function macPintar() {
  const c = document.getElementById('mac_pasos');
  c.textContent = '';
  if (!macPasos.length) {
    const v = document.createElement('div');
    v.className = 'small';
    v.textContent = 'Aun no hay pasos. Elige uno abajo y pulsa AÑADIR.';
    c.appendChild(v);
  }
  macPasos.forEach((p, i) => {
    const f = document.createElement('div');
    f.className = 'rfila';
    const a = document.createElement('span');
    a.className = 'v';
    a.style.textAlign = 'left';
    a.textContent = (i + 1) + '. ' + describirPaso(p);
    const b = document.createElement('button');
    b.className = 'x';
    b.textContent = 'X';
    b.onclick = () => { macPasos.splice(i, 1); macPintar(); };
    f.appendChild(a);
    f.appendChild(b);
    c.appendChild(f);
  });
}

async function macGuardar() {
  const nombre = document.getElementById('mac_nombre').value.trim();
  if (!nombre) { aviso('Ponle un nombre al boton'); return; }
  if (!macPasos.length) { aviso('Añade al menos un paso'); return; }
  if (!pedirPin()) return;
  try {
    const r = await fetch('/api/macro_guardar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: macId, nombre: nombre, pasos: macPasos, pin: pin })
    });
    const d = await r.json();
    if (r.status === 403) pin = '';
    aviso(d.msg);
    if (d.ok) { macCerrarEd(); cargarMacros(); }
  } catch (e) {
    aviso('Error de conexion');
  }
}

async function macBorrar() {
  if (!macId || !confirm('Borrar este boton?')) return;
  if (!pedirPin()) return;
  try {
    const r = await fetch('/api/macro_borrar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: macId, pin: pin })
    });
    const d = await r.json();
    if (r.status === 403) pin = '';
    aviso(d.msg);
    if (d.ok) { macCerrarEd(); cargarMacros(); }
  } catch (e) {
    aviso('Error de conexion');
  }
}

// ---- archivos ----
function fmtTam(b) {
  if (b >= 1073741824) return (b / 1073741824).toFixed(1) + ' GB';
  if (b >= 1048576) return (b / 1048576).toFixed(1) + ' MB';
  return Math.max(1, Math.round(b / 1024)) + ' KB';
}

function herrAbierta() {
  if (document.getElementById('herr').style.display !== 'none' && token) archListar();
}

async function archListar() {
  if (!(await asegurarToken())) return;
  try {
    const r = await fetch('/api/archivos', { headers: { 'X-Token': token } });
    if (r.status === 401) { token = ''; aviso('Sesion caducada, repite la accion'); return; }
    const d = await r.json();
    const c = document.getElementById('arch_lista');
    c.textContent = '';
    if (!d.archivos.length) {
      const v = document.createElement('div');
      v.className = 'small';
      v.style.padding = '8px 0';
      v.textContent = 'La carpeta esta vacia. Sube algo o copia archivos en PanelPC_Archivos del PC.';
      c.appendChild(v);
    }
    d.archivos.forEach(a => {
      const f = document.createElement('div');
      f.className = 'fila';
      const info = document.createElement('div');
      info.className = 'info';
      const n = document.createElement('div');
      n.className = 'nom';
      n.textContent = a.nombre;
      const s = document.createElement('div');
      s.className = 'small';
      s.textContent = fmtTam(a.size);
      info.appendChild(n);
      info.appendChild(s);
      const bd = document.createElement('button');
      bd.className = 'ed';
      bd.textContent = 'Bajar';
      bd.onclick = () => archBajar(a.nombre);
      const bx = document.createElement('button');
      bx.className = 'x';
      bx.textContent = 'X';
      bx.onclick = () => archBorrar(a.nombre);
      f.appendChild(info);
      f.appendChild(bd);
      f.appendChild(bx);
      c.appendChild(f);
    });
  } catch (e) {
    aviso('Error de conexion');
  }
}

function archSubir() { document.getElementById('arch_in').click(); }

async function archSubidos() {
  const inp = document.getElementById('arch_in');
  if (!inp.files.length) return;
  if (!(await asegurarToken())) { inp.value = ''; return; }
  const fd = new FormData();
  for (let i = 0; i < inp.files.length; i++) fd.append('archivo', inp.files[i], inp.files[i].name);
  const x = new XMLHttpRequest();
  x.open('POST', '/api/subir');
  x.setRequestHeader('X-Token', token);
  x.upload.onprogress = e => {
    if (e.lengthComputable) set('arch_prog', 'Subiendo ' + Math.round(100 * e.loaded / e.total) + ' %');
  };
  x.onload = () => {
    set('arch_prog', '');
    inp.value = '';
    try {
      if (x.status === 401) { token = ''; aviso('Sesion caducada, repite la accion'); return; }
      aviso(JSON.parse(x.responseText).msg);
    } catch (e) { aviso('Error al subir'); }
    archListar();
  };
  x.onerror = () => { set('arch_prog', ''); inp.value = ''; aviso('Error de conexion'); };
  x.send(fd);
}

function archBajar(nombre) {
  window.location.href = '/api/descargar?nombre=' + encodeURIComponent(nombre) + '&t=' + token;
}

async function archBorrar(nombre) {
  if (!confirm('Borrar ' + nombre + ' del PC?')) return;
  const d = await apiAuth('/api/borrar_archivo', { nombre: nombre });
  if (d) { aviso(d.msg); archListar(); }
}

async function archCarpeta() {
  const d = await apiAuth('/api/abrir_carpeta', {});
  if (d) aviso(d.msg);
}
// ==EXTRA_FIN==

let histMin = 60;

function histRango(m) {
  histMin = m;
  [15, 60, 360].forEach(x => { document.getElementById('hr_' + x).className = (x === m) ? 'on' : ''; });
  cargarHistorial();
}

async function cargarHistorial() {
  if (tab !== 'rend' || vista !== 'home') return;
  try {
    const r = await fetch('/api/historial?min=' + histMin);
    const d = await r.json();
    if (!d.n) {
      set('hist_max', 'Aun no hay datos, espera unos segundos.');
      return;
    }
    set('hist_cubre', d.cubre + ' min de datos');
    draw('h_cu', d.cpu, '0,255,170', 100);
    if (hayGpu) {
      draw('h_gt', d.gpu_temp, '255,145,0', 100);
      draw('h_gu', d.gpu, '118,255,3', 100);
      set('hist_max', 'Maximos: GPU ' + d.max_gpu_temp + ' °C (a las ' + d.max_gpu_temp_h + '), uso GPU ' + d.max_gpu + ' %, uso CPU ' + d.max_cpu + ' %');
    } else {
      set('hist_max', 'Maximo: uso CPU ' + d.max_cpu + ' %');
    }
  } catch (e) {}
}

let volReal = false;
let volArrastrando = false;

function volPintar(d) {
  if (!d || !d.real) return;
  volReal = true;
  document.getElementById('vol_caja').style.display = 'block';
  muteado = !!d.mute;
  pintarMute();
  if (!volArrastrando) {
    document.getElementById('vol_rng').value = d.nivel;
    set('vol_txt', d.nivel + ' %' + (d.mute ? ' (silenciado)' : ''));
  }
}

async function cargarVolumen(forzar) {
  if (tab !== 'ctrl' && !forzar) return;
  try {
    const r = await fetch('/api/volumen');
    volPintar(await r.json());
  } catch (e) {}
}

function volMover(v) {
  volArrastrando = true;
  set('vol_txt', v + ' %');
}

async function postVol(cuerpo) {
  try {
    const r = await fetch('/api/volumen', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(cuerpo)
    });
    volPintar(await r.json());
  } catch (e) {
    aviso('Error de conexion');
  }
}

async function volFijar(v) {
  volArrastrando = false;
  await postVol({ nivel: parseInt(v) });
}

const TEMAS = {
  'cristal-oscuro': { nombre: 'Cristal oscuro', desc: 'Negro puro, limpio y suave', sw: ['#000000', '#0a84ff', '#30d158'], glow: false,
    map: { '0,255,170': '48,209,88', '118,255,3': '155,227,74', '255,145,0': '255,159,10', '255,82,82': '255,69,58', '64,196,255': '100,210,255', '179,136,255': '191,90,242' } },
  'cristal-claro': { nombre: 'Cristal claro', desc: 'Blanco limpio y suave', sw: ['#f2f2f7', '#007aff', '#34c759'], glow: false,
    map: { '0,255,170': '45,179,79', '118,255,3': '111,191,42', '255,145,0': '255,149,0', '255,82,82': '255,59,48', '64,196,255': '30,155,214', '179,136,255': '175,82,222' } },
  'game-purple': { nombre: 'Gaming morado', desc: 'Lila con brillo', sw: ['#0c0714', '#b967ff', '#ff6ec7'], glow: true,
    map: { '0,255,170': '185,103,255', '118,255,3': '255,110,199', '255,145,0': '255,179,71', '255,82,82': '255,77,109', '64,196,255': '92,225,255', '179,136,255': '139,123,255' } },
  'game-green': { nombre: 'Gaming verde', desc: 'El neon de siempre', sw: ['#0b0b12', '#00ffaa', '#76ff03'], glow: true, map: {} },
  'oled-negro': { nombre: 'OLED negro', desc: 'Negro absoluto: pixeles apagados, gasta menos', sw: ['#000000', '#7ab0ff', '#5fc98a'], glow: false,
    map: { '0,255,170': '95,201,138', '118,255,3': '156,207,106', '255,145,0': '224,168,74', '255,82,82': '255,107,107', '64,196,255': '122,176,255', '179,136,255': '165,139,240' } },
  'oled-antracita': { nombre: 'OLED antracita', desc: 'Gris oscuro suave, sin contraste duro', sw: ['#17191c', '#6cc4b8', '#e5b45c'], glow: false,
    map: { '0,255,170': '108,196,184', '118,255,3': '163,207,122', '255,145,0': '229,180,92', '255,82,82': '240,113,120', '64,196,255': '127,180,240', '179,136,255': '177,156,240' } },
  'dragon': { nombre: 'Dragon rojo', desc: 'Rojo y negro, esquinas afiladas', sw: ['#0a0a0b', '#ff2d2d', '#ff9f1a'], glow: true,
    map: { '0,255,170': '255,45,45', '118,255,3': '255,138,61', '255,145,0': '255,159,26', '255,82,82': '255,210,74', '64,196,255': '255,179,179', '179,136,255': '255,92,138' } },
  'halcon': { nombre: 'Halcon naranja', desc: 'Naranja y negro, esquinas cruzadas', sw: ['#0b0907', '#ff7a00', '#ffc247'], glow: true,
    map: { '0,255,170': '255,122,0', '118,255,3': '255,194,71', '255,145,0': '255,106,61', '255,82,82': '255,69,69', '64,196,255': '255,209,153', '179,136,255': '255,154,46' } },
  'militar': { nombre: 'Militar amarillo', desc: 'Amarillo de peligro y bordes rayados', sw: ['#11120e', '#ffc400', '#b5d334'], glow: false,
    map: { '0,255,170': '181,211,52', '118,255,3': '214,230,90', '255,145,0': '255,154,26', '255,82,82': '255,90,54', '64,196,255': '159,201,160', '179,136,255': '224,160,48' } },
  'aura': { nombre: 'Aura RGB', desc: 'Bordes de colores degradados, sin curvas', sw: ['#07070d', '#00e5ff', '#ff2bd6'], glow: true,
    map: { '0,255,170': '0,229,255', '118,255,3': '122,255,192', '255,145,0': '255,157,92', '255,82,82': '255,77,141', '64,196,255': '92,200,255', '179,136,255': '122,92,255' } },
  'titanio': { nombre: 'Titanio', desc: 'Metal claro con relieve y azul', sw: ['#d9dde3', '#0077c8', '#d62839'], glow: false,
    map: { '0,255,170': '10,143,90', '118,255,3': '90,154,26', '255,145,0': '217,115,13', '255,82,82': '214,40,57', '64,196,255': '0,119,200', '179,136,255': '106,79,196' } },
  'sobrio': { nombre: 'Sobrio blanco y negro', desc: 'Discreto y redondeado', sw: ['#000000', '#ffffff', '#9e9e9e'], glow: false,
    map: { '0,255,170': '255,255,255', '118,255,3': '224,224,224', '255,145,0': '207,207,207', '255,82,82': '255,107,107', '64,196,255': '158,158,158', '179,136,255': '189,189,189' } },
  'terminal': { nombre: 'Terminal', desc: 'Pelicula de hackers, verde sobre negro', sw: ['#000000', '#33ff33', '#99ff66'], glow: true,
    map: { '0,255,170': '51,255,51', '118,255,3': '153,255,102', '255,145,0': '204,255,51', '255,82,82': '255,51,51', '64,196,255': '102,255,204', '179,136,255': '0,204,102' } }
};
let temaActual = 'cristal-oscuro';

function leerTema() {
  let t = 'cristal-oscuro';
  try {
    const g = localStorage.getItem('tema');
    if (g && TEMAS[g]) t = g;
    else if (localStorage.getItem('estilo') === 'neon') t = 'game-green';
  } catch (e) {}
  return t;
}

function aplicarTema() {
  temaActual = leerTema();
  document.body.className = (temaActual === 'game-green') ? '' : ('t ' + temaActual);
  pintarTemas();
}

function cambiarTema(id) {
  try { localStorage.setItem('tema', id); } catch (e) {}
  aplicarTema();
  load();
  cargarDetalle();
  cargarHistorial();
}

function toggleTemas() {
  const c = document.getElementById('menu_temas');
  const abierto = c.style.display !== 'none';
  c.style.display = abierto ? 'none' : 'block';
  document.getElementById('temas_flecha').innerHTML = abierto ? '&#9662;' : '&#9652;';
}

function pintarTemas() {
  const c = document.getElementById('menu_temas');
  if (!c) return;
  const tn0 = document.getElementById('temas_nombre');
  if (tn0 && TEMAS[temaActual]) tn0.textContent = 'Temas: ' + TEMAS[temaActual].nombre;
  c.textContent = '';
  Object.keys(TEMAS).forEach(id => {
    const t = TEMAS[id];
    const b = document.createElement('button');
    b.className = 'tema' + (id === temaActual ? ' sel' : '');
    const sw = document.createElement('div');
    sw.className = 'sw';
    t.sw.forEach(col => {
      const i = document.createElement('i');
      i.style.background = col;
      sw.appendChild(i);
    });
    const tn = document.createElement('div');
    tn.className = 'tn';
    const n = document.createElement('b');
    n.textContent = t.nombre;
    const d = document.createElement('span');
    d.textContent = t.desc;
    tn.appendChild(n);
    tn.appendChild(d);
    b.appendChild(sw);
    b.appendChild(tn);
    if (id === temaActual) {
      const k = document.createElement('span');
      k.className = 'tick';
      k.textContent = 'OK';
      b.appendChild(k);
    }
    b.onclick = () => cambiarTema(id);
    c.appendChild(b);
  });
}

function filaMenu(k, v) {
  const f = document.createElement('div');
  f.className = 'mrow';
  const a = document.createElement('span');
  a.className = 'k';
  a.textContent = k;
  const b = document.createElement('span');
  b.className = 'v';
  b.textContent = v;
  f.appendChild(a);
  f.appendChild(b);
  return f;
}

async function menuAbrir() {
  document.getElementById('menu_fondo').style.display = 'block';
  document.getElementById('menu').className = 'abierto';
  pintarTemas();
  try {
    if (window.PanelAndroid && PanelAndroid.cambiarPC) {
      document.getElementById('msec_con').style.display = '';
      document.getElementById('mbtn_pc').style.display = '';
    }
  } catch (e) {}
  try {
    const r = await fetch('/api/info');
    const d = await r.json();
    const c = document.getElementById('menu_info');
    c.textContent = '';
    c.appendChild(filaMenu('Version', d.version));
    c.appendChild(filaMenu('Equipo', d.pc));
    c.appendChild(filaMenu('Sistema', d.equipo));
    c.appendChild(filaMenu('IP de casa', d.ip));
    c.appendChild(filaMenu('IP Tailscale', d.tailscale || 'no detectada'));
    c.appendChild(filaMenu('Panel activo', fmtTiempo(d.activo)));
    c.appendChild(filaMenu('Codigo de seguridad', d.pin ? 'configurado' : 'sin crear'));
    c.appendChild(filaMenu('Botones propios', String(d.macros)));
    c.appendChild(filaMenu('Carpeta de archivos', d.carpeta));
    c.appendChild(filaMenu('Python', d.python));
    menuTienePin = !!d.pin;
    set('mbtn_pin', d.pin ? 'Cambiar codigo de seguridad' : 'Crear codigo de seguridad');
  } catch (e) {}
}

function aplicarAsistente() {
  document.getElementById('fab').style.display = asistenteOn ? '' : 'none';
  document.getElementById('msw_voz').className = 'mswitch' + (asistenteOn ? ' on' : '');
  document.getElementById('mbtn_ayuda').style.display = asistenteOn ? '' : 'none';
  if (!asistenteOn) cerrarVoz();
}

function toggleAsistente() {
  asistenteOn = !asistenteOn;
  try { localStorage.setItem('asistente', asistenteOn ? '1' : '0'); } catch (e) {}
  aplicarAsistente();
  aviso(asistenteOn ? 'Asistente de voz activado' : 'Asistente de voz desactivado');
}

async function verRegistro() {
  const c = document.getElementById('reg_lista');
  if (c.style.display === 'block') {
    c.style.display = 'none';
    set('mbtn_reg', 'Ver registro de actividad');
    return;
  }
  if (!(await asegurarToken())) return;
  try {
    const r = await fetch('/api/registro', { headers: { 'X-Token': token } });
    if (r.status === 401) { token = ''; aviso('Sesion caducada, repite la accion'); return; }
    const d = await r.json();
    c.textContent = '';
    if (!d.items || !d.items.length) {
      const v = document.createElement('div');
      v.className = 'small';
      v.style.padding = '10px 0';
      v.textContent = 'Todavia no hay nada anotado';
      c.appendChild(v);
    }
    (d.items || []).forEach(function (it) {
      const f = document.createElement('div');
      f.className = 'mrow';
      f.style.flexDirection = 'column';
      f.style.gap = '2px';
      const a = document.createElement('span');
      a.className = 'v';
      a.style.textAlign = 'left';
      a.style.fontWeight = '600';
      a.textContent = it.evento.split('_').join(' ') + (it.detalle ? ': ' + it.detalle : '');
      const b = document.createElement('span');
      b.className = 'k';
      b.style.fontSize = '11px';
      b.textContent = it.fecha + '  ·  desde ' + it.ip;
      f.appendChild(a);
      f.appendChild(b);
      c.appendChild(f);
    });
    c.style.display = 'block';
    set('mbtn_reg', 'Ocultar registro');
  } catch (e) {
    aviso('Error de conexion');
  }
}

let menuTienePin = true;

function menuPin() {
  menuCerrar();
  if (menuTienePin) cambiarPin();
  else abrirSetup();
}

async function abrirSetup(estado) {
  let pide = true;
  try {
    const d = estado || await (await fetchOriginal('/api/pin_estado')).json();
    pide = d.pide_codigo !== false;
  } catch (e) {}
  document.getElementById('pin_cod').style.display = pide ? 'block' : 'none';
  document.getElementById('cod_txt').style.display = pide ? 'block' : 'none';
  document.getElementById('bloqueo').style.display = 'none';
  document.getElementById('setup').style.display = 'flex';
  // sin codigo en el servidor, la huella y la sesion guardadas ya no valen
  try { PanelAndroid.huellaBorrar(); } catch (e) {}
  guardar('huella', '0');
  guardar('huellaPreg', '0');
  token = ''; pin = '';
}

function menuCerrar() {
  document.getElementById('menu').className = '';
  document.getElementById('menu_fondo').style.display = 'none';
}

function colorRam(mb) {
  if (mb >= 3000) return 'c3';
  if (mb >= 1500) return 'c2';
  if (mb >= 500) return 'c1';
  return '';
}

function colorCpu(p) {
  if (p >= 50) return 'c3';
  if (p >= 20) return 'c2';
  if (p >= 5) return 'c1';
  return '';
}

function toggleDesp(id, btn) {
  const e = document.getElementById(id);
  const b = document.getElementById(btn);
  const abrir = (e.style.display === 'none');
  e.style.display = abrir ? (id === 'en_mas' ? 'grid' : 'block') : 'none';
  b.textContent = (b.dataset.t ? b.dataset.t + ' ' : '') + (abrir ? '-' : '+');
}

let muteado = false;
const ICO_MUTE = '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle"><path d="M4 9v6h4l5 4V5L8 9H4z" fill="currentColor"/><path d="M17 9.5l5 5M22 9.5l-5 5"/></svg>';
const ICO_SONIDO = '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle"><path d="M4 9v6h4l5 4V5L8 9H4z" fill="currentColor"/><path d="M16.5 8.5a5 5 0 0 1 0 7"/><path d="M19 6a8.5 8.5 0 0 1 0 12"/></svg>';
try { muteado = (localStorage.getItem('mute') === '1'); } catch (e) {}

function pintarMute() {
  const b = document.getElementById('b_mute');
  if (!b) return;
  b.innerHTML = muteado ? ICO_MUTE : ICO_SONIDO;
  b.className = muteado ? 'btn on' : 'btn';
}

function fmtTiempo(seg) {
  const d = Math.floor(seg / 86400);
  const h = Math.floor((seg % 86400) / 3600);
  const m = Math.floor((seg % 3600) / 60);
  if (d > 0) return d + ' d ' + h + ' h';
  if (h > 0) return h + ' h ' + m + ' min';
  return m + ' min';
}

function filaResumen(k, v, clase) {
  const f = document.createElement('div');
  f.className = 'rfila';
  const a = document.createElement('span');
  a.className = 'k';
  a.textContent = k;
  const b = document.createElement('span');
  b.className = 'v' + (clase ? ' ' + clase : '');
  b.textContent = v;
  f.appendChild(a);
  f.appendChild(b);
  return f;
}

async function cargarResumen() {
  if (tab !== 'rend') return;
  if (document.getElementById('vista_home').style.display === 'none') return;
  try {
    const r = await fetch('/api/resumen');
    const d = await r.json();
    const c = document.getElementById('resumen');
    c.textContent = '';
    c.appendChild(filaResumen('Sistema', d.equipo));
    c.appendChild(filaResumen('Procesador', d.cpu_nombre));
    c.appendChild(filaResumen('Nucleos', d.nucleos + ' nucleos, ' + d.hilos + ' hilos'));
    if (d.gpu_nombre) c.appendChild(filaResumen('Grafica', d.gpu_nombre));
    c.appendChild(filaResumen('Memoria', d.ram_total + ' GB'));
    const ndisco = d.disco_nombre || 'Disco C:';
    set('disk_lbl', ndisco);
    c.appendChild(filaResumen(ndisco, d.disco_libre + ' GB libres de ' + d.disco_total));
    c.appendChild(filaResumen('Encendido hace', fmtTiempo(d.arranque)));
    if (d.ip) c.appendChild(filaResumen('IP del PC', d.ip));
    const t = document.getElementById('resumen_top');
    t.textContent = '';
    (d.top || []).forEach(x => t.appendChild(filaResumen(x.nombre, x.ram + ' MB', colorRam(x.ram))));
    if (!d.top || d.top.length === 0) t.appendChild(filaResumen('Sin datos', ''));
  } catch (e) {}
}

function pintar() {
  const q = document.getElementById('buscar').value.trim().toLowerCase();
  let lista = ultimaLista.slice();
  if (q) lista = lista.filter(p => p.nombre.toLowerCase().includes(q));
  if (orden === 'nombre') {
    lista.sort((a, b) => a.nombre.toLowerCase().localeCompare(b.nombre.toLowerCase()));
  } else {
    lista.sort((a, b) => b[orden] - a[orden]);
  }
  lista = lista.slice(0, 60);
  const cont = document.getElementById('lista');
  cont.textContent = '';
  if (lista.length === 0) {
    const vacio = document.createElement('div');
    vacio.className = 'small';
    vacio.style.padding = '12px';
    vacio.textContent = q ? 'No hay ningun programa con ese nombre' : 'Cargando...';
    cont.appendChild(vacio);
    return;
  }
  lista.forEach(p => {
    const fila = document.createElement('div');
    fila.className = 'fila';
    const info = document.createElement('div');
    info.className = 'info';
    const nom = document.createElement('div');
    nom.className = 'nom';
    nom.textContent = p.nombre;
    const det = document.createElement('div');
    det.className = 'small';
    det.textContent = p.n + (p.n === 1 ? ' proceso' : ' procesos');
    info.appendChild(nom);
    info.appendChild(det);
    const dc = document.createElement('div');
    dc.className = 'num ' + colorCpu(p.cpu);
    dc.textContent = p.cpu + ' %';
    const dr = document.createElement('div');
    dr.className = 'num ' + colorRam(p.ram);
    dr.textContent = p.ram + ' MB';
    fila.appendChild(info);
    fila.appendChild(dc);
    fila.appendChild(dr);
    if (p.protegido) {
      const v = document.createElement('div');
      v.className = 'x0';
      fila.appendChild(v);
    } else {
      const b = document.createElement('button');
      b.className = 'x';
      b.textContent = 'X';
      b.onclick = () => matar(p.nombre);
      fila.appendChild(b);
    }
    cont.appendChild(fila);
  });
}

async function cargarProcesos() {
  if (tab !== 'proc') return;
  try {
    const r = await fetch('/api/procesos');
    ultimaLista = await r.json();
    pintar();
  } catch (e) {}
}

async function matar(nombre) {
  if (!confirm('Cerrar ' + nombre + ' ?')) return;
  if (!pin) {
    const x = prompt('PIN del panel:');
    if (!x) return;
    pin = x;
  }
  try {
    const r = await fetch('/api/matar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nombre: nombre, pin: pin })
    });
    const d = await r.json();
    if (r.status === 403) pin = '';
    aviso(d.msg);
  } catch (e) {
    aviso('Error de conexion');
  }
  setTimeout(cargarProcesos, 800);
}

async function tecla(accion, veces) {
  if (accion === 'mute' && volReal) { await postVol({ mute: 'toggle' }); return; }
  try {
    const r = await fetch('/api/tecla', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ accion: accion, veces: veces })
    });
    const d = await r.json();
    if (!d.ok) {
      aviso(d.msg);
    } else if (volReal && (accion === 'vol_up' || accion === 'vol_down')) {
      setTimeout(() => cargarVolumen(true), 400);
    } else if (accion === 'mute') {
      muteado = !muteado;
      try { localStorage.setItem('mute', muteado ? '1' : '0'); } catch (e) {}
      pintarMute();
    }
  } catch (e) {
    aviso('Error de conexion');
  }
}

async function abrir(id) {
  try {
    const r = await fetch('/api/abrir', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: id })
    });
    const d = await r.json();
    aviso(d.msg);
  } catch (e) {
    aviso('Error de conexion');
  }
}

let modoEditar = false;
let instalados = [];

function pedirPin() {
  if (!pin) {
    const x = prompt('PIN del panel:');
    if (!x) return false;
    pin = x;
  }
  return true;
}

function editar() {
  modoEditar = !modoEditar;
  const b = document.getElementById('b_ed');
  b.className = modoEditar ? 'ed on' : 'ed';
  b.textContent = modoEditar ? 'Listo' : 'Editar';
  cargarLanzadores();
}

async function cargarLanzadores() {
  const cont = document.getElementById('lanz');
  try {
    const r = await fetch('/api/lanzadores');
    const lista = await r.json();
    cont.textContent = '';
    lista.forEach(l => {
      const b = document.createElement('button');
      if (modoEditar) {
        b.className = 'btn rojo';
        b.textContent = '\u2715 ' + l.nombre;
        b.onclick = () => quitar(l.id, l.nombre);
      } else {
        b.className = 'btn';
        b.textContent = l.nombre;
        b.onclick = () => abrir(l.id);
      }
      cont.appendChild(b);
    });
    const mas = document.createElement('button');
    mas.className = 'btn mas';
    mas.textContent = '+';
    mas.onclick = abrirAdd;
    cont.appendChild(mas);
    if (modoEditar) {
      const rs = document.createElement('button');
      rs.className = 'btn';
      rs.style.gridColumn = '1 / -1';
      rs.style.fontSize = '13px';
      rs.style.padding = '12px 4px';
      rs.textContent = 'Restaurar originales';
      rs.onclick = restaurar;
      cont.appendChild(rs);
    }
  } catch (e) {}
}

async function abrirAdd() {
  document.getElementById('panel_add').style.display = 'block';
  document.getElementById('buscar_add').value = '';
  document.getElementById('lista_add').textContent = 'Cargando...';
  try {
    const r = await fetch('/api/instalados');
    instalados = await r.json();
  } catch (e) {
    instalados = [];
  }
  pintarAdd();
  document.getElementById('panel_add').scrollIntoView();
}

function cerrarAdd() {
  document.getElementById('panel_add').style.display = 'none';
}

function pintarAdd() {
  const q = document.getElementById('buscar_add').value.trim().toLowerCase();
  let lista = instalados;
  if (q) lista = lista.filter(p => p.nombre.toLowerCase().includes(q));
  lista = lista.slice(0, 50);
  const cont = document.getElementById('lista_add');
  cont.textContent = '';
  if (lista.length === 0) {
    cont.textContent = q ? 'Nada con ese nombre' : 'No se encontraron programas';
    return;
  }
  lista.forEach(p => {
    const it = document.createElement('div');
    it.className = 'item';
    it.textContent = p.nombre;
    it.onclick = () => anadir(p.id, p.nombre);
    cont.appendChild(it);
  });
}

async function anadir(id, nombre) {
  if (!confirm('Anadir ' + nombre + ' a los accesos?')) return;
  if (!pedirPin()) return;
  try {
    const r = await fetch('/api/anadir', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: id, pin: pin })
    });
    const d = await r.json();
    if (r.status === 403) pin = '';
    aviso(d.msg);
    if (d.ok) { cerrarAdd(); cargarLanzadores(); }
  } catch (e) {
    aviso('Error de conexion');
  }
}

let cuentaT = null;

function iniciarCuenta(nombre) {
  let n = 20;
  document.getElementById('cuenta').style.display = 'block';
  set('cuenta_txt', nombre + ' en ' + n + ' s');
  clearInterval(cuentaT);
  cuentaT = setInterval(() => {
    n--;
    if (n <= 0) {
      clearInterval(cuentaT);
      set('cuenta_txt', 'Ejecutando...');
      return;
    }
    set('cuenta_txt', nombre + ' en ' + n + ' s');
  }, 1000);
}

async function energia(accion, nombre) {
  if (!confirm(nombre + ' el PC?')) return;
  if (!pedirPin()) return;
  try {
    const r = await fetch('/api/energia', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ accion: accion, pin: pin })
    });
    const d = await r.json();
    if (r.status === 403) pin = '';
    aviso(d.msg);
    if (d.ok && d.cuenta) iniciarCuenta(nombre);
  } catch (e) {
    aviso('Error de conexion');
  }
}

async function cancelarEnergia() {
  clearInterval(cuentaT);
  document.getElementById('cuenta').style.display = 'none';
  try {
    const r = await fetch('/api/energia', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ accion: 'cancelar' })
    });
    const d = await r.json();
    aviso(d.msg);
  } catch (e) {
    aviso('Error de conexion');
  }
}

async function restaurar() {
  if (!confirm('Volver a mostrar los accesos originales?')) return;
  if (!pedirPin()) return;
  try {
    const r = await fetch('/api/restaurar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pin: pin })
    });
    const d = await r.json();
    if (r.status === 403) pin = '';
    aviso(d.msg);
    cargarLanzadores();
  } catch (e) {
    aviso('Error de conexion');
  }
}

async function quitar(id, nombre) {
  if (!confirm('Quitar ' + nombre + ' de los accesos?')) return;
  if (!pedirPin()) return;
  try {
    const r = await fetch('/api/quitar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: id, pin: pin })
    });
    const d = await r.json();
    if (r.status === 403) pin = '';
    aviso(d.msg);
    cargarLanzadores();
  } catch (e) {
    aviso('Error de conexion');
  }
}

let token = '';
let pidiendoToken = false;

const fetchOriginal = window.fetch.bind(window);
window.fetch = function (u, o) {
  o = o || {};
  const api = (typeof u === 'string') && u.indexOf('/api/') === 0;
  const libre = api && (u.indexOf('/api/sesion') === 0 || u.indexOf('/api/pin_estado') === 0 || u.indexOf('/api/pin_crear') === 0);
  if (api && !libre && token) {
    o.headers = Object.assign({}, o.headers || {}, { 'X-Token': token });
  }
  const usado = token;
  return fetchOriginal(u, o).then(function (r) {
    // solo cuenta si la sesion no ha cambiado mientras la peticion estaba en vuelo
    if (api && !libre && r.status === 401 && token === usado) { token = ''; mostrarBloqueo(); }
    return r;
  });
};

function mostrarBloqueo(noComprobar) {
  const s = document.getElementById('setup');
  if (s && s.style.display === 'flex') return;
  const b = document.getElementById('bloqueo');
  const yaVisible = b.style.display === 'flex';
  b.style.display = 'flex';
  pintarBotonHuella();
  if (!yaVisible && huellaVigente() && !sinAutoHuella) setTimeout(usarHuella, 350);
  sinAutoHuella = false;
  if (!noComprobar && !yaVisible) verificarSinPin();
}

// Si el servidor ya no tiene codigo (por ejemplo se borro pin.json), la pantalla
// de bloqueo no sirve: hay que crear uno nuevo.
async function verificarSinPin() {
  try {
    const d = await (await fetchOriginal('/api/pin_estado')).json();
    if (d && d.configurado === false) abrirSetup(d);
  } catch (e) {}
}

async function entrar() {
  const p = document.getElementById('pin_b').value;
  if (!p) return;
  intentarEntrar(p, false);
}

async function intentarEntrar(p, porHuella) {
  const err = document.getElementById('bloqueo_err');
  try {
    const r = await fetchOriginal('/api/sesion', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pin: p, minutos: bloqueoMin() })
    });
    const d = await r.json();
    if (d.ok) {
      token = d.token; pin = p;
      document.getElementById('pin_b').value = '';
      err.textContent = '';
      document.getElementById('bloqueo').style.display = 'none';
      if (!porHuella) { guardar('pinTs', Date.now()); ofrecerHuella(); }
    } else if (d.msg && d.msg.indexOf('Primero crea') === 0) {
      verificarSinPin();
    } else if (porHuella && d.msg === 'PIN incorrecto') {
      try { PanelAndroid.huellaBorrar(); } catch (e) {}
      guardar('huella', '0');
      err.textContent = 'El codigo ha cambiado. Escribelo otra vez.';
      pintarBotonHuella();
    } else {
      err.textContent = d.msg;
    }
  } catch (e) {
    err.textContent = 'Error de conexion';
  }
}

// ---- huella (solo en la app de Android) ----
function hayHuella() {
  try { return !!(window.PanelAndroid && PanelAndroid.huellaDisponible && PanelAndroid.huellaDisponible()); } catch (e) { return false; }
}
function huellaActiva() {
  try { return hayHuella() && leer('huella', '0') === '1' && PanelAndroid.huellaTiene(); } catch (e) { return false; }
}
function huellaDias() { return parseInt(leer('huellaDias', '7'), 10) || 7; }
function huellaVigente() {
  if (!huellaActiva()) return false;
  const t = parseInt(leer('pinTs', '0'), 10) || 0;
  return (Date.now() - t) < huellaDias() * 86400000;
}
let huellaOcupada = false;
let sinAutoHuella = false;
function usarHuella() {
  if (huellaOcupada || !huellaVigente()) return;
  huellaOcupada = true;
  try { PanelAndroid.huellaEntrar(); } catch (e) { huellaOcupada = false; }
}
function huellaOk(p) {
  huellaOcupada = false;
  intentarEntrar(p, true);
}
function huellaFallo(msg, borrar) {
  huellaOcupada = false;
  if (borrar) { guardar('huella', '0'); pintarPersonalizar(); pintarBotonHuella(); }
  const b = document.getElementById('bloqueo');
  if (b && b.style.display === 'flex') document.getElementById('bloqueo_err').textContent = msg || '';
  else if (msg) aviso(msg);
}
function huellaGuardadoOk() {
  guardar('huella', '1');
  guardar('pinTs', Date.now());
  pintarPersonalizar();
  aviso('Huella activada');
}
function activarHuella(p) {
  try { PanelAndroid.huellaGuardar(p); } catch (e) { aviso('No se pudo activar la huella'); }
}
function pintarBotonHuella() {
  const b = document.getElementById('bl_huella');
  if (b) b.style.display = huellaVigente() ? 'block' : 'none';
}
function ofrecerHuella() {
  if (hayHuella() && !huellaActiva() && leer('huellaPreg', '0') !== '1') {
    document.getElementById('dlghuella').style.display = 'flex';
  }
}
function huellaAhoraNo() {
  guardar('huellaPreg', '1');
  document.getElementById('dlghuella').style.display = 'none';
}
function huellaSi() {
  guardar('huellaPreg', '1');
  document.getElementById('dlghuella').style.display = 'none';
  activarHuella(pin);
}
async function toggleHuella() {
  if (huellaActiva()) {
    try { PanelAndroid.huellaBorrar(); } catch (e) {}
    guardar('huella', '0');
    pintarPersonalizar();
    aviso('Huella desactivada');
    return;
  }
  let p = pin;
  if (!p) {
    p = prompt('Codigo de seguridad:');
    if (!p) return;
    try {
      const r = await fetchOriginal('/api/sesion', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pin: p, minutos: bloqueoMin() })
      });
      const d = await r.json();
      if (!d.ok) { aviso(d.msg); return; }
      token = d.token; pin = p;
    } catch (e) { aviso('Error de conexion'); return; }
  }
  activarHuella(p);
}

async function asegurarToken() {
  if (token) return true;
  const p = pin || prompt('Codigo de seguridad:');
  if (!p) return false;
  try {
    const r = await fetch('/api/sesion', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pin: p, minutos: bloqueoMin() })
    });
    const d = await r.json();
    if (d.ok) { token = d.token; pin = p; return true; }
    pin = '';
    aviso(d.msg);
  } catch (e) {
    aviso('Error de conexion');
  }
  return false;
}

async function apiAuth(url, cuerpo, esperaMs) {
  if (!(await asegurarToken())) return null;
  const ctl = new AbortController();
  const corte = setTimeout(function () { try { ctl.abort(); } catch (e) {} }, esperaMs || 8000);
  try {
    const r = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Token': token },
      body: JSON.stringify(cuerpo),
      signal: ctl.signal
    });
    if (r.status === 401) { token = ''; aviso('Sesion caducada, repite la accion'); return null; }
    if (r.status === 403) {
      const d = await r.json().catch(function () { return null; });
      if (d && d.msg) aviso(d.msg);
      return d;
    }
    return await r.json();
  } catch (e) {
    if (!(e && e.name === 'AbortError')) aviso('Error de conexion');
    return null;
  } finally {
    clearTimeout(corte);
  }
}

async function raton(a) {
  const d = await apiAuth('/api/raton', { accion: a });
  if (d && !d.ok) aviso(d.msg);
  return d;
}

let arrastrando = false;
async function arrastrar() {
  const quiere = !arrastrando;
  const d = await raton(quiere ? 'izq_down' : 'izq_up');
  if (d && d.ok) {
    arrastrando = quiere;
    document.getElementById('b_arr').className = arrastrando ? 'btn peq on' : 'btn peq';
  }
}

async function enviarTexto() {
  const i = document.getElementById('txt');
  if (!i.value) return;
  const d = await apiAuth('/api/teclado', { accion: 'texto', texto: i.value });
  if (d && d.ok) i.value = '';
  else if (d) aviso(d.msg);
}

async function tecladoTecla(k) {
  const d = await apiAuth('/api/teclado', { accion: 'tecla', tecla: k });
  if (d && !d.ok) aviso(d.msg);
}

async function tecladoCombo(c) {
  const d = await apiAuth('/api/teclado', { accion: 'combo', combo: c });
  if (d && !d.ok) aviso(d.msg);
}

const pad = document.getElementById('pad');
let acum = { x: 0, y: 0 };
let scrollAcum = 0;
let ult = null;
let mov = 0;
let tInicio = 0;
let nDedos = 0;
let enviando = false;

function centro(ts) {
  let x = 0, y = 0;
  for (let i = 0; i < ts.length; i++) { x += ts[i].clientX; y += ts[i].clientY; }
  return { x: x / ts.length, y: y / ts.length };
}

pad.addEventListener('touchstart', e => {
  e.preventDefault();
  if (e.touches.length === 1) { mov = 0; tInicio = Date.now(); nDedos = 1; }
  else { nDedos = Math.max(nDedos, e.touches.length); }
  ult = centro(e.touches);
}, { passive: false });

pad.addEventListener('touchmove', e => {
  e.preventDefault();
  if (!ult) return;
  const c = centro(e.touches);
  const dx = c.x - ult.x, dy = c.y - ult.y;
  ult = c;
  mov += Math.abs(dx) + Math.abs(dy);
  if (e.touches.length >= 2) { scrollAcum += dy; }
  else { acum.x += dx * 1.6; acum.y += dy * 1.6; }
}, { passive: false });

pad.addEventListener('touchend', e => {
  e.preventDefault();
  if (e.touches.length === 0) {
    if (mov < 8 && Date.now() - tInicio < 300) raton(nDedos >= 2 ? 'der' : 'izq');
    ult = null;
  }
}, { passive: false });

setInterval(async () => {
  if (enviando || tab !== 'rem') return;
  const dx = Math.round(acum.x), dy = Math.round(acum.y);
  const sc = Math.trunc(scrollAcum / 14);
  if (!dx && !dy && !sc) return;
  if (!token) {
    acum = { x: 0, y: 0 };
    scrollAcum = 0;
    if (!pidiendoToken) {
      pidiendoToken = true;
      asegurarToken().finally(() => { pidiendoToken = false; });
    }
    return;
  }
  acum.x -= dx; acum.y -= dy; scrollAcum -= sc * 14;
  enviando = true;
  try {
    if (dx || dy) await apiAuth('/api/raton', { accion: 'mover', dx: dx, dy: dy }, 3000);
    if (sc) await apiAuth('/api/raton', { accion: 'scroll', pasos: sc }, 3000);
  } finally {
    enviando = false;
  }
}, 30);

let pantallaOn = false;
let capAncho = 760;
let capCalidad = 52;
let capFps = 10;
let capFallos = 0;
let capMs = 0;
let ultimoInicio = 0;
let enCurso = [false, false];
let bombaT = null;
let demoUrl = ['', ''];

const capas = [document.getElementById('vim'), document.getElementById('vim2')];

function botonPantalla() {
  const b = document.getElementById('b_pant');
  b.className = pantallaOn ? 'ed on' : 'ed';
  b.textContent = pantallaOn ? 'Ocultar pantalla' : 'Ver pantalla';
}

function pararBomba() {
  if (bombaT) { clearInterval(bombaT); bombaT = null; }
}

function soltarCapas() {
  enCurso = [false, false];
  capas.forEach(function (el) {
    el.onload = null;
    el.onerror = null;
    try { el.removeAttribute('src'); } catch (e) {}
    el.style.display = 'none';
  });
}

function pararVista() {
  pantallaOn = false;
  pararBomba();
  soltarCapas();
  pad.style.color = '';
}

function pausarVista() {
  // Deja de pedir imagen (al cambiar de pestaña o bloquear el movil) pero recuerda
  // que el usuario quiere verla, para reanudar al volver.
  pararBomba();
  soltarCapas();
  pad.style.color = '#555577';
}

function ajustarFoto(ms) {
  capMs = capMs ? (capMs * 0.7 + ms * 0.3) : ms;
  if (capMs > 700) {
    capAncho = Math.max(560, capAncho - 40);
    capCalidad = Math.max(38, capCalidad - 3);
  } else if (capMs < 260) {
    capAncho = Math.min(820, capAncho + 20);
    capCalidad = Math.min(60, capCalidad + 1);
  }
}

function mostrarCapa(i, t0) {
  const el = capas[i];
  // La imagen ya esta cargada y decodificada: pasa al frente sin parpadeo.
  el.style.display = 'block';
  el.style.zIndex = 2;
  capas[1 - i].style.zIndex = 1;
  capas[1 - i].style.display = 'block';
  pad.style.color = 'transparent';
  capFallos = 0;
  ajustarFoto(Date.now() - t0);
}

function falloFoto() {
  capFallos++;
  if (!pantallaOn) return;
  if (capFallos >= 8) {
    pararVista(); botonPantalla();
    aviso('Se ha cortado la imagen. Vuelve a pulsar Ver pantalla.');
  }
}

function cargarFoto(i) {
  if (!pantallaOn || tab !== 'rem' || document.hidden) return;
  if (enCurso[i]) return;
  const t0 = Date.now();
  if (window.PANEL_DEMO) { cargarFotoDemo(i, t0); return; }
  const el = capas[i];
  enCurso[i] = true;
  el.onload = function () {
    enCurso[i] = false;
    if (!pantallaOn) return;
    if (!el.naturalWidth) { falloFoto(); return; }
    mostrarCapa(i, t0);
  };
  el.onerror = function () {
    enCurso[i] = false;
    falloFoto();
  };
  el.src = '/api/captura?w=' + capAncho + '&q=' + capCalidad +
           '&t=' + encodeURIComponent(token) + '&_=' + Date.now();
}

function cargarFotoDemo(i, t0) {
  // En el modo demo no hay servidor detras: la "foto" la fabrica el propio movil.
  const el = capas[i];
  enCurso[i] = true;
  fetch('/api/captura').then(function (r) { return r.blob(); }).then(function (b) {
    if (!pantallaOn) { enCurso[i] = false; return; }
    const u = URL.createObjectURL(b);
    el.onload = function () {
      enCurso[i] = false;
      if (demoUrl[i]) URL.revokeObjectURL(demoUrl[i]);   // solo la anterior
      demoUrl[i] = u;
      mostrarCapa(i, t0);
    };
    el.onerror = function () { enCurso[i] = false; URL.revokeObjectURL(u); falloFoto(); };
    el.src = u;
  }).catch(function () { enCurso[i] = false; falloFoto(); });
}

function bombear() {
  if (!pantallaOn || tab !== 'rem' || document.hidden) return;
  if (Date.now() - ultimoInicio < 1000 / capFps) return;
  const i = enCurso[0] ? (enCurso[1] ? -1 : 1) : 0;
  if (i < 0) return;             // las dos ocupadas: se espera a que llegue una
  ultimoInicio = Date.now();
  cargarFoto(i);
}

function iniciarFotos() {
  capFallos = 0;
  capMs = 0;
  ultimoInicio = 0;
  soltarCapas();
  capas[0].style.zIndex = 2;
  capas[1].style.zIndex = 1;
  pad.style.color = 'transparent';
  pararBomba();
  // Dos imagenes seguidas en paralelo: mientras una llega, la otra ya esta en
  // camino. Asi no hay hueco muerto entre fotograma y fotograma.
  bombaT = setInterval(bombear, 15);
  bombear();
}

async function togglePantalla() {
  if (pantallaOn) {
    pararVista();
    botonPantalla();
    return;
  }
  if (!(await asegurarToken())) return;
  capAncho = 760; capCalidad = 52; capFps = 10; capFallos = 0;
  try {
    // En datos moviles (o ahorro de datos) mejor menos peso y menos fotogramas.
    const c = navigator.connection || {};
    if (c.saveData || /2g|3g/.test(c.effectiveType || '')) {
      capAncho = 640; capCalidad = 45; capFps = 6;
    }
  } catch (e) {}
  pantallaOn = true;
  botonPantalla();
  if (tab !== 'rem') mostrar('rem'); else iniciarFotos();
}

document.addEventListener('visibilitychange', function () {
  if (!pantallaOn) return;
  if (document.hidden) {
    pausarVista();
  } else if (tab === 'rem') {
    iniciarFotos();
  }
});

async function cargarComandos() {
  const cont = document.getElementById('cmds');
  if (cont.children.length) return;
  try {
    const r = await fetch('/api/comandos');
    const lista = await r.json();
    lista.forEach(c => {
      const b = document.createElement('button');
      b.className = 'btn peq';
      b.textContent = c.nombre;
      b.onclick = () => ejecutarComando(c.id);
      cont.appendChild(b);
    });
  } catch (e) {}
}

async function ejecutarComando(id) {
  const out = document.getElementById('salida');
  out.style.display = 'block';
  out.textContent = id === 'ping' ? 'Midiendo... (puede tardar unos 20 segundos)' : 'Ejecutando...';
  const d = await apiAuth('/api/comando', { id: id });
  out.textContent = d ? d.msg : 'No se pudo ejecutar';
}

let silencioHasta = 0;

function silenciar() {
  silencioHasta = Date.now() + 60000;
  document.getElementById('alerta').style.display = 'none';
}

// ==VOZ_INI==
let vozOn = true;
let asistenteOn = true;
try { asistenteOn = (localStorage.getItem('asistente') !== '0'); } catch (e) {}
let escuchando = false;
let vozPanel = false;
const nativo = (typeof PanelAndroid !== 'undefined');

function decir(t) {
  if (!vozOn || !asistenteOn || !t) return;
  try {
    if (nativo) {
      PanelAndroid.decir(t);
    } else if (window.speechSynthesis) {
      const u = new SpeechSynthesisUtterance(t);
      u.lang = 'es-ES';
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(u);
    }
  } catch (e) {}
}

function toggleSonido() {
  vozOn = !vozOn;
  set('voz_son', vozOn ? 'Voz: si' : 'Voz: no');
  if (!vozOn) {
    try {
      if (nativo) PanelAndroid.callar();
      else if (window.speechSynthesis) window.speechSynthesis.cancel();
    } catch (e) {}
  }
}

function vozEstado(on) {
  escuchando = on;
  document.getElementById('fab').className = on ? 'esc' : '';
  set('voz_hablar', on ? 'Parar' : 'Hablar');
}

function vozListo() { vozEstado(true); set('voz_oyendo', 'Escuchando...'); }
function vozParcial(t) { set('voz_oyendo', '"' + t + '"'); }
function vozResultado(t) { vozEstado(false); enviarVoz(t); }
function vozError(m) { vozEstado(false); set('voz_oyendo', ''); set('voz_resp', m); }

function escucharVoz() {
  if (!nativo) return;
  set('voz_resp', '');
  try { PanelAndroid.hablar(); } catch (e) { set('voz_resp', 'No se pudo activar el micrófono'); }
}

function pararVoz() {
  if (nativo && escuchando) { try { PanelAndroid.parar(); } catch (e) {} }
  vozEstado(false);
}

function tutoVisto() {
  try { return localStorage.getItem('tutoVoz') === '1'; } catch (e) { return true; }
}

function tutoAbierto() {
  return document.getElementById('voz_tuto').style.display === 'block';
}

function mostrarTuto() {
  pararVoz();
  document.getElementById('voz_tuto').style.display = 'block';
}

function cerrarTuto() {
  try { localStorage.setItem('tutoVoz', '1'); } catch (e) {}
  document.getElementById('voz_tuto').style.display = 'none';
  if (nativo) escucharVoz();
}

function abrirVoz() {
  vozPanel = true;
  document.getElementById('voz').style.display = 'block';
  if (!tutoVisto()) { mostrarTuto(); return; }
  if (nativo) escucharVoz();
}

function cerrarVoz() {
  vozPanel = false;
  document.getElementById('voz').style.display = 'none';
  pararVoz();
}

function fabClick() {
  if (!vozPanel) { abrirVoz(); return; }
  if (tutoAbierto()) return;
  if (nativo) {
    if (escuchando) pararVoz(); else escucharVoz();
  } else {
    cerrarVoz();
  }
}

function enviarManual() {
  const i = document.getElementById('voz_txt');
  const t = i.value.trim();
  if (!t) return;
  i.value = '';
  enviarVoz(t);
}

async function enviarVoz(texto) {
  set('voz_oyendo', '"' + texto + '"');
  try {
    const r = await fetch('/api/voz', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ texto: texto })
    });
    const d = await r.json();
    await ejecutarVoz(d);
  } catch (e) {
    set('voz_resp', 'Error de conexión');
  }
}

async function teclaVarias(accion, total) {
  let resto = total;
  while (resto > 0) {
    const n = Math.min(10, resto);
    await tecla(accion, n);
    resto -= n;
  }
}

async function matarVarios(nombres) {
  if (!confirm('Cerrar ' + nombres.join(', ') + ' ?')) return;
  if (!pedirPin()) return;
  let cerrados = 0;
  const fallos = [];
  for (const nombre of nombres) {
    try {
      const r = await fetch('/api/matar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ nombre: nombre, pin: pin })
      });
      const d = await r.json();
      if (r.status === 403) { pin = ''; aviso(d.msg); return; }
      if (d.ok) cerrados++; else fallos.push(nombre);
    } catch (e) {
      aviso('Error de conexion');
      return;
    }
  }
  aviso('Cerrados: ' + cerrados + (fallos.length ? '. No se pudo: ' + fallos.join(', ') : ''));
  setTimeout(cargarProcesos, 800);
}

async function ejecutarVoz(d) {
  const t = d.texto || '';
  set('voz_resp', t);
  decir(t);
  if (d.tipo === 'tecla') await teclaVarias(d.accion, d.veces || 1);
  else if (d.tipo === 'volumen') await postVol({ nivel: d.nivel });
  else if (d.tipo === 'programar') programarPC(d.accion, d.minutos);
  else if (d.tipo === 'macro') ejecutarMacro(d.id, d.cerrar);
  else if (d.tipo === 'abrir') await abrir(d.id);
  else if (d.tipo === 'energia') energia(d.accion, d.nombre);
  else if (d.tipo === 'cancelar') cancelarEnergia();
  else if (d.tipo === 'matar') matarVarios(d.nombres);
  else if (d.tipo === 'comando') { mostrar('ctrl'); ejecutarComando(d.id); }
  else if (d.tipo === 'nav') { mostrar(d.destino); if (d.destino === 'rend') verDetalle('home'); }
  else if (d.tipo === 'detalle') { mostrar('rend'); verDetalle(d.comp); }
  else if (d.tipo === 'pantalla') { mostrar('rem'); if (!pantallaOn) togglePantalla(); }
}

(function () {
  const fab = document.getElementById('fab');
  let x0 = 0, y0 = 0, bx = 0, by = 0, movido = false;
  function poner(l, t) {
    const w = window.innerWidth - fab.offsetWidth;
    const h = window.innerHeight - fab.offsetHeight;
    l = Math.max(0, Math.min(w, l));
    t = Math.max(0, Math.min(h, t));
    fab.style.left = l + 'px';
    fab.style.top = t + 'px';
    fab.style.right = 'auto';
    fab.style.bottom = 'auto';
    return [l, t];
  }
  try {
    const g = JSON.parse(localStorage.getItem('fabPos') || 'null');
    if (g) poner(g[0], g[1]);
  } catch (e) {}
  fab.addEventListener('touchstart', function (e) {
    const t = e.touches[0];
    const r = fab.getBoundingClientRect();
    x0 = t.clientX; y0 = t.clientY; bx = r.left; by = r.top; movido = false;
  }, { passive: true });
  fab.addEventListener('touchmove', function (e) {
    const t = e.touches[0];
    const dx = t.clientX - x0, dy = t.clientY - y0;
    if (Math.abs(dx) + Math.abs(dy) > 10) movido = true;
    if (movido) { e.preventDefault(); poner(bx + dx, by + dy); }
  }, { passive: false });
  fab.addEventListener('touchend', function (e) {
    e.preventDefault();
    if (movido) {
      const r = fab.getBoundingClientRect();
      try { localStorage.setItem('fabPos', JSON.stringify([r.left, r.top])); } catch (er) {}
    } else {
      fabClick();
    }
  });
  fab.addEventListener('click', function () {
    if (!('ontouchstart' in window)) fabClick();
  });
})();

document.getElementById('voz_hablar').style.display = nativo ? 'block' : 'none';
set('voz_ayuda', nativo
  ? 'Pulsa HABLAR y dime una orden. Di "ayuda" para ver ejemplos.'
  : 'Dicta con el micro de tu teclado y pulsa ENVIAR. Di "ayuda" para ver ejemplos.');
// ==VOZ_FIN==

let umbrales = { gpu: 85, cpu: 90, ram: 95 };
try {
  const gu = JSON.parse(localStorage.getItem('umbrales') || 'null');
  if (gu) umbrales = gu;
} catch (e) {}
let alertaActiva = false;

function pintarUmbrales() {
  document.getElementById('u_gpu').value = umbrales.gpu;
  document.getElementById('u_cpu').value = umbrales.cpu;
  document.getElementById('u_ram').value = umbrales.ram;
}

function guardarUmbrales() {
  const g = parseInt(document.getElementById('u_gpu').value);
  const c = parseInt(document.getElementById('u_cpu').value);
  const r = parseInt(document.getElementById('u_ram').value);
  if (g > 0 && g <= 120) umbrales.gpu = g;
  if (c > 0 && c <= 120) umbrales.cpu = c;
  if (r > 0 && r <= 100) umbrales.ram = r;
  try { localStorage.setItem('umbrales', JSON.stringify(umbrales)); } catch (e) {}
  pintarUmbrales();
  aviso('Alertas guardadas');
}

function revisarAlertas(d) {
  const m = [];
  if (d.gpu_ok !== false && d.gpu_temp >= umbrales.gpu) m.push('GPU ' + d.gpu_temp + ' °C');
  if (d.cpu_temp !== null && d.cpu_temp >= umbrales.cpu) m.push('CPU ' + d.cpu_temp + ' °C');
  if (d.ram >= umbrales.ram) m.push('RAM ' + d.ram + ' %');
  const b = document.getElementById('alerta');
  if (m.length && Date.now() > silencioHasta) {
    b.textContent = 'ALERTA: ' + m.join(' | ') + ' (toca para silenciar 1 min)';
    b.style.display = 'block';
    if (!alertaActiva) {
      alertaActiva = true;
      hacerVibrar(450);
      decir('Alerta. ' + m.join(', ').replace(/ °C/g, ' grados').replace(/ %/g, ' por ciento'));
    }
  } else {
    b.style.display = 'none';
    if (!m.length) alertaActiva = false;
  }
}

function fmtRed(v) {
  if (v >= 1e6) return (v / 1e6).toFixed(1) + ' MB/s';
  return Math.round(v / 1e3) + ' KB/s';
}

async function comprobarPin() {
  try {
    const r = await fetch('/api/pin_estado');
    const d = await r.json();
    if (d.configurado) document.getElementById('setup').style.display = 'none';
    else abrirSetup(d);
    if (d.configurado && !token) mostrarBloqueo(true);
  } catch (e) {}
}

async function crearPin() {
  const a = document.getElementById('pin1').value;
  const b = document.getElementById('pin2').value;
  const err = document.getElementById('setup_err');
  if (!/^[0-9]{4,12}$/.test(a)) { err.textContent = 'Usa entre 4 y 12 numeros'; return; }
  if (a !== b) { err.textContent = 'Los codigos no coinciden'; return; }
  try {
    const r = await fetch('/api/pin_crear', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pin: a, codigo: document.getElementById('pin_cod').value })
    });
    const d = await r.json();
    if (d.ok) {
      pin = a;
      document.getElementById('setup').style.display = 'none';
      aviso('Codigo guardado');
      asegurarToken();
    } else {
      err.textContent = d.msg;
    }
  } catch (e) {
    err.textContent = 'Error de conexion';
  }
}

async function cambiarPin() {
  const actual = prompt('Codigo actual:');
  if (!actual) return;
  const nuevo = prompt('Codigo nuevo (4 a 12 numeros):');
  if (!nuevo) return;
  if (!/^[0-9]{4,12}$/.test(nuevo)) { aviso('Usa entre 4 y 12 numeros'); return; }
  const rep = prompt('Repite el codigo nuevo:');
  if (rep !== nuevo) { aviso('Los codigos no coinciden'); return; }
  try {
    const r = await fetch('/api/pin_cambiar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pin: actual, nuevo: nuevo })
    });
    const d = await r.json();
    pin = d.ok ? nuevo : '';
    if (d.ok && huellaActiva()) activarHuella(nuevo);
    aviso(d.msg);
  } catch (e) {
    aviso('Error de conexion');
  }
}

function verDetalle(v) {
  vista = v;
  document.getElementById('vista_home').style.display = (v === 'home') ? 'block' : 'none';
  document.getElementById('d_cpu').style.display = (v === 'cpu') ? 'block' : 'none';
  document.getElementById('d_gpu').style.display = (v === 'gpu') ? 'block' : 'none';
  document.getElementById('d_bat').style.display = (v === 'bat') ? 'block' : 'none';
  window.scrollTo(0, 0);
  if (v !== 'home') cargarDetalle();
}

function volver() { verDetalle('home'); cargarHistorial(); }

function renderGrupos(id, grupos) {
  const cont = document.getElementById(id);
  cont.textContent = '';
  grupos.forEach(g => {
    const caja = document.createElement('div');
    caja.className = 'grupo';
    const t = document.createElement('div');
    t.className = 'gt';
    t.textContent = g.titulo.toUpperCase();
    caja.appendChild(t);
    g.filas.forEach(f => {
      const fila = document.createElement('div');
      fila.className = 'dato';
      const n = document.createElement('div');
      n.className = 'n';
      n.textContent = f[0];
      const v = document.createElement('div');
      v.className = 'v';
      v.textContent = f[1];
      if (f[2]) {
        const x = document.createElement('span');
        x.className = 'extra';
        x.textContent = f[2];
        v.appendChild(x);
      }
      fila.appendChild(n);
      fila.appendChild(v);
      caja.appendChild(fila);
    });
    cont.appendChild(caja);
  });
}

function pintarNucleos(arr) {
  const cont = document.getElementById('cpu_nucleos');
  cont.textContent = '';
  arr.forEach((p, i) => {
    const f = document.createElement('div');
    f.className = 'nuc';
    const id = document.createElement('div');
    id.className = 'id';
    id.textContent = 'H' + i;
    const b = document.createElement('div');
    b.className = 'barra';
    const r = document.createElement('div');
    r.className = 'relleno';
    r.style.width = p + '%';
    if (p >= 90) r.style.background = '#ff5252';
    else if (p >= 60) r.style.background = '#ffd740';
    b.appendChild(r);
    const pc = document.createElement('div');
    pc.className = 'pct';
    pc.textContent = p + '%';
    f.appendChild(id);
    f.appendChild(b);
    f.appendChild(pc);
    cont.appendChild(f);
  });
}

async function cargarDetalle() {
  if (detOcupado || tab !== 'rend' || vista === 'home') return;
  detOcupado = true;
  try {
    if (vista === 'cpu') {
      const r = await fetch('/api/cpu_detalle');
      const d = await r.json();
      set('cpu_nombre', d.nombre);
      set('dcpu_freq', d.freq ? d.freq + ' MHz' : '—');
      pintarNucleos(d.por_nucleo);
      renderGrupos('cpu_datos', [{ titulo: 'General', filas: d.datos }].concat(d.grupos));
      if (d.aviso) document.getElementById('cpu_aviso').textContent = d.aviso;
      document.getElementById('cpu_aviso').style.display = (d.lhm || !d.aviso) ? 'none' : 'block';
    } else if (vista === 'bat') {
      const r = await fetch('/api/bat_detalle');
      const d = await r.json();
      const msg = document.getElementById('bat_msg');
      msg.style.display = d.ok ? 'none' : 'block';
      if (!d.ok) msg.textContent = d.msg;
      renderGrupos('bat_datos', d.ok ? d.grupos : []);
    } else if (vista === 'gpu') {
      const r = await fetch('/api/gpu_detalle');
      const d = await r.json();
      const msg = document.getElementById('gpu_msg');
      if (!d.ok) {
        msg.textContent = d.msg;
        msg.style.display = 'block';
      } else {
        msg.style.display = 'none';
        set('gpu_nombre', d.nombre);
        renderGrupos('gpu_grupos', d.grupos);
        renderGrupos('gpu_procs', d.procesos.length ? [{
          titulo: 'Procesos usando la GPU',
          filas: d.procesos.map(p => [p.nombre + ' (' + p.pid + ')', p.memoria, ''])
        }] : []);
        renderGrupos('gpu_lhm', d.lhm_grupos);
      }
    }
  } catch (e) {
  } finally {
    detOcupado = false;
  }
}

function maximo(a, minimo) {
  return Math.max(minimo, Math.max.apply(null, a.length ? a : [0]));
}

// Sin tarjeta NVIDIA (por ejemplo en un Mac) se ocultan GPU y VRAM
let hayGpu = true;
function tiempoBat(m) {
  const h = Math.floor(m / 60), r = m % 60;
  return h ? (h + ' h' + (r ? ' ' + r + ' min' : '')) : (r + ' min');
}

function pintarBateria(b) {
  document.getElementById('t_bat').style.display = b ? '' : 'none';
  if (!b) return;
  push(H.bat, b.pct);
  if (b.w !== null && b.w !== undefined) push(H.batw, b.w);
  const partes = [b.estado];
  if (b.mins) partes.push('quedan ' + tiempoBat(b.mins));
  if (b.w) partes.push(String(b.w).replace('.', ',') + ' W');
  set('bat', b.pct + ' %');
  set('bat_sub', partes.join(' \u00b7 '));
  set('dbat_pct', b.pct + ' %');
  set('dbat_est', b.estado);
  set('dbat_t', b.mins ? tiempoBat(b.mins) : (b.cargando ? 'cargando' : '—'));
  set('dbat_w', (b.w !== null && b.w !== undefined) ? String(b.w).replace('.', ',') + ' W' : '—');
  document.getElementById('db_w_caja').style.display = (b.w !== null && b.w !== undefined) ? '' : 'none';
  const col = b.pct <= 15 ? '#ff5252' : (b.pct <= 35 ? '#ffd740' : '#69f0ae');
  document.getElementById('bat').style.color = col;
}

function mostrarGpu(si) {
  if (si === hayGpu) return;
  hayGpu = si;
  ['t_gpu', 't_vram', 'h_gpu_caja'].forEach(function (id) {
    const e = document.getElementById(id);
    if (e) e.style.display = si ? '' : 'none';
  });
}

async function load() {
  try {
    const r = await fetch('/api/metrics');
    const d = await r.json();
    conexionOk(r.ok);
    if (d.vram_total) vramTotal = d.vram_total;
    mostrarGpu(d.gpu_ok !== false);
    const tc = d.cpu_temp === null ? '—' : d.cpu_temp + ' °C';
    const wc = d.cpu_watts === null ? '—' : d.cpu_watts + ' W';
    set('cpu', d.cpu + ' %');
    set('ctemp', tc);
    set('cwatts', wc);
    set('gpu', d.gpu + ' %');
    set('temp', d.gpu_temp + ' °C');
    set('watts', d.gpu_watts + ' W');
    set('ram', d.ram + ' %');
    set('ramdet', d.ram_used + ' / ' + d.ram_total + ' GB');
    set('vram', d.vram_used + ' GB');
    set('vramdet', 'de ' + d.vram_total + ' GB');
    set('disk', d.disk + ' %');
    set('down', fmtRed(d.net_down));
    set('up', fmtRed(d.net_up));
    set('dcpu_uso', d.cpu + ' %');
    set('dcpu_temp', tc);
    set('dcpu_pot', wc);
    set('dgpu_uso', d.gpu + ' %');
    set('dgpu_temp', d.gpu_temp + ' °C');
    set('dgpu_pot', d.gpu_watts + ' W');
    set('dgpu_vram', d.vram_used + ' / ' + d.vram_total + ' GB');
    push(H.cpu, d.cpu); push(H.gpu, d.gpu); push(H.temp, d.gpu_temp); push(H.watts, d.gpu_watts);
    push(H.vram, d.vram_used);
    if (d.cpu_temp !== null) push(H.ctemp, d.cpu_temp);
    if (d.cpu_watts !== null) push(H.cwatts, d.cpu_watts);
    pintarBateria(d.bateria);
    if (tab === 'rend') {
      if (vista === 'home') {
        draw('c_cpu', H.cpu, '0,255,170', 100);
        draw('c_gpu', H.gpu, '118,255,3', 100);
        if (d.bateria) draw('c_bat', H.bat, '105,240,174', 100);
      } else if (vista === 'cpu') {
        draw('dc_uso', H.cpu, '0,255,170', 100);
        draw('dc_temp', H.ctemp, '255,145,0', 100);
        draw('dc_pot', H.cwatts, '255,82,82', maximo(H.cwatts, 50));
      } else if (vista === 'bat') {
        draw('db_pct', H.bat, '105,240,174', 100);
        draw('db_w', H.batw, '255,82,82', maximo(H.batw, 20));
      } else if (vista === 'gpu') {
        draw('dg_uso', H.gpu, '118,255,3', 100);
        draw('dg_temp', H.temp, '255,145,0', 100);
        draw('dg_pot', H.watts, '255,82,82', maximo(H.watts, 100));
        draw('dg_vram', H.vram, '64,196,255', vramTotal);
      }
    }
    revisarAlertas(d);
  } catch (e) {
    conexionOk(false);
    set('cpu', 'sin conexión');
  }
}

// ===== Personalizar =====
function guardar(k, v) { try { localStorage.setItem(k, String(v)); } catch (e) {} }
function leer(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } }

function nombrePanel() { return leer('nombre', 'Panel PC'); }
function aplicarNombre() {
  const e = document.getElementById('titulo_pc');
  if (e) e.textContent = nombrePanel();
  document.title = nombrePanel();
}
function cambiarNombre() {
  const d = document.getElementById('dlgnom');
  const i = document.getElementById('nom_in');
  i.value = nombrePanel();
  d.style.display = 'flex';
  setTimeout(function () { i.focus(); i.select(); }, 50);
}
function cerrarNombre() { document.getElementById('dlgnom').style.display = 'none'; }
function guardarNombre() {
  const n = document.getElementById('nom_in').value;
  guardar('nombre', n.trim().slice(0, 20) || 'Panel PC');
  aplicarNombre();
  cerrarNombre();
}

const ACENTOS = ['#00ffaa', '#0a84ff', '#ff2d55', '#ff9f0a', '#ffd60a', '#bf5af2', '#ff6ec7', '#5ce1ff'];
function luminosidad(hex) {
  const n = parseInt(hex.slice(1), 16);
  return (0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
}
function aplicarAcento() {
  const a = leer('acento', '');
  const st = document.body.style;
  if (a) {
    st.setProperty('--ac', a);
    st.setProperty('--act', luminosidad(a) > 0.6 ? '#000000' : '#ffffff');
  } else {
    st.removeProperty('--ac');
    st.removeProperty('--act');
  }
  pintarAcentos();
}
function elegirAcento(c) { guardar('acento', c); aplicarAcento(); cargarHistorial(); }
function pintarAcentos() {
  const c = document.getElementById('menu_acentos');
  if (!c) return;
  c.textContent = '';
  const actual = leer('acento', '');
  const auto = document.createElement('button');
  auto.className = 'auto' + (actual === '' ? ' on' : '');
  auto.textContent = 'Del tema';
  auto.onclick = function () { elegirAcento(''); };
  c.appendChild(auto);
  ACENTOS.forEach(function (col) {
    const b = document.createElement('button');
    b.style.background = col;
    b.className = (col === actual) ? 'on' : '';
    b.onclick = function () { elegirAcento(col); };
    c.appendChild(b);
  });
}

function pintarOpc(id, lista, actual, fn) {
  const c = document.getElementById(id);
  if (!c) return;
  c.textContent = '';
  lista.forEach(function (it) {
    const b = document.createElement('button');
    b.textContent = it[0];
    b.className = (it[1] === actual) ? 'on' : '';
    b.onclick = function () { fn(it[1]); };
    c.appendChild(b);
  });
}

const ZOOMS = [['90 %', '0.9'], ['100 %', '1'], ['110 %', '1.1'], ['125 %', '1.25']];
function aplicarZoom() {
  const z = leer('zoom', '1');
  let st = document.getElementById('zoomcss');
  if (!st) { st = document.createElement('style'); st.id = 'zoomcss'; document.head.appendChild(st); }
  st.textContent = (z === '1') ? '' : '.cabecera,.tabs,#v_rend,#v_proc,#v_ctrl,#v_rem{zoom:' + z + '}';
}

const RITMOS = [['Rapida', '0.6'], ['Normal', '1'], ['Ahorro', '2.5']];
function factorRitmo() { return parseFloat(leer('ritmo', '1')) || 1; }

const HDIAS = [['1 dia', '1'], ['7 dias', '7'], ['30 dias', '30']];
const BLOQUEOS = [['5 min', '5'], ['15 min', '15'], ['30 min', '30'], ['1 hora', '60']];
function bloqueoMin() { return parseInt(leer('bloqueoMin', '30'), 10) || 30; }

function hacerVibrar(ms) {
  try {
    if (window.PanelAndroid && PanelAndroid.vibrar) { PanelAndroid.vibrar(ms); return; }
    if (navigator.vibrate) navigator.vibrate(ms);
  } catch (er) {}
}
function vibraOn() { return leer('vibra', '1') === '1'; }
function vibMs() { return parseInt(leer('vibraMs', '15'), 10) || 15; }
function vibNivel(v) { return v <= 15 ? 'suave' : (v <= 35 ? 'media' : 'fuerte'); }
function vibMover(v) {
  const t = document.getElementById('vib_txt');
  if (t) t.textContent = 'Intensidad de la vibracion: ' + vibNivel(parseInt(v, 10));
}
function vibFijar(v) {
  guardar('vibraMs', String(parseInt(v, 10)));
  vibMover(v);
  hacerVibrar(vibMs());
}
function toggleVibra() {
  guardar('vibra', vibraOn() ? '0' : '1'); pintarVibra();
  if (vibraOn()) hacerVibrar(vibMs());
}
function pintarVibra() {
  const b = document.getElementById('msw_vibra');
  if (b) b.className = vibraOn() ? 'mswitch on' : 'mswitch';
  const r = document.getElementById('vib_rng');
  if (r) { r.value = String(vibMs()); r.disabled = !vibraOn(); r.style.opacity = vibraOn() ? '1' : '0.4'; }
  vibMover(vibMs());
}
document.addEventListener('click', function (e) {
  if (vibraOn() && e.target.closest && e.target.closest('button')) {
    hacerVibrar(vibMs());
  }
}, true);

function pintarPersonalizar() {
  pintarAcentos();
  pintarVibra();
  const bh = document.getElementById('blq_huella');
  if (bh) {
    bh.style.display = hayHuella() ? 'block' : 'none';
    const sw = document.getElementById('msw_huella');
    if (sw) sw.className = huellaActiva() ? 'mswitch on' : 'mswitch';
    pintarOpc('opc_huellaDias', HDIAS, String(huellaDias()), function (v) {
      guardar('huellaDias', v);
      pintarPersonalizar();
      aviso('Pedire el codigo cada ' + v + (v === '1' ? ' dia' : ' dias'));
    });
  }
  pintarOpc('opc_zoom', ZOOMS, leer('zoom', '1'), function (v) { guardar('zoom', v); aplicarZoom(); pintarPersonalizar(); load(); cargarHistorial(); });
  pintarOpc('opc_ritmo', RITMOS, leer('ritmo', '1'), function (v) { guardar('ritmo', v); pintarPersonalizar(); });
  pintarOpc('opc_bloqueo', BLOQUEOS, String(bloqueoMin()), function (v) {
    guardar('bloqueoMin', v);
    pintarPersonalizar();
    if (pin) { token = ''; asegurarToken(); }
    aviso('Bloqueo automatico: ' + v + ' min');
  });
}

async function bloquearAhora() {
  try { await fetchOriginal('/api/salir', { method: 'POST', headers: { 'X-Token': token } }); } catch (e) {}
  token = ''; pin = '';
  sinAutoHuella = true;
  menuCerrar();
  mostrarBloqueo();
}

function conexionOk(ok) {
  const p = document.getElementById('punto');
  if (p) p.className = ok ? '' : 'off';
}

function enPausa() {
  const b = document.getElementById('bloqueo');
  return document.hidden || (b && b.style.display === 'flex');
}
function bucle(fn, ms) {
  (function paso() {
    if (!enPausa()) { try { fn(); } catch (e) {} }
    setTimeout(paso, ms * factorRitmo());
  })();
}
document.addEventListener('visibilitychange', function () {
  if (!document.hidden) { load(); cargarProgramado(); cargarVolumen(); cargarProcesos(); cargarResumen(); }
});

comprobarPin();
load();
bucle(load, 1500);
bucle(cargarDetalle, 1500);
bucle(cargarProcesos, 3000);
bucle(cargarResumen, 5000);
bucle(cargarHistorial, 15000);
bucle(cargarProgramado, 5000);
cargarProgramado();
bucle(cargarVolumen, 3000);
cargarResumen();
cargarHistorial();
cargarVolumen(true);
pintarUmbrales();
pintarMute();
aplicarTema();
aplicarNombre();
aplicarAcento();
aplicarZoom();
pintarPersonalizar();
aplicarAsistente();
</script>
<script>
// ==DEMO_AJUSTES==
function entrarDemo() {
  try { menuCerrar(); } catch (e) {}
  try { if (window.PanelAndroid && PanelAndroid.entrarDemo) { PanelAndroid.entrarDemo(); return; } } catch (e) {}
  location.href = '/?demo=1';
}

function salirDemo() {
  try { if (window.PanelAndroid && PanelAndroid.salirDemo) { PanelAndroid.salirDemo(); return; } } catch (e) {}
  location.href = '/';
}

function alternarDemo() {
  if (window.PANEL_DEMO) {
    if (confirm('Salir del modo demo y volver a tu PC?')) salirDemo();
  } else if (confirm('El modo demo enseña la app con datos inventados. No se toca ningun PC. Entrar?')) {
    entrarDemo();
  }
}

(function () {
  if (!window.PANEL_DEMO) return;
  token = 'demo';
  pin = '0000';
  archBajar = function (nombre) { aviso('Demo: ' + nombre + ' se descargaria al movil'); };
  const bt = document.getElementById('mbtn_demo');
  if (bt) bt.textContent = 'Salir del modo demo';
  const b = document.createElement('div');
  b.id = 'demo_banda';
  b.textContent = 'MODO DEMO · datos simulados';
  b.onclick = alternarDemo;
  document.body.appendChild(b);
})();
</script>
</body>
</html>
"""

def num(x):
    try:
        return float(x)
    except Exception:
        return 0.0

GPU_HAY = {"si": None}

def gpu_data():
    vacio = dict(gpu=0, gpu_temp=0, gpu_watts=0, vram_used=0, vram_total=0, fan=0, gpu_ok=False)
    if GPU_HAY["si"] is False:
        return vacio
    try:
        out = subprocess.check_output(
            ["nvidia-smi",
             "--query-gpu=utilization.gpu,temperature.gpu,power.draw,memory.used,memory.total,fan.speed",
             "--format=csv,noheader,nounits"],
            text=True, timeout=3,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        v = [p.strip() for p in out.strip().splitlines()[0].split(",")]
        return dict(
            gpu=round(num(v[0])),
            gpu_temp=round(num(v[1])),
            gpu_watts=round(num(v[2]), 1),
            vram_used=round(num(v[3]) / 1024, 1),
            vram_total=round(num(v[4]) / 1024, 1),
            fan=round(num(v[5])),
            gpu_ok=True,
        )
    except FileNotFoundError:
        # no hay nvidia-smi: no se vuelve a intentar en cada lectura
        GPU_HAY["si"] = False
        return vacio
    except Exception:
        return vacio

def tecla_sistema(accion, veces=1):
    # vol_up, vol_down, mute, play, next, prev
    if ES_MAC:
        mac.tecla(accion, veces)
    else:
        pulsar_tecla(TECLAS[accion], veces)

def pulsar_tecla(codigo, veces):
    u = u32()
    for _ in range(veces):
        u.keybd_event(codigo, 0, 0, 0)
        u.keybd_event(codigo, 0, 2, 0)
        time.sleep(0.03)

DISCO = mac.DISCO if ES_MAC else "C:\\"
NOMBRE_DISCO = "Disco" if ES_MAC else "Disco C:"

@app.route("/")
def home():
    return PAGE

def bateria_datos():
    """Bateria del portatil (Windows o Mac), o None en un equipo sin bateria."""
    try:
        b = psutil.sensors_battery()
    except Exception:
        b = None
    if b is None:
        return None
    pct = int(round(b.percent))
    enchufado = bool(b.power_plugged)
    mins = None
    if isinstance(b.secsleft, (int, float)) and b.secsleft > 0 and not enchufado:
        mins = int(b.secsleft // 60)
    extra = mac.bateria() if ES_MAC else None
    cargando = enchufado and pct < 100
    if extra:
        enchufado = extra["enchufado"]
        cargando = extra["cargando"]
    if cargando:
        estado = "Cargando"
    elif enchufado:
        estado = "Cargada" if pct >= 99 or (extra and extra["completa"]) else "Enchufado"
    else:
        estado = "Con bateria"
    return dict(pct=pct, estado=estado, enchufado=enchufado, cargando=cargando, mins=mins,
                w=extra["vatios"] if extra else None)

def texto_tiempo(mins):
    h, m = divmod(int(mins), 60)
    if h and m:
        return "%d h %d min" % (h, m)
    return ("%d h" % h) if h else ("%d min" % m)

def datos_metricas(con_red=True):
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(DISCO)
    data = dict(
        cpu=psutil.cpu_percent(interval=0.3),
        ram=mem.percent,
        ram_used=round(mem.used / 1e9, 1),
        ram_total=round(mem.total / 1e9, 1),
        disk=disk.percent,
    )
    data.update(gpu_data())
    data.update(lhm_data())
    data["bateria"] = bateria_datos()
    if con_red:
        up, down = red_actual()
        data["net_up"] = round(up)
        data["net_down"] = round(down)
    return data

@app.route("/api/metrics")
def metrics():
    return jsonify(datos_metricas())

def agrupar_procesos():
    grupos = {}
    for p in psutil.process_iter(["name", "memory_info"]):
        try:
            nombre = p.info["name"] or "?"
            if nombre.lower() == "system idle process":
                continue
            mi = p.info["memory_info"]
            mem = mi.rss if mi else 0
            cpu = p.cpu_percent(None) / NCPU
        except Exception:
            continue
        g = grupos.setdefault(nombre, dict(nombre=nombre, n=0, cpu=0.0, ram=0))
        g["n"] += 1
        g["cpu"] += cpu
        g["ram"] += mem
    lista = []
    for g in grupos.values():
        lista.append(dict(
            nombre=g["nombre"],
            n=g["n"],
            cpu=round(g["cpu"], 1),
            ram=round(g["ram"] / 1048576),
            protegido=g["nombre"].lower() in PROTEGIDOS,
        ))
    return lista

@app.route("/api/procesos")
def procesos():
    return jsonify(agrupar_procesos())

@app.route("/api/matar", methods=["POST"])
def matar():
    datos = request.get_json(silent=True) or {}
    err = comprobar_pin(datos)
    if err:
        return err
    nombre = str(datos.get("nombre", "")).lower()
    if not nombre or nombre in PROTEGIDOS:
        return jsonify(ok=False, msg="Proceso protegido"), 400
    cerrados = 0
    fallos = 0
    for p in psutil.process_iter(["name"]):
        try:
            if (p.info["name"] or "").lower() == nombre and p.pid != MI_PID:
                p.kill()
                cerrados += 1
        except Exception:
            fallos += 1
    if cerrados:
        registrar("CERRAR_PROCESO", nombre)
        return jsonify(ok=True, msg="Cerrado: " + nombre + " (" + str(cerrados) + ")")
    return jsonify(ok=False, msg="No se pudo cerrar " + nombre + " (permisos)")

@app.route("/api/tecla", methods=["POST"])
def tecla():
    datos = request.get_json(silent=True) or {}
    accion = str(datos.get("accion", ""))
    if accion not in TECLAS:
        return jsonify(ok=False, msg="Accion desconocida"), 400
    try:
        veces = max(1, min(10, int(datos.get("veces", 1))))
        tecla_sistema(accion, veces)
        return jsonify(ok=True, msg="OK")
    except Exception as e:
        return jsonify(ok=False, msg="No se pudo: " + str(e)), 500

@app.route("/api/energia", methods=["POST"])
def energia():
    datos = request.get_json(silent=True) or {}
    accion = str(datos.get("accion", ""))
    if accion == "cancelar":
        habia = PROG["accion"] is not None or CUENTA["timer"] is not None
        registrar("ENERGIA", "cancelar")
        prog_cancelar()
        if habia:
            return jsonify(ok=True, msg="Cancelado")
        if ES_MAC:
            return jsonify(ok=True, msg="No habia nada que cancelar")
        try:
            r = subprocess.run(["shutdown", "/a"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if r.returncode == 0:
                return jsonify(ok=True, msg="Cancelado")
        except Exception:
            pass
        return jsonify(ok=True, msg="No habia nada que cancelar")
    err = comprobar_pin(datos)
    if err:
        return err
    if accion not in ENERGIA:
        return jsonify(ok=False, msg="Accion desconocida"), 400
    args, msg = ENERGIA[accion]
    registrar("ENERGIA", accion)
    if ES_MAC and accion in ("apagar", "reiniciar"):
        # macOS no tiene cuenta atras propia: se espera 20 s aqui y se puede cancelar
        cuenta_lanzar(args, 20)
        return jsonify(ok=True, msg=msg, cuenta=True)
    threading.Timer(0.5, ejecutar, args=(args,)).start()
    return jsonify(ok=True, msg=msg, cuenta=accion in ("apagar", "reiniciar"))

@app.route("/api/cpu_detalle")
def cpu_detalle():
    hilos = 0
    for p in psutil.process_iter(["num_threads"]):
        try:
            hilos += p.info["num_threads"] or 0
        except Exception:
            pass
    f = psutil.cpu_freq()
    freq = round(f.current) if f and f.current else None
    seg = int(time.time() - psutil.boot_time())
    dias, r = divmod(seg, 86400)
    horas, r = divmod(r, 3600)
    datos = [
        ["Procesador", nombre_cpu()],
        ["Nucleos fisicos", str(psutil.cpu_count(logical=False))],
        ["Hilos logicos", str(psutil.cpu_count())],
    ]
    if f and f.max:
        datos.append(["Frecuencia maxima (sistema)", "%d MHz" % round(f.max)])
    datos += [
        ["Procesos", str(len(psutil.pids()))],
        ["Hilos en ejecucion", str(hilos)],
        ["Tiempo encendido", "%d dias, %d h, %d min" % (dias, horas, r // 60)],
    ]
    arbol = lhm_arbol()
    grupos = []
    if arbol:
        grupos = grupos_lhm(arbol, "cpu")
        relojes = [x["num"] for x in sensores_hw(arbol, "cpu")
                   if x["tipo"].startswith("clock") and x["nombre"].lower().startswith(("core", "cpu core"))]
        if relojes:
            freq = round(max(relojes))
    aviso = ""
    if ES_MAC:
        t, w = mac.sensores_cpu()
        if t is not None:
            datos.append(["Temperatura (sensor del Mac)", "%s °C" % n_es(t, 1)])
        if w is not None:
            datos.append(["Consumo de la CPU", "%s W" % n_es(w, 1)])
        total = mac.consumo_total()
        if total is not None:
            datos.append(["Consumo total del Mac", "%s W" % n_es(total, 1)])
        for i, rpm in enumerate(mac.ventiladores()):
            datos.append(["Ventilador %d" % (i + 1), "%d rpm" % rpm])
        if t is None:
            aviso = "Este Mac no deja leer la temperatura de la CPU."
    return jsonify(ok=True, nombre=nombre_cpu(), freq=freq, lhm=bool(arbol), aviso=aviso,
                   por_nucleo=[round(x) for x in psutil.cpu_percent(interval=None, percpu=True)],
                   datos=datos, grupos=grupos)

@app.route("/api/bat_detalle")
def bat_detalle():
    b = bateria_datos()
    if b is None:
        return jsonify(ok=False, msg="Este equipo no tiene bateria.")
    filas = [["Carga", "%d %%" % b["pct"]], ["Estado", b["estado"]]]
    if b["mins"]:
        filas.append(["Tiempo restante", texto_tiempo(b["mins"])])
    salud = []
    ex = mac.bateria() if ES_MAC else None
    if ex:
        if ex["vatios"]:
            filas.append(["Consumo" if not ex["cargando"] else "Entrando", "%s W" % n_es(ex["vatios"], 1)])
        if ex["voltios"]:
            filas.append(["Voltaje", "%s V" % n_es(ex["voltios"], 2)])
        filas.append(["Corriente", "%s A" % n_es(ex["amperios"], 2)])
        if ex["temp"] is not None:
            filas.append(["Temperatura", "%s °C" % n_es(ex["temp"], 1)])
        if ex["salud"] is not None:
            salud.append(["Salud", "%d %%" % ex["salud"],
                          "  revisala: por debajo del 80 %" if ex["salud"] < 80 else "  buen estado"])
        if ex["cap_max"] and ex["cap_diseno"]:
            salud.append(["Capacidad", "%d de %d mAh" % (ex["cap_max"], ex["cap_diseno"])])
        if ex["ciclos"] is not None:
            salud.append(["Ciclos de carga", str(ex["ciclos"]),
                          ("  de %d previstos" % ex["ciclos_diseno"]) if ex.get("ciclos_diseno") else ""])
        if ex["fabricante"]:
            salud.append(["Fabricante", ex["fabricante"]])
    grupos = [dict(titulo="Ahora", filas=filas)]
    if salud:
        grupos.append(dict(titulo="Estado de la bateria", filas=salud))
    return jsonify(ok=True, bat=b, grupos=grupos)

@app.route("/api/gpu_detalle")
def gpu_detalle():
    try:
        d = gpu_detalle_xml()
    except FileNotFoundError:
        if ES_MAC:
            return jsonify(ok=False, msg="Este Mac no tiene una tarjeta NVIDIA: no hay datos de GPU")
        return jsonify(ok=False, msg="No se encuentra nvidia-smi (necesitas una tarjeta NVIDIA con sus drivers)")
    except Exception:
        return jsonify(ok=False, msg="No se pudo leer la GPU")
    arbol = lhm_arbol()
    d["lhm_grupos"] = grupos_lhm(arbol, "gpu", "LHM - ") if arbol else []
    d["lhm"] = bool(arbol)
    d["ok"] = True
    return jsonify(d)

WAKE = {"oye", "ey", "hey", "panel", "venga", "porfa", "vale"}
RELLENO = {"el", "la", "los", "las", "un", "una", "unos", "unas", "mi", "mis", "de", "del", "por", "favor", "ya",
           "ahora", "programa", "programas", "aplicacion", "app", "juego", "proceso", "ventana", "pc", "ordenador",
           "equipo", "puedes", "puedas", "podrias", "quiero", "que", "se", "me", "te", "lo", "y", "a", "al", "en",
           "para", "ese", "esa", "esto"}
OBJ_PC = {"pc", "ordenador", "equipo", "computadora", "computador", "torre", "sistema", "maquina"}
V_CERRAR = {"cierra", "cerrar", "mata", "matar", "termina", "terminar", "finaliza", "finalizar"}
V_ABRIR = {"abre", "abrir", "lanza", "lanzar", "inicia", "iniciar", "arranca", "arrancar", "ejecuta", "ejecutar"}
V_NAV = {"ve", "ir", "muestra", "muestrame", "mostrar", "abre", "abrir", "pon", "cambia", "vamos", "lleva",
         "llevame", "ensename"}
NAVD = {"monitor": "rend", "rendimiento": "rend", "procesos": "proc", "control": "ctrl", "controles": "ctrl",
        "remoto": "rem"}
NUMEROS = {"cinco": 5, "diez": 10, "quince": 15, "veinte": 20, "veinticinco": 25, "treinta": 30, "cuarenta": 40,
           "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100}
STATUSW = {"temperatura", "grados", "uso", "consume", "consumo", "vatios", "watts", "calor", "caliente",
           "ventilador", "cuanto", "cuanta", "como", "esta", "va", "estado", "tiene", "gasta"}
TEXTO_AYUDA = ('Puedes decir: "sube el volumen", "silencia", "pausa la música", "siguiente canción", "abre Steam", '
               '"cierra Chrome", "cómo está la GPU", "qué temperatura tiene la CPU", "qué consume más", '
               '"ver pantalla", "apaga el PC" o "cancela".')

def normalizar(t):
    t = unicodedata.normalize("NFD", str(t).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()

def compacto(t):
    return re.sub(r"[^a-z0-9]", "", normalizar(t))

def n_es(x, dec=0):
    return (("%." + str(dec) + "f") % x).replace(".", ",")

def hablado(n):
    return re.sub(r"\.exe$", "", str(n), flags=re.I)

def mem_txt(mb):
    if mb >= 1024:
        return n_es(mb / 1024, 1) + " gigas"
    return str(int(mb)) + " megas"

def red_txt(v):
    if v >= 1e6:
        return n_es(v / 1e6, 1) + " megas por segundo"
    return n_es(v / 1e3, 0) + " kilobytes por segundo"

def extraer_numero(tk):
    for x in tk:
        if x.isdigit():
            return int(x)
        if x in NUMEROS:
            return NUMEROS[x]
    return None

def lanzadores_visibles():
    ocultos = cargar_ocultos()
    lst = [(k, v[0]) for k, v in LANZADORES.items() if k not in ocultos]
    lst += [(k, v.get("nombre", "?")) for k, v in cargar_custom().items()]
    return lst

def resolver_lanzador(objetivo):
    o = compacto(objetivo)
    if len(o) < 2:
        return None
    cands = [(k, n, compacto(n)) for k, n in lanzadores_visibles()]
    for k, n, c in cands:
        if c == o:
            return k, n
    for k, n, c in cands:
        if len(c) >= 3 and (c.startswith(o) or o.startswith(c)):
            return k, n
    for k, n, c in cands:
        if o in c:
            return k, n
    return None

def resolver_procesos(objetivo):
    o = compacto(objetivo)
    if len(o) < 3:
        return None, []
    nombres = {}
    for p in psutil.process_iter(["name"]):
        try:
            n = p.info["name"] or ""
        except Exception:
            continue
        if n and n.lower() != "system idle process":
            nombres[n.lower()] = n
    libres, prot = [], []
    for baja, n in nombres.items():
        if o in compacto(re.sub(r"\.exe$", "", n, flags=re.I)):
            (prot if baja in PROTEGIDOS else libres).append(n)
    return sorted(libres, key=str.lower), sorted(prot, key=str.lower)

def texto_top():
    agrupar_procesos()
    time.sleep(0.5)
    lista = [x for x in agrupar_procesos() if not x["protegido"]]
    por_ram = sorted(lista, key=lambda x: x["ram"], reverse=True)[:3]
    por_cpu = sorted(lista, key=lambda x: x["cpu"], reverse=True)[:1]
    partes = []
    if por_ram:
        partes.append("Lo que más memoria usa: " + ", ".join(
            "%s con %s" % (hablado(x["nombre"]), mem_txt(x["ram"])) for x in por_ram) + ".")
    if por_cpu and por_cpu[0]["cpu"] >= 3:
        partes.append("El que más CPU gasta es %s, con un %s por ciento." % (
            hablado(por_cpu[0]["nombre"]), n_es(por_cpu[0]["cpu"], 0)))
    else:
        partes.append("Ahora mismo ningún programa gasta mucha CPU.")
    return " ".join(partes)

def texto_resumen(m):
    t = "La CPU está al %s por ciento" % n_es(m["cpu"])
    if m["cpu_temp"] is not None:
        t += " y a %s grados" % n_es(m["cpu_temp"])
    if m.get("gpu_ok"):
        t += ". La GPU está al %s por ciento y a %s grados" % (n_es(m["gpu"]), n_es(m["gpu_temp"]))
    t += ". La memoria RAM está al %s por ciento." % n_es(m["ram"])
    return t

def texto_comp(m, comp, met):
    if comp == "cpu":
        if met == "temp":
            if m["cpu_temp"] is None:
                if ES_MAC:
                    return "En el Mac no puedo leer la temperatura de la CPU."
                return "No puedo leer la temperatura de la CPU. Abre LibreHardwareMonitor como administrador."
            return "La CPU está a %s grados." % n_es(m["cpu_temp"])
        if met == "watts":
            if m["cpu_watts"] is None:
                if ES_MAC:
                    return "En el Mac no puedo leer el consumo de la CPU."
                return "No puedo leer el consumo de la CPU. Abre LibreHardwareMonitor como administrador."
            return "La CPU está gastando %s vatios." % n_es(m["cpu_watts"])
        extra = []
        if m["cpu_temp"] is not None:
            extra.append("a %s grados" % n_es(m["cpu_temp"]))
        if m["cpu_watts"] is not None:
            extra.append("gastando %s vatios" % n_es(m["cpu_watts"]))
        return "La CPU está al %s por ciento%s." % (n_es(m["cpu"]), (", " + " y ".join(extra)) if extra else "")
    if comp in ("gpu", "vram") and not m.get("gpu_ok"):
        return "No hay datos de la tarjeta gráfica en este equipo."
    if comp == "gpu":
        if met == "temp":
            return "La GPU está a %s grados." % n_es(m["gpu_temp"])
        if met == "watts":
            return "La GPU está gastando %s vatios." % n_es(m["gpu_watts"])
        if met == "fan":
            return "El ventilador de la GPU está al %s por ciento." % n_es(m["fan"])
        return "La GPU está al %s por ciento, a %s grados y gastando %s vatios." % (
            n_es(m["gpu"]), n_es(m["gpu_temp"]), n_es(m["gpu_watts"]))
    if comp == "vram":
        return "La memoria de vídeo usa %s gigas de %s." % (n_es(m["vram_used"], 1), n_es(m["vram_total"], 1))
    if comp == "ram":
        return "La memoria RAM está al %s por ciento: %s gigas de %s." % (
            n_es(m["ram"]), n_es(m["ram_used"], 1), n_es(m["ram_total"], 1))
    if comp == "disco":
        return "El disco%s está al %s por ciento." % ("" if ES_MAC else " C", n_es(m["disk"]))
    if comp == "red":
        return "Bajada a %s y subida a %s." % (red_txt(m["net_down"]), red_txt(m["net_up"]))
    return None

def consultar(S):
    if ("mas" in S and S & {"consume", "consumiendo", "gasta", "gastando", "usa", "usando", "come", "pesa", "ocupa"}) \
            or S & {"lento", "lenta", "cuelga", "colgado", "ralentiza", "pesado"}:
        return dict(tipo="hablar", texto=texto_top())
    if S & {"bateria", "baterias", "pila", "autonomia"}:
        b = bateria_datos()
        if b is None:
            return dict(tipo="hablar", texto="Este equipo no tiene batería.")
        t = "La batería está al %d por ciento" % b["pct"]
        if b["cargando"]:
            t += " y se está cargando"
        elif b["enchufado"]:
            t += " y está enchufado"
        elif b["mins"]:
            h, m = divmod(b["mins"], 60)
            t += ". Quedan unas %s" % ((("%d horas y %d minutos" % (h, m)) if h else ("%d minutos" % m)))
        if ES_MAC:
            ex = mac.bateria()
            if ex and ex["salud"] is not None:
                t += ". Su salud es del %d por ciento" % ex["salud"]
        return dict(tipo="hablar", texto=t + ".")
    comp = None
    if S & {"cpu", "procesador"}:
        comp = "cpu"
    elif "vram" in S or ("memoria" in S and S & {"video", "grafica"}):
        comp = "vram"
    elif S & {"gpu", "grafica", "tarjeta"}:
        comp = "gpu"
    elif S & {"ram", "memoria"}:
        comp = "ram"
    elif S & {"disco", "almacenamiento"}:
        comp = "disco"
    elif S & {"internet", "red", "wifi", "descarga", "subida", "velocidad", "conexion"}:
        comp = "red"
    met = None
    if S & {"temperatura", "temperaturas", "grados", "calor", "caliente", "temp"}:
        met = "temp"
    elif S & {"vatios", "watts", "consumo", "consume", "potencia", "gasta", "gastando", "consumiendo"}:
        met = "watts"
    elif S & {"ventilador", "ventiladores", "fan"}:
        met = "fan"
    m = datos_metricas()
    if ES_MAC and met == "fan" and comp in (None, "cpu"):
        v = mac.ventiladores()
        if not v:
            return dict(tipo="hablar", texto="En este Mac no puedo leer los ventiladores.")
        if len(v) == 1:
            return dict(tipo="hablar", texto="El ventilador va a %s revoluciones por minuto." % n_es(v[0]))
        return dict(tipo="hablar", texto="Los ventiladores van a " + " y ".join(n_es(x) for x in v) + " revoluciones por minuto.")
    if comp is None and met == "temp":
        partes = []
        if m["cpu_temp"] is not None:
            partes.append("la CPU a %s grados" % n_es(m["cpu_temp"]))
        if m.get("gpu_ok"):
            partes.append("la GPU a %s grados" % n_es(m["gpu_temp"]))
        if not partes:
            return dict(tipo="hablar", texto="En este equipo no puedo leer las temperaturas.")
        return dict(tipo="hablar", texto="Ahora mismo " + " y ".join(partes) + ".")
    if comp is not None:
        return dict(tipo="hablar", texto=texto_comp(m, comp, met))
    if S & {"estado", "resumen", "situacion"} or ("como" in S and S & (OBJ_PC | {"todo", "va", "anda"})):
        return dict(tipo="hablar", texto=texto_resumen(m))
    return None

SMALL = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
         "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "quince": 15, "veinte": 20, "veinticinco": 25,
         "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60}

def extraer_minutos(tk):
    S = set(tk)
    unidad = None
    if S & {"hora", "horas"}:
        unidad = 60
    if S & {"minuto", "minutos", "min", "mins"}:
        unidad = 1
    if "cuarto" in S and unidad == 60:
        return 15
    if unidad is None:
        return None
    vals = []
    for x in tk:
        if x.isdigit():
            vals.append(int(x))
        elif x in SMALL:
            vals.append(SMALL[x])
    n = vals[0] if vals else None
    if len(vals) >= 2 and vals[0] >= 20 and vals[1] < 10 and unidad == 1:
        n = vals[0] + vals[1]
    if "media" in S and unidad == 60:
        i = tk.index("media")
        if i > 0 and tk[i - 1] == "y":
            mins = (n or 1) * 60 + 30
        else:
            mins = 30 if n is None else n * 60 + 30
    elif n is None:
        return None
    else:
        mins = n * unidad
    return mins if 1 <= mins <= 720 else None

def interpretar(texto):
    t = normalizar(texto)
    tk = [x for x in t.split() if x not in WAKE]
    S = set(tk)
    if not tk:
        return dict(tipo="hablar", texto="No he oído nada. Prueba otra vez.")
    if S & {"cancela", "cancelar", "anula", "aborta"}:
        return dict(tipo="cancelar", texto="Cancelando.")
    if S & {"ayuda", "ayudame", "comandos", "opciones"} or ("puedo" in S and S & {"decir", "hacer", "pedir"}):
        return dict(tipo="hablar", texto=TEXTO_AYUDA)

    # energia
    if S & {"bloquea", "bloquear"}:
        return dict(tipo="energia", accion="bloquear", nombre="Bloquear",
                    texto="Vale, para bloquear el PC confirma en pantalla y escribe tu código.")
    if S & OBJ_PC:
        for palabras, accion, nombre, verbo in (
                ({"apaga", "apagar"}, "apagar", "Apagar", "apagar"),
                ({"reinicia", "reiniciar", "reinicio"}, "reiniciar", "Reiniciar", "reiniciar"),
                ({"suspende", "suspender", "suspension", "duerme", "dormir"}, "suspender", "Suspender", "suspender")):
            if S & palabras:
                mins = extraer_minutos(tk) if accion != "bloquear" else None
                if mins:
                    return dict(tipo="programar", accion=accion, minutos=mins,
                                texto="Vale, programo %s el PC en %d minutos. Confirma en pantalla y escribe tu código." % (verbo, mins))
                return dict(tipo="energia", accion=accion, nombre=nombre,
                            texto="Vale, para %s el PC confirma en pantalla y escribe tu código." % verbo)

    # navegacion
    destino = [NAVD[x] for x in tk if x in NAVD]
    if destino and S & V_NAV:
        return dict(tipo="nav", destino=destino[0], texto="Abriendo la pestaña.")
    if S & {"cpu", "procesador", "gpu", "grafica"}:
        if S & {"detalle", "detalles", "datos", "todo", "completo", "completa"} or (S & V_NAV and not S & STATUSW):
            comp = "cpu" if S & {"cpu", "procesador"} else "gpu"
            return dict(tipo="detalle", comp=comp, texto="Mostrando los datos de la %s." % comp.upper())
    if "pantalla" in S and S & {"ver", "ve", "muestra", "muestrame", "mostrar", "ensename", "abre"}:
        return dict(tipo="pantalla", texto="Mostrando la pantalla del PC.")

    # botones personalizados
    cm = compacto(" ".join(tk))
    for mid, m in cargar_macros().items():
        cn = compacto(m.get("nombre", ""))
        if len(cn) >= 3 and cn in cm and (cm == cn or S & {"activa", "activar", "ejecuta", "ejecutar", "lanza", "pon", "modo", "inicia"}):
            tiene = any(p.get("tipo") == "cerrar" for p in m.get("pasos", []))
            return dict(tipo="macro", id=mid, cerrar=tiene,
                        texto="Ejecutando %s." % m.get("nombre", "") + (" Confirma con tu código." if tiene else ""))

    # cerrar lo que mas gasta
    if S & V_CERRAR and "mas" in S and S & {"gasta", "gastando", "consume", "consumiendo", "usa", "memoria", "ram",
                                            "cpu", "procesador", "pesa", "ocupa"}:
        lista = [x for x in agrupar_procesos() if not x["protegido"]]
        if not lista:
            return dict(tipo="hablar", texto="No veo ningún programa que se pueda cerrar.")
        clave = "cpu" if S & {"cpu", "procesador"} else "ram"
        top = max(lista, key=lambda x: x[clave])
        return dict(tipo="matar", nombres=[top["nombre"]],
                    texto="El que más gasta es %s. Voy a cerrarlo, confirma en pantalla y escribe tu código." % hablado(top["nombre"]))

    # cerrar programas
    for i, x in enumerate(tk):
        if x in V_CERRAR:
            objetivo = " ".join(y for y in tk[i + 1:] if y not in RELLENO)
            if not objetivo:
                return dict(tipo="hablar", texto="¿Qué programa quieres cerrar?")
            libres, prot = resolver_procesos(objetivo)
            if libres is None:
                return dict(tipo="hablar", texto="Dime el nombre completo del programa que quieres cerrar.")
            if not libres and prot:
                return dict(tipo="hablar", texto="%s es un proceso protegido del sistema. No lo cierro." % hablado(prot[0]))
            if not libres:
                return dict(tipo="hablar", texto="No veo ningún programa abierto que se llame %s." % objetivo)
            if len(libres) > 4:
                return dict(tipo="hablar", texto="Hay demasiados programas con ese nombre. Sé más concreto.")
            nombres_h = " y ".join(hablado(n) for n in libres)
            return dict(tipo="matar", nombres=libres,
                        texto="Voy a cerrar %s. Confirma en pantalla y escribe tu código." % nombres_h)

    # abrir programas
    for i, x in enumerate(tk):
        if x in V_ABRIR:
            objetivo = " ".join(y for y in tk[i + 1:] if y not in RELLENO)
            if not objetivo:
                return dict(tipo="hablar", texto="¿Qué programa quieres abrir?")
            if "tareas" in objetivo.split():
                return dict(tipo="comando", id="tareas", texto="Abriendo el administrador de tareas en el PC.")
            r = resolver_lanzador(objetivo)
            if r:
                return dict(tipo="abrir", id=r[0], texto="Abriendo %s." % r[1])
            return dict(tipo="hablar",
                        texto="No tengo %s en tus accesos. Puedes añadirlo con el botón más de la pestaña CONTROL." % objetivo)

    # volumen
    if S & {"volumen", "sonido", "audio", "sube", "subir", "baja", "bajar", "aumenta", "disminuye",
            "silencia", "silenciar", "mute", "mutea", "calla", "callate"}:
        if S & {"silencia", "silenciar", "mute", "mutea", "calla", "callate", "silencio"} \
                or (S & {"sonido", "volumen"} and S & {"quita", "apaga", "apagar", "corta", "anula", "activa"}):
            return dict(tipo="tecla", accion="mute", veces=1, texto="Silenciando.")
        nvl = extraer_numero(tk)
        if "volumen" in S and S & {"cuanto", "cual", "nivel", "tiene", "esta", "hay"} and not S & {"sube", "baja", "pon", "subir", "bajar"}:
            est = vol_operar()
            if est.get("real"):
                return dict(tipo="hablar", texto="El volumen está al %d por ciento%s." % (
                    est["nivel"], " y silenciado" if est["mute"] else ""))
        if nvl is not None and 0 <= nvl <= 100 and (S & {"al", "a", "ciento", "porciento", "porcentaje"}):
            aprox = "" if vol_operar().get("real") else ", aproximado"
            return dict(tipo="volumen", nivel=nvl, texto="Volumen al %d por ciento%s." % (nvl, aprox))
        arriba = S & {"sube", "subir", "aumenta", "aumentar", "alto", "fuerte", "maximo", "mas"}
        abajo = S & {"baja", "bajar", "disminuye", "reduce", "reducir", "bajito", "bajo", "minimo", "menos"}
        n = extraer_numero(tk)
        if "maximo" in S or "minimo" in S:
            veces = 50
        elif S & {"mucho", "bastante", "monton"}:
            veces = 10
        elif S & {"poco", "poquito", "pelin"}:
            veces = 2
        elif n is not None:
            veces = max(1, min(50, int(round(n / 2.0))))
        else:
            veces = 5
        if arriba and not abajo:
            return dict(tipo="tecla", accion="vol_up", veces=veces, texto="Subiendo el volumen.")
        if abajo and not arriba:
            return dict(tipo="tecla", accion="vol_down", veces=veces, texto="Bajando el volumen.")
        return dict(tipo="hablar", texto="¿Quieres que suba o que baje el volumen?")

    # multimedia
    if S & {"pausa", "pausar", "pause", "play", "reproduce", "reproducir", "reanuda", "reanudar", "continua", "continuar"}:
        return dict(tipo="tecla", accion="play", veces=1, texto="Play o pausa.")
    if S & {"siguiente", "salta", "saltar", "next", "proxima", "proximo"}:
        return dict(tipo="tecla", accion="next", veces=1, texto="Siguiente.")
    if S & {"anterior", "previa", "previo", "prev"} or (S & {"atras", "vuelve", "retrocede"} and S & {"cancion", "tema", "pista", "musica"}):
        return dict(tipo="tecla", accion="prev", veces=1, texto="Anterior.")

    # preguntas sobre el PC
    r = consultar(S)
    if r:
        return r
    return dict(tipo="hablar",
                texto='No te he entendido. Prueba con "sube el volumen", "abre Steam" o "cómo está la GPU". Di "ayuda" para ver más.')

@app.route("/api/voz", methods=["POST"])
def voz():
    d = request.get_json(silent=True) or {}
    texto = str(d.get("texto", ""))[:200]
    try:
        r = interpretar(texto)
    except Exception:
        r = dict(tipo="hablar", texto="Algo ha fallado al interpretar la orden.")
    r["ok"] = True
    r["entendido"] = texto
    return jsonify(r)

_ESTATICO = {}

def ip_local():
    try:
        sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sk.connect(("8.8.8.8", 80))
        ip = sk.getsockname()[0]
        sk.close()
        return ip
    except Exception:
        return ""

def resumen_estatico():
    if _ESTATICO:
        return _ESTATICO
    cpu = nombre_cpu()
    gpu = ""
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True,
                                      timeout=3, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        gpu = out.strip().splitlines()[0].strip()
    except Exception:
        gpu = ""
    win = platform.system() + " " + platform.release()
    if ES_MAC:
        win = mac.nombre_sistema()
    try:
        build = int(platform.version().split(".")[-1])
        if platform.system() == "Windows" and build >= 22000:
            win = "Windows 11"
    except Exception:
        pass
    _ESTATICO.update(
        equipo=win, cpu_nombre=cpu, gpu_nombre=gpu,
        nucleos=psutil.cpu_count(logical=False) or 0, hilos=psutil.cpu_count(logical=True) or 0,
        ram_total=round(psutil.virtual_memory().total / 1e9))
    return _ESTATICO

@app.route("/api/resumen")
def resumen():
    d = dict(resumen_estatico())
    try:
        du = psutil.disk_usage(DISCO)
        d["disco_libre"] = round(du.free / 1e9)
        d["disco_total"] = round(du.total / 1e9)
    except Exception:
        d["disco_libre"] = 0
        d["disco_total"] = 0
    d["disco_nombre"] = NOMBRE_DISCO
    d["arranque"] = int(time.time() - psutil.boot_time())
    d["ip"] = ip_local()
    try:
        lista = [x for x in agrupar_procesos() if not x["protegido"]]
        top = sorted(lista, key=lambda x: x["ram"], reverse=True)[:3]
        d["top"] = [dict(nombre=x["nombre"], ram=x["ram"]) for x in top]
    except Exception:
        d["top"] = []
    return jsonify(d)

HIST = deque(maxlen=2160)

def muestrear():
    while True:
        try:
            m = datos_metricas(False)
            HIST.append((time.time(), m["cpu"], m["gpu"], m["gpu_temp"], m["cpu_temp"], m["ram"], m["gpu_watts"]))
        except Exception:
            pass
        time.sleep(10)

def iniciar_muestreo():
    threading.Thread(target=muestrear, daemon=True).start()

def agrupar_serie(vals, n=60):
    if len(vals) <= n:
        return [round(v, 1) for v in vals]
    salida = []
    for i in range(n):
        a = int(i * len(vals) / n)
        b = max(a + 1, int((i + 1) * len(vals) / n))
        trozo = vals[a:b]
        salida.append(round(sum(trozo) / len(trozo), 1))
    return salida

@app.route("/api/historial")
def historial():
    try:
        minutos = max(5, min(360, int(request.args.get("min", "60"))))
    except Exception:
        minutos = 60
    desde = time.time() - minutos * 60
    datos = [x for x in list(HIST) if x[0] >= desde]
    r = dict(ok=True, n=len(datos), cubre=0, cpu=[], gpu=[], gpu_temp=[], ram=[],
             max_gpu_temp=None, max_gpu_temp_h="", max_cpu=None, max_gpu=None)
    if not datos:
        return jsonify(r)
    r["cubre"] = round((datos[-1][0] - datos[0][0]) / 60)
    r["cpu"] = agrupar_serie([x[1] for x in datos])
    r["gpu"] = agrupar_serie([x[2] for x in datos])
    r["gpu_temp"] = agrupar_serie([x[3] for x in datos])
    r["ram"] = agrupar_serie([x[5] for x in datos])
    pico = max(datos, key=lambda x: x[3])
    r["max_gpu_temp"] = pico[3]
    r["max_gpu_temp_h"] = time.strftime("%H:%M", time.localtime(pico[0]))
    r["max_cpu"] = max(x[1] for x in datos)
    r["max_gpu"] = max(x[2] for x in datos)
    return jsonify(r)

def vol_endpoint():
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    dev = AudioUtilities.GetSpeakers()
    if hasattr(dev, "EndpointVolume"):
        return dev.EndpointVolume
    iface = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(iface, POINTER(IAudioEndpointVolume))

def vol_operar(nivel=None, mute=None):
    if ES_MAC:
        return mac.vol_operar(nivel, mute)
    try:
        import comtypes
        comtypes.CoInitialize()
    except Exception:
        return dict(real=False)
    try:
        ep = vol_endpoint()
        if nivel is not None:
            ep.SetMasterVolumeLevelScalar(max(0, min(100, int(nivel))) / 100.0, None)
            if mute is None and int(nivel) > 0:
                ep.SetMute(0, None)
        if mute is not None:
            if mute == "toggle":
                mute = not bool(ep.GetMute())
            ep.SetMute(1 if mute else 0, None)
        return dict(real=True, nivel=int(round(ep.GetMasterVolumeLevelScalar() * 100)), mute=bool(ep.GetMute()))
    except Exception:
        return dict(real=False)
    finally:
        try:
            comtypes.CoUninitialize()
        except Exception:
            pass

@app.route("/api/volumen", methods=["GET", "POST"])
def volumen():
    if request.method == "GET":
        return jsonify(vol_operar())
    d = request.get_json(silent=True) or {}
    nivel = d.get("nivel")
    mute = d.get("mute")
    if nivel is not None:
        try:
            nivel = int(nivel)
        except Exception:
            nivel = None
    if mute not in (None, True, False, "toggle"):
        mute = None
    res = vol_operar(nivel, mute)
    if nivel is not None and not res.get("real"):
        threading.Thread(target=volumen_por_teclas, args=(nivel,), daemon=True).start()
        res = dict(real=False, aprox=True)
    return jsonify(res)

# ================= APAGADO PROGRAMADO =================
PROG = {"accion": None, "t": 0.0, "timer": None}
# cuenta atras de 20 s de apagar/reiniciar en Mac (en Windows la hace "shutdown /t 20")
CUENTA = {"timer": None}

def cuenta_lanzar(args, seg):
    tm = CUENTA.get("timer")
    if tm:
        tm.cancel()

    def fin():
        CUENTA["timer"] = None
        ejecutar(args)

    tm = threading.Timer(seg, fin)
    tm.daemon = True
    tm.start()
    CUENTA["timer"] = tm

def prog_cancelar():
    if CUENTA.get("timer"):
        try:
            CUENTA["timer"].cancel()
        except Exception:
            pass
        CUENTA["timer"] = None
    tm = PROG.get("timer")
    if tm:
        try:
            tm.cancel()
        except Exception:
            pass
    PROG["accion"] = None
    PROG["t"] = 0.0
    PROG["timer"] = None
    if ES_MAC:
        return
    try:
        subprocess.run(["shutdown", "/a"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception:
        pass

def prog_lanzar(args):
    ejecutar(args)
    PROG["accion"] = None
    PROG["t"] = 0.0
    PROG["timer"] = None

@app.route("/api/programar", methods=["POST"])
def programar():
    d = request.get_json(silent=True) or {}
    err = comprobar_pin(d)
    if err:
        return err
    accion = str(d.get("accion", ""))
    if accion not in ("apagar", "reiniciar", "suspender"):
        return jsonify(ok=False, msg="Accion desconocida"), 400
    try:
        minutos = int(d.get("minutos", 0))
    except Exception:
        minutos = 0
    if minutos < 1 or minutos > 720:
        return jsonify(ok=False, msg="Elige entre 1 minuto y 12 horas"), 400
    prog_cancelar()
    seg = minutos * 60
    if accion in ("apagar", "reiniciar") and not ES_MAC:
        marca = "/s" if accion == "apagar" else "/r"
        try:
            r = subprocess.run(["shutdown", marca, "/t", str(seg)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if r.returncode != 0:
                return jsonify(ok=False, msg="Windows no pudo programarlo"), 500
        except Exception:
            return jsonify(ok=False, msg="Windows no pudo programarlo"), 500
    else:
        tm = threading.Timer(seg, prog_lanzar, args=(ENERGIA[accion][0],))
        tm.daemon = True
        tm.start()
        PROG["timer"] = tm
    PROG["accion"] = accion
    PROG["t"] = time.time() + seg
    registrar("PROGRAMAR", "%s en %d min" % (accion, minutos))
    return jsonify(ok=True, msg="Programado: %s en %d min" % (accion, minutos))

@app.route("/api/programado")
def programado():
    if PROG["accion"] and time.time() > PROG["t"] + 120:
        PROG["accion"] = None
        PROG["t"] = 0.0
    if not PROG["accion"]:
        return jsonify(activo=False)
    return jsonify(activo=True, accion=PROG["accion"], restante=max(0, int(PROG["t"] - time.time())))

# ================= PORTAPAPELES =================
def _ps(script, tiempo=10):
    return subprocess.run(["powershell", "-Sta", "-NoProfile", "-NonInteractive", "-Command", "-"],
                          input=script.encode("ascii"), capture_output=True, timeout=tiempo,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

def clip_leer():
    if ES_MAC:
        return mac.clip_leer()
    r = _ps("$t = Get-Clipboard -Raw; if ($t) { [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($t)) }")
    b64 = (r.stdout or b"").decode("ascii", "ignore").strip()
    if not b64:
        return ""
    import base64
    return base64.b64decode(b64).decode("utf-8", "replace")[:20000]

def clip_escribir(texto):
    if ES_MAC:
        return mac.clip_escribir(texto)
    import base64
    b64 = base64.b64encode(texto.encode("utf-8")).decode("ascii")
    r = _ps("Set-Clipboard -Value ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('%s')))" % b64)
    return r.returncode == 0

@app.route("/api/portapapeles", methods=["GET", "POST"])
def portapapeles():
    if not token_valido():
        return sin_token()
    try:
        if request.method == "GET":
            return jsonify(ok=True, texto=clip_leer())
        d = request.get_json(silent=True) or {}
        texto = str(d.get("texto", ""))[:20000]
        if not texto.strip():
            return jsonify(ok=False, msg="No hay nada que enviar")
        if clip_escribir(texto):
            registrar("PORTAPAPELES", "texto enviado al PC (" + str(len(texto)) + " caracteres)")
            return jsonify(ok=True, msg="Copiado en el portapapeles del PC")
        return jsonify(ok=False, msg="No se pudo copiar en el PC")
    except Exception:
        return jsonify(ok=False, msg="Error con el portapapeles del PC")

# ================= MACROS (BOTONES PERSONALIZADOS) =================
ARCHIVO_MAC = os.path.join(DATOS_DIR, "macros.json")

def cargar_macros():
    try:
        with open(ARCHIVO_MAC, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}

def guardar_macros(d):
    with open(ARCHIVO_MAC, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)

def limpiar_pasos(pasos):
    if not isinstance(pasos, list) or not pasos or len(pasos) > 20:
        return None
    validos = {k for k, _ in lanzadores_visibles()}
    out = []
    for p in pasos:
        if not isinstance(p, dict):
            return None
        t = p.get("tipo")
        try:
            if t == "abrir":
                clave = str(p.get("id", ""))
                if clave not in validos:
                    return None
                out.append(dict(tipo="abrir", id=clave))
            elif t == "cerrar":
                n = str(p.get("nombre", "")).strip().lower()[:80]
                if not n or n in PROTEGIDOS or not re.fullmatch(r"[\w .()\-]+", n):
                    return None
                out.append(dict(tipo="cerrar", nombre=n))
            elif t == "volumen":
                n = int(p.get("nivel"))
                if n < 0 or n > 100:
                    return None
                out.append(dict(tipo="volumen", nivel=n))
            elif t == "silencio":
                v = p.get("valor")
                if v not in (True, False, "toggle"):
                    return None
                out.append(dict(tipo="silencio", valor=v))
            elif t == "tecla":
                a = str(p.get("accion", ""))
                if a not in ("play", "next", "prev"):
                    return None
                out.append(dict(tipo="tecla", accion=a))
            elif t == "esperar":
                n = int(p.get("seg"))
                if n < 1 or n > 60:
                    return None
                out.append(dict(tipo="esperar", seg=n))
            else:
                return None
        except Exception:
            return None
    return out

def abrir_programa(clave):
    if clave in LANZADORES:
        if clave in cargar_ocultos():
            return False
        destino = LANZADORES[clave][1]
    else:
        v = cargar_custom().get(clave)
        if not v or not str(v.get("ruta", "")).lower().endswith(EXT_ACCESO):
            return False
        destino = v["ruta"]
    try:
        return abrir_destino(destino)
    except Exception:
        return False

def cerrar_programa(nombre):
    nombre = str(nombre).lower()
    if "." not in nombre and not ES_MAC:
        nombre += ".exe"
    if nombre in PROTEGIDOS:
        return 0
    n = 0
    for p in psutil.process_iter(["name"]):
        try:
            if (p.info["name"] or "").lower() == nombre and p.pid != MI_PID:
                p.kill()
                n += 1
        except Exception:
            pass
    return n

def volumen_por_teclas(n):
    n = max(0, min(100, int(n)))
    if ES_MAC:
        mac.vol_operar(nivel=n)
        return
    pulsar_tecla(TECLAS["vol_down"], 50)
    time.sleep(0.2)
    if n > 0:
        pulsar_tecla(TECLAS["vol_up"], int(round(n / 2.0)))

def fijar_volumen(n):
    if vol_operar(nivel=n).get("real"):
        return
    volumen_por_teclas(n)

def macro_correr(pasos):
    for p in pasos:
        try:
            t = p["tipo"]
            if t == "abrir":
                abrir_programa(p["id"])
            elif t == "cerrar":
                cerrar_programa(p["nombre"])
            elif t == "volumen":
                fijar_volumen(p["nivel"])
            elif t == "silencio":
                est = vol_operar(mute=p["valor"])
                if not est.get("real") and p["valor"] == "toggle" and not ES_MAC:
                    pulsar_tecla(TECLAS["mute"], 1)
            elif t == "tecla":
                tecla_sistema(p["accion"], 1)
            elif t == "esperar":
                time.sleep(p["seg"])
        except Exception:
            pass
        time.sleep(0.3)

@app.route("/api/macros")
def macros_lista():
    lista = []
    for k, m in cargar_macros().items():
        pasos = m.get("pasos", [])
        lista.append(dict(id=k, nombre=m.get("nombre", "?"), pasos=pasos,
                          cerrar=any(p.get("tipo") == "cerrar" for p in pasos)))
    return jsonify(lista)

@app.route("/api/macro_guardar", methods=["POST"])
def macro_guardar():
    d = request.get_json(silent=True) or {}
    err = comprobar_pin(d)
    if err:
        return err
    nombre = str(d.get("nombre", "")).strip()[:30]
    pasos = limpiar_pasos(d.get("pasos"))
    if not nombre or pasos is None:
        return jsonify(ok=False, msg="Pon un nombre y al menos un paso valido"), 400
    macros = cargar_macros()
    mid = str(d.get("id", ""))
    if mid not in macros:
        if len(macros) >= 12:
            return jsonify(ok=False, msg="Maximo 12 botones"), 400
        mid = "m" + secrets.token_hex(3)
    macros[mid] = dict(nombre=nombre, pasos=pasos)
    guardar_macros(macros)
    registrar("MACRO_GUARDAR", nombre)
    return jsonify(ok=True, msg="Guardado: " + nombre, id=mid)

@app.route("/api/macro_borrar", methods=["POST"])
def macro_borrar():
    d = request.get_json(silent=True) or {}
    err = comprobar_pin(d)
    if err:
        return err
    macros = cargar_macros()
    mid = str(d.get("id", ""))
    if mid not in macros:
        return jsonify(ok=False, msg="No existe"), 404
    nombre = macros[mid].get("nombre", "?")
    del macros[mid]
    guardar_macros(macros)
    registrar("MACRO_BORRAR", nombre)
    return jsonify(ok=True, msg="Borrado: " + nombre)

@app.route("/api/macro_ejecutar", methods=["POST"])
def macro_ejecutar():
    d = request.get_json(silent=True) or {}
    macros = cargar_macros()
    m = macros.get(str(d.get("id", "")))
    if not m:
        return jsonify(ok=False, msg="No existe ese boton"), 404
    pasos = m.get("pasos", [])
    if any(p.get("tipo") == "cerrar" for p in pasos):
        err = comprobar_pin(d)
        if err:
            return err
    registrar("MACRO_EJECUTAR", m.get("nombre", "?"))
    threading.Thread(target=macro_correr, args=(pasos,), daemon=True).start()
    return jsonify(ok=True, msg="Ejecutando " + m.get("nombre", "?"))

# ================= ARCHIVOS =================
ARCH_DIR = os.path.join(os.path.expanduser("~"), "PanelPC_Archivos")

def nombre_seguro(n):
    n = os.path.basename(str(n).replace("\\", "/"))
    n = re.sub(r"[^\w .()\-]", "_", n, flags=re.U).strip(" .")
    return n[:120] or "archivo"

def nombre_libre(n):
    base, ext = os.path.splitext(n)
    c = n
    i = 1
    while os.path.exists(os.path.join(ARCH_DIR, c)):
        c = "%s (%d)%s" % (base, i, ext)
        i += 1
    return c

@app.route("/api/archivos")
def archivos():
    if not token_valido():
        return sin_token()
    os.makedirs(ARCH_DIR, exist_ok=True)
    lista = []
    for n in os.listdir(ARCH_DIR):
        p = os.path.join(ARCH_DIR, n)
        if os.path.isfile(p):
            st = os.stat(p)
            lista.append(dict(nombre=n, size=st.st_size, mtime=int(st.st_mtime)))
    lista.sort(key=lambda x: x["mtime"], reverse=True)
    return jsonify(ok=True, archivos=lista[:200], carpeta=ARCH_DIR)

@app.route("/api/subir", methods=["POST"])
def subir():
    if not token_valido():
        return sin_token()
    os.makedirs(ARCH_DIR, exist_ok=True)
    n = 0
    for f in request.files.getlist("archivo"):
        if not f or not f.filename:
            continue
        f.save(os.path.join(ARCH_DIR, nombre_libre(nombre_seguro(f.filename))))
        n += 1
    if not n:
        return jsonify(ok=False, msg="No llego ningun archivo")
    registrar("ARCHIVO_SUBIDO", str(n) + " archivo(s)")
    return jsonify(ok=True, msg="Subidos: %d. Estan en la carpeta PanelPC_Archivos del PC" % n)

@app.route("/api/descargar")
def descargar():
    if not token_valido():
        return sin_token()
    n = request.args.get("nombre", "")
    if not n or n != os.path.basename(n) or not os.path.isfile(os.path.join(ARCH_DIR, n)):
        return jsonify(ok=False, msg="No existe"), 404
    registrar("ARCHIVO_DESCARGADO", n)
    return send_from_directory(ARCH_DIR, n, as_attachment=True)

@app.route("/api/borrar_archivo", methods=["POST"])
def borrar_archivo():
    if not token_valido():
        return sin_token()
    d = request.get_json(silent=True) or {}
    n = str(d.get("nombre", ""))
    p = os.path.join(ARCH_DIR, n)
    if not n or n != os.path.basename(n) or not os.path.isfile(p):
        return jsonify(ok=False, msg="No existe"), 404
    os.remove(p)
    registrar("ARCHIVO_BORRADO", n)
    return jsonify(ok=True, msg="Borrado: " + n)

@app.route("/api/abrir_carpeta", methods=["POST"])
def abrir_carpeta():
    if not token_valido():
        return sin_token()
    try:
        os.makedirs(ARCH_DIR, exist_ok=True)
        if not abrir_destino(ARCH_DIR):
            raise OSError("open")
        return jsonify(ok=True, msg="Carpeta abierta en el PC")
    except Exception:
        return jsonify(ok=False, msg="No se pudo abrir la carpeta")

VERSION_PANEL = "1.9"

def ip_tailscale():
    try:
        for nombre, dirs in psutil.net_if_addrs().items():
            for d in dirs:
                if d.family == socket.AF_INET and d.address.startswith("100."):
                    seg = int(d.address.split(".")[1])
                    if 64 <= seg <= 127:
                        return d.address
    except Exception:
        pass
    return ""

@app.route("/api/info")
def info():
    r = resumen_estatico()
    try:
        activo = int(time.time() - psutil.Process(MI_PID).create_time())
    except Exception:
        activo = 0
    return jsonify(version=VERSION_PANEL, equipo=r.get("equipo", ""), pc=socket.gethostname(), ip=ip_local(),
                   tailscale=ip_tailscale(), python=platform.python_version(), activo=activo,
                   pin=bool(pin_guardado()), macros=len(cargar_macros()), carpeta=ARCH_DIR)

@app.route("/api/sesion", methods=["POST"])
def sesion():
    datos = request.get_json(silent=True) or {}
    err = comprobar_pin(datos)
    if err:
        return err
    try:
        mins = int(datos.get("minutos", 30))
    except Exception:
        mins = 30
    mins = max(5, min(240, mins))
    registrar("ENTRADA", "sesion iniciada (%d min)" % mins)
    return jsonify(ok=True, token=nuevo_token(mins))

@app.route("/api/salir", methods=["POST"])
def salir():
    t = request.headers.get("X-Token", "") or request.args.get("t", "")
    TOKENS.pop(t, None)
    registrar("SALIDA", "sesion cerrada")
    return jsonify(ok=True)

@app.route("/api/raton", methods=["POST"])
def raton_ctl():
    if not token_valido():
        return sin_token()
    registrar_poco("RATON_TECLADO", "controlando el PC con raton o teclado", 120)
    d = request.get_json(silent=True) or {}
    a = str(d.get("accion", ""))
    if ES_MAC:
        return raton_mac(a, d)
    try:
        u = u32()
        if a == "mover":
            dx = max(-300, min(300, int(d.get("dx", 0))))
            dy = max(-300, min(300, int(d.get("dy", 0))))
            u.mouse_event(0x0001, dx, dy, 0, 0)
        elif a == "scroll":
            p = max(-20, min(20, int(d.get("pasos", 0))))
            u.mouse_event(0x0800, 0, 0, p * 120, 0)
        elif a in CLICS:
            abajo, arriba = CLICS[a]
            u.mouse_event(abajo, 0, 0, 0, 0)
            u.mouse_event(arriba, 0, 0, 0, 0)
        elif a == "doble":
            for _ in range(2):
                u.mouse_event(0x0002, 0, 0, 0, 0)
                u.mouse_event(0x0004, 0, 0, 0, 0)
                time.sleep(0.05)
        elif a == "izq_down":
            u.mouse_event(0x0002, 0, 0, 0, 0)
        elif a == "izq_up":
            u.mouse_event(0x0004, 0, 0, 0, 0)
        else:
            return jsonify(ok=False, msg="Accion desconocida"), 400
        return jsonify(ok=True, msg="OK")
    except Exception as e:
        return jsonify(ok=False, msg="No se pudo: " + str(e)), 500

def raton_mac(a, d):
    try:
        # Si macOS ha retirado el permiso, los eventos se pierden sin dar error:
        # el raton "no responde" y no hay pista de por que. Mejor decirlo claro.
        if not mac.accesibilidad_ok():
            return jsonify(ok=False, msg="Falta el permiso de Accesibilidad en el Mac"), 403
        if a == "mover":
            dx = max(-300, min(300, int(d.get("dx", 0))))
            dy = max(-300, min(300, int(d.get("dy", 0))))
            mac.raton_mover(dx, dy)
        elif a == "scroll":
            mac.raton_scroll(max(-20, min(20, int(d.get("pasos", 0)))))
        elif a in CLICS:
            mac.raton_clic(a)
        elif a == "doble":
            mac.raton_clic("izq", 2)
        elif a == "izq_down":
            mac.raton_izq(True)
        elif a == "izq_up":
            mac.raton_izq(False)
        else:
            return jsonify(ok=False, msg="Accion desconocida"), 400
        return jsonify(ok=True, msg="OK")
    except Exception as e:
        return jsonify(ok=False, msg="No se pudo: " + str(e)), 500

@app.route("/api/teclado", methods=["POST"])
def teclado_ctl():
    if not token_valido():
        return sin_token()
    registrar_poco("RATON_TECLADO", "controlando el PC con raton o teclado", 120)
    d = request.get_json(silent=True) or {}
    a = str(d.get("accion", ""))
    if ES_MAC and not mac.accesibilidad_ok():
        return jsonify(ok=False, msg="Falta el permiso de Accesibilidad en el Mac"), 403
    try:
        if a == "texto":
            t = str(d.get("texto", ""))[:300]
            if not t:
                return jsonify(ok=False, msg="Texto vacio"), 400
            escribir_texto(t)
        elif a == "tecla":
            k = str(d.get("tecla", ""))
            if k not in TECLAS_VK:
                return jsonify(ok=False, msg="Tecla desconocida"), 400
            pulsar_vk(TECLAS_VK[k])
        elif a == "combo":
            c = str(d.get("combo", ""))
            if c not in COMBOS:
                return jsonify(ok=False, msg="Combinacion desconocida"), 400
            if ES_MAC:
                mac.combo(c)
            else:
                presionar_combo(COMBOS[c])
        else:
            return jsonify(ok=False, msg="Accion desconocida"), 400
        return jsonify(ok=True, msg="OK")
    except Exception as e:
        return jsonify(ok=False, msg="No se pudo: " + str(e)), 500

def _fotograma_jpeg(ancho, calidad):
    """Un fotograma de la pantalla en JPEG (bytes), con el cursor dibujado."""
    img = None
    if ES_MAC:
        try:
            img = mac.capturar_pantalla()
        except Exception:
            img = None
    if img is None:
        img = ImageGrab.grab()              # Windows (o Mac sin Quartz)
    ancho0 = img.width or 1
    if ancho0 > ancho:
        alto = max(1, int(img.height * ancho / ancho0))
        img = img.resize((ancho, alto), Image.BILINEAR)
    if img.mode != "RGB":
        img = img.convert("RGB")
    try:
        dibujar_cursor(img, img.width / float(ancho0), pos_cursor(ancho0))
    except Exception:
        pass
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=calidad, subsampling=2, optimize=False)
    return buf.getvalue()

@app.route("/api/captura")
def captura():
    if not token_valido():
        return sin_token()
    if ImageGrab is None:
        return jsonify(ok=False, msg="Falta instalar pillow"), 500
    registrar_poco("PANTALLA", "viendo la pantalla del PC", 120)
    try:
        # El movil puede pedir menos ancho y mas compresion si la red va justa.
        try:
            ancho = int(request.args.get("w") or 760)
            calidad = int(request.args.get("q") or 52)
        except (TypeError, ValueError):
            ancho, calidad = 760, 52
        ancho = max(480, min(1400, ancho))
        calidad = max(35, min(80, calidad))
        r = Response(_fotograma_jpeg(ancho, calidad), mimetype="image/jpeg")
        r.headers["Cache-Control"] = "no-store"
        return r
    except Exception:
        return jsonify(ok=False, msg="No se pudo capturar la pantalla"), 500

@app.route("/api/comandos")
def comandos():
    return jsonify([dict(id=k, nombre=v) for k, v in COMANDOS.items()])

@app.route("/api/comando", methods=["POST"])
def comando():
    if not token_valido():
        return sin_token()
    d = request.get_json(silent=True) or {}
    clave = str(d.get("id", ""))
    if clave not in COMANDOS:
        return jsonify(ok=False, msg="Comando no permitido"), 400
    try:
        registrar("COMANDO", clave)
        texto = hacer_comando(clave) or "Hecho"
        return jsonify(ok=True, msg=texto[:1500])
    except Exception:
        return jsonify(ok=False, msg="No se pudo ejecutar"), 500

@app.route("/api/registro")
def registro_ver():
    if not token_valido():
        return sin_token()
    return jsonify(ok=True, items=leer_registro(80))

@app.route("/api/pin_estado")
def pin_estado():
    return jsonify(configurado=pin_guardado() is not None, pide_codigo=not es_local())

@app.route("/api/emparejar")
def emparejar():
    # solo lo puede pedir el propio PC (lo usa PanelPC.exe para mostrarlo)
    if not es_local() or pin_guardado():
        return jsonify(ok=False), 404
    return jsonify(ok=True, codigo=CODIGO_EMPAREJAR)

@app.route("/api/pin_crear", methods=["POST"])
def pin_crear():
    if pin_guardado():
        return jsonify(ok=False, msg="Ya hay un codigo configurado"), 403
    datos = request.get_json(silent=True) or {}
    if not es_local():
        ahora = time.time()
        if ahora < FALLOS_COD["hasta"]:
            return jsonify(ok=False, msg="Demasiados intentos. Espera " + str(int(FALLOS_COD["hasta"] - ahora) + 1) + " s"), 403
        if not hmac.compare_digest(str(datos.get("codigo", "")).strip(), CODIGO_EMPAREJAR):
            FALLOS_COD["n"] += 1
            registrar("EMPAREJAR_FALLIDO", "intento " + str(FALLOS_COD["n"]) + " de 5")
            if FALLOS_COD["n"] >= 5:
                FALLOS_COD["n"] = 0
                FALLOS_COD["hasta"] = ahora + 60
            time.sleep(1)
            return jsonify(ok=False, msg="Codigo de emparejamiento incorrecto. Lo ves en la ventana de PanelPC en el PC."), 403
        FALLOS_COD["n"] = 0
    nuevo = datos.get("pin")
    if not formato_pin_ok(nuevo):
        return jsonify(ok=False, msg="Usa entre 4 y 12 numeros"), 400
    guardar_pin(nuevo)
    registrar("PIN_CREADO", "")
    return jsonify(ok=True, msg="Codigo guardado")

@app.route("/api/pin_cambiar", methods=["POST"])
def pin_cambiar():
    datos = request.get_json(silent=True) or {}
    err = comprobar_pin(datos)
    if err:
        return err
    nuevo = datos.get("nuevo")
    if not formato_pin_ok(nuevo):
        return jsonify(ok=False, msg="Usa entre 4 y 12 numeros"), 400
    guardar_pin(nuevo)
    registrar("PIN_CAMBIADO", "")
    return jsonify(ok=True, msg="Codigo cambiado")

@app.route("/api/lanzadores")
def lanzadores():
    ocultos = cargar_ocultos()
    lista = [dict(id=k, nombre=v[0], custom=False) for k, v in LANZADORES.items() if k not in ocultos]
    for k, v in cargar_custom().items():
        lista.append(dict(id=k, nombre=v.get("nombre", "?"), custom=True))
    return jsonify(lista)

@app.route("/api/instalados")
def instalados():
    res = escanear()
    lista = [dict(id=k, nombre=v[0]) for k, v in res.items()]
    lista.sort(key=lambda x: x["nombre"].lower())
    return jsonify(lista)

@app.route("/api/anadir", methods=["POST"])
def anadir():
    datos = request.get_json(silent=True) or {}
    err = comprobar_pin(datos)
    if err:
        return err
    ident = str(datos.get("id", ""))
    res = escanear()
    if ident not in res:
        return jsonify(ok=False, msg="Programa no encontrado"), 400
    nombre, ruta = res[ident]
    custom = cargar_custom()
    clave = "c_" + ident
    if clave in custom:
        return jsonify(ok=False, msg=nombre + " ya esta anadido")
    custom[clave] = dict(nombre=nombre, ruta=ruta)
    guardar_custom(custom)
    return jsonify(ok=True, msg="Anadido: " + nombre)

@app.route("/api/quitar", methods=["POST"])
def quitar():
    datos = request.get_json(silent=True) or {}
    err = comprobar_pin(datos)
    if err:
        return err
    clave = str(datos.get("id", ""))
    custom = cargar_custom()
    if clave in custom:
        nombre = custom[clave].get("nombre", "?")
        del custom[clave]
        guardar_custom(custom)
        return jsonify(ok=True, msg="Quitado: " + nombre)
    if clave in LANZADORES:
        ocultos = cargar_ocultos()
        if clave not in ocultos:
            ocultos.append(clave)
            guardar_ocultos(ocultos)
        return jsonify(ok=True, msg="Quitado: " + LANZADORES[clave][0])
    return jsonify(ok=False, msg="No existe"), 400

@app.route("/api/restaurar", methods=["POST"])
def restaurar():
    datos = request.get_json(silent=True) or {}
    err = comprobar_pin(datos)
    if err:
        return err
    guardar_ocultos([])
    return jsonify(ok=True, msg="Accesos originales restaurados")

@app.route("/api/abrir", methods=["POST"])
def abrir():
    datos = request.get_json(silent=True) or {}
    clave = str(datos.get("id", ""))
    if clave in LANZADORES:
        if clave in cargar_ocultos():
            return jsonify(ok=False, msg="Programa no permitido"), 400
        nombre, destino = LANZADORES[clave]
    else:
        v = cargar_custom().get(clave)
        if not v or not str(v.get("ruta", "")).lower().endswith(EXT_ACCESO):
            return jsonify(ok=False, msg="Programa no permitido"), 400
        nombre, destino = v.get("nombre", "?"), v["ruta"]
    try:
        if not abrir_destino(destino):
            raise OSError("open")
        registrar("ABRIR_PROGRAMA", nombre)
        return jsonify(ok=True, msg="Abriendo " + nombre)
    except Exception:
        return jsonify(ok=False, msg="No se pudo abrir " + nombre + " (esta instalado?)")

def puerto_libre(puerto):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # Sin esto, un socket en TIME_WAIT (de un reinicio reciente) da un falso
        # "puerto ocupado" y el panel se niega a arrancar.
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", puerto))
        return True
    except OSError:
        return False
    finally:
        s.close()

def avisos_mac(puerto):
    acc, pant = mac.permisos(pedir=True)
    print("=" * 56)
    print("  Panel PC para Mac " + VERSION_PANEL + "  (puerto " + str(puerto) + ")")
    print("  Datos en: " + DATOS_DIR)
    if acc is False:
        print("  FALTA PERMISO: Accesibilidad (raton y teclado).")
        print("  Ajustes del Sistema > Privacidad y seguridad > Accesibilidad")
    if pant is False:
        print("  FALTA PERMISO: Grabacion de pantalla (ver la pantalla).")
        print("  Ajustes del Sistema > Privacidad y seguridad > Grabacion de pantalla")
    if acc is False or pant is False:
        print("  Activa la app desde la que lo abres (Terminal) y vuelve a abrir el panel.")
    print("=" * 56, flush=True)

def arrancar():
    try:
        puerto = int(os.environ.get("PANELPC_PUERTO") or 5000)
    except Exception:
        puerto = 5000
    if ES_MAC:
        avisos_mac(puerto)
        if not puerto_libre(puerto):
            print("")
            print("  ERROR: el puerto " + str(puerto) + " ya esta en uso.")
            print("  En macOS lo suele ocupar el 'Receptor AirPlay'. Desactivalo en:")
            print("  Ajustes del Sistema > General > AirDrop y Handoff > Receptor AirPlay")
            print("  (o cierra la otra copia del panel) y vuelve a abrirlo.", flush=True)
            sys.exit(1)
    registrar("PANEL_INICIADO", "version " + VERSION_PANEL)
    if not pin_guardado():
        print("=" * 56)
        print("  CODIGO DE EMPAREJAMIENTO: " + CODIGO_EMPAREJAR)
        print("  Escribelo en la app del movil al crear tu codigo de seguridad.")
        print("=" * 56, flush=True)
    iniciar_muestreo()
    app.run(host="0.0.0.0", port=puerto)


if __name__ == "__main__":
    arrancar()
