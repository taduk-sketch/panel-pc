# Instala o actualiza el HocicoOS. Se lanza con Instalar_o_Actualizar_Panel.bat
$ErrorActionPreference = "Continue"
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$origen = Join-Path $aqui "app.py"
$idiomasOrigen = Join-Path $aqui "idiomas.py"
$destino = Join-Path $env:USERPROFILE "panel"

function Parar-Panel {
    $lista = Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match 'app\.py' }
    foreach ($p in $lista) {
        try { Stop-Process -Id $p.ProcessId -Force -ErrorAction Stop }
        catch { Write-Host ("    Aviso: no se pudo parar el panel (proceso " + $p.ProcessId + "). Seguramente lo arrancaste como administrador: cierralo desde un PowerShell de administrador.") -ForegroundColor Yellow }
    }
}

Write-Host ""
Write-Host "=== PANEL PC: instalar / actualizar ===" -ForegroundColor Green
if (-not (Test-Path $origen) -or -not (Test-Path $idiomasOrigen)) { Write-Host "No encuentro app.py o idiomas.py junto a este script." -ForegroundColor Red; exit 1 }
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Host "No tienes Python instalado (comando py). Mira 4_Notas\Reinstalar_tras_formatear.txt" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $destino)) { New-Item -ItemType Directory -Path $destino | Out-Null }

Write-Host "1/5 Parando el panel antiguo..."
Parar-Panel
Start-Sleep -Seconds 1

Write-Host "2/5 Copia de seguridad..."
$actual = Join-Path $destino "app.py"
if (Test-Path $actual) {
    $marca = Get-Date -Format "yyyyMMdd_HHmmss"
    Copy-Item $actual (Join-Path $destino ("app_copia_" + $marca + ".py"))
    Write-Host ("    Guardada: app_copia_" + $marca + ".py")
}

Write-Host "3/5 Copiando la version nueva..."
Copy-Item $origen $actual -Force
Copy-Item $idiomasOrigen (Join-Path $destino "idiomas.py") -Force
Copy-Item (Join-Path $aqui "refrigeracion.py") (Join-Path $destino "refrigeracion.py") -Force
Copy-Item (Join-Path $aqui "Iniciar_Panel.bat") (Join-Path $destino "Iniciar_Panel.bat") -Force
$a = (Get-Item $origen).Length
$b = (Get-Item $actual).Length
if ($a -ne $b) { Write-Host "ERROR: el archivo copiado no coincide." -ForegroundColor Red; exit 1 }
Write-Host ("    OK, " + $b + " bytes")

Write-Host "4/5 Comprobando librerias de Python..."
$ok = $true
& py -c "import flask, psutil, PIL" 2>$null
if ($LASTEXITCODE -ne 0) { $ok = $false }
if (-not $ok) {
    Write-Host "    Faltan librerias, instalando (necesita internet)..."
    & py -m pip install flask psutil pillow pycaw comtypes segno
}

Write-Host "5/5 Arrancando el panel..."
Start-Process py -ArgumentList "app.py" -WorkingDirectory $destino -WindowStyle Minimized
Write-Host ""
Write-Host "Listo. El panel esta arrancando (ventana minimizada)." -ForegroundColor Green
Write-Host "Si Windows pregunta por el cortafuegos de Python, pulsa CANCELAR."
