"""Genera los modelos GLB de la web y, opcionalmente, sus vistas previas.

    python construir.py                      # exporta y comprime todos los modelos
    python construir.py intercooler --vista  # exporta uno y lo fotografía
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import estudio  # noqa: E402
import lib  # noqa: E402
import radiadores  # noqa: E402
import vehiculos  # noqa: E402

SALIDA = AQUI.parent / "src" / "modelos"
COMPRESOR = "@gltf-transform/cli@4.2.1"


def catalogo():
    modelos = {nombre: (radiadores, nombre) for nombre in radiadores.MODELOS}
    modelos.update({nombre: (vehiculos, nombre) for nombre in vehiculos.MODELOS})
    return modelos


def comprimir(destino):
    """Meshopt deja cada GLB en la cuarta parte; el visor ya trae el descompresor."""
    npx = shutil.which("npx")
    if not npx:
        print("  sin npx: el modelo queda sin comprimir")
        return
    subprocess.run([npx, "--yes", COMPRESOR, "meshopt", str(destino), str(destino), "--level", "medium"],
                   check=True, stdout=subprocess.DEVNULL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modelos", nargs="*")
    parser.add_argument("--vista", action="store_true", help="renderiza una vista previa con Cycles")
    parser.add_argument("--vistas", default=str(AQUI / "vistas"), help="carpeta de vistas previas")
    parser.add_argument("--muestras", type=int, default=48)
    parser.add_argument("--direccion", default="-0.55,-1,0.32")
    parser.add_argument("--margen", type=float, default=1.16)
    parser.add_argument("--sin-comprimir", action="store_true", help="deja el GLB tal como sale de Blender")
    args = parser.parse_args()

    disponibles = catalogo()
    SALIDA.mkdir(parents=True, exist_ok=True)
    for nombre in args.modelos or disponibles:
        modulo, clave = disponibles[nombre]
        modulo.construir(clave)
        triangulos = lib.triangle_count()
        destino = SALIDA / f"{nombre}.glb"
        lib.export_glb(destino)
        if not args.sin_comprimir:
            comprimir(destino)
        print(f"{nombre}: {triangulos} triángulos, {destino.stat().st_size / 1024:.0f} KiB")
        if args.vista:
            carpeta = Path(args.vistas)
            carpeta.mkdir(parents=True, exist_ok=True)
            direccion = tuple(float(v) for v in args.direccion.split(","))
            estudio.render(carpeta / f"{nombre}.png", direction=direccion, size=(1000, 800),
                           samples=args.muestras, margin=args.margen)


if __name__ == "__main__":
    main()
