#!/bin/bash
# Crea PanelPC_Mac.dmg (con "HocicoOS.app" dentro) en la carpeta Paquete_Usuario.
# Necesita Python 3.10 o mas nuevo (por ejemplo: brew install python@3.12) e Internet la primera vez.
# Doble clic en este archivo, o:  bash 1_PC/Crear_INSTALADOR_Mac.command

set -e
CARPETA="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(dirname "$CARPETA")"
SALIDA="$RAIZ/Paquete_Usuario"
OBRA="$HOME/panel_compilar"
VENV="$OBRA/venv"
PAQUETES="pyinstaller flask psutil pillow segno pyobjc-framework-Quartz pyobjc-framework-Cocoa pyobjc-framework-ApplicationServices pyobjc-framework-WebKit"

echo "== HocicoOS: creando el instalador para Mac =="

PY=""
for p in /usr/local/bin/python3.12 /opt/homebrew/bin/python3.12 python3.13 python3.12 python3.11 python3.10; do
  if command -v "$p" >/dev/null 2>&1; then PY="$(command -v "$p")"; break; fi
done
if [ -z "$PY" ]; then
  echo "No encuentro Python 3.10 o mas nuevo. Instalalo con:  brew install python@3.12"
  read -r -p "Pulsa Intro para cerrar..." _; exit 1
fi

mkdir -p "$OBRA" "$SALIDA"
if [ ! -x "$VENV/bin/python" ]; then
  echo "[1/4] Preparando Python para compilar (solo la primera vez)..."
  "$PY" -m venv "$VENV"
  "$VENV/bin/python" -m pip install --upgrade pip
fi
"$VENV/bin/python" -m pip install --upgrade $PAQUETES

echo "[2/4] Creando el icono..."
ICONSET="$OBRA/PanelPC.iconset"
rm -rf "$ICONSET"; mkdir -p "$ICONSET"
PNG="$RAIZ/2_Movil/Iconos/Icono_512.png"
for t in 16 32 128 256 512; do
  sips -z $t $t "$PNG" --out "$ICONSET/icon_${t}x${t}.png" >/dev/null
  d=$((t * 2))
  sips -z $d $d "$PNG" --out "$ICONSET/icon_${t}x${t}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$OBRA/PanelPC.icns"
export PANELPC_ICONO="$OBRA/PanelPC.icns"

echo "[3/4] Compilando HocicoOS.app..."
"$VENV/bin/python" -m PyInstaller --noconfirm --clean \
  --distpath "$OBRA/dist" --workpath "$OBRA/build" "$CARPETA/PanelPC_Mac.spec"

# Ayudante de ventiladores (un solo ejecutable; se instala como root solo si el
# usuario lo activa desde HocicoOS). Va dentro de la app, en Resources.
echo "[3a/4] Compilando el ayudante de ventiladores..."
"$VENV/bin/python" -m PyInstaller --noconfirm --clean --onefile --name es.panelpc.ventiladores \
  --paths "$CARPETA" --distpath "$OBRA/dist_ayudante" --workpath "$OBRA/build_ayudante" \
  --specpath "$OBRA" "$CARPETA/ayudante_ventiladores.py"
cp "$OBRA/dist_ayudante/es.panelpc.ventiladores" "$OBRA/dist/HocicoOS.app/Contents/Resources/"

# Firmar con una identidad estable. Sin esto PyInstaller deja la app "adhoc" y
# macOS invalida los permisos (Accesibilidad / Grabacion de pantalla) en cada
# version nueva, aunque el interruptor siga encendido.
echo "[3b/4] Firmando la app..."
APP="$OBRA/dist/HocicoOS.app"
FIRMA="${PANELPC_FIRMA:-}"
if [ -z "$FIRMA" ]; then
  FIRMA="$(security find-identity -v -p codesigning 2>/dev/null \
    | sed -n 's/.*"\(Apple Development:[^"]*\)".*/\1/p' | head -1)"
fi
if [ -z "$FIRMA" ]; then
  FIRMA="$(security find-identity -v -p codesigning 2>/dev/null \
    | sed -n 's/.*"\(Developer ID Application:[^"]*\)".*/\1/p' | head -1)"
fi
if [ -n "$FIRMA" ]; then
  codesign --force --sign "$FIRMA" --identifier es.panelpc.ventiladores "$APP/Contents/Resources/es.panelpc.ventiladores"
  codesign --force --deep --sign "$FIRMA" --identifier es.panelpc.mac "$APP"
  codesign --verify --deep --strict "$APP"
  echo "    Firmada con: $FIRMA"
else
  echo "    AVISO: no hay ninguna identidad de firma en este Mac."
  echo "    macOS volvera a pedir los permisos en cada version nueva."
  echo "    Solucion: Xcode > Settings > Accounts > Manage Certificates > + Apple Development."
fi

echo "[4/4] Creando PanelPC_Mac.dmg..."
DMGDIR="$OBRA/dmg"
rm -rf "$DMGDIR"; mkdir -p "$DMGDIR"
cp -R "$OBRA/dist/HocicoOS.app" "$DMGDIR/"
cat > "$DMGDIR/LEEME.txt" <<'FIN'
HocicoOS para Mac

1. Haz doble clic en "HocicoOS".
2. Si macOS dice que no puede comprobar el desarrollador: abre
   Ajustes del Sistema > Privacidad y seguridad, baja hasta el final y pulsa
   "Abrir igualmente". Vuelve a abrir "HocicoOS".
3. Sigue los pasos: se instala solo en Aplicaciones y queda funcionando.

Para quitarlo todo: abre HocicoOS desde Aplicaciones y pulsa "Desinstalar...".
FIN
rm -f "$SALIDA/PanelPC_Mac.dmg"
hdiutil create -volname "HocicoOS" -srcfolder "$DMGDIR" -ov -format UDZO "$SALIDA/PanelPC_Mac.dmg" >/dev/null

echo ""
echo "Listo:  $SALIDA/PanelPC_Mac.dmg"
open "$SALIDA"
