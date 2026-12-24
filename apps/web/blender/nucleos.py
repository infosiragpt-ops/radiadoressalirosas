"""Piezas comunes de los productos del catálogo: materiales, núcleos y herrajes.

El conjunto se arma en metros con el frente en -Y, el ancho en X y la altura en Z. Cada
tanque se describe en coordenadas propias (`Lado`): `u` recorre el tanque desde su centro,
`w` sale del borde del núcleo hacia fuera e `y` es la profundidad.
"""

import math

import numpy as np

import lib
import radiadores

COLORES = {
    "azul": (0.02, 0.30, 0.82), "celeste": (0.10, 0.52, 0.86), "roja": (0.78, 0.05, 0.04), "negra": (0.045, 0.047, 0.052),
    "blanca": (0.42, 0.43, 0.43), "gris": (0.05, 0.20, 0.29), "verde": (0.03, 0.36, 0.10), "amarilla": (0.88, 0.55, 0.02),
}


def materiales():
    mats = radiadores.materiales()
    for nombre, color in COLORES.items():
        mats["tapa_" + nombre] = lib.material("tapa_" + nombre, color, roughness=0.38)
    mats.update({
        # Sobre el fondo blanco de la tienda el aluminio claro se quema: aquí va algo más oscuro.
        "marco": lib.material("aluminio_marco", (0.60, 0.61, 0.625), metallic=1.0, roughness=0.36),
        "tubo": lib.material("aluminio_tubo", (0.64, 0.65, 0.665), metallic=1.0, roughness=0.32),
        "plastico": lib.material("plastico_tanque", (0.016, 0.017, 0.019), roughness=0.5),
        "colada": lib.material("aluminio_colada", (0.43, 0.44, 0.455), metallic=0.9, roughness=0.44),
        "pintado": lib.material("pintura_plata", (0.36, 0.375, 0.395), metallic=0.4, roughness=0.46),
        "grafito": lib.material("pintura_grafito", (0.085, 0.088, 0.095), metallic=0.45, roughness=0.42),
        "negro": lib.material("pintura_negra", (0.016, 0.0165, 0.018), metallic=0.15, roughness=0.42),
        "chapa": lib.material("chapa_aluminio", (0.50, 0.51, 0.525), metallic=0.95, roughness=0.38),
        "cobre": lib.material("cobre", (0.62, 0.27, 0.13), metallic=1.0, roughness=0.3),
        "bronce_viejo": lib.material("bronce_soldado", (0.50, 0.33, 0.16), metallic=1.0, roughness=0.36),
        "oro": lib.material("laton", (0.66, 0.46, 0.17), metallic=1.0, roughness=0.26),
        "inox": lib.material("acero_inoxidable", (0.50, 0.505, 0.505), metallic=1.0, roughness=0.26),
        "teal": lib.material("pintura_turquesa", (0.02, 0.30, 0.33), roughness=0.4),
        "verde_motor": lib.material("pintura_verde", (0.03, 0.26, 0.13), roughness=0.4),
        "blanco": lib.material("plastico_blanco", (0.80, 0.80, 0.77), roughness=0.4),
        "natural": lib.material("plastico_natural", (0.40, 0.41, 0.385), roughness=0.36),
    })
    return mats


class Lado:
    """Sistema de coordenadas de un tanque: izq, der, sup o inf."""

    def __init__(self, clave, ancho, alto):
        self.clave, self.ancho, self.alto = clave, ancho, alto
        self.vertical = clave in ("izq", "der")
        self.largo = alto if self.vertical else ancho
        self.signo = 1 if clave in ("der", "sup") else -1
        self.borde = (ancho if self.vertical else alto) / 2

    def p(self, u, w, y=0.0):
        fuera = self.signo * (self.borde + w)
        return (fuera, y, u) if self.vertical else (u, y, fuera)

    def d(self, du, dw, dy=0.0):
        return (self.signo * dw, dy, du) if self.vertical else (du, dy, self.signo * dw)

    def uwy(self, p):
        fuera, a_lo_largo = (p[..., 0], p[..., 2]) if self.vertical else (p[..., 2], p[..., 0])
        return a_lo_largo, fuera * self.signo - self.borde, p[..., 1]

    def pos(self, fraccion):
        """De 0..1 (abajo-arriba o izquierda-derecha) a metros desde el centro."""
        return (fraccion - 0.5) * self.largo

    def caja(self, nombre, u, w, y, mat, bevel=0.0, segments=1):
        """Caja dada por intervalos (u0, u1), (w0, w1), (y0, y1)."""
        a, b = self.p(u[0], w[0], y[0]), self.p(u[1], w[1], y[1])
        centro = tuple((m + n) / 2 for m, n in zip(a, b))
        tamano = tuple(abs(m - n) for m, n in zip(a, b))
        return lib.box(nombre, tamano, centro, mat, bevel=bevel, segments=segments)

    def limites(self, u, w, y):
        a, b = np.array(self.p(u[0], w[0], y[0])), np.array(self.p(u[1], w[1], y[1]))
        return np.minimum(a, b), np.maximum(a, b)


def aletas(mats, tono=1.0):
    clave = f"_aletas_{tono}"
    if clave not in mats:
        mats[clave] = radiadores.textura_aletas() if tono == 1.0 else _aletas_negras()
    return mats[clave]


def _aletas_negras():
    material = radiadores.textura_aletas()
    copia = material.copy()
    copia.name = "aletas_negras"
    bsdf = next(n for n in copia.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    entrada = bsdf.inputs["Base Color"]
    for enlace in list(entrada.links):
        copia.node_tree.links.remove(enlace)
    entrada.default_value = (0.030, 0.031, 0.034, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.3
    return copia


def nucleo(ancho, alto, fondo, tubos, mats, horizontal, grosor=0.0022, paso_aletas=0.0032, hundido=0.0014, negro=False):
    """Tubos planos con aletas entre ellos; mide exactamente ancho x alto x fondo."""
    frente, largo = (alto, ancho) if horizontal else (ancho, alto)
    paso = frente / tubos
    material = aletas(mats, 0.5 if negro else 1.0)
    tubo = mats["negro"] if negro else mats["tubo"]
    m, n, f = frente / 2, largo / 2, fondo / 2

    def coloca(a, y, b):
        return (b, y, a) if horizontal else (a, y, b)

    # Aletas: cara frontal y posterior con textura, y los cuatro cantos lisos.
    vertices, caras, uvs = [], [], []
    h = f - hundido
    for y in (-h, h):
        base = len(vertices)
        vertices += [coloca(-m, y, -n), coloca(m, y, -n), coloca(m, y, n), coloca(-m, y, n)]
        caras.append(tuple(range(base, base + 4)))
        uvs += [(0, 0), (tubos, 0), (tubos, largo / (4 * paso_aletas)), (0, largo / (4 * paso_aletas))]
    for (a0, b0), (a1, b1) in (((-m, -n), (m, -n)), ((m, -n), (m, n)), ((m, n), (-m, n)), ((-m, n), (-m, -n))):
        base = len(vertices)
        vertices += [coloca(a0, -h, b0), coloca(a1, -h, b1), coloca(a1, h, b1), coloca(a0, h, b0)]
        caras.append(tuple(range(base, base + 4)))
        uvs += [(0.5, 0.0)] * 4
    bloque = lib.mesh_object("nucleo_aletas", vertices, caras, material, recalc=False)
    malla = bloque.data
    _orientar_fuera(malla)
    capa = malla.uv_layers.new(name="UVMap")
    for bucle in malla.loops:
        capa.data[bucle.index].uv = uvs[bucle.vertex_index]

    # Tubos: solo se ven la nariz delantera y la trasera, así que cada una es una media caña.
    vertices, caras = [], []
    media = grosor / 2
    nariz = min(media, 0.0022)
    seccion = [(-media, h - 0.001), (-media, f - nariz), (-media * 0.62, f - nariz * 0.25), (0.0, f), (media * 0.62, f - nariz * 0.25),
               (media, f - nariz), (media, h - 0.001)]
    for i in range(tubos):
        a = -m + paso * (i + 0.5)
        for cara in (-1, 1):
            base = len(vertices)
            for b in (-n, n):
                vertices += [coloca(a + da, cara * y, b) for da, y in seccion]
            k = len(seccion)
            for j in range(k - 1):
                cuad = (base + j, base + j + 1, base + k + j + 1, base + k + j)
                caras.append(cuad if (cara > 0) == horizontal else cuad[::-1])
    haz = lib.mesh_object("nucleo_tubos", vertices, caras, tubo, sharp=70, recalc=False)
    return lib.join("nucleo", [bloque, haz])


def _orientar_fuera(malla):
    for poligono in malla.polygons:
        if poligono.normal.dot(poligono.center) < 0:
            poligono.flip()
    malla.update()


# --- Herrajes ------------------------------------------------------------------------------

def barra(nombre, a, b, radio, mat, segmentos=10):
    centro = [(m + n) / 2 for m, n in zip(a, b)]
    eje = [n - m for m, n in zip(a, b)]
    return lib.cylinder(nombre, radio, math.dist(a, b), centro, eje, mat, segments=segmentos)


def anillo(nombre, centro, eje, radio, mats, material, ancho=0.0045, alto=0.0022):
    """Cordón de retención de una manguera."""
    return lib.lathe(nombre, [(radio - 0.0005, -ancho), (radio + alto * 0.8, -ancho * 0.45), (radio + alto, 0.0),
                              (radio + alto * 0.8, ancho * 0.45), (radio - 0.0005, ancho)], centro, eje, material, segments=26, sharp=70)


def tapa(nombre, punta, eje, radio, color, mats, largo=0.020):
    """Tapa protectora de plástico encajada en la punta de una toma."""
    r = radio * 1.075 + 0.0015
    return lib.lathe(nombre, [(r + 0.0030, -largo), (r + 0.0036, -largo + 0.002), (r + 0.0030, -largo + 0.0045), (r, -largo + 0.0052),
                              (r * 0.992, 0.0015), (r * 0.965, 0.0042), (r * 0.90, 0.0055), (r * 0.72, 0.0055), (r * 0.69, 0.0035),
                              (0.0, 0.0035)], punta, eje, mats["tapa_" + color], segments=32, sharp=40)


def chapa_perforada(nombre, puntos_xz, y0, y1, mat, bevel=0.0012):
    return lib.prism_y(nombre, puntos_xz, min(y0, y1), max(y0, y1), mat, bevel=bevel, segments=1)


def oreja(nombre, a, b, radio, y0, y1, mat, mats, paso=0.0058):
    """Chapa de fijación: una punta redonda con agujero en `b` que nace en `a` (puntos xz)."""
    ax, az = a
    bx, bz = b
    largo = math.hypot(bx - ax, bz - az)
    if largo < 1e-4:
        ax, largo = ax - 1e-3, 1e-3
    ux, uz = (bx - ax) / largo, (bz - az) / largo
    angulo = math.atan2(uz, ux)
    puntos = [(ax + uz * radio * 1.25, az - ux * radio * 1.25)]
    for i in range(9):
        t = angulo - math.pi / 2 + math.pi * i / 8
        puntos.append((bx + radio * math.cos(t), bz + radio * math.sin(t)))
    puntos.append((ax - uz * radio * 1.25, az + ux * radio * 1.25))
    centro = (bx, (y0 + y1) / 2, bz)
    grosor = abs(y1 - y0)
    return [
        chapa_perforada(nombre, puntos, y0, y1, mat),
        lib.tube(nombre + "_buje", paso * 1.75, paso, grosor + 0.003, centro, (0, 1, 0), mats["acero"], segments=16),
        lib.cylinder(nombre + "_paso", paso * 1.01, grosor + 0.0012, centro, (0, 1, 0), mats["sombra"], segments=14),
    ]


def ojal(nombre, x, z, fondo, mats, radio=0.011):
    return [
        lib.cylinder(nombre, radio * 1.75, fondo * 0.60, (x, 0, z), (0, 1, 0), mats["plastico"], segments=20, chamfer=0.0025),
        lib.tube(nombre + "_casquillo", radio, radio * 0.55, fondo * 0.64, (x, 0, z), (0, 1, 0), mats["marco"], segments=16),
        lib.cylinder(nombre + "_paso", radio * 0.56, fondo * 0.57, (x, 0, z), (0, 1, 0), mats["sombra"], segments=12),
    ]
