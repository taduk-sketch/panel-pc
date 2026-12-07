# Lanzador del Panel PC. Se compila a PanelPC.exe (ver Crear_INSTALADOR.bat).
#
#   PanelPC.exe                 arranca el panel si no esta; si ya esta, lo comprueba
#   PanelPC.exe --silencioso    igual pero sin ventanas (para el arranque con Windows)
#   PanelPC.exe --parar         para el panel
#   PanelPC.exe --desinstalar   quita Panel PC del ordenador (pide confirmacion)
#   PanelPC.exe --autoinicio / --sin-autoinicio
#   PanelPC.exe --servidor      (interno) es el propio servidor, sin ventana
#
# Los datos (PIN, botones, registro) se guardan en %USERPROFILE%\panel,
# la misma carpeta que usa "py app.py", asi no se pierde nada al cambiar.

import os
import sys
import json
import time
import shutil
import tempfile
import subprocess

from comun import (DATOS, DESTINO, EXE_DESTINO, PUERTO, SIN_VENTANA, GRUPO_NUEVO,
                   REGLA_FW, TS_EXE, VERSION,
                   mensaje, ejecutar, parar_programa,
                   autoinicio_activo, autoinicio_poner, quitar_desinstalador,
                   quitar_accesos, elevar, script_desinstalar, regla_existe,
                   leer_config, guardar_config)

os.environ.setdefault("PANELPC_DATOS", DATOS)   # antes de importar app
URL_ESTADO = "http://127.0.0.1:%d/api/pin_estado" % PUERTO


# ---------------------------------------------------------------- comprobaciones
def estado_servidor(espera=3):
    """Devuelve el JSON de /api/pin_estado si el panel responde, o None."""
    try:
        import urllib.request
        with urllib.request.urlopen(URL_ESTADO, timeout=espera) as r:
            if r.status == 200:
                return json.loads(r.read().decode("utf-8"))
    except Exception:
        pass
    return None


def codigo_emparejar(espera=3):
    """Codigo para crear el primer PIN desde el movil (solo existe si aun no hay PIN)."""
    try:
        import urllib.request
        with urllib.request.urlopen("http://127.0.0.1:%d/api/emparejar" % PUERTO, timeout=espera) as r:
            return json.loads(r.read().decode("utf-8")).get("codigo")
    except Exception:
        return None


def exe_tailscale():
    for c in (TS_EXE, r"C:\Program Files (x86)\Tailscale\tailscale.exe"):
        if os.path.exists(c):
            return c
    return shutil.which("tailscale")


def ip_tailscale():
    ts = exe_tailscale()
    if not ts:
        return None, False
    rc, salida = ejecutar([ts, "ip", "-4"])
    ip = salida.strip().splitlines()[0].strip() if rc == 0 and salida.strip() else None
    return ip, True


def regla_cortafuegos():
    rc, salida = ejecutar(["netsh", "advfirewall", "firewall", "show", "rule",
                           "name=" + REGLA_FW])
    return rc == 0 and REGLA_FW in salida


# ---------------------------------------------------------------- arranque / parada
def ruta_exe():
    if getattr(sys, "frozen", False):
        return sys.executable
    return None


def lanzar_servidor():
    if getattr(sys, "frozen", False):
        cmd = [sys.executable, "--servidor"]
    else:
        cmd = [sys.executable, os.path.abspath(__file__), "--servidor"]
    entorno = dict(os.environ)
    # el .exe de un solo archivo debe extraerse de nuevo para el proceso hijo
    entorno["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    flags = (SIN_VENTANA | GRUPO_NUEVO) if os.name == "nt" else 0
    subprocess.Popen(cmd, env=entorno, cwd=DATOS, close_fds=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, creationflags=flags)


def esperar_servidor(segundos=30):
    limite = time.time() + segundos
    while time.time() < limite:
        e = estado_servidor(2)
        if e is not None:
            return e
        time.sleep(0.5)
    return None


def parar_servidor():
    import psutil
    yo = os.getpid()
    victimas = []
    for p in psutil.process_iter(["pid", "cmdline"]):
        try:
            if p.info["pid"] != yo and "--servidor" in (p.info["cmdline"] or []):
                victimas.append(p)
        except Exception:
            pass
    for p in victimas:
        try:
            p.kill()
        except Exception:
            pass
    psutil.wait_procs(victimas, timeout=5)
    time.sleep(0.5)
    return estado_servidor(2) is None


# ---------------------------------------------------------------- modo servidor
def modo_servidor():
    os.makedirs(DATOS, exist_ok=True)
    os.chdir(DATOS)
    # sin consola: lo que el panel escriba va a un archivo
    try:
        registro = open(os.path.join(DATOS, "servidor.log"), "w", buffering=1,
                        encoding="utf-8", errors="replace")
        sys.stdout = registro
        sys.stderr = registro
    except Exception:
        pass
    if estado_servidor(2) is not None:
        return  # ya hay uno funcionando
    # los programas que el panel lanza (nvidia-smi, etc.) no deben abrir ventanas
    if os.name == "nt":
        original = subprocess.Popen.__init__

        def _init(self, *a, **k):
            k["creationflags"] = k.get("creationflags", 0) | SIN_VENTANA
            original(self, *a, **k)
        subprocess.Popen.__init__ = _init
    import logging
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    import app as panel
    panel.arrancar()


# ---------------------------------------------------------------- modo normal
def revisar():
    """Devuelve (lineas, hay_avisos, direccion) con el estado de todo."""
    lineas = []
    avisos = False
    estado = estado_servidor()
    if estado is None:
        return ["[!] El panel no responde"], True, None
    lineas.append("[OK] Panel funcionando")
    if estado.get("configurado"):
        lineas.append("[OK] Codigo de seguridad creado")
    else:
        cod = codigo_emparejar()
        lineas.append("[!] Aun no hay codigo de seguridad: crealo en la app del movil")
        if cod:
            lineas.append("      Codigo de emparejamiento (la app te lo pedira):  " + cod)
        avisos = True
    ip, instalado = ip_tailscale()
    if ip:
        lineas.append("[OK] Tailscale conectado")
    elif instalado:
        lineas.append("[!] Tailscale no esta conectado: abre Tailscale e inicia sesion")
        avisos = True
    else:
        lineas.append("[!] Tailscale no esta instalado (tailscale.com/download)")
        avisos = True
    if regla_cortafuegos():
        lineas.append("[OK] Cortafuegos: solo Tailscale puede entrar")
    else:
        lineas.append("[!] Falta la regla del cortafuegos (vuelve a ejecutar el instalador)")
        avisos = True
    return lineas, avisos, ip


def principal(args):
    silencioso = "--silencioso" in args
    os.makedirs(DATOS, exist_ok=True)

    ya_estaba = estado_servidor() is not None
    if not ya_estaba:
        lanzar_servidor()
        if esperar_servidor() is None:
            if not silencioso:
                mensaje("Panel PC - no arranca",
                        "No he podido arrancar el panel.\n\n"
                        "Mira el archivo servidor.log en:\n" + DATOS + "\n\n"
                        "Si Windows pregunto por el cortafuegos, vuelve a abrir "
                        "PanelPC y pulsa Permitir acceso.")
            return 1
    if silencioso:
        return 0

    lineas, avisos, ip = revisar()
    cabecera = "Panel PC ya estaba funcionando." if ya_estaba else "Panel PC arrancado."
    texto = cabecera + "\n\n" + "\n".join(lineas)
    if ip:
        texto += "\n\nDireccion para la app del movil:\n    " + ip
    titulo = "Panel PC - revisa esto" if avisos else "Panel PC - todo correcto"

    if ya_estaba:
        texto += "\n\nQuieres PARARLO ahora?  (No lo deja funcionando)"
        if mensaje(titulo, texto, preguntar=True, por_defecto_no=True):
            if parar_servidor():
                mensaje("Panel PC", "Panel parado.")
            else:
                mensaje("Panel PC", "No he podido pararlo. Si lo arrancaste con Iniciar_Panel, cierra su ventana; si no, cierra PanelPC desde el administrador de tareas.")
            return 0
    else:
        mensaje(titulo, texto)

    cfg = leer_config()
    if ruta_exe() and not cfg.get("autoinicio_preguntado") and not autoinicio_activo():
        cfg["autoinicio_preguntado"] = True
        guardar_config(cfg)
        if mensaje("Panel PC",
                   "Quieres que el panel arranque solo cuando enciendas el PC?\n\n"
                   "(Podras cambiarlo ejecutando PanelPC.exe --autoinicio o --sin-autoinicio)",
                   preguntar=True):
            autoinicio_poner(True, ruta_exe())
    return 0


# ---------------------------------------------------------------- desinstalar
def borrar_carpeta(ruta):
    for _ in range(5):
        shutil.rmtree(ruta, ignore_errors=True)
        if not os.path.exists(ruta):
            return True
        time.sleep(1)
    return not os.path.exists(ruta)


def desinstalar(args):
    exe = ruta_exe()
    # Siempre seguimos desde una copia temporal: asi se puede borrar la carpeta del
    # programa y no nos cerramos a nosotros mismos al parar PanelPC.exe.
    if exe and "--desde-temp" not in args:
        copia = os.path.join(tempfile.gettempdir(), "PanelPC_desinstalar_%d.exe" % os.getpid())
        shutil.copy2(exe, copia)
        entorno = dict(os.environ)
        entorno["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
        subprocess.Popen([copia, "--desinstalar", "--desde-temp"], env=entorno, close_fds=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL,
                         creationflags=GRUPO_NUEVO if os.name == "nt" else 0)
        return 0

    texto = ("Se va a QUITAR Panel PC de este ordenador:\n\n"
             "  - el programa y sus accesos directos\n"
             "  - el arranque automatico con Windows\n"
             "  - las reglas del cortafuegos\n"
             "  - tu configuracion: codigo de seguridad, botones y registro\n\n"
             "Los archivos que recibiste del movil (carpeta PanelPC_Archivos) no se tocan.\n\n"
             "Quieres desinstalarlo todo?")
    if not mensaje("Desinstalar Panel PC", texto, preguntar=True, por_defecto_no=True):
        return 0
    quitar_ts = mensaje("Desinstalar Panel PC",
                        "Quieres quitar tambien Tailscale?\n\n"
                        "Dejalo en No si lo usas para otra cosa.",
                        preguntar=True, por_defecto_no=True)

    fallos = []
    parar_programa()
    for paso, funcion in (("arranque automatico", lambda: autoinicio_poner(False)),
                          ("accesos directos", quitar_accesos),
                          ("lista de aplicaciones", quitar_desinstalador)):
        try:
            funcion()
        except Exception:
            fallos.append(paso)
    res = elevar(script_desinstalar(quitar_ts))
    if res is None:
        fallos.append("reglas del cortafuegos (no se dio permiso de administrador)")
    elif regla_existe(REGLA_FW):
        fallos.append("reglas del cortafuegos (siguen puestas; quitalas en Seguridad de Windows)")
    if not borrar_carpeta(DESTINO):
        fallos.append("la carpeta " + DESTINO)
    if not borrar_carpeta(DATOS):
        fallos.append("la carpeta " + DATOS)

    if fallos:
        mensaje("Panel PC", "Desinstalado, pero no he podido quitar:\n\n  - " + "\n  - ".join(fallos))
    else:
        mensaje("Panel PC", "Panel PC se ha desinstalado por completo.\n\n"
                            "Si quieres, borra tambien la app del movil.")
    # la copia temporal se borra a si misma al terminar
    propia = ruta_exe()
    if propia and "--desde-temp" in args and os.name == "nt":
        subprocess.Popen('cmd /c ping 127.0.0.1 -n 4 >nul & del /f /q "%s"' % propia,
                         shell=True, creationflags=SIN_VENTANA)
    return 0


def main():
    args = sys.argv[1:]
    silencio = "--silencioso" in args
    if "--servidor" in args:
        modo_servidor()
        return 0
    if "--desinstalar" in args:
        return desinstalar(args)
    if "--parar" in args:
        estaba = estado_servidor() is not None
        parado = parar_servidor()
        if not silencio:
            if not estaba:
                mensaje("Panel PC", "El panel no estaba funcionando.")
            elif parado:
                mensaje("Panel PC", "Panel parado.")
            else:
                mensaje("Panel PC", "No he podido pararlo. Si lo arrancaste con Iniciar_Panel, cierra su ventana.")
        return 0
    if "--autoinicio" in args:
        autoinicio_poner(True, ruta_exe())
        if not silencio:
            mensaje("Panel PC", "El panel arrancara solo al encender el PC.")
        return 0
    if "--sin-autoinicio" in args:
        autoinicio_poner(False)
        if not silencio:
            mensaje("Panel PC", "El panel ya no arrancara solo.")
        return 0
    return principal(args)


if __name__ == "__main__":
    sys.exit(main())
