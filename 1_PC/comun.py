# Piezas comunes del lanzador (PanelPC.exe) y del instalador (PanelPC_Instalador.exe).
# No importa nada pesado a proposito: el instalador no debe llevarse Flask dentro.

import os
import sys
import json
import time
import shutil
import tempfile
import subprocess

VERSION = "2.1"
NOMBRE = "HocicoOS"
PUERTO = 5000

# datos del usuario (PIN, botones, registro): la misma carpeta que "py app.py"
DATOS = os.path.join(os.path.expanduser("~"), "panel")
# donde instala el instalador (no necesita administrador)
DESTINO = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
                       "Programs", "PanelPC")
EXE_DESTINO = os.path.join(DESTINO, "PanelPC.exe")

SIN_VENTANA = 0x08000000      # CREATE_NO_WINDOW
GRUPO_NUEVO = 0x00000200      # CREATE_NEW_PROCESS_GROUP
EJE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOMBRE_RUN = "PanelPC"
EJE_DESINSTALAR = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\PanelPC"
REGLA_FW = "HocicoOS Tailscale"
REGLA_FW_CASA = "HocicoOS Casa"
# Nombres de la version anterior (Panel PC): se quitan al actualizar y al desinstalar,
# para que no quede abierta una regla antigua de la red de casa.
REGLAS_FW_ANTIGUAS = ("Panel PC Tailscale", "Panel PC Casa")
ACCESOS_ANTIGUOS = ("Panel PC.lnk", "Desinstalar Panel PC.lnk")
TS_EXE = r"C:\Program Files\Tailscale\tailscale.exe"


# ---------------------------------------------------------------- ventanas
def _caja(titulo, texto, banderas):
    if os.name != "nt":
        print("[%s] %s" % (titulo, texto))
        return 0
    import ctypes
    return ctypes.windll.user32.MessageBoxW(0, texto, titulo, banderas | 0x40000)


def mensaje(titulo, texto, preguntar=False, por_defecto_no=False):
    """Ventana con Aceptar, o con Si/No si preguntar. Devuelve True si se pulsa Si."""
    if not preguntar:
        _caja(titulo, texto, 0x40)
        return False
    banderas = 0x20 | 0x4 | (0x100 if por_defecto_no else 0)
    return _caja(titulo, texto, banderas) == 6


def mensaje3(titulo, texto):
    """Si / No / Cancelar. Devuelve 'si', 'no' o 'cancelar'."""
    r = _caja(titulo, texto, 0x20 | 0x3)
    return {6: "si", 7: "no"}.get(r, "cancelar")


# ---------------------------------------------------------------- procesos
def ejecutar(cmd, espera=6, shell=False):
    try:
        flags = SIN_VENTANA if os.name == "nt" else 0
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=espera,
                           creationflags=flags, shell=shell)
        return r.returncode, r.stdout.decode("utf-8", "replace")
    except Exception:
        return None, ""


def es_admin():
    if os.name != "nt":
        return False
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def parar_programa():
    """Cierra PanelPC.exe (lanzador y servidor). No toca a quien lo llama si se llama distinto."""
    if os.name == "nt":
        ejecutar(["taskkill", "/F", "/T", "/IM", "PanelPC.exe"], 15)
        time.sleep(1)


# ---------------------------------------------------------------- arranque con Windows
def autoinicio_activo():
    if os.name != "nt":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, EJE_RUN) as k:
            winreg.QueryValueEx(k, NOMBRE_RUN)
            return True
    except Exception:
        return False


def autoinicio_poner(activar, exe=None):
    if os.name != "nt":
        return
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, EJE_RUN) as k:
        if activar:
            winreg.SetValueEx(k, NOMBRE_RUN, 0, winreg.REG_SZ,
                              '"%s" --silencioso' % (exe or sys.executable))
        else:
            try:
                winreg.DeleteValue(k, NOMBRE_RUN)
            except FileNotFoundError:
                pass


# ---------------------------------------------------------------- aplicaciones de Windows
def registrar_desinstalador(exe):
    """Aparece en Configuracion > Aplicaciones con su boton Desinstalar."""
    if os.name != "nt":
        return
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, EJE_DESINSTALAR) as k:
        winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, NOMBRE)
        winreg.SetValueEx(k, "DisplayVersion", 0, winreg.REG_SZ, VERSION)
        winreg.SetValueEx(k, "DisplayIcon", 0, winreg.REG_SZ, exe)
        winreg.SetValueEx(k, "InstallLocation", 0, winreg.REG_SZ, os.path.dirname(exe))
        winreg.SetValueEx(k, "UninstallString", 0, winreg.REG_SZ, '"%s" --desinstalar' % exe)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)


def quitar_desinstalador():
    if os.name != "nt":
        return
    try:
        import winreg
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, EJE_DESINSTALAR)
    except Exception:
        pass


# ---------------------------------------------------------------- accesos directos
def _ps(texto, espera=30):
    return ejecutar(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", texto], espera)


def script_accesos(exe):
    e = exe.replace("'", "''")
    d = os.path.dirname(exe).replace("'", "''")
    return (
        "$w = New-Object -ComObject WScript.Shell; "
        "$esc = [Environment]::GetFolderPath('Desktop'); "
        "$men = Join-Path $env:APPDATA 'Microsoft\\Windows\\Start Menu\\Programs'; "
        "foreach ($v in @(" + ", ".join("(Join-Path $esc '%s'), (Join-Path $men '%s')" % (n, n) for n in ACCESOS_ANTIGUOS) + ")) { "
        "if (Test-Path $v) { Remove-Item $v -Force -ErrorAction SilentlyContinue } }; "
        "foreach ($ruta in @((Join-Path $esc 'HocicoOS.lnk'), (Join-Path $men 'HocicoOS.lnk'))) { "
        "$s = $w.CreateShortcut($ruta); $s.TargetPath = '" + e + "'; $s.WorkingDirectory = '" + d + "'; "
        "$s.IconLocation = '" + e + ",0'; $s.Description = 'HocicoOS'; $s.Save() }; "
        "foreach ($ruta in @((Join-Path $esc 'Panel de escritorio HocicoOS.lnk'), "
        "(Join-Path $men 'Panel de escritorio HocicoOS.lnk'))) { "
        "$p = $w.CreateShortcut($ruta); $p.TargetPath = '" + e + "'; $p.Arguments = '--abrir'; "
        "$p.WorkingDirectory = '" + d + "'; $p.IconLocation = '" + e + ",0'; "
        "$p.Description = 'Abrir el panel de HocicoOS en este PC'; $p.Save() }; "
        "$o = $w.CreateShortcut((Join-Path $men 'HocicoOS en otro ordenador.lnk')); "
        "$o.TargetPath = '" + e + "'; $o.Arguments = '--conectar'; $o.WorkingDirectory = '" + d + "'; "
        "$o.IconLocation = '" + e + ",0'; $o.Description = 'Abrir el panel de otro ordenador con HocicoOS'; $o.Save(); "
        "$q = $w.CreateShortcut((Join-Path $men 'Vincular movil HocicoOS.lnk')); "
        "$q.TargetPath = '" + e + "'; $q.Arguments = '--vincular'; $q.WorkingDirectory = '" + d + "'; "
        "$q.IconLocation = '" + e + ",0'; $q.Description = 'Ver el codigo QR para conectar el movil'; $q.Save(); "
        "$u = $w.CreateShortcut((Join-Path $men 'Desinstalar HocicoOS.lnk')); "
        "$u.TargetPath = '" + e + "'; $u.Arguments = '--desinstalar'; $u.WorkingDirectory = '" + d + "'; "
        "$u.IconLocation = '" + e + ",0'; $u.Description = 'Quitar HocicoOS'; $u.Save()"
    )


def script_quitar_accesos():
    return (
        "$esc = [Environment]::GetFolderPath('Desktop'); "
        "$men = Join-Path $env:APPDATA 'Microsoft\\Windows\\Start Menu\\Programs'; "
        "foreach ($ruta in @((Join-Path $esc 'HocicoOS.lnk'), (Join-Path $men 'HocicoOS.lnk'), "
        "(Join-Path $esc 'Panel de escritorio HocicoOS.lnk'), "
        "(Join-Path $men 'Panel de escritorio HocicoOS.lnk'), "
        "(Join-Path $men 'Vincular movil HocicoOS.lnk'), "
        "(Join-Path $men 'HocicoOS en otro ordenador.lnk'), "
        "(Join-Path $men 'Desinstalar HocicoOS.lnk'))) { "
        "if (Test-Path $ruta) { Remove-Item $ruta -Force -ErrorAction SilentlyContinue } }; "
        "foreach ($v in @(" + ", ".join("(Join-Path $esc '%s'), (Join-Path $men '%s')" % (n, n) for n in ACCESOS_ANTIGUOS) + ")) { "
        "if (Test-Path $v) { Remove-Item $v -Force -ErrorAction SilentlyContinue } }"
    )


def crear_accesos(exe):
    return _ps(script_accesos(exe))[0] == 0


def quitar_accesos():
    return _ps(script_quitar_accesos())[0] == 0


# ---------------------------------------------------------------- pasos con administrador
def script_instalar(exe):
    return r'''$ErrorActionPreference = "Continue"
$res = @()
$ts = "''' + TS_EXE + r'''"
if (-not (Test-Path $ts)) {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        winget install -e --id Tailscale.Tailscale --accept-package-agreements --accept-source-agreements --silent
    }
}
if (Test-Path $ts) { $res += "tailscale=ok" } else { $res += "tailscale=falta" }
try {
    Get-NetFirewallRule -DisplayName "''' + REGLA_FW + r'''" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    New-NetFirewallRule -DisplayName "''' + REGLA_FW + r'''" -Direction Inbound -Protocol TCP -LocalPort ''' + str(PUERTO) + r''' -RemoteAddress "100.64.0.0/10" -Program "''' + exe + r'''" -Action Allow -Profile Any | Out-Null
    if (Get-NetFirewallRule -DisplayName "''' + REGLA_FW_CASA + r'''" -ErrorAction SilentlyContinue) { Disable-NetFirewallRule -DisplayName "''' + REGLA_FW_CASA + r'''" }
    foreach ($v in @(''' + ", ".join('"%s"' % n for n in REGLAS_FW_ANTIGUAS) + r''')) { Get-NetFirewallRule -DisplayName $v -ErrorAction SilentlyContinue | Remove-NetFirewallRule }
    $res += "cortafuegos=ok"
} catch { $res += "cortafuegos=error" }
Set-Content -Path "@@RESULTADO@@" -Value $res
'''


def script_desinstalar(quitar_tailscale):
    s = r'''$ErrorActionPreference = "Continue"
$res = @()
try {
    foreach ($n in @("''' + REGLA_FW + r'''", "''' + REGLA_FW_CASA + r'''", ''' + ", ".join('"%s"' % n for n in REGLAS_FW_ANTIGUAS) + r''')) {
        Get-NetFirewallRule -DisplayName $n -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    }
    $res += "cortafuegos=ok"
} catch { $res += "cortafuegos=error" }
'''
    if quitar_tailscale:
        s += r'''if (Get-Command winget -ErrorAction SilentlyContinue) {
    winget uninstall -e --id Tailscale.Tailscale --silent
    $res += "tailscale=quitado"
}
'''
    return s + 'Set-Content -Path "@@RESULTADO@@" -Value $res\n'


ULTIMO_ERROR = ""   # motivo del ultimo fallo de elevar(), para mostrarlo al usuario


def elevar(script, espera=600):
    """Ejecuta un script de PowerShell como administrador (un aviso de Windows).
    Devuelve el contenido de 'resultado' como dict, o None si no se pudo.
    En ese caso, ULTIMO_ERROR dice por que."""
    global ULTIMO_ERROR
    ULTIMO_ERROR = ""
    # carpeta normal (hereda los permisos de %TEMP%); mkdtemp la deja con permisos
    # restringidos y el proceso de administrador crea ahi un resultado que no podriamos leer
    carpeta = os.path.join(tempfile.gettempdir(), "panelpc_" + os.urandom(4).hex())
    os.makedirs(carpeta)
    ruta = os.path.join(carpeta, "paso.ps1")
    lanza = os.path.join(carpeta, "lanza.ps1")
    resultado = os.path.join(carpeta, "resultado.txt")
    with open(ruta, "w", encoding="utf-8-sig") as f:
        f.write(script.replace("@@RESULTADO@@", resultado))
    # el lanzador va en su propio archivo para no mezclar comillas de la linea de comandos
    with open(lanza, "w", encoding="utf-8-sig") as f:
        f.write("try {\n"
                "  $p = Start-Process -FilePath powershell.exe -Verb RunAs -Wait -PassThru "
                "-WindowStyle Hidden -ErrorAction Stop "
                "-ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','\"" + ruta + "\"'\n"
                "  Write-Output ('SALIDA=' + $p.ExitCode)\n"
                "} catch { Write-Output ('ERROR=' + $_.Exception.Message) }\n")
    rc, salida = ejecutar(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                           "-File", lanza], espera)
    if "SALIDA=" not in (salida or ""):
        ULTIMO_ERROR = (salida or "").strip() or ("sin respuesta de PowerShell (codigo %s)" % rc)
        try:
            os.makedirs(DATOS, exist_ok=True)
            with open(os.path.join(DATOS, "instalacion.log"), "a", encoding="utf-8") as f:
                f.write("elevar fallo: rc=%s salida=%r\n" % (rc, salida))
        except Exception:
            pass
        return None
    # lo que dice el archivo es solo informativo: el que decide es quien llama,
    # comprobando el estado real del PC (tailscale_instalado, regla_con_programa)
    datos = {}
    try:
        with open(resultado, encoding="utf-8-sig", errors="replace") as f:
            for linea in f:
                if "=" in linea:
                    k, v = linea.strip().split("=", 1)
                    datos[k] = v
        shutil.rmtree(carpeta, ignore_errors=True)
    except Exception:
        pass
    return datos


def tailscale_instalado():
    return any(os.path.exists(c) for c in (TS_EXE, r"C:\Program Files (x86)\Tailscale\tailscale.exe"))


def regla_con_programa(nombre, exe):
    """True si existe la regla del cortafuegos y apunta a este programa."""
    rc, salida = ejecutar(["netsh", "advfirewall", "firewall", "show", "rule",
                           "name=" + nombre, "verbose"])
    return rc == 0 and nombre in salida and exe.lower() in salida.lower()


def regla_existe(nombre):
    rc, salida = ejecutar(["netsh", "advfirewall", "firewall", "show", "rule", "name=" + nombre])
    return rc == 0 and nombre in salida


# ---------------------------------------------------------------- configuracion del lanzador
def leer_config():
    try:
        with open(os.path.join(DATOS, "lanzador.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def guardar_config(c):
    try:
        os.makedirs(DATOS, exist_ok=True)
        with open(os.path.join(DATOS, "lanzador.json"), "w", encoding="utf-8") as f:
            json.dump(c, f)
    except Exception:
        pass
