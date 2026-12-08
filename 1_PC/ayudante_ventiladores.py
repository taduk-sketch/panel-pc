# Ayudante de HocicoOS para los ventiladores del Mac.
# Se instala (con la contrasena del Mac, una sola vez) en
# /Library/PrivilegedHelperTools/es.panelpc.ventiladores y se ejecuta como root con sudo.
# Solo acepta estas ordenes, y comprueba todos los valores:
#   estado                      -> JSON con los ventiladores y el modo de bajo consumo
#   auto                        -> todos los ventiladores en automatico
#   max                         -> todos los ventiladores al maximo
#   porcentaje <0-100>          -> todos al tanto por ciento entre su minimo y su maximo
#   bajo_consumo <si|no>        -> modo de bajo consumo de macOS (pmset)
import json
import os
import subprocess
import sys

import smc_mac


def _bajo_consumo():
    try:
        r = subprocess.run(["/usr/bin/pmset", "-g"], capture_output=True, timeout=5)
        for linea in r.stdout.decode("utf-8", "replace").splitlines():
            partes = linea.split()
            if len(partes) >= 2 and partes[0] in ("lowpowermode", "powermode"):
                return partes[1] == "1"
    except Exception:
        pass
    return None


def _porcentaje(p):
    ok = True
    for i, v in enumerate(smc_mac.info_ventiladores()):
        if not v.get("max"):
            ok = False
            continue
        mn = v.get("min") or 0
        ok = smc_mac.fijar_ventilador(i, mn + (v["max"] - mn) * p / 100.0) and ok
    return ok


def main(args):
    if not args:
        return 2
    orden = args[0]
    if orden == "estado":
        print(json.dumps(dict(ventiladores=smc_mac.info_ventiladores(), bajo_consumo=_bajo_consumo(),
                              root=(os.geteuid() == 0))))
        return 0
    if os.geteuid() != 0:
        print("hace falta root")
        return 3
    if orden == "auto" and len(args) == 1:
        return 0 if smc_mac.ventiladores_auto() else 1
    if orden == "max" and len(args) == 1:
        return 0 if _porcentaje(100) else 1
    if orden == "porcentaje" and len(args) == 2 and args[1].isdigit():
        p = int(args[1])
        if 0 <= p <= 100:
            return 0 if _porcentaje(p) else 1
        return 2
    if orden == "bajo_consumo" and len(args) == 2 and args[1] in ("si", "no"):
        r = subprocess.run(["/usr/bin/pmset", "-a", "lowpowermode", "1" if args[1] == "si" else "0"],
                           capture_output=True, timeout=10)
        return 0 if r.returncode == 0 else 1
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
