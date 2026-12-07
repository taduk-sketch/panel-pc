#!/bin/bash
# Prepara el icono de la app movil (a partir del icono de Android) y abre el proyecto en Xcode.
CARPETA="$(cd "$(dirname "$0")" && pwd)"
ICONO="$CARPETA/PanelPC/Assets.xcassets/AppIcon.appiconset/Icono_1024.png"
ORIGEN="$CARPETA/../Iconos/Icono_512.png"
if [ ! -f "$ICONO" ] && [ -f "$ORIGEN" ]; then
  sips -s format png -z 1024 1024 "$ORIGEN" --out "$ICONO" >/dev/null && echo "Icono preparado."
fi
XCODE=""
for x in /Applications/Xcode.app "$HOME/Applications/Xcode.app" "$HOME/Downloads/Xcode.app"; do
  [ -d "$x" ] && { XCODE="$x"; break; }
done
if [ -z "$XCODE" ]; then
  echo "No encuentro Xcode."
  read -r -p "Pulsa Intro para cerrar..." _; exit 1
fi
echo "Abriendo el proyecto con $XCODE ..."
open -a "$XCODE" "$CARPETA/PanelPC.xcodeproj"
