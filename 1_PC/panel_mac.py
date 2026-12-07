# Panel PC para Mac: instalador, lanzador y desinstalador en una sola app ("Panel PC.app").
# Se compila con Crear_INSTALADOR_Mac.command (PyInstaller) y se reparte dentro de PanelPC_Mac.dmg.
#
# Al abrir "Panel PC":
#   - si no esta instalado: lo instala (con un clic) y lo deja funcionando
#   - si ya esta instalado: muestra como esta todo, con botones Parar/Arrancar y Desinstalar
#
#   Panel PC --servidor     (interno) el propio servidor; lo arranca macOS (LaunchAgent)
#   Panel PC --permisos     (interno) imprime el estado de los permisos en JSON
#
# Los datos (PIN, botones, registro) se guardan en ~/panel, la misma carpeta que
# usa Iniciar_Panel_Mac.command, asi no se pierde nada al cambiar de uno a otro.

import os
import sys
import json
import time
import shutil
import socket
import plistlib
import subprocess

VERSION = "1.9"
NOMBRE = "Panel PC"
PUERTO = 5000
NOMBRE_APP = "Panel PC.app"

CASA = os.path.expanduser("~")
DATOS = os.path.join(CASA, "panel")
ETIQUETA = "es.panelpc.servidor"
PLIST = os.path.join(CASA, "Library", "LaunchAgents", ETIQUETA + ".plist")
CARPETAS_APP = ["/Applications", os.path.join(CASA, "Applications")]
TAILSCALE_APP = "/Applications/Tailscale.app"
URL_TAILSCALE = "macappstore://apps.apple.com/app/id1475387142"
URL_ESTADO = "http://127.0.0.1:%d/api/pin_estado" % PUERTO

AJUSTES_ACCESIBILIDAD = "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"
AJUSTES_PANTALLA = "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture"
AJUSTES_AIRPLAY = "x-apple.systempreferences:com.apple.AirDrop-Handoff-Settings.extension"


# ---------------------------------------------------------------- utilidades
def ejecutar(cmd, espera=15):
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=espera)
        return r.returncode, (r.stdout or b"").decode("utf-8", "replace")
    except Exception:
        return None, ""


def abrir(cosa):
    ejecutar(["open", cosa])


def dialogo(texto, botones=("Aceptar",), titulo=None, defecto=None, aviso=False):
    """Ventana de macOS. Devuelve el texto del boton pulsado, o None si se cierra."""
    botones = list(botones)
    script = [
        "on run argv",
        "set b to items 3 thru -1 of argv",
        "set d to (display dialog (item 1 of argv) with title (item 2 of argv) buttons b "
        "default button %d with icon %s)" % (
            (botones.index(defecto) + 1) if defecto in botones else len(botones),
            "caution" if aviso else "note"),
        "return button returned of d",
        "end run",
    ]
    cmd = ["osascript"]
    for linea in script:
        cmd += ["-e", linea]
    cmd += [texto, titulo or NOMBRE] + botones
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=3600)
        if r.returncode != 0:
            return None
        return r.stdout.decode("utf-8", "replace").strip()
    except Exception:
        return None


def esta_congelado():
    return getattr(sys, "frozen", False)


def bundle_actual():
    """Ruta de "Panel PC.app" desde la que se esta ejecutando (o None con python)."""
    if not esta_congelado():
        return None
    p = os.path.realpath(sys.executable)
    for _ in range(3):
        p = os.path.dirname(p)
    return p if p.endswith(".app") else None


def bundle_instalado():
    for c in CARPETAS_APP:
        p = os.path.join(c, NOMBRE_APP)
        if os.path.isdir(p):
            return p
    return None


def exe_de(bundle):
    return os.path.join(bundle, "Contents", "MacOS", "PanelPC")


def destino_nuevo():
    for c in CARPETAS_APP:
        try:
            os.makedirs(c, exist_ok=True)
            if os.access(c, os.W_OK):
                return os.path.join(c, NOMBRE_APP)
        except Exception:
            pass
    return os.path.join(CARPETAS_APP[-1], NOMBRE_APP)


# ---------------------------------------------------------------- estado del panel
def estado_servidor(espera=3):
    try:
        import urllib.request
        with urllib.request.urlopen(URL_ESTADO, timeout=espera) as r:
            if r.status == 200:
                return json.loads(r.read().decode("utf-8"))
    except Exception:
        pass
    return None


def codigo_emparejar(espera=3):
    try:
        import urllib.request
        with urllib.request.urlopen("http://127.0.0.1:%d/api/emparejar" % PUERTO, timeout=espera) as r:
            return json.loads(r.read().decode("utf-8")).get("codigo")
    except Exception:
        return None


def esperar_servidor(segundos=30):
    limite = time.time() + segundos
    while time.time() < limite:
        e = estado_servidor(2)
        if e is not None:
            return e
        time.sleep(0.5)
    return None


def puerto_ocupado():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # Un socket en TIME_WAIT no es un puerto ocupado de verdad.
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", PUERTO))
        return False
    except OSError:
        return True
    finally:
        s.close()


def ip_tailscale():
    try:
        import psutil
        for _, dirs in psutil.net_if_addrs().items():
            for d in dirs:
                if d.family == socket.AF_INET and d.address.startswith("100."):
                    if 64 <= int(d.address.split(".")[1]) <= 127:
                        return d.address
    except Exception:
        pass
    return None


def tailscale_instalado():
    return os.path.isdir(TAILSCALE_APP)


# ---------------------------------------------------------------- permisos
def permisos_ahora(bundle=None, pedir=False):
    """Pregunta a un proceso nuevo de la app instalada (macOS guarda el estado al arrancar)."""
    exe = exe_de(bundle) if bundle else None
    if exe and os.path.exists(exe):
        cmd = [exe, "--permisos"] + (["--pedir"] if pedir else [])
    else:
        cmd = [sys.executable, os.path.abspath(__file__), "--permisos"] + (["--pedir"] if pedir else [])
    rc, salida = ejecutar(cmd, 20)
    try:
        d = json.loads(salida.strip().splitlines()[-1])
        return d.get("accesibilidad"), d.get("pantalla")
    except Exception:
        return None, None


def modo_permisos(pedir):
    import sistema_mac
    acc, pant = sistema_mac.permisos(pedir=pedir)
    print(json.dumps({"accesibilidad": acc, "pantalla": pant}), flush=True)


# ---------------------------------------------------------------- arranque con macOS (launchd)
def gui():
    return "gui/%d" % os.getuid()


def agente_escribir(bundle, autoinicio):
    os.makedirs(os.path.dirname(PLIST), exist_ok=True)
    os.makedirs(DATOS, exist_ok=True)
    datos = {
        "Label": ETIQUETA,
        "ProgramArguments": [exe_de(bundle), "--servidor"],
        "RunAtLoad": bool(autoinicio),
        "KeepAlive": {"SuccessfulExit": False},
        "ThrottleInterval": 20,
        "ProcessType": "Interactive",
        "WorkingDirectory": DATOS,
        "StandardOutPath": os.path.join(DATOS, "servidor.log"),
        "StandardErrorPath": os.path.join(DATOS, "servidor.log"),
        "EnvironmentVariables": {"PANELPC_DATOS": DATOS},
    }
    with open(PLIST, "wb") as f:
        plistlib.dump(datos, f)


def agente_autoinicio():
    try:
        with open(PLIST, "rb") as f:
            return bool(plistlib.load(f).get("RunAtLoad"))
    except Exception:
        return False


def agente_cargado():
    rc, _ = ejecutar(["launchctl", "print", gui() + "/" + ETIQUETA], 10)
    return rc == 0


def agente_arrancar():
    if not agente_cargado():
        ejecutar(["launchctl", "bootstrap", gui(), PLIST], 20)
    ejecutar(["launchctl", "kickstart", "-k", gui() + "/" + ETIQUETA], 20)


def agente_quitar():
    ejecutar(["launchctl", "bootout", gui() + "/" + ETIQUETA], 20)
    for _ in range(20):
        if estado_servidor(1) is None:
            break
        time.sleep(0.5)


# ---------------------------------------------------------------- pasos de la instalacion
def copiar_app(origen, destino):
    if os.path.realpath(origen) == os.path.realpath(destino):
        return True
    if os.path.exists(destino):
        shutil.rmtree(destino, ignore_errors=True)
    shutil.copytree(origen, destino, symlinks=True)
    return os.path.exists(exe_de(destino))


def resolver_puerto():
    """El Receptor AirPlay de macOS usa el puerto 5000. Se pide desactivarlo."""
    while puerto_ocupado() and estado_servidor(2) is None:
        r = dialogo("El puerto %d de este Mac esta ocupado.\n\n"
                    "Casi siempre es el \"Receptor AirPlay\" de macOS. Desactivalo en:\n"
                    "Ajustes del Sistema > General > AirDrop y Handoff > Receptor AirPlay\n\n"
                    "Cuando lo hayas desactivado, pulsa Reintentar." % PUERTO,
                    ("Cancelar", "Abrir Ajustes", "Reintentar"), defecto="Abrir Ajustes", aviso=True)
        if r == "Abrir Ajustes":
            abrir(AJUSTES_AIRPLAY)
            dialogo("Desactiva \"Receptor AirPlay\" y pulsa Continuar.", ("Continuar",))
        elif r != "Reintentar":
            return False
    return True


def reiniciar_permisos():
    """Borra las entradas antiguas de Panel PC en macOS para que se vuelvan a pedir limpias.

    Hace falta cuando la app se actualiza y macOS conserva el interruptor encendido pero
    atado a la version anterior: entonces el permiso "esta" pero no funciona.
    """
    for servicio in ("Accessibility", "ScreenCapture"):
        ejecutar(["tccutil", "reset", servicio, "es.panelpc.mac"], 20)


def resolver_permisos(bundle):
    acc, pant = permisos_ahora(bundle, pedir=True)
    intentos = 0
    while not (acc and pant):
        faltan = []
        if not acc:
            faltan.append("  - Accesibilidad (para mover el raton y escribir)")
        if not pant:
            faltan.append("  - Grabacion de pantalla (para ver la pantalla)")
        botones = ("Mas tarde", "Abrir Ajustes", "Comprobar")
        if intentos >= 1:
            botones = ("Mas tarde", "Arreglar", "Comprobar")
        r = dialogo("Para controlar el Mac desde el movil, activa \"Panel PC\" en:\n\n" +
                    "\n".join(faltan) + "\n\n"
                    "Ajustes del Sistema > Privacidad y seguridad. Si Panel PC no sale en la lista, "
                    "pulsa el boton + y eligelo en Aplicaciones.\n\n"
                    "Cuando lo tengas, pulsa Comprobar."
                    + ("\n\nSi el interruptor ya estaba encendido y aun asi falla, pulsa Arreglar: "
                       "borra la entrada antigua para que macOS la vuelva a pedir bien." if intentos >= 1 else ""),
                    botones, defecto="Arreglar" if intentos >= 1 else "Abrir Ajustes")
        if r == "Arreglar":
            reiniciar_permisos()
            acc, pant = permisos_ahora(bundle, pedir=True)
            abrir(AJUSTES_ACCESIBILIDAD if not acc else AJUSTES_PANTALLA)
            intentos += 1
            continue
        if r == "Abrir Ajustes":
            abrir(AJUSTES_ACCESIBILIDAD if not acc else AJUSTES_PANTALLA)
            intentos += 1
            continue
        if r != "Comprobar":
            return False
        acc, pant = permisos_ahora(bundle)
        intentos += 1
    return True


def resolver_tailscale():
    if not tailscale_instalado():
        r = dialogo("Falta Tailscale, la conexion privada entre el movil y el Mac (es gratis).\n\n"
                    "Se abrira la App Store: pulsa Obtener, instalalo y abrelo. Despues inicia sesion "
                    "con la MISMA cuenta que usas en el movil.",
                    ("Mas tarde", "Abrir App Store"), defecto="Abrir App Store")
        if r != "Abrir App Store":
            return
        abrir(URL_TAILSCALE)
        dialogo("Cuando Tailscale este instalado y hayas iniciado sesion, pulsa Continuar.",
                ("Continuar",))
    if tailscale_instalado() and not ip_tailscale():
        abrir(TAILSCALE_APP)
        dialogo("Abre Tailscale (icono de la barra de menus) e inicia sesion con la MISMA cuenta "
                "que usas en el movil.\n\nCuando lo hayas hecho, pulsa Continuar.", ("Continuar",))


def resumen(cabecera):
    lineas = [cabecera, ""]
    est = estado_servidor()
    if est is None:
        lineas.append("[!] El panel no responde (mira ~/panel/servidor.log)")
    else:
        lineas.append("[OK] Panel funcionando")
        if est.get("configurado"):
            lineas.append("[OK] Codigo de seguridad creado")
        else:
            lineas.append("[!] Aun no hay codigo de seguridad: crealo en la app del movil")
            cod = codigo_emparejar()
            if cod:
                lineas.append("      Codigo de emparejamiento:  " + cod)
    acc, pant = permisos_ahora(bundle_instalado())
    lineas.append("[OK] Permisos de raton, teclado y pantalla" if (acc and pant)
                  else "[!] Faltan permisos (Accesibilidad o Grabacion de pantalla)")
    ip = ip_tailscale()
    if ip:
        lineas.append("[OK] Tailscale conectado")
    elif tailscale_instalado():
        lineas.append("[!] Tailscale no esta conectado: abrelo e inicia sesion")
    else:
        lineas.append("[!] Tailscale no esta instalado")
    lineas.append("[OK] Arranca solo al encender el Mac" if agente_autoinicio()
                  else "[--] No arranca solo al encender el Mac")
    if ip:
        lineas += ["", "Direccion para la app del movil:", "    " + ip]
    return "\n".join(lineas)


def instalar(origen):
    fallos = []
    agente_quitar()

    destino = bundle_instalado() or destino_nuevo()
    try:
        if not copiar_app(origen, destino):
            raise OSError("copia incompleta")
    except Exception as e:
        dialogo("No he podido copiar Panel PC a:\n" + destino + "\n\n" + str(e), aviso=True)
        return 1

    auto = dialogo("Quieres que el panel arranque solo cada vez que enciendas el Mac?\n\n"
                   "(Funciona en segundo plano, sin ventanas.)", ("No", "Si"), defecto="Si") == "Si"
    agente_escribir(destino, auto)

    if not resolver_puerto():
        fallos.append("El puerto %d esta ocupado (Receptor AirPlay)." % PUERTO)

    if not resolver_permisos(destino):
        fallos.append("Faltan permisos: abre Panel PC otra vez cuando quieras activarlos.")

    agente_arrancar()
    if esperar_servidor() is None:
        fallos.append("El panel no ha arrancado. Mira ~/panel/servidor.log")

    resolver_tailscale()

    texto = resumen("Panel PC %s instalado." % VERSION)
    if fallos:
        texto += "\n\nAVISOS:\n  - " + "\n  - ".join(fallos)
    texto += ("\n\nPara verlo o quitarlo mas adelante: abre Panel PC desde Aplicaciones.")
    dialogo(texto, ("Aceptar",))
    return 0


# ---------------------------------------------------------------- desinstalar
def desinstalar():
    texto = ("Se va a QUITAR Panel PC de este Mac:\n\n"
             "  - la aplicacion\n"
             "  - el arranque automatico\n"
             "  - tu configuracion: codigo de seguridad, botones y registro (carpeta ~/panel)\n\n"
             "Los archivos recibidos del movil (carpeta PanelPC_Archivos) no se tocan.\n\n"
             "Quieres desinstalarlo todo?")
    if dialogo(texto, ("Cancelar", "Desinstalar"), defecto="Cancelar", aviso=True) != "Desinstalar":
        return 0
    fallos = []
    agente_quitar()
    try:
        if os.path.exists(PLIST):
            os.remove(PLIST)
    except Exception:
        fallos.append(PLIST)
    for c in CARPETAS_APP:
        p = os.path.join(c, NOMBRE_APP)
        if os.path.exists(p):
            shutil.rmtree(p, ignore_errors=True)
            if os.path.exists(p):
                fallos.append(p)
    shutil.rmtree(DATOS, ignore_errors=True)
    if os.path.exists(DATOS):
        fallos.append(DATOS)
    for servicio in ("Accessibility", "ScreenCapture", "AppleEvents"):
        ejecutar(["tccutil", "reset", servicio, "es.panelpc.mac"], 10)

    if fallos:
        dialogo("Desinstalado, pero no he podido quitar:\n\n  - " + "\n  - ".join(fallos), aviso=True)
    else:
        dialogo("Panel PC se ha desinstalado por completo.\n\n"
                "Tailscale no se ha tocado: si no lo usas para nada mas, puedes borrarlo desde Aplicaciones.\n"
                "Si quieres, vuelve a activar el Receptor AirPlay en Ajustes > General > AirDrop y Handoff.")
    return 0


# ---------------------------------------------------------------- modo servidor
def modo_servidor():
    os.environ.setdefault("PANELPC_DATOS", DATOS)
    os.makedirs(DATOS, exist_ok=True)
    os.chdir(DATOS)
    if estado_servidor(2) is not None:
        return 0  # ya hay uno funcionando
    import logging
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    import app as panel
    panel.arrancar()
    return 0


# ---------------------------------------------------------------- abrir la app
def panel_instalado():
    return bundle_instalado() is not None and os.path.exists(PLIST)


def menu_principal():
    if estado_servidor(2) is None:
        agente_arrancar()
        esperar_servidor(20)
    funcionando = estado_servidor(2) is not None
    texto = resumen("Panel PC %s" % VERSION)
    botones = ["Desinstalar...", "Parar" if funcionando else "Arrancar", "Cerrar"]
    r = dialogo(texto, botones, defecto="Cerrar")
    if r == "Desinstalar...":
        return desinstalar()
    if r == "Parar":
        agente_quitar()
        dialogo("Panel parado. Para volver a arrancarlo, abre Panel PC." +
                ("\n\nSe arrancara solo la proxima vez que enciendas el Mac." if agente_autoinicio() else ""))
    elif r == "Arrancar":
        agente_arrancar()
        if esperar_servidor() is None:
            dialogo("No he podido arrancar el panel.\n\nMira ~/panel/servidor.log", aviso=True)
        else:
            return menu_principal()
    return 0


def principal():
    origen = bundle_actual()
    instalado = bundle_instalado()
    desde_instalado = (origen is not None and instalado is not None and
                       os.path.realpath(origen) == os.path.realpath(instalado))

    if panel_instalado() and desde_instalado:
        bundle = instalado
        acc, pant = permisos_ahora(bundle)
        if not (acc and pant):
            if resolver_permisos(bundle):
                agente_arrancar()
        return menu_principal()

    if origen is None:
        dialogo("Este programa es el instalador de la app \"Panel PC\" para Mac.\n\n"
                "Para usar el panel sin compilarlo, ejecuta Iniciar_Panel_Mac.command.")
        return 0

    if panel_instalado():
        r = dialogo("Panel PC ya esta instalado en este Mac.\n\n"
                    "Que quieres hacer?", ("Cancelar", "Desinstalar...", "Actualizar o reparar"),
                    defecto="Actualizar o reparar")
        if r == "Desinstalar...":
            return desinstalar()
        if r != "Actualizar o reparar":
            return 0
    else:
        r = dialogo("Vas a instalar Panel PC %s en este Mac.\n\n"
                    "Se hara:\n"
                    "  - copiar la app a Aplicaciones\n"
                    "  - dejar el panel funcionando en segundo plano\n"
                    "  - pedirte los permisos de macOS para raton, teclado y pantalla\n"
                    "  - comprobar Tailscale (la conexion privada con el movil)\n\n"
                    "Para quitarlo todo mas adelante: abre Panel PC y pulsa Desinstalar.\n\n"
                    "Continuar?" % VERSION, ("Cancelar", "Instalar"), defecto="Instalar")
        if r != "Instalar":
            return 0
    try:
        return instalar(origen)
    except Exception as e:
        dialogo("Algo ha fallado:\n\n" + str(e), aviso=True)
        return 1


def main():
    args = sys.argv[1:]
    if "--servidor" in args:
        return modo_servidor()
    if "--permisos" in args:
        modo_permisos("--pedir" in args)
        return 0
    return principal()


if __name__ == "__main__":
    sys.exit(main())
