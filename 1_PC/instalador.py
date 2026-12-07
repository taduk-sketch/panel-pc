# Instalador de un solo archivo del Panel PC (se compila a PanelPC_Instalador.exe).
# Lleva dentro PanelPC.exe, asi que no hace falta tener Python ni nada instalado.
#
# Hace, con un doble clic:
#   1. copia el programa a %LOCALAPPDATA%\Programs\PanelPC
#   2. instala Tailscale si falta y abre el cortafuegos SOLO para Tailscale
#      (un unico aviso de administrador de Windows)
#   3. crea accesos directos (escritorio y menu Inicio, con "Desinstalar Panel PC")
#      y lo registra en Configuracion > Aplicaciones
#   4. ofrece arrancar con Windows
#   5. lo arranca y muestra la comprobacion, la direccion y el codigo de emparejamiento
# Si ya esta instalado, ofrece actualizar o desinstalar todo.

import os
import sys
import shutil
import subprocess
import time

import comun
from comun import (DESTINO, EXE_DESTINO, DATOS, VERSION,
                   mensaje, mensaje3, ejecutar, es_admin, parar_programa,
                   autoinicio_poner, registrar_desinstalador, crear_accesos,
                   script_instalar, elevar, guardar_config, leer_config)


def recurso(nombre):
    """Ruta de un archivo que va dentro del instalador."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nombre)


def paso(n, total, texto):
    print("[%d/%d] %s" % (n, total, texto), flush=True)


def copiar_programa(origen, destino):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    for _ in range(5):
        try:
            shutil.copy2(origen, destino)
            break
        except PermissionError:
            time.sleep(1)  # el programa anterior aun se esta cerrando
    return os.path.exists(destino) and os.path.getsize(destino) == os.path.getsize(origen)


def lanzar_tailscale():
    for c in (r"C:\Program Files\Tailscale\tailscale-ipn.exe", comun.TS_EXE):
        if os.path.exists(c):
            try:
                os.startfile(c)
                return True
            except Exception:
                pass
    return False


def instalar():
    total = 6
    fallos = []

    paso(1, total, "Cerrando el panel si estaba en marcha...")
    parar_programa()

    paso(2, total, "Copiando Panel PC...")
    if not copiar_programa(recurso("PanelPC.exe"), EXE_DESTINO):
        mensaje("Panel PC", "No he podido copiar el programa a:\n" + DESTINO)
        return 1

    paso(3, total, "Tailscale y cortafuegos (Windows pedira permiso de administrador)...")
    res = elevar(script_instalar(EXE_DESTINO))
    if res is None:
        fallos.append("No se ha podido pedir el permiso de administrador: Tailscale y el cortafuegos no se han configurado.")
        fallos.append("Motivo que da Windows: " + (comun.ULTIMO_ERROR or "(ninguno)"))
    # lo que cuenta es como ha quedado el PC, no lo que diga el script
    tailscale_ok = comun.tailscale_instalado()
    if not tailscale_ok and res is not None:
        fallos.append("Tailscale no se ha podido instalar solo. Descargalo de https://tailscale.com/download")
    if res is not None and not comun.regla_con_programa(comun.REGLA_FW, EXE_DESTINO):
        fallos.append("No se pudo crear la regla del cortafuegos.")

    paso(4, total, "Accesos directos...")
    try:
        crear_accesos(EXE_DESTINO)
        registrar_desinstalador(EXE_DESTINO)
    except Exception:
        fallos.append("No se pudieron crear los accesos directos.")

    paso(5, total, "Arranque automatico...")
    cfg = leer_config()
    cfg["autoinicio_preguntado"] = True
    guardar_config(cfg)
    if mensaje("Panel PC",
               "Quieres que el panel arranque solo cuando enciendas el PC?",
               preguntar=True):
        autoinicio_poner(True, EXE_DESTINO)
    else:
        autoinicio_poner(False)

    paso(6, total, "Arrancando el panel...")
    if tailscale_ok:
        lanzar_tailscale()
        mensaje("Panel PC",
                "Ahora abre Tailscale (icono junto al reloj) e inicia sesion con la MISMA cuenta que usas en el movil.\n\n"
                "Cuando lo hayas hecho, pulsa Aceptar.")
    subprocess.Popen([EXE_DESTINO], close_fds=True, cwd=DESTINO)

    if fallos:
        print("")
        print("AVISOS:")
        for f in fallos:
            print("  - " + f)
        print("")
        input("Pulsa Enter para cerrar...")
    return 0


def main():
    if es_admin():
        # Pasa con la cuenta "Administrador" integrada o con el control de cuentas (UAC) apagado:
        # ahi todo se abre como administrador y no hay forma de evitarlo. Se avisa y se deja elegir.
        if not mensaje("Panel PC",
                       "Windows ha abierto este instalador con permisos de administrador "
                       "(esta cuenta es Administrador, o el control de cuentas esta desactivado).\n\n"
                       "Se puede instalar igualmente, pero el panel funcionara con permisos de "
                       "administrador: es menos seguro, porque quien entre al panel tendria control total del PC.\n\n"
                       "Lo ideal es instalarlo desde una cuenta de Windows normal.\n\n"
                       "Continuar de todos modos?", preguntar=True, por_defecto_no=True):
            return 1

    if os.path.exists(EXE_DESTINO):
        r = mensaje3("Panel PC " + VERSION,
                     "Panel PC ya esta instalado en este ordenador.\n\n"
                     "   Si           ->  Actualizar o reparar\n"
                     "   No           ->  DESINSTALAR todo\n"
                     "   Cancelar  ->  Salir")
        if r == "cancelar":
            return 0
        if r == "no":
            subprocess.Popen([EXE_DESTINO, "--desinstalar"], close_fds=True)
            return 0
    else:
        if not mensaje("Instalar Panel PC " + VERSION,
                       "Vas a instalar Panel PC en este ordenador.\n\n"
                       "Se hara:\n"
                       "  - copiar el programa (sin administrador)\n"
                       "  - instalar Tailscale si falta, y abrir el cortafuegos solo para Tailscale "
                       "(Windows pedira permiso una vez)\n"
                       "  - crear accesos directos\n\n"
                       "Para quitarlo todo mas adelante: menu Inicio > Desinstalar Panel PC.\n\n"
                       "Continuar?", preguntar=True):
            return 0
    try:
        return instalar()
    except Exception as e:
        mensaje("Panel PC", "Algo ha fallado:\n\n" + str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
