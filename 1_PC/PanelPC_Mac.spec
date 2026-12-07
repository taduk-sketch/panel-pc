# -*- mode: python ; coding: utf-8 -*-
# Receta de PyInstaller para "Panel PC.app" (macOS). La usa Crear_INSTALADOR_Mac.command.
import os

CARPETA = SPECPATH
ICONO = os.environ.get("PANELPC_ICONO") or None

a = Analysis(
    [os.path.join(CARPETA, "panel_mac.py")],
    pathex=[CARPETA],
    hiddenimports=["app", "sistema_mac", "smc_mac", "Quartz", "AppKit", "HIServices",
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
    name="Panel PC.app",
    icon=ICONO,
    bundle_identifier="es.panelpc.mac",
    version="1.9",
    info_plist={
        "CFBundleName": "Panel PC",
        "CFBundleDisplayName": "Panel PC",
        "CFBundleShortVersionString": "1.9",
        "CFBundleVersion": "1.9",
        "LSUIElement": True,
        "LSMinimumSystemVersion": "11.0",
        "NSHighResolutionCapable": True,
        "NSAppleEventsUsageDescription":
            "Panel PC lo necesita para apagar o reiniciar el Mac cuando lo pides desde el movil.",
    },
)
