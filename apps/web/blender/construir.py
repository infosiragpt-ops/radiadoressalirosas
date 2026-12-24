"""Genera los modelos GLB de la web y, opcionalmente, sus vistas previas.

    python construir.py                      # exporta y comprime todos los modelos
    python construir.py intercooler --vista  # exporta uno y lo fotografía
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import bpy  # noqa: E402

import estudio  # noqa: E402
import lib  # noqa: E402
import radiadores  # noqa: E402
import vehiculos  # noqa: E402

SALIDA = AQUI.parent / "src" / "modelos"
MEDIDAS = SALIDA / "medidas.json"
COMPRESOR = "@gltf-transform/cli@4.2.1"
TOLERANCIA_MM = 0.01


def catalogo():
    modelos = {nombre: (radiadores, nombre) for nombre in radiadores.MODELOS}
    modelos.update({nombre: (vehiculos, nombre) for nombre in vehiculos.MODELOS})
    return modelos


MOVIL = {"camion-convencional": ("0.36", "0.0008")}  # proporción de triángulos y desvío máximo


def aligerar(origen, destino, proporcion, desvio):
    """Versión con menos triángulos, para teléfonos: misma silueta y mismos nombres."""
    npx = shutil.which("npx")
    subprocess.run([npx, "--yes", COMPRESOR, "simplify", str(origen), str(destino), "--ratio", proporcion, "--error", desvio],
                   check=True, stdout=subprocess.DEVNULL)
    comprimir(destino, 14, 8)


def comprimir(destino, bits_posicion=14, bits_normal=10):
    """Meshopt deja cada GLB en la cuarta parte; el visor ya trae el descompresor.

    La compresión redondea las posiciones a una rejilla: con 14 bits el paso ronda
    los 0,06 mm en un radiador de un metro; con 16, los 0,015 mm.
    """
    npx = shutil.which("npx")
    if not npx:
        print("  sin npx: el modelo queda sin comprimir")
        return
    subprocess.run([npx, "--yes", COMPRESOR, "meshopt", str(destino), str(destino), "--level", "medium",
                    "--quantize-position", str(bits_posicion), "--quantize-normal", str(bits_normal)], check=True, stdout=subprocess.DEVNULL)


def medir(nombre, esperado):
    """Mide el objeto `nucleo` de la escena y exige que coincida con las cotas del catálogo (mm)."""
    nucleo = bpy.data.objects["nucleo"]
    xs, ys, zs = zip(*(nucleo.matrix_world @ vertice.co for vertice in nucleo.data.vertices))
    medido = [round((max(eje) - min(eje)) * 1000, 3) for eje in (xs, zs, ys)]  # ancho, alto, espesor
    desvio = max(abs(a - b) for a, b in zip(medido, esperado))
    if desvio > TOLERANCIA_MM:
        raise SystemExit(f"{nombre}: el núcleo mide {medido} mm y el catálogo pide {esperado} mm")
    return medido


def medir_nucleo(nombre):
    spec = radiadores.CATALOGO[nombre]
    medido = medir(nombre, [valor * 1000 for valor in spec["nucleo"]])
    return {"sku": spec["sku"], "catalogo": spec["catalogo"], "nucleo_mm": medido, "tubos": spec["tubos"]}


def guardar_medidas(nuevas):
    medidas = json.loads(MEDIDAS.read_text()) if MEDIDAS.exists() else {}
    medidas.update(nuevas)
    MEDIDAS.write_text(json.dumps(dict(sorted(medidas.items())), ensure_ascii=False, indent=2) + "\n")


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
    medidas = {}
    for nombre in args.modelos or disponibles:
        modulo, clave = disponibles[nombre]
        modulo.construir(clave)
        if nombre in radiadores.CATALOGO:
            medidas[nombre] = medir_nucleo(nombre)
            print(f"{nombre}: núcleo de {' x '.join(f'{v:g}' for v in medidas[nombre]['nucleo_mm'])} mm")
        triangulos = lib.triangle_count()
        destino = SALIDA / f"{nombre}.glb"
        lib.export_glb(destino)
        if not args.sin_comprimir:
            comprimir(destino, *((16, 10) if nombre in radiadores.CATALOGO else (14, 8)))
            if nombre in MOVIL:
                aligerar(destino, SALIDA / f"{nombre}-movil.glb", *MOVIL[nombre])
        print(f"{nombre}: {triangulos} triángulos, {destino.stat().st_size / 1024:.0f} KiB")
        if args.vista:
            carpeta = Path(args.vistas)
            carpeta.mkdir(parents=True, exist_ok=True)
            direccion = tuple(float(v) for v in args.direccion.split(","))
            estudio.render(carpeta / f"{nombre}.png", direction=direccion, size=(1000, 800),
                           samples=args.muestras, margin=args.margen)
    if medidas:
        guardar_medidas(medidas)


if __name__ == "__main__":
    main()
