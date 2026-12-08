#!/bin/bash
# HocicoOS para Mac: prepara Python (solo la primera vez) y arranca el panel.
# Uso:  bash ~/panel-pc/1_PC/Iniciar_Panel_Mac.command

CARPETA="$(cd "$(dirname "$0")" && pwd)"
DATOS="$HOME/panel"
VENV="$DATOS/venv"
PAQUETES="flask psutil pillow segno pyobjc-framework-Quartz pyobjc-framework-Cocoa pyobjc-framework-ApplicationServices"

mkdir -p "$DATOS"

# Buscar Python 3.10 o mas nuevo (el de Apple, 3.9, no se usa)
PY=""
for p in /usr/local/bin/python3.12 /opt/homebrew/bin/python3.12 python3.13 python3.12 python3.11 python3.10; do
  if command -v "$p" >/dev/null 2>&1; then PY="$(command -v "$p")"; break; fi
done
if [ -z "$PY" ]; then
  echo "No encuentro Python 3.10 o mas nuevo."
  echo "Instalalo con:  brew install python@3.12"
  exit 1
fi

if [ ! -x "$VENV/bin/python" ]; then
  echo "Primera vez: preparando Python en $VENV ..."
  "$PY" -m venv "$VENV" || { echo "No se pudo crear el entorno de Python"; exit 1; }
  "$VENV/bin/python" -m pip install --upgrade pip
  "$VENV/bin/python" -m pip install $PAQUETES || { echo "Fallo al instalar las librerias"; exit 1; }
  echo "Listo."
fi

# Comprobar que estan todas las librerias (por si falto alguna)
"$VENV/bin/python" -c "import flask, psutil, PIL, Quartz, AppKit, HIServices" 2>/dev/null || \
  "$VENV/bin/python" -m pip install $PAQUETES

export PANELPC_DATOS="$DATOS"
cd "$CARPETA" || exit 1
echo "Arrancando HocicoOS... (para pararlo: Ctrl + C)"
exec "$VENV/bin/python" app.py
