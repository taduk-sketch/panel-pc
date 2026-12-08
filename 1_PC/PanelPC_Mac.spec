# -*- mode: python ; coding: utf-8 -*-
# Receta de PyInstaller para "HocicoOS.app" (macOS). La usa Crear_INSTALADOR_Mac.command.
import os

CARPETA = SPECPATH
ICONO = os.environ.get("PANELPC_ICONO") or None

a = Analysis(
    [os.path.join(CARPETA, "panel_mac.py")],
    pathex=[CARPETA],
    hiddenimports=["app", "idiomas", "segno", "sistema_mac", "smc_mac", "refrigeracion", "cliente_mac", "WebKit", "Quartz", "AppKit", "HIServices",
                   "PIL.ImageGrab", "PIL.ImageDraw", "psutil"],
    excludes=["tkinter", "comun", "lanzador", "instalador"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PanelPC",
    console=False,
    argv_emulation=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="PanelPC")
app = BUNDLE(
    coll,
    name="HocicoOS.app",
    icon=ICONO,
    bundle_identifier="es.panelpc.mac",
    version="2.1",
    info_plist={
        "CFBundleName": "HocicoOS",
        "CFBundleDisplayName": "HocicoOS",
        "CFBundleShortVersionString": "2.1",
        "CFBundleVersion": "2.1",
        "LSUIElement": True,
        "LSMinimumSystemVersion": "11.0",
        "NSHighResolutionCapable": True,
        "NSAppleEventsUsageDescription":
            "HocicoOS lo necesita para apagar o reiniciar el Mac cuando lo pides desde el movil.",
    },
)
