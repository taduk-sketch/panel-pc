# Instalador de un clic del HocicoOS. Se lanza con INSTALAR_PANEL_PC.bat
$ErrorActionPreference = "Continue"
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$raiz = Split-Path -Parent $aqui
$destino = Join-Path $env:USERPROFILE "panel"

function Parar-Panel {
    $lista = Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match 'app\.py' }
    foreach ($p in $lista) {
        try { Stop-Process -Id $p.ProcessId -Force -ErrorAction Stop }
        catch { Write-Host ("    Aviso: no se pudo parar el panel (proceso " + $p.ProcessId + "). Seguramente lo arrancaste como administrador: cierralo desde un PowerShell de administrador.") -ForegroundColor Yellow }
    }
}

function Titulo($t) { Write-Host ""; Write-Host $t -ForegroundColor Green }
function Pregunta($t, $porDefecto) {
    $r = Read-Host $t
    if ([string]::IsNullOrWhiteSpace($r)) { return $porDefecto }
    return ($r.Trim().ToLower().StartsWith("s"))
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "   PANEL PC - INSTALADOR" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green

# 0. No debe ir como administrador
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if ($admin) {
    Write-Host ""
    Write-Host "Has abierto el instalador como administrador." -ForegroundColor Red
    Write-Host "Cierra esta ventana y vuelve a abrirlo con doble clic normal."
    Write-Host "(El panel debe funcionar SIN permisos de administrador, es mas seguro.)"
    exit 1
}
if (-not (Test-Path (Join-Path $aqui "app.py")) -or -not (Test-Path (Join-Path $aqui "idiomas.py"))) {
    Write-Host "No encuentro app.py o idiomas.py junto al instalador. No muevas los archivos del zip." -ForegroundColor Red
    exit 1
}

# 1. Python
Titulo "1/7 Python"
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Host "No tienes Python."
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        if (Pregunta "Instalarlo ahora con winget? (S/n)" $true) {
            winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
            Write-Host ""
            Write-Host "Python instalado. CIERRA esta ventana y vuelve a abrir INSTALAR_PANEL_PC.bat" -ForegroundColor Yellow
            Write-Host "(hace falta abrirlo otra vez para que Windows encuentre Python)."
            exit 0
        }
    }
    Write-Host "Instala Python desde https://www.python.org/downloads/ marcando 'Add python.exe to PATH'" -ForegroundColor Red
    Write-Host "y vuelve a abrir este instalador."
    exit 1
}
Write-Host "    OK"

# 2. Librerias
Titulo "2/7 Librerias de Python (necesita internet)"
& py -m pip install --disable-pip-version-check flask psutil pillow pycaw comtypes segno
Write-Host "    Hecho"

# 3. Copiar el panel
Titulo "3/7 Copiando el panel"
if (-not (Test-Path $destino)) { New-Item -ItemType Directory -Path $destino | Out-Null }
Parar-Panel
Start-Sleep -Seconds 1
$actual = Join-Path $destino "app.py"
if (Test-Path $actual) {
    $marca = Get-Date -Format "yyyyMMdd_HHmmss"
    Copy-Item $actual (Join-Path $destino ("app_copia_" + $marca + ".py"))
    Write-Host ("    Copia de seguridad: app_copia_" + $marca + ".py")
}
Copy-Item (Join-Path $aqui "app.py") $actual -Force
Copy-Item (Join-Path $aqui "idiomas.py") (Join-Path $destino "idiomas.py") -Force
Copy-Item (Join-Path $aqui "refrigeracion.py") (Join-Path $destino "refrigeracion.py") -Force
Copy-Item (Join-Path $aqui "Iniciar_Panel.bat") (Join-Path $destino "Iniciar_Panel.bat") -Force
if ((Get-Item (Join-Path $aqui "app.py")).Length -ne (Get-Item $actual).Length) {
    Write-Host "ERROR: el archivo copiado no coincide." -ForegroundColor Red
    exit 1
}
Write-Host "    Copiado en $destino"

# 4. Tailscale
Titulo "4/7 Tailscale (conexion privada y cifrada con el movil)"
$tsExe = "C:\Program Files\Tailscale\tailscale.exe"
if (-not (Test-Path $tsExe)) {
    $cmd = Get-Command tailscale -ErrorAction SilentlyContinue
    if ($cmd) { $tsExe = $cmd.Source }
}
if (-not (Test-Path $tsExe)) {
    Write-Host "Tailscale no esta instalado."
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        if (Pregunta "Instalarlo ahora? (S/n)" $true) {
            winget install -e --id Tailscale.Tailscale --accept-package-agreements --accept-source-agreements
        }
    } else {
        Write-Host "Descargalo de https://tailscale.com/download"
    }
    $tsExe = "C:\Program Files\Tailscale\tailscale.exe"
    if (Test-Path $tsExe) {
        Write-Host ""
        Write-Host "Ahora inicia sesion en Tailscale (icono junto al reloj) con la MISMA cuenta que en el movil." -ForegroundColor Yellow
        Read-Host "Cuando lo hayas hecho, pulsa Enter para seguir"
    }
} else {
    Write-Host "    Ya instalado"
}

# 5. Cortafuegos
Titulo "5/7 Cortafuegos (pedira permiso de administrador)"
$fw = Join-Path $raiz "3_Seguridad\Seguridad_Cortafuegos.ps1"
if (Test-Path $fw) {
    try {
        Start-Process powershell -Verb RunAs -Wait -ArgumentList ("-NoProfile -ExecutionPolicy Bypass -File `"" + $fw + "`" -SoloTailscale")
        Write-Host "    Reglas aplicadas (solo Tailscale puede entrar al puerto 5000)"
    } catch {
        Write-Host "    No se dieron permisos. Luego ejecuta 3_Seguridad\Seguridad_Cortafuegos.bat" -ForegroundColor Yellow
    }
} else {
    Write-Host "    No encuentro 3_Seguridad. Ejecuta Seguridad_Cortafuegos.bat mas tarde." -ForegroundColor Yellow
}

# 6. Arranque automatico
Titulo "6/7 Arranque automatico"
if (Pregunta "Arrancar el panel solo al encender el PC? (S/n)" $true) {
    $inicio = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup"
    Copy-Item (Join-Path $aqui "PanelPC.bat") (Join-Path $inicio "PanelPC.bat") -Force
    Write-Host "    Activado"
} else {
    Write-Host "    Sin arranque automatico (usa Iniciar_Panel.bat cuando lo quieras)"
}

# 7. Arrancar y comprobar
Titulo "7/7 Arrancando el panel"
Start-Process py -ArgumentList "app.py" -WorkingDirectory $destino -WindowStyle Minimized
Start-Sleep -Seconds 6
$funciona = $false
try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:5000/api/pin_estado" -UseBasicParsing -TimeoutSec 5
    if ($r.StatusCode -eq 200) { $funciona = $true }
} catch { }

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
if ($funciona) { Write-Host "   PANEL FUNCIONANDO" -ForegroundColor Green } else { Write-Host "   EL PANEL NO RESPONDE (mira abajo)" -ForegroundColor Red }
Write-Host "==========================================" -ForegroundColor Green
$ip = ""
if (Test-Path $tsExe) {
    $salida = & $tsExe ip -4 2>$null
    if ($salida) { $ip = ($salida | Select-Object -First 1).ToString().Trim() }
}
Write-Host ""
if ($ip) {
    Write-Host "Direccion de este PC para la app del movil:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host ("        " + $ip) -ForegroundColor Yellow
} else {
    Write-Host "Aun no hay direccion de Tailscale. Inicia sesion en Tailscale y mira la IP (empieza por 100.)."
}
Write-Host ""
Write-Host "En el movil: instala la app, pon esa direccion y crea tu PIN (tres rayas > Seguridad)."
try {
    $c = Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/emparejar" -TimeoutSec 5
    if ($c.codigo) {
        Write-Host ""
        Write-Host "Codigo de emparejamiento (la app te lo pedira al crear tu PIN):" -ForegroundColor Yellow
        Write-Host ""
        Write-Host ("        " + $c.codigo) -ForegroundColor Yellow
    }
} catch { }
if (-not $funciona) {
    Write-Host ""
    Write-Host "Si no responde: abre 1_PC\Iniciar_Panel.bat para ver el error en pantalla." -ForegroundColor Red
}
