"""Render de estudio (Cycles) del radiador BHTB4763002 para el catálogo.

    python render_producto.py
"""

import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import estudio  # noqa: E402
import radiadores  # noqa: E402
from PIL import Image  # noqa: E402

DESTINO = AQUI.parent / "public" / "productos" / "bhtb4763002" / "render.webp"
TARJETA = DESTINO.with_name("render-tarjeta.webp")  # portada de la tarjeta y miniaturas


def main():
    radiadores.construir("radiador-bhtb4763002")
    temporal = DESTINO.with_suffix(".png")
    estudio.render(temporal, direction=(-0.62, -1.0, 0.3), size=(1400, 1400), samples=160, margin=1.08)
    imagen = Image.open(temporal).convert("RGB")
    imagen.save(DESTINO, "WEBP", quality=88, method=6)
    imagen.resize((640, 640), Image.LANCZOS).save(TARJETA, "WEBP", quality=80, method=6)
    temporal.unlink()
    for archivo in (DESTINO, TARJETA):
        print(f"{archivo}: {archivo.stat().st_size / 1024:.0f} KiB")


if __name__ == "__main__":
    main()
