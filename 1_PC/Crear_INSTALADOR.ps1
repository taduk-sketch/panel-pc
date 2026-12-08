# Crea PanelPC_Instalador.exe: UN solo archivo que instala todo en cualquier PC con Windows,
# sin necesitar Python. Esto solo lo haces tu, una vez por version (necesita Python e internet).
# Resultado: carpeta "Paquete_Usuario" lista para copiar a otro PC.
$ErrorActionPreference = "Continue"
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $aqui

Write-Host ""
Write-Host "=== PANEL PC: crear el instalador de un solo archivo ===" -ForegroundColor Green

foreach ($f in @("app.py", "idiomas.py", "refrigeracion.py", "rgb.py", "lanzador.py", "comun.py", "instalador.py", "PanelPC.ico", "LEEME_Paquete.txt")) {
    if (-not (Test-Path (Join-Path $aqui $f))) {
        Write-Host ("Falta " + $f + " junto a este archivo.") -ForegroundColor Red
        exit 1
    }
}
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Host "No tienes Python. Instala Python desde https://www.python.org/downloads/ y vuelve a abrir esto." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "1/4 Instalando herramientas (necesita internet)..." -ForegroundColor Green
& py -m pip install --disable-pip-version-check pyinstaller flask psutil pillow pycaw comtypes segno
if ($LASTEXITCODE -ne 0) { Write-Host "No se pudieron instalar las herramientas." -ForegroundColor Red; exit 1 }

Write-Host ""
Write-Host "2/4 Compilando PanelPC.exe (el panel)..." -ForegroundColor Green
& py -m PyInstaller --noconfirm --clean --onefile --noconsole --name PanelPC --icon PanelPC.ico --collect-submodules pycaw --collect-submodules comtypes --hidden-import segno --hidden-import idiomas --hidden-import refrigeracion --hidden-import rgb lanzador.py
if ($LASTEXITCODE -ne 0 -or -not (Test-Path "dist\PanelPC.exe")) {
    Write-Host "Error al compilar PanelPC.exe. Copia lo que sale arriba en rojo." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "3/4 Compilando PanelPC_Instalador.exe (lleva el panel dentro)..." -ForegroundColor Green
& py -m PyInstaller --noconfirm --onefile --console --name PanelPC_Instalador --icon PanelPC.ico --add-data "dist\PanelPC.exe;." instalador.py
if ($LASTEXITCODE -ne 0 -or -not (Test-Path "dist\PanelPC_Instalador.exe")) {
    Write-Host "Error al compilar el instalador. Copia lo que sale arriba en rojo." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "4/4 Preparando la carpeta para el usuario..." -ForegroundColor Green
$paquete = Join-Path $aqui "Paquete_Usuario"
if (Test-Path $paquete) { Remove-Item $paquete -Recurse -Force }
New-Item -ItemType Directory -Path $paquete | Out-Null
Copy-Item "dist\PanelPC_Instalador.exe" $paquete
Copy-Item "LEEME_Paquete.txt" (Join-Path $paquete "LEEME.txt")
$apk = Get-ChildItem $aqui -Filter "*.apk" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($apk) {
    Copy-Item $apk.FullName $paquete
    Write-Host ("    Incluido el APK: " + $apk.Name)
} else {
    Write-Host "    (No hay ningun .apk junto a este archivo: copialo tu a la carpeta Paquete_Usuario.)" -ForegroundColor Yellow
}

$mb = [math]::Round((Get-Item (Join-Path $paquete "PanelPC_Instalador.exe")).Length / 1MB, 1)
Write-Host ""
Write-Host "LISTO" -ForegroundColor Green
Write-Host ("    Carpeta: " + $paquete)
Write-Host ("    PanelPC_Instalador.exe (" + $mb + " MB): doble clic para instalar todo.")
Start-Process explorer.exe $paquete
