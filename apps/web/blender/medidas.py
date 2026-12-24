"""Lee del catálogo las medidas del núcleo de cada producto.

El nombre trae tres cotas en pulgadas (con fracciones), milímetros, centímetros o metros,
en cualquier orden: `36″ x 30 3/4″ x 2 1/4″`, `800x 748 x 48`, `0.82 x 0.607 x 0.05`…
La menor es el espesor; las otras dos son ancho y alto según la orientación de la ficha.
"""

import json
import re
from pathlib import Path

CATALOGO = Path(__file__).resolve().parents[3] / "data" / "catalog.json"
PULGADA = 25.4

# Cotas del catálogo que no pueden ser literales. Cada una dice qué se leyó en su lugar.
CORRECCIONES = {
    "5735": ("26 15/15″ se leyó como 26 15/16″", [40.25 * PULGADA, 26.9375 * PULGADA, 2.1875 * PULGADA]),
    "5928": ("el espesor, 48, está en milímetros y el resto en pulgadas", [35.5 * PULGADA, 28.25 * PULGADA, 48.0]),
    "5976": ("un condensador no mide 150 mm de espesor: se usaron 15 mm", [950.0, 450.0, 15.0]),
    "6096": ("35.8 se leyó como 358 mm", [650.0, 358.0, 62.0]),
}


def productos():
    datos = json.loads(CATALOGO.read_text())
    lista = datos["products"] if isinstance(datos, dict) else datos
    return {str(p["id"]): p for p in lista}


def _numero(texto):
    """Una cota escrita como `30 3/4`, `2″ 3/16`, `1.194` o `11`."""
    partes = re.findall(r"\d+/\d+|\d*\.\d+|\d+", texto)
    total = 0.0
    for parte in partes:
        if "/" in parte:
            a, b = parte.split("/")
            total += int(a) / int(b)
        else:
            total += float(parte)
    return total, "/" in texto


def texto_de_medidas(producto):
    """El tramo del nombre que contiene las tres cotas, tal como está escrito."""
    nombre = producto["name"].replace("”", "″").replace("“", "″").replace('"', "″")
    for tramo in reversed(re.split(r"\s/\s|\s/$|–", nombre)):
        tramo = tramo.strip(" /")
        cotas = re.split(r"\s*[x×]\s*", tramo)
        if len(cotas) >= 3 and all(re.search(r"\d", c) for c in cotas[-3:]):
            hallado = re.search(r"(\d[\d.\s/″]*)\s*[x×]\s*([\d.\s/″]+)\s*[x×]\s*([\d.\s/″]+)$", tramo)
            if hallado:
                return re.sub(r"\s+", " ", hallado.group(0)).strip()
    return None


def cotas_mm(producto):
    """Las tres cotas en milímetros y el texto original, o (None, None)."""
    numero = str(producto["id"])
    texto = texto_de_medidas(producto)
    if not texto:
        return None, None
    if numero in CORRECCIONES:
        return list(CORRECCIONES[numero][1]), texto
    valores, fracciones = zip(*(_numero(c) for c in re.split(r"[x×]", texto)))
    mayor = max(valores)
    if "″" in texto or any(fracciones):
        factor = PULGADA
    elif mayor < 3:
        factor = 1000.0
    elif mayor < 60 and all(v == int(v) for v in valores[:2]) and min(valores) <= 3:
        factor = PULGADA
    elif mayor < 100:
        factor = 10.0
    else:
        factor = 1.0
    return [v * factor for v in valores], texto


def nucleo_mm(producto, orientacion):
    """(ancho, alto, espesor) en milímetros, o None si el catálogo no los da."""
    cotas, texto = cotas_mm(producto)
    if not cotas:
        return None, None
    espesor = min(cotas)
    resto = list(cotas)
    resto.remove(espesor)
    mayor, menor = max(resto), min(resto)
    ancho, alto = (mayor, menor) if orientacion == "A" else (menor, mayor)
    return (ancho, alto, espesor), texto


if __name__ == "__main__":
    from fichas import FICHAS
    for numero, producto in productos().items():
        ficha = FICHAS.get(numero, {})
        medida, texto = nucleo_mm(producto, ficha.get("orientacion", "A"))
        print(numero, ficha.get("familia", "propio"), "|", texto, "→", [round(v, 1) for v in medida] if medida else None)
