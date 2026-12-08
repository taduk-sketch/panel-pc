# Lanzador del HocicoOS. Se compila a PanelPC.exe (ver Crear_INSTALADOR.bat).
#
#   PanelPC.exe                 arranca el panel si no esta; si ya esta, lo comprueba
#   PanelPC.exe --silencioso    igual pero sin ventanas (para el arranque con Windows)
#   PanelPC.exe --abrir        abre el panel en su ventana (como en el movil)
#   PanelPC.exe --conectar     elige a que ordenador se conecta esa ventana
#   PanelPC.exe --parar         para el panel
#   PanelPC.exe --desinstalar   quita HocicoOS del ordenador (pide confirmacion)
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
import webbrowser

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


def abrir_vincular():
    """Abre en el navegador la pagina local con el codigo QR para vincular el movil."""
    try:
        if webbrowser.open("http://127.0.0.1:%d/vincular" % PUERTO, new=2):
            return 0
    except Exception:
        pass
    mensaje("HocicoOS", "Abre esta direccion en el navegador de este PC para ver el codigo QR:\n"
            "http://127.0.0.1:%d/vincular" % PUERTO)
    return 1


def _navegador_app():
    """Edge o Chrome, que pueden abrir una pagina como ventana de aplicacion."""
    bases = [os.environ.get(v, "") for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
        for b in bases:
            if b and os.path.isfile(os.path.join(b, rel)):
                return os.path.join(b, rel)
    return None


def direccion_ventana():
    """Direccion del panel que abre la ventana: este PC u otro ordenador guardado."""
    d = (leer_config().get("ventana_direccion") or "").strip()
    if not d:
        return "http://127.0.0.1:%d" % PUERTO
    if not d.startswith(("http://", "https://")):
        d = "http://" + d
    if d.count(":") < 2:
        d += ":5000"
    return d.rstrip("/")


def pedir_direccion():
    """Pregunta a que ordenador conectar la ventana (vacio = este PC)."""
    actual = (leer_config().get("ventana_direccion") or "").replace("'", "")
    ps = ("Add-Type -AssemblyName Microsoft.VisualBasic; "
          "[Microsoft.VisualBasic.Interaction]::InputBox('Direccion del ordenador con HocicoOS "
          "(la de Tailscale, por ejemplo 100.64.0.7:5000). Dejalo vacio para usar este PC.', "
          "'HocicoOS - conectar a otro ordenador', '%s')" % actual)
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=600,
                           creationflags=SIN_VENTANA)
        texto = r.stdout.decode("utf-8", "replace").strip()
    except Exception:
        return 1
    import re
    if texto and not re.fullmatch(r"(https?://)?[A-Za-z0-9.\-]+(:\d{1,5})?/?", texto):
        mensaje("HocicoOS", "Direccion no valida.")
        return 1
    c = leer_config()
    c["ventana_direccion"] = texto
    guardar_config(c)
    return abrir_panel_local()


def abrir_panel_local():
    """Abre el panel en su propia ventana, con el aspecto del movil (si no se puede, en el navegador)."""
    os.makedirs(DATOS, exist_ok=True)
    url = direccion_ventana()
    if url.startswith("http://127.0.0.1") and estado_servidor() is None:
        lanzar_servidor()
        if esperar_servidor() is None:
            mensaje("HocicoOS - no arranca",
                    "No he podido iniciar el panel.\n\n"
                    "Mira el archivo servidor.log en:\n" + DATOS)
            return 1
    nav = _navegador_app()
    if nav:
        try:
            perfil = os.path.join(DATOS, "ventana")
            subprocess.Popen([nav, "--app=" + url, "--window-size=440,900", "--user-data-dir=" + perfil,
                              "--no-first-run", "--no-default-browser-check"], close_fds=True)
            return 0
        except Exception:
            pass
    try:
        if webbrowser.open(url, new=2):
            return 0
    except Exception:
        pass
    mensaje("HocicoOS",
            "No he podido abrir el navegador.\n\n"
            "Escribe esta dirección en el navegador:\n" + url)
    return 1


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
                mensaje("HocicoOS - no arranca",
                        "No he podido arrancar el panel.\n\n"
                        "Mira el archivo servidor.log en:\n" + DATOS + "\n\n"
                        "Si Windows pregunto por el cortafuegos, vuelve a abrir "
                        "PanelPC y pulsa Permitir acceso.")
            return 1
    if silencioso:
        return 0

    lineas, avisos, ip = revisar()
    cabecera = "HocicoOS ya estaba funcionando." if ya_estaba else "HocicoOS arrancado."
    texto = cabecera + "\n\n" + "\n".join(lineas)
    if ip:
        texto += "\n\nDireccion para la app del movil:\n    " + ip
        estado = estado_servidor()
        if estado and not estado.get("configurado"):
            texto += ("\n\nSIGUIENTE, EN EL MOVIL:\n"
                      "1. Instala/abre Tailscale e inicia sesion con la misma cuenta.\n"
                      "2. Instala HocicoOS y escanea con la camara el codigo QR que te voy a mostrar\n"
                      "   (o escribe la direccion de arriba y el codigo de emparejamiento).\n"
                      "3. Crea tu PIN.")
        else:
            texto += "\n\nEn el movil, abre HocicoOS y escribe la direccion de arriba."
    else:
        texto += ("\n\nPara conectar el movil, abre Tailscale e inicia sesion con la misma cuenta. "
                  "Cuando aparezca conectado, vuelve a abrir HocicoOS para ver la direccion.")
    titulo = "HocicoOS - revisa esto" if avisos else "HocicoOS - todo correcto"

    if ya_estaba:
        texto += ("\n\nHocicoOS sigue funcionando en segundo plano.\n"
                  "¿Quieres detenerlo ahora?\n\n"
                  "Sí = detenerlo.   No = dejarlo funcionando (recomendado).")
        if mensaje(titulo, texto, preguntar=True, por_defecto_no=True):
            if parar_servidor():
                mensaje("HocicoOS", "Panel parado.")
            else:
                mensaje("HocicoOS", "No he podido pararlo. Si lo arrancaste con Iniciar_Panel, cierra su ventana; si no, cierra PanelPC desde el administrador de tareas.")
            return 0
    elif ip:
        if mensaje(titulo, texto + "\n\n¿Quieres ver ahora el codigo QR para vincular el movil sin escribir nada?",
                   preguntar=True):
            abrir_vincular()
    else:
        mensaje(titulo, texto)

    cfg = leer_config()
    if ruta_exe() and not cfg.get("autoinicio_preguntado") and not autoinicio_activo():
        cfg["autoinicio_preguntado"] = True
        guardar_config(cfg)
        if mensaje("HocicoOS",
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

    texto = ("Se va a QUITAR HocicoOS de este ordenador:\n\n"
             "  - el programa y sus accesos directos\n"
             "  - el arranque automatico con Windows\n"
             "  - las reglas del cortafuegos\n"
             "  - tu configuracion: codigo de seguridad, botones y registro\n\n"
             "Los archivos que recibiste del movil (carpeta PanelPC_Archivos) no se tocan.\n\n"
             "Quieres desinstalarlo todo?")
    if not mensaje("Desinstalar HocicoOS", texto, preguntar=True, por_defecto_no=True):
        return 0
    quitar_ts = mensaje("Desinstalar HocicoOS",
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
        mensaje("HocicoOS", "Desinstalado, pero no he podido quitar:\n\n  - " + "\n  - ".join(fallos))
    else:
        mensaje("HocicoOS", "HocicoOS se ha desinstalado por completo.\n\n"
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
    if "--abrir" in args:
        return abrir_panel_local()
    if "--conectar" in args:
        return pedir_direccion()
    if "--vincular" in args:
        os.makedirs(DATOS, exist_ok=True)
        if estado_servidor() is None:
            lanzar_servidor()
            if esperar_servidor() is None:
                mensaje("HocicoOS - no arranca",
                        "No he podido iniciar el panel.\n\n"
                        "Mira el archivo servidor.log en:\n" + DATOS)
                return 1
        return abrir_vincular()
    if "--desinstalar" in args:
        return desinstalar(args)
    if "--parar" in args:
        estaba = estado_servidor() is not None
        parado = parar_servidor()
        if not silencio:
            if not estaba:
                mensaje("HocicoOS", "El panel no estaba funcionando.")
            elif parado:
                mensaje("HocicoOS", "Panel parado.")
            else:
                mensaje("HocicoOS", "No he podido pararlo. Si lo arrancaste con Iniciar_Panel, cierra su ventana.")
        return 0
    if "--autoinicio" in args:
        autoinicio_poner(True, ruta_exe())
        if not silencio:
            mensaje("HocicoOS", "El panel arrancara solo al encender el PC.")
        return 0
    if "--sin-autoinicio" in args:
        autoinicio_poner(False)
        if not silencio:
            mensaje("HocicoOS", "El panel ya no arrancara solo.")
        return 0
    return principal(args)


if __name__ == "__main__":
    sys.exit(main())
