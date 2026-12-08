# Instalador de un solo archivo del HocicoOS (se compila a PanelPC_Instalador.exe).
# Lleva dentro PanelPC.exe, asi que no hace falta tener Python ni nada instalado.
#
# Hace, con un doble clic:
#   1. copia el programa a %LOCALAPPDATA%\Programs\PanelPC
#   2. instala Tailscale si falta y abre el cortafuegos SOLO para Tailscale
#      (un unico aviso de administrador de Windows)
#   3. crea accesos directos (escritorio y menu Inicio, con "Desinstalar HocicoOS")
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
    for c in (r"C:\Program Files\Tailscale\tailscale-ipn.exe",
              r"C:\Program Files (x86)\Tailscale\tailscale-ipn.exe",
              comun.TS_EXE,
              r"C:\Program Files (x86)\Tailscale\tailscale.exe"):
        if os.path.exists(c):
            try:
                os.startfile(c)
                return True
            except Exception:
                pass
    return False


def tailscale_conectado():
    for c in (comun.TS_EXE, r"C:\Program Files (x86)\Tailscale\tailscale.exe"):
        if not os.path.exists(c):
            continue
        rc, salida = ejecutar([c, "ip", "-4"], espera=8)
        if rc == 0 and any(x.strip() for x in salida.splitlines()):
            return True
    return False


def instalar():
    total = 6
    fallos = []

    paso(1, total, "Cerrando el panel si estaba en marcha...")
    parar_programa()

    paso(2, total, "Copiando HocicoOS...")
    if not copiar_programa(recurso("PanelPC.exe"), EXE_DESTINO):
        mensaje("HocicoOS", "No he podido copiar el programa a:\n" + DESTINO)
        return 1

    paso(3, total, "Comprobando Tailscale y el cortafuegos...")
    tailscale_ok = comun.tailscale_instalado()
    regla_ok = comun.regla_con_programa(comun.REGLA_FW, EXE_DESTINO)
    res = {}
    if not tailscale_ok or not regla_ok:
        print("    Windows puede pedir permiso de administrador para completar este paso.", flush=True)
        res = elevar(script_instalar(EXE_DESTINO))
        if res is None:
            fallos.append("Windows no dio permiso para configurar Tailscale y el cortafuegos. "
                          "Vuelve a ejecutar el instalador y acepta la ventana de permisos.")
    else:
        print("    Tailscale y el cortafuegos ya están listos; no hace falta permiso de administrador.", flush=True)
    # Lo que cuenta es cómo quedó el PC, no lo que diga el script.
    tailscale_ok = comun.tailscale_instalado()
    if not tailscale_ok and res is not None:
        fallos.append("Tailscale no se instaló automáticamente. Descárgalo de "
                      "https://tailscale.com/download y vuelve a iniciar sesión.")
    if res is not None and not comun.regla_con_programa(comun.REGLA_FW, EXE_DESTINO):
        fallos.append("El cortafuegos no quedó configurado. Vuelve a ejecutar el instalador "
                      "y acepta los permisos de Windows; no abras el puerto 5000 en el router.")

    paso(4, total, "Accesos directos...")
    try:
        if not crear_accesos(EXE_DESTINO):
            raise OSError("Windows no pudo crear los accesos")
        registrar_desinstalador(EXE_DESTINO)
    except Exception:
        fallos.append("No se pudieron crear los accesos directos. El programa está en:\n" + DESTINO)

    paso(5, total, "Arranque automático...")
    cfg = leer_config()
    if not cfg.get("autoinicio_preguntado"):
        cfg["autoinicio_preguntado"] = True
        guardar_config(cfg)
        try:
            if mensaje("HocicoOS",
                       "¿Quieres que HocicoOS arranque automáticamente al encender el PC?\n\n"
                       "Puedes cambiarlo más adelante.",
                       preguntar=True):
                autoinicio_poner(True, EXE_DESTINO)
            else:
                autoinicio_poner(False)
        except Exception:
            fallos.append("No se pudo configurar el arranque automático. HocicoOS seguirá funcionando "
                          "y puedes abrirlo desde el acceso directo.")

    paso(6, total, "Arrancando el panel...")
    if tailscale_ok and not tailscale_conectado():
        if lanzar_tailscale():
            mensaje("HocicoOS",
                    "Abre Tailscale (icono junto al reloj) e inicia sesión con la MISMA cuenta que usarás en el móvil.\n\n"
                    "Cuando termines, pulsa Aceptar. Si todavía no tienes cuenta, puedes crearla gratis en Tailscale.")
        else:
            fallos.append("No se pudo abrir Tailscale. Ábrelo desde el menú Inicio e inicia sesión con la misma cuenta del móvil.")
    subprocess.Popen([EXE_DESTINO], close_fds=True, cwd=DESTINO)

    if fallos:
        print("")
        print("AVISOS:")
        for f in fallos:
            print("  - " + f)
        print("")
        mensaje("HocicoOS: falta completar un paso",
                "El programa quedó instalado y se está iniciando, pero falta completar:\n\n  - " +
                "\n\n  - ".join(fallos) +
                "\n\nPuedes volver a ejecutar este instalador para reparar la instalación.")
    return 0


def main():
    if es_admin():
        # Pasa con la cuenta "Administrador" integrada o con el control de cuentas (UAC) apagado:
        # ahi todo se abre como administrador y no hay forma de evitarlo. Se avisa y se deja elegir.
        if not mensaje("HocicoOS",
                       "Windows ha abierto este instalador con permisos de administrador "
                       "(esta cuenta es Administrador, o el control de cuentas esta desactivado).\n\n"
                       "Se puede instalar igualmente, pero el panel funcionara con permisos de "
                       "administrador: es menos seguro, porque quien entre al panel tendria control total del PC.\n\n"
                       "Lo ideal es instalarlo desde una cuenta de Windows normal.\n\n"
                       "Continuar de todos modos?", preguntar=True, por_defecto_no=True):
            return 1

    if os.path.exists(EXE_DESTINO):
        r = mensaje3("HocicoOS " + VERSION,
                     "HocicoOS ya esta instalado en este ordenador.\n\n"
                     "   Si           ->  Actualizar o reparar\n"
                     "   No           ->  Abrir la confirmacion para desinstalar\n"
                     "   Cancelar  ->  Salir sin cambios")
        if r == "cancelar":
            return 0
        if r == "no":
            subprocess.Popen([EXE_DESTINO, "--desinstalar"], close_fds=True)
            return 0
    else:
        if not mensaje("Instalar HocicoOS " + VERSION,
                       "Vas a instalar HocicoOS en este ordenador.\n\n"
                       "Se hara:\n"
                       "  - copiar el programa (sin administrador)\n"
                       "  - instalar Tailscale si falta, y abrir el cortafuegos solo para Tailscale "
                       "(Windows pedira permiso una vez)\n"
                       "  - crear accesos directos\n\n"
                       "Para quitarlo todo mas adelante: menu Inicio > Desinstalar HocicoOS.\n\n"
                       "Continuar?", preguntar=True):
            return 0
    try:
        return instalar()
    except Exception as e:
        mensaje("HocicoOS", "Algo ha fallado:\n\n" + str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
