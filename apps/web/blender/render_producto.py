"""Imágenes de producto para el catálogo: render de estudio, plano de medidas y foto.

    python render_producto.py                       # todos los productos
    python render_producto.py radiador-bhtd5292     # solo uno
    python render_producto.py --solo medidas        # solo los planos acotados

Por cada producto deja en `public/productos/<código>/`:

- `render.webp` y `render-tarjeta.webp`: fotografía de estudio (Cycles) del modelo.
- `medidas.webp`: vista frontal sin perspectiva con el núcleo acotado en milímetros.
- `foto.webp` y `foto-mini.webp`: la foto del repuesto que ya trae el catálogo.
"""

import argparse
import json
import math
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import estudio  # noqa: E402
import numpy  # noqa: E402
import radiadores  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

WEB = AQUI.parent
PRODUCTOS = WEB / "public" / "productos"
CATALOGO_JSON = WEB.parent.parent / "data" / "catalog.json"
FUENTE = WEB / "public" / "fonts" / "barlow-condensed-bold.woff2"

TINTA = (17, 43, 67)       # --shop-ink
ACENTO = (189, 68, 1)      # --shop-accent
TENUE = (83, 100, 116)     # --shop-muted
LADO = 1400
SOBREMUESTREO = 2
AIRE_FICHA = 1.24     # aire alrededor de la pieza en la imagen grande
AIRE_TARJETA = 1.07   # y en la tarjeta

# El radiador BHTB4763002 tiene su propia función y solo lleva render de estudio.
MODELOS = {"radiador-bhtb4763002": {"sku": "BHTB4763002", "direccion": (-0.62, -1.0, 0.3)}}
MODELOS.update({nombre: {"sku": spec["sku"], "direccion": (-0.62, -1.0, 0.3)}
                for nombre, spec in radiadores.CATALOGO.items()})


def carpeta(sku):
    destino = PRODUCTOS / sku.lower()
    destino.mkdir(parents=True, exist_ok=True)
    return destino


def guardar(imagen, destino, calidad):
    imagen.save(destino, "WEBP", quality=calidad, method=6)
    print(f"{destino.relative_to(WEB)}: {destino.stat().st_size / 1024:.0f} KiB")


def sobre_blanco(capa):
    """Pasa el render a fondo blanco; la sombra del suelo se desvanece antes de llegar al borde."""
    lado = capa.width
    pixeles = numpy.asarray(capa).astype(numpy.float32) / 255
    alfa = pixeles[..., 3]
    eje = numpy.arange(lado, dtype=numpy.float32)
    al_borde = numpy.minimum(eje, lado - 1 - eje) / (lado * 0.11)
    rampa = numpy.clip(al_borde, 0, 1)
    rampa = rampa * rampa * (3 - 2 * rampa)
    difuminado = numpy.minimum.outer(rampa, rampa)
    alfa = numpy.where(alfa > 0.985, alfa, alfa * difuminado)[..., None]
    color = pixeles[..., :3] * alfa + (1 - alfa)
    return Image.fromarray((numpy.clip(color, 0, 1) * 255 + 0.5).astype(numpy.uint8), "RGB")


def fotografiar(destino, direccion, muestras, lado=LADO, tarjeta=640, calidad=(88, 82), rapido=False):
    """Fotografía de estudio de lo que haya en la escena: imagen grande y tarjeta."""
    temporal = destino / "render.png"
    estudio.render(temporal, direction=direccion, size=(lado, lado), samples=muestras,
                   margin=AIRE_FICHA, transparent=True, rapido=rapido)
    capa = Image.open(temporal).convert("RGBA")
    temporal.unlink()
    guardar(sobre_blanco(capa), destino / "render.webp", calidad[0])
    # La tarjeta del catálogo es pequeña: la misma toma, recortada para que la pieza la llene.
    borde = round(lado * (1 - AIRE_TARJETA / AIRE_FICHA) / 2)
    recorte = capa.crop((borde, borde, lado - borde, lado - borde))
    guardar(sobre_blanco(recorte).resize((tarjeta, tarjeta), Image.LANCZOS), destino / "render-tarjeta.webp", calidad[1])


def render_estudio(nombre, datos, muestras):
    radiadores.construir(nombre)
    fotografiar(carpeta(datos["sku"]), datos["direccion"], muestras)


def milimetros(valor):
    """1028.7 -> '1028,7 mm'; 936.625 -> '936,63 mm', con el mismo redondeo que la ficha de la web."""
    texto = f"{math.floor(round(valor, 3) * 100 + 0.5 + 1e-6) / 100:.2f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",") + " mm"


def _flecha(lienzo, punta, direccion, tamano, color):
    dx, dy = direccion
    px, py = -dy, dx
    x, y = punta
    lienzo.polygon([(x, y), (x - dx * tamano + px * tamano * 0.32, y - dy * tamano + py * tamano * 0.32),
                    (x - dx * tamano - px * tamano * 0.32, y - dy * tamano - py * tamano * 0.32)], fill=color)


def _rotulo(imagen, texto, centro, fuente, color, vertical=False):
    """Texto centrado sobre un fondo blanco que corta la línea de cota."""
    caja = fuente.getbbox(texto)
    ancho, alto = caja[2] - caja[0], caja[3] - caja[1]
    margen = round(fuente.size * 0.28)
    placa = Image.new("RGBA", (ancho + 2 * margen, alto + 2 * margen), (255, 255, 255, 255))
    ImageDraw.Draw(placa).text((margen - caja[0], margen - caja[1]), texto, font=fuente, fill=color)
    if vertical:
        placa = placa.rotate(90, expand=True)
    imagen.alpha_composite(placa, (round(centro[0] - placa.width / 2), round(centro[1] - placa.height / 2)))


def plano_medidas(nombre, datos, muestras):
    spec = radiadores.CATALOGO[nombre]
    radiadores.construir(nombre)
    acotar(carpeta(datos["sku"]), spec, muestras)


def acotar(destino, spec, muestras, tomada=LADO, salida=LADO, mini=640, calidad=(86, 78), rapido=False):
    """Vista frontal sin perspectiva con el ancho y el alto del núcleo acotados.

    `spec` trae `sku`, `catalogo` (las cotas como las escribe el catálogo) y `nucleo` en metros.
    `tomada` es el lado del render y `salida` el de la imagen final.
    """
    temporal = destino / "medidas.png"
    vista = estudio.render(temporal, direction=(0.0, -1.0, 0.0), size=(tomada, tomada), samples=muestras,
                           margin=1.44, floor=False, ortho=True, rapido=rapido)
    k = SOBREMUESTREO
    imagen = Image.open(temporal).convert("RGBA").resize((LADO * k, LADO * k), Image.LANCZOS)
    temporal.unlink()
    lienzo = ImageDraw.Draw(imagen)
    escala = vista["pixeles_por_metro"] * k * LADO / tomada
    cx, cz = vista["centro"]

    def a_pixel(x, z):
        return (LADO * k / 2 + (x - cx) * escala, LADO * k / 2 - (z - cz) * escala)

    ancho, alto, espesor = spec["nucleo"]
    izquierda, abajo = a_pixel(-ancho / 2, -alto / 2)
    derecha, arriba = a_pixel(ancho / 2, alto / 2)
    borde_izquierdo, borde_inferior = a_pixel(*vista["bajo"])
    linea, fina, punta = 3 * k, 2 * k, 20 * k
    # Tamaños pensados para un teléfono, donde la imagen se ve a un cuarto de su ancho.
    grande = ImageFont.truetype(str(FUENTE), 62 * k)
    media = ImageFont.truetype(str(FUENTE), 44 * k)
    chica = ImageFont.truetype(str(FUENTE), 36 * k)

    # Ancho: debajo de la pieza.
    cota_y = borde_inferior + 80 * k
    for x in (izquierda, derecha):
        lienzo.line([(x, abajo + 10 * k), (x, cota_y + 16 * k)], fill=TENUE, width=fina)
    lienzo.line([(izquierda, cota_y), (derecha, cota_y)], fill=ACENTO, width=linea)
    _flecha(lienzo, (izquierda, cota_y), (-1, 0), punta, ACENTO)
    _flecha(lienzo, (derecha, cota_y), (1, 0), punta, ACENTO)
    _rotulo(imagen, milimetros(ancho * 1000), ((izquierda + derecha) / 2, cota_y), grande, TINTA)

    # Alto: a la izquierda de la pieza.
    cota_x = borde_izquierdo - 80 * k
    for y in (arriba, abajo):
        lienzo.line([(izquierda - 10 * k, y), (cota_x - 16 * k, y)], fill=TENUE, width=fina)
    lienzo.line([(cota_x, arriba), (cota_x, abajo)], fill=ACENTO, width=linea)
    _flecha(lienzo, (cota_x, arriba), (0, -1), punta, ACENTO)
    _flecha(lienzo, (cota_x, abajo), (0, 1), punta, ACENTO)
    _rotulo(imagen, milimetros(alto * 1000), (cota_x, (arriba + abajo) / 2), grande, TINTA, vertical=True)

    # Cabecera y espesor.
    lienzo = ImageDraw.Draw(imagen)
    margen = 56 * k
    lienzo.text((margen, margen), "MEDIDAS DEL NÚCLEO", font=media, fill=TINTA)
    cabecera = f"Código {spec['sku']}  ·  catálogo: {spec['catalogo']}"
    while chica.getlength(cabecera) > (LADO - 112) * k:
        chica = chica.font_variant(size=chica.size - k)
    lienzo.text((margen, margen + 56 * k), cabecera, font=chica, fill=TENUE)
    pie = f"Espesor del núcleo: {milimetros(espesor * 1000)}"
    caja = media.getbbox(pie)
    lienzo.text((LADO * k - margen - (caja[2] - caja[0]), LADO * k - margen - (caja[3] - caja[1]) - caja[1]),
                pie, font=media, fill=TINTA)

    final = imagen.convert("RGB").resize((LADO, LADO), Image.LANCZOS)
    guardar(final.resize((salida, salida), Image.LANCZOS), destino / "medidas.webp", calidad[0])
    guardar(final.resize((mini, mini), Image.LANCZOS), destino / "medidas-mini.webp", calidad[1])


def foto_catalogo(datos):
    productos = json.loads(CATALOGO_JSON.read_text())["products"]
    producto = next((p for p in productos if p["sku"].upper() == datos["sku"].upper()), None)
    if not producto:
        return
    copiar_foto(producto, carpeta(datos["sku"]))


def copiar_foto(producto, destino, lado=1200, mini=360, calidad=(80, 76)):
    """Copia optimizada de la foto del repuesto que ya publica el catálogo."""
    origen = WEB / "public" / producto["image"]["localPath"].lstrip("/")
    if not origen.exists():
        print(f"sin foto de catálogo: {origen}")
        return
    foto = Image.open(origen).convert("RGB")
    grande = foto.copy()
    grande.thumbnail((lado, lado), Image.LANCZOS)
    guardar(grande, destino / "foto.webp", calidad[0])
    foto.thumbnail((mini, mini), Image.LANCZOS)
    guardar(foto, destino / "foto-mini.webp", calidad[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modelos", nargs="*")
    parser.add_argument("--solo", choices=("estudio", "medidas", "foto"))
    parser.add_argument("--muestras", type=int, default=128)
    args = parser.parse_args()
    for nombre in args.modelos or MODELOS:
        datos = MODELOS[nombre]
        if args.solo in (None, "estudio"):
            render_estudio(nombre, datos, args.muestras)
        if nombre in radiadores.CATALOGO:
            if args.solo in (None, "medidas"):
                plano_medidas(nombre, datos, max(32, args.muestras // 2))
            if args.solo in (None, "foto"):
                foto_catalogo(datos)


if __name__ == "__main__":
    main()
