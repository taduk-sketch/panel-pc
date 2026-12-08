# HocicoOS para Mac: instalador, lanzador y desinstalador en una sola app ("HocicoOS.app").
# Se compila con Crear_INSTALADOR_Mac.command (PyInstaller) y se reparte dentro de PanelPC_Mac.dmg.
#
# Al abrir "HocicoOS":
#   - si no esta instalado: lo instala (con un clic) y lo deja funcionando
#   - si ya esta instalado: muestra como esta todo, con botones Parar/Arrancar y Desinstalar
#
#   HocicoOS --servidor     (interno) el propio servidor; lo arranca macOS (LaunchAgent)
#   HocicoOS --permisos     (interno) imprime el estado de los permisos en JSON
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

VERSION = "2.1"
NOMBRE = "HocicoOS"
PUERTO = 5000
NOMBRE_APP = "HocicoOS.app"
NOMBRE_APP_ANTERIOR = "Panel PC.app"

CASA = os.path.expanduser("~")
DATOS = os.path.join(CASA, "panel")
ETIQUETA = "es.panelpc.servidor"
PLIST = os.path.join(CASA, "Library", "LaunchAgents", ETIQUETA + ".plist")
CARPETAS_APP = ["/Applications", os.path.join(CASA, "Applications")]
TAILSCALE_APP = "/Applications/Tailscale.app"
URL_TAILSCALE = "macappstore://apps.apple.com/app/id1475387142"
URL_ESTADO = "http://127.0.0.1:%d/api/pin_estado" % PUERTO
RESPALDO_APP = None
RESPALDO_APP_DESTINO = None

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


def elegir(texto, opciones, titulo=None):
    """Lista de macOS para elegir una opcion. Devuelve el texto elegido o None."""
    script = [
        "on run argv",
        "set o to items 3 thru -1 of argv",
        "set r to (choose from list o with title (item 2 of argv) with prompt (item 1 of argv) "
        "OK button name \"Aceptar\" cancel button name \"Cerrar\")",
        "if r is false then return \"\"",
        "return item 1 of r",
        "end run",
    ]
    cmd = ["osascript"]
    for linea in script:
        cmd += ["-e", linea]
    cmd += [texto, titulo or NOMBRE] + list(opciones)
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=3600)
        res = r.stdout.decode("utf-8", "replace").strip()
        return res if r.returncode == 0 and res else None
    except Exception:
        return None


def abrir_ventana_panel():
    """Abre el panel en su propia ventana (como en el movil). Si falla, en el navegador."""
    try:
        import cliente_mac
        return cliente_mac.abrir(PUERTO)
    except Exception:
        abrir("http://127.0.0.1:%d" % PUERTO)
        return 0


def esta_congelado():
    return getattr(sys, "frozen", False)


def bundle_actual():
    """Ruta de "HocicoOS.app" desde la que se esta ejecutando (o None con python)."""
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


def bundles_anteriores():
    return [
        os.path.join(c, NOMBRE_APP_ANTERIOR)
        for c in CARPETAS_APP
        if os.path.isdir(os.path.join(c, NOMBRE_APP_ANTERIOR))
    ]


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
    global RESPALDO_APP, RESPALDO_APP_DESTINO
    if os.path.realpath(origen) == os.path.realpath(destino):
        return True
    padre = os.path.dirname(destino)
    os.makedirs(padre, exist_ok=True)
    temporal = destino + ".instalando-" + str(os.getpid())
    respaldo = destino + ".anterior-" + str(os.getpid())
    shutil.rmtree(temporal, ignore_errors=True)
    if os.path.exists(respaldo):
        shutil.rmtree(respaldo, ignore_errors=True)
    RESPALDO_APP = None
    RESPALDO_APP_DESTINO = destino
    try:
        shutil.copytree(origen, temporal, symlinks=True)
        if not os.path.exists(exe_de(temporal)):
            raise OSError("la copia no contiene la aplicación ejecutable")
        if os.path.exists(destino):
            os.replace(destino, respaldo)
            RESPALDO_APP = respaldo
        try:
            os.replace(temporal, destino)
        except Exception:
            if RESPALDO_APP and not os.path.exists(destino):
                os.replace(RESPALDO_APP, destino)
                RESPALDO_APP = None
                RESPALDO_APP_DESTINO = None
            raise
        return os.path.exists(exe_de(destino))
    except Exception:
        shutil.rmtree(temporal, ignore_errors=True)
        raise


def cerrar_respaldo_app(restaurar=False):
    """Conserva la versión previa hasta que la nueva haya arrancado."""
    global RESPALDO_APP, RESPALDO_APP_DESTINO
    respaldo = RESPALDO_APP
    destino = RESPALDO_APP_DESTINO
    RESPALDO_APP = None
    RESPALDO_APP_DESTINO = None
    if not respaldo or not os.path.exists(respaldo):
        return
    if not destino:
        return
    if restaurar:
        fallida = destino + ".fallida-" + str(os.getpid())
        try:
            if os.path.exists(destino):
                os.replace(destino, fallida)
            os.replace(respaldo, destino)
            shutil.rmtree(fallida, ignore_errors=True)
            return
        except Exception:
            # Si no se puede restaurar, conserva la copia anterior para soporte.
            if os.path.exists(fallida) and not os.path.exists(destino):
                try:
                    os.replace(fallida, destino)
                except Exception:
                    pass
            RESPALDO_APP = respaldo
            return
    shutil.rmtree(respaldo, ignore_errors=True)


def resolver_puerto():
    """El Receptor AirPlay de macOS usa el puerto 5000. Se pide desactivarlo."""
    # Al actualizar, el panel anterior tarda unos segundos en soltar el puerto: se espera.
    for _ in range(30):
        if not puerto_ocupado() or estado_servidor(2) is not None:
            break
        time.sleep(0.5)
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
    """Borra las entradas antiguas de HocicoOS en macOS para que se vuelvan a pedir limpias.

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
        r = dialogo("Para controlar el Mac desde el movil, activa \"HocicoOS\" en:\n\n" +
                    "\n".join(faltan) + "\n\n"
                    "Ajustes del Sistema > Privacidad y seguridad. Si HocicoOS no sale en la lista, "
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
    if est is None:
        pass
    elif est.get("configurado"):
        lineas.append("[OK] Codigo de seguridad creado")
    else:
        lineas.append("[!] Primera configuracion pendiente: crear el PIN en la app del movil")
        cod = codigo_emparejar()
        if cod:
            lineas.append("      Codigo de emparejamiento (lo pedira la app):  " + cod)
    bundle_permiso = bundle_instalado()
    if not bundle_permiso:
        anteriores = bundles_anteriores()
        bundle_permiso = anteriores[0] if anteriores else None
    acc, pant = permisos_ahora(bundle_permiso)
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
        if est is not None and not est.get("configurado"):
            lineas += [
                "",
                "SIGUIENTE, EN EL MOVIL:",
                "1. Instala/abre Tailscale e inicia sesion con la misma cuenta.",
                "2. Abre HocicoOS y escribe la direccion de arriba.",
                "3. Introduce el codigo de emparejamiento y crea tu PIN.",
            ]
        elif est is not None:
            lineas += [
                "",
                "En el movil, abre HocicoOS y escribe la direccion de arriba.",
            ]
    elif tailscale_instalado():
        lineas += [
            "",
            "Cuando Tailscale aparezca conectado, vuelve a abrir HocicoOS para ver la direccion.",
        ]
    else:
        lineas += [
            "",
            "Para conectarlo al movil, instala Tailscale y usa la misma cuenta en ambos dispositivos.",
            "Despues abre HocicoOS otra vez para ver la direccion del Mac.",
        ]
    return "\n".join(lineas)


def instalar(origen):
    fallos = []
    habia_app = bundle_instalado() is not None or bool(bundles_anteriores())
    habia_preferencia = os.path.exists(PLIST)
    auto = agente_autoinicio()
    agente_quitar()

    # Instala siempre con el nombre nuevo; el paquete anterior se retira solo
    # después de comprobar que la nueva versión arrancó y quedó registrada.
    destino = bundle_instalado() or destino_nuevo()
    try:
        if not copiar_app(origen, destino):
            raise OSError("copia incompleta")
    except Exception as e:
        dialogo("No he podido copiar HocicoOS a:\n" + destino + "\n\n" + str(e), aviso=True)
        return 1

    if not (habia_app and habia_preferencia):
        auto = dialogo("¿Quieres que HocicoOS arranque automáticamente al iniciar sesión en tu Mac?\n\n"
                       "Puedes cambiarlo más adelante.", ("No", "Si"), defecto="Si") == "Si"
    agente_escribir(destino, auto)

    if not resolver_puerto():
        fallos.append("El puerto %d esta ocupado (Receptor AirPlay)." % PUERTO)

    if not resolver_permisos(destino):
        fallos.append("Faltan permisos: abre HocicoOS otra vez cuando quieras activarlos.")

    agente_arrancar()
    servidor_arranco = esperar_servidor() is not None
    if not servidor_arranco:
        fallos.append("El panel no ha arrancado. Mira ~/panel/servidor.log")
        if RESPALDO_APP and os.path.exists(RESPALDO_APP):
            agente_quitar()
            cerrar_respaldo_app(restaurar=True)
            agente_arrancar()
            if esperar_servidor() is not None:
                fallos.append("He restaurado automáticamente la versión anterior.")
        elif bundles_anteriores():
            # Una instalación antigua con otro nombre queda intacta si el cambio falla.
            agente_escribir(bundles_anteriores()[0], auto)
            agente_arrancar()
            esperar_servidor()
    else:
        cerrar_respaldo_app()
        for anterior in bundles_anteriores():
            try:
                shutil.rmtree(anterior)
            except Exception:
                pass

    resolver_tailscale()

    texto = resumen("HocicoOS %s instalado." % VERSION)
    if fallos:
        texto += "\n\nAVISOS:\n  - " + "\n  - ".join(fallos)
    texto += ("\n\nPara verlo o quitarlo mas adelante: abre HocicoOS desde Aplicaciones."
              "\n\nPara conectar el movil sin escribir nada, pulsa \"Vincular movil (QR)\" y escanea "
              "el codigo con el boton \"Escanear QR\" de la app (o con la camara del movil).")
    if dialogo(texto, ("Aceptar", "Vincular movil (QR)"), defecto="Vincular movil (QR)") == "Vincular movil (QR)":
        abrir_vincular()
    return 0


def abrir_vincular():
    """Abre en el navegador la pagina local con el QR para vincular el movil."""
    abrir("http://127.0.0.1:%d/vincular" % PUERTO)


def reiniciar_panel():
    agente_quitar()
    agente_arrancar()
    if esperar_servidor(25) is not None:
        dialogo("El panel se ha reiniciado correctamente.")
        return 0
    dialogo("No se pudo reiniciar el panel. Mira ~/panel/servidor.log.", aviso=True)
    return 1


# ---------------------------------------------------------------- desinstalar
def desinstalar():
    texto = ("Se va a QUITAR HocicoOS de este Mac:\n\n"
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
        for nombre_app in (NOMBRE_APP, NOMBRE_APP_ANTERIOR):
            p = os.path.join(c, nombre_app)
            if os.path.exists(p):
                shutil.rmtree(p, ignore_errors=True)
                if os.path.exists(p):
                    fallos.append(p)
    shutil.rmtree(DATOS, ignore_errors=True)
    if os.path.exists(DATOS):
        fallos.append(DATOS)
    for servicio in ("Accessibility", "ScreenCapture", "AppleEvents"):
        ejecutar(["tccutil", "reset", servicio, "es.panelpc.mac"], 10)
    try:
        import refrigeracion
        if os.path.exists(refrigeracion.AYUDANTE) or os.path.exists(refrigeracion.SUDOERS):
            subprocess.run(["osascript", "-e", 'do shell script "%s" with administrator privileges with prompt '
                            '"HocicoOS va a quitar el control de ventiladores."'
                            % refrigeracion.desinstalar_ayudante_mac_guion()], timeout=300)
            if os.path.exists(refrigeracion.AYUDANTE):
                fallos.append(refrigeracion.AYUDANTE)
    except Exception:
        pass

    if fallos:
        dialogo("Desinstalado, pero no he podido quitar:\n\n  - " + "\n  - ".join(fallos), aviso=True)
    else:
        dialogo("HocicoOS se ha desinstalado por completo.\n\n"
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
    return (bundle_instalado() is not None or bool(bundles_anteriores())) and os.path.exists(PLIST)


def menu_principal():
    if estado_servidor(2) is None:
        agente_arrancar()
        esperar_servidor(20)
    funcionando = estado_servidor(2) is not None
    texto = resumen("HocicoOS %s" % VERSION)
    try:
        import refrigeracion
        if os.path.exists(refrigeracion.AYUDANTE):
            texto += "\n\nVentiladores: control activado."
        elif refrigeracion._mac_ventiladores():
            texto += ("\n\nVentiladores: sin activar. Para controlarlos desde el movil pulsa "
                      "\"Más opciones…\" y elige \"Activar control de ventiladores\".")
    except Exception:
        pass
    botones = ["Más opciones…", "Vincular movil (QR)", "Abrir panel"]
    r = dialogo(texto, botones, defecto="Abrir panel")
    if r == "Abrir panel":
        return abrir_ventana_panel()
    if r == "Vincular movil (QR)":
        abrir_vincular()
        return 0
    if r is None:
        return 0
    import refrigeracion
    op_vent = "Activar control de ventiladores" if not os.path.exists(refrigeracion.AYUDANTE) else \
        "Reparar control de ventiladores"
    op_motor = "Parar el panel" if funcionando else "Arrancar el panel"
    op_reiniciar = "Reiniciar el panel"
    opciones = ["Abrir en el navegador", op_reiniciar, op_vent, op_motor, "Desinstalar..."]
    r = elegir("Opciones de HocicoOS\n\n" + texto, opciones)
    if r == "Abrir en el navegador":
        abrir("http://127.0.0.1:%d" % PUERTO)
    elif r == op_reiniciar:
        return reiniciar_panel()
    elif r == op_vent:
        ok, msg = refrigeracion.instalar_ayudante_mac()
        dialogo(msg, aviso=not ok)
    elif r == "Desinstalar...":
        return desinstalar()
    elif r == "Parar el panel":
        agente_quitar()
        dialogo("Panel parado. Para volver a arrancarlo, abre HocicoOS." +
                ("\n\nSe arrancara solo la proxima vez que enciendas el Mac." if agente_autoinicio() else ""))
    elif r == "Arrancar el panel":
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
        dialogo("Este programa es el instalador de la app \"HocicoOS\" para Mac.\n\n"
                "Para usar el panel sin compilarlo, ejecuta Iniciar_Panel_Mac.command.")
        return 0

    if panel_instalado():
        r = dialogo("HocicoOS ya esta instalado en este Mac.\n\n"
                    "Que quieres hacer?", ("Cancelar", "Desinstalar...", "Actualizar o reparar"),
                    defecto="Actualizar o reparar")
        if r == "Desinstalar...":
            return desinstalar()
        if r != "Actualizar o reparar":
            return 0
    else:
        r = dialogo("Vas a instalar HocicoOS %s en este Mac.\n\n"
                    "Se hara:\n"
                    "  - copiar la app a Aplicaciones\n"
                    "  - dejar el panel funcionando en segundo plano\n"
                    "  - pedirte los permisos de macOS para raton, teclado y pantalla\n"
                    "  - comprobar Tailscale (la conexion privada con el movil)\n\n"
                    "Para quitarlo todo mas adelante: abre HocicoOS y pulsa Desinstalar.\n\n"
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
    if "--cliente" in args:
        return abrir_ventana_panel()
    if "--permisos" in args:
        modo_permisos("--pedir" in args)
        return 0
    return principal()


if __name__ == "__main__":
    sys.exit(main())
