# Lectura de sensores del Mac (chip SMC) sin permisos de administrador.
# Solo funciona en los Mac con procesador Intel; en los demas devuelve None.
import ctypes
import ctypes.util
import struct
import threading
import time


class _Vers(ctypes.Structure):
    _fields_ = [("major", ctypes.c_uint8), ("minor", ctypes.c_uint8), ("build", ctypes.c_uint8),
                ("reserved", ctypes.c_uint8), ("release", ctypes.c_uint16)]


class _PLimit(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint16), ("length", ctypes.c_uint16), ("cpuPLimit", ctypes.c_uint32),
                ("gpuPLimit", ctypes.c_uint32), ("memPLimit", ctypes.c_uint32)]


class _KeyInfo(ctypes.Structure):
    _fields_ = [("dataSize", ctypes.c_uint32), ("dataType", ctypes.c_uint32), ("dataAttributes", ctypes.c_uint8)]


class _Datos(ctypes.Structure):
    _fields_ = [("key", ctypes.c_uint32), ("vers", _Vers), ("pLimitData", _PLimit), ("keyInfo", _KeyInfo),
                ("result", ctypes.c_uint8), ("status", ctypes.c_uint8), ("data8", ctypes.c_uint8),
                ("data32", ctypes.c_uint32), ("bytes", ctypes.c_uint8 * 32)]


_LEER_INFO = 9
_LEER_BYTES = 5
_ESCRIBIR_BYTES = 6
_CERROJO = threading.Lock()
_ESTADO = {"conexion": None, "fallo": False, "tipos": {}}


def _clave(txt):
    return struct.unpack(">I", txt.encode("ascii"))[0]


def _abrir():
    if _ESTADO["conexion"] is not None or _ESTADO["fallo"]:
        return _ESTADO["conexion"]
    try:
        iokit = ctypes.CDLL(ctypes.util.find_library("IOKit"))
        libc = ctypes.CDLL(ctypes.util.find_library("c"))
        iokit.IOServiceMatching.restype = ctypes.c_void_p
        iokit.IOServiceMatching.argtypes = [ctypes.c_char_p]
        iokit.IOServiceGetMatchingService.restype = ctypes.c_uint32
        iokit.IOServiceGetMatchingService.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
        iokit.IOServiceOpen.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
                                        ctypes.POINTER(ctypes.c_uint32)]
        iokit.IOObjectRelease.argtypes = [ctypes.c_uint32]
        iokit.IOConnectCallStructMethod.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
                                                    ctypes.c_size_t, ctypes.c_void_p,
                                                    ctypes.POINTER(ctypes.c_size_t)]
        servicio = iokit.IOServiceGetMatchingService(0, iokit.IOServiceMatching(b"AppleSMC"))
        if not servicio:
            raise OSError("sin SMC")
        tarea = ctypes.c_uint32.in_dll(libc, "mach_task_self_").value
        con = ctypes.c_uint32(0)
        r = iokit.IOServiceOpen(servicio, tarea, 0, ctypes.byref(con))
        iokit.IOObjectRelease(servicio)
        if r != 0 or not con.value:
            raise OSError("SMC cerrado")
        _ESTADO["iokit"] = iokit
        _ESTADO["conexion"] = con.value
    except Exception:
        _ESTADO["fallo"] = True
    return _ESTADO["conexion"]


def _llamar(entrada):
    salida = _Datos()
    tam = ctypes.c_size_t(ctypes.sizeof(_Datos))
    r = _ESTADO["iokit"].IOConnectCallStructMethod(_ESTADO["conexion"], 2, ctypes.byref(entrada),
                                                   ctypes.sizeof(_Datos), ctypes.byref(salida),
                                                   ctypes.byref(tam))
    if r != 0 or salida.result != 0:
        return None
    return salida


def leer(clave):
    """Valor numerico de una clave del SMC (por ejemplo "TC0P"), o None."""
    with _CERROJO:
        if not _abrir():
            return None
        try:
            info = _ESTADO["tipos"].get(clave)
            if info is None:
                e = _Datos()
                e.key = _clave(clave)
                e.data8 = _LEER_INFO
                s = _llamar(e)
                if s is None or not s.keyInfo.dataSize:
                    _ESTADO["tipos"][clave] = False
                    return None
                info = (s.keyInfo.dataSize, s.keyInfo.dataType)
                _ESTADO["tipos"][clave] = info
            if info is False:
                return None
            tam, tipo = info
            e = _Datos()
            e.key = _clave(clave)
            e.keyInfo.dataSize = tam
            e.data8 = _LEER_BYTES
            s = _llamar(e)
            if s is None:
                return None
            b = bytes(s.bytes[:tam])
            tipo = struct.pack(">I", tipo).decode("ascii", "replace")
            if tipo == "sp78" and tam == 2:
                return struct.unpack(">h", b)[0] / 256.0
            if tipo == "flt " and tam == 4:
                return struct.unpack("<f", b)[0]
            if tipo == "sp96" and tam == 2:
                return struct.unpack(">h", b)[0] / 64.0
            if tipo == "fpe2" and tam == 2:
                return struct.unpack(">H", b)[0] / 4.0
            if tipo in ("ui8 ", "ui16", "ui32") and tam in (1, 2, 4):
                return int.from_bytes(b, "big")
            return None
        except Exception:
            return None


# Sensores de la CPU, del mas fiable al menos (cambian segun el modelo de Mac).
CLAVES_TEMP = ("TCXC", "TC0D", "TC0E", "TC0F", "TC0P", "TC0H", "TCAD")
CLAVES_VATIOS = ("PCPC", "PC0R", "PC0C", "PCTR")
_CACHE = {"t": 0.0, "datos": (None, None)}


def _primera(claves, minimo, maximo):
    for c in claves:
        v = leer(c)
        if v is not None and minimo < v < maximo:
            return v
    return None


def cpu():
    """(temperatura en grados, vatios) de la CPU; None en lo que no se pueda leer."""
    ahora = time.time()
    if ahora - _CACHE["t"] < 2:
        return _CACHE["datos"]
    t = _primera(CLAVES_TEMP, 5, 125)
    w = _primera(CLAVES_VATIOS, 0.1, 400)
    _CACHE["t"], _CACHE["datos"] = ahora, (t, w)
    return _CACHE["datos"]


def consumo_total():
    """Vatios que gasta el Mac entero (clave PSTR), o None."""
    v = leer("PSTR")
    return v if v is not None and 0.1 < v < 1000 else None


def ventiladores():
    """Lista de revoluciones por minuto de cada ventilador."""
    n = leer("FNum")
    res = []
    for i in range(int(n or 0)):
        v = leer("F%dAc" % i)
        if v is not None and v >= 0:
            res.append(round(v))
    return res


def _info(clave):
    """(tamano, tipo en texto) de una clave, o None. Llamar con el cerrojo cogido."""
    info = _ESTADO["tipos"].get(clave)
    if info is None:
        e = _Datos()
        e.key = _clave(clave)
        e.data8 = _LEER_INFO
        s = _llamar(e)
        info = (s.keyInfo.dataSize, s.keyInfo.dataType) if s is not None and s.keyInfo.dataSize else False
        _ESTADO["tipos"][clave] = info
    if not info:
        return None
    return info[0], struct.pack(">I", info[1]).decode("ascii", "replace")


def escribir(clave, valor):
    """Escribe un numero en una clave del SMC. Solo funciona como administrador (root).
    Devuelve True si el SMC lo acepta."""
    with _CERROJO:
        if not _abrir():
            return False
        try:
            info = _info(clave)
            if not info:
                return False
            tam, tipo = info
            if tipo == "flt " and tam == 4:
                b = struct.pack("<f", float(valor))
            elif tipo == "fpe2" and tam == 2:
                b = struct.pack(">H", max(0, min(65535, int(round(float(valor) * 4)))))
            elif tipo in ("ui8 ", "ui16", "ui32", "flag") and tam in (1, 2, 4):
                b = int(valor).to_bytes(tam, "big")
            else:
                return False
            e = _Datos()
            e.key = _clave(clave)
            e.keyInfo.dataSize = tam
            e.data8 = _ESCRIBIR_BYTES
            for i, x in enumerate(b):
                e.bytes[i] = x
            return _llamar(e) is not None
        except Exception:
            return False


def info_ventiladores():
    """Lista de dicts {rpm, min, max} por ventilador."""
    res = []
    for i in range(int(leer("FNum") or 0)):
        ac, mn, mx = leer("F%dAc" % i), leer("F%dMn" % i), leer("F%dMx" % i)
        if ac is None:
            continue
        res.append(dict(rpm=round(ac), min=round(mn) if mn else None, max=round(mx) if mx else None))
    return res


def _modo_forzado(i, forzar):
    """Pone el ventilador i en modo manual (forzar=True) o automatico."""
    if leer("F%dMd" % i) is not None:
        return escribir("F%dMd" % i, 1 if forzar else 0)
    mascara = leer("FS! ")
    if mascara is None:
        return False
    mascara = (mascara | (1 << i)) if forzar else (mascara & ~(1 << i))
    return escribir("FS! ", mascara)


def fijar_ventilador(i, rpm):
    """Fuerza el ventilador i a unas rpm (se recortan entre su minimo y su maximo)."""
    mn, mx = leer("F%dMn" % i), leer("F%dMx" % i)
    if not mx:
        return False
    rpm = max(mn or 0, min(mx, float(rpm)))
    return _modo_forzado(i, True) and escribir("F%dTg" % i, rpm)


def ventiladores_auto():
    """Devuelve todos los ventiladores al control automatico del Mac."""
    ok = True
    for i in range(int(leer("FNum") or 0)):
        ok = _modo_forzado(i, False) and ok
    return ok


if __name__ == "__main__":
    print("Temperatura y vatios CPU:", cpu())
    for c in CLAVES_TEMP + CLAVES_VATIOS:
        print(c, leer(c))
    print("Ventiladores:", ventiladores())
    print("Consumo total:", consumo_total())
