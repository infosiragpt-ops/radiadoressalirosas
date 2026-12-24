"""Genera el modelo 3D y las imágenes de todos los productos del catálogo.

    python catalogo3d.py                       # los 181 que se arman desde su ficha
    python catalogo3d.py 5733 5742             # solo esos
    python catalogo3d.py --parte 1/4           # un cuarto del trabajo, para repartir núcleos
    python catalogo3d.py --solo modelos        # sin volver a fotografiar

Deja en `public/productos/<id>/`:

- `modelo.glb`: la pieza, comprimida. El objeto `nucleo` mide lo que dice el catálogo.
- `render.webp` y `render-tarjeta.webp`: fotografía de estudio.
- `medidas.webp` y `medidas-mini.webp`: plano acotado, si el catálogo publica las medidas.
- `foto.webp` y `foto-mini.webp`: la foto del repuesto real.

y anota cada núcleo medido en `src/modelos/catalogo.json`, que es lo que lee la web.
Los cinco radiadores de `radiadores.py` tienen modelo propio y no pasan por aquí.
"""

import argparse
import fcntl
import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import bpy  # noqa: E402

import construir  # noqa: E402
import fichas  # noqa: E402
import lib  # noqa: E402
import medidas  # noqa: E402
import productos  # noqa: E402
import render_producto  # noqa: E402

DESTINO = AQUI.parent / "public" / "productos"
REGISTRO = AQUI.parent / "src" / "modelos" / "catalogo.json"
VISTA = (-0.62, -1.0, 0.3)


def anotar(numero, datos):
    """Guarda el producto en el registro; el candado permite varios procesos a la vez."""
    REGISTRO.touch()
    with REGISTRO.open("r+") as archivo:
        fcntl.flock(archivo, fcntl.LOCK_EX)
        registro = json.loads(archivo.read() or "{}")
        registro[numero] = datos
        filas = (f'  "{k}": {json.dumps(registro[k], ensure_ascii=False)}' for k in sorted(registro, key=int))
        archivo.seek(0)
        archivo.truncate()
        archivo.write("{\n" + ",\n".join(filas) + "\n}\n")


def modelo(numero, carpeta):
    datos = productos.construir(numero)
    ficha = {"sku": datos["sku"], "familia": datos["familia"]}
    if "nucleo_mm" in datos:
        ficha.update(catalogo=datos["catalogo"], nucleo_mm=construir.medir(numero, datos["nucleo_mm"]))
        if "nota" in datos:
            ficha["nota"] = datos["nota"]
    lib.quitar_uv_sin_textura()
    destino = carpeta / "modelo.glb"
    lib.export_glb(destino)
    construir.comprimir(destino, 16 if "nucleo_mm" in datos else 14, 8)
    anotar(numero, ficha)
    return destino.stat().st_size / 1024


def escena(numero, hilos):
    datos = productos.construir(numero)
    if hilos:
        bpy.context.scene.render.threads_mode = "FIXED"
        bpy.context.scene.render.threads = hilos
    return datos


def imagenes(numero, carpeta, muestras, hilos=0):
    datos = escena(numero, hilos)
    render_producto.fotografiar(carpeta, VISTA, muestras, lado=840, tarjeta=520, calidad=(84, 80), rapido=True)
    if "nucleo_mm" in datos:
        escena(numero, hilos)
        spec = {"sku": datos["sku"], "catalogo": datos["catalogo"], "nucleo": [v / 1000 for v in datos["nucleo_mm"]]}
        render_producto.acotar(carpeta, spec, max(8, muestras // 2), tomada=760, salida=1100, mini=320, calidad=(82, 74), rapido=True)
    render_producto.copiar_foto(medidas.productos()[numero], carpeta, 1000, 320, (78, 72))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("productos", nargs="*")
    parser.add_argument("--solo", choices=("modelos", "imagenes"))
    parser.add_argument("--muestras", type=int, default=14)
    parser.add_argument("--parte", default="1/1", help="qué parte del trabajo hace este proceso, p. ej. 2/4")
    parser.add_argument("--hilos", type=int, default=0, help="hilos de Cycles (0: todos)")
    args = parser.parse_args()
    parte, partes = map(int, args.parte.split("/"))
    for numero in (args.productos or list(map(str, fichas.FICHAS)))[parte - 1::partes]:
        inicio = time.time()
        carpeta = DESTINO / numero
        carpeta.mkdir(parents=True, exist_ok=True)
        peso = modelo(numero, carpeta) if args.solo != "imagenes" else 0
        if args.solo != "modelos":
            imagenes(numero, carpeta, args.muestras, args.hilos)
        print(f"LISTO {numero}: {peso:.0f} KiB, {time.time() - inicio:.0f} s", flush=True)


if __name__ == "__main__":
    main()
