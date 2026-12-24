"""Radiadores e intercooler para la portada y las fichas de producto.

`radiador_bhtb4763002` sigue las fotos del repuesto real: núcleo de aluminio de
36" x 30 3/4" x 2 1/4", tanques plásticos superior e inferior con nervaduras,
cuatro bocas con tapas (tres negras y una azul), grifo de purga de bronce y
canales laterales de aluminio.

Los radiadores de `CATALOGO` salen de `radiador_plastico`: el núcleo mide
exactamente lo que indica el catálogo (ancho x alto x espesor) y queda como
objeto aparte, `nucleo`, para poder comprobarlo en el GLB. Tanques, bocas y
soportes siguen la foto de cada repuesto; sus cotas son estimadas.
"""

import math

import bpy
from mathutils import Matrix

import lib

PULGADA = 0.0254


def materiales():
    return {
        "marco": lib.material("aluminio", (0.80, 0.81, 0.82), metallic=1.0, roughness=0.34),
        "fundido": lib.material("aluminio_fundido", (0.62, 0.63, 0.65), metallic=1.0, roughness=0.5),
        "plastico": lib.material("plastico_negro", (0.028, 0.03, 0.034), roughness=0.52),
        "tapa_negra": lib.material("tapa_negra", (0.045, 0.047, 0.052), roughness=0.38),
        "tapa_azul": lib.material("tapa_azul", (0.02, 0.30, 0.82), roughness=0.36),
        "tapa_roja": lib.material("tapa_roja", (0.78, 0.05, 0.04), roughness=0.36),
        "bronce": lib.material("bronce", (0.83, 0.60, 0.24), metallic=1.0, roughness=0.3),
        "sombra": lib.material("hueco", (0.01, 0.01, 0.012), roughness=0.9),
        "verde": lib.material("marca_verde", (0.05, 0.62, 0.2), roughness=0.5),
        "tubo": lib.material("tubo_aluminio", (0.84, 0.85, 0.86), metallic=1.0, roughness=0.3),
        "goma": lib.material("goma", (0.02, 0.02, 0.022), roughness=0.82),
        "acero": lib.material("acero_cincado", (0.74, 0.74, 0.70), metallic=1.0, roughness=0.36),
        "tapa_gris": lib.material("tapa_gris", (0.05, 0.20, 0.29), roughness=0.4),
    }


def textura_panal():
    """Mosaico repetible de un tubo plano y sus aletas onduladas."""
    ancho, alto, ondas = 64, 64, 6
    altura = [[0.0] * ancho for _ in range(alto)]
    for fila in range(alto):
        onda = 0.5 + 0.5 * math.cos(math.tau * ondas * fila / alto)
        for columna in range(ancho):
            u = (columna + 0.5) / ancho
            tubo = max(0.0, 1.0 - abs(u - 0.5) / 0.13)
            tubo = min(1.0, tubo * 2.2)
            aleta = 0.25 + 0.55 * onda
            altura[fila][columna] = max(tubo, aleta * (1.0 - tubo))
    color, normal = [], []
    for fila in range(alto):
        fila_color, fila_normal = [], []
        for columna in range(ancho):
            h = altura[fila][columna]
            dx = altura[fila][(columna + 1) % ancho] - altura[fila][(columna - 1) % ancho]
            dy = altura[(fila + 1) % alto][columna] - altura[(fila - 1) % alto][columna]
            nx, ny, nz = -dx * 2.4, -dy * 2.4, 1.0
            largo = math.sqrt(nx * nx + ny * ny + nz * nz)
            fila_normal.append((nx / largo * 0.5 + 0.5, ny / largo * 0.5 + 0.5, nz / largo * 0.5 + 0.5, 1.0))
            tono = 0.34 + 0.52 * h
            fila_color.append((tono, tono * 1.005, tono * 1.02, 1.0))
        color.append(fila_color)
        normal.append(fila_normal)
    base = lib.image_from_pixels("panal_color", ancho, alto, color)
    relieve = lib.image_from_pixels("panal_normal", ancho, alto, normal, colorspace="Non-Color")
    return lib.textured_material("panal_aluminio", base, relieve, metallic=0.7, roughness=0.46)


def nucleo(nombre, ancho, alto, fondo, material, paso=0.0135, horizontal=False):
    """Bloque del panal con UV repetidas en las caras frontal y posterior."""
    obj = lib.box(nombre, (ancho, fondo, alto), (0, 0, 0), material)
    malla = obj.data
    uv = malla.uv_layers.new(name="UVMap")
    for poligono in malla.polygons:
        frontal = abs(poligono.normal.y) > 0.9
        for indice in poligono.loop_indices:
            x, _, z = malla.vertices[malla.loops[indice].vertex_index].co
            if not frontal:
                uv.data[indice].uv = (0.5, 0.02)
            elif horizontal:
                uv.data[indice].uv = (z / paso, x / paso)
            else:
                uv.data[indice].uv = (x / paso, z / paso)
    return obj


def boca(nombre, centro, direccion, radio, largo, mats, tapa):
    """Boca de manguera con reborde y tapa protectora."""
    piezas = [
        lib.lathe(nombre + "_cuello", [
            (radio * 1.22, 0.0), (radio * 1.22, 0.007), (radio, 0.011),
            (radio, largo * 0.62), (radio * 1.06, largo * 0.68), (radio, largo * 0.74),
        ], centro, direccion, mats["plastico"], segments=28),
    ]
    inicio = largo * 0.55
    piezas.append(lib.lathe(nombre + "_tapa", [
        (radio * 1.2, inicio), (radio * 1.24, inicio + 0.004), (radio * 1.24, inicio + 0.012),
        (radio * 1.17, inicio + 0.014), (radio * 1.17, largo - 0.005), (radio * 1.11, largo),
        (0.0, largo),
    ], centro, direccion, mats[tapa], segments=28))
    return piezas


def grifo(nombre, centro, mats):
    """Grifo de purga de bronce con manija en T."""
    x, y, z = centro
    return [
        lib.lathe(nombre + "_base", [(0.011, 0.0), (0.011, 0.008), (0.0075, 0.010), (0.0075, 0.026),
                                     (0.010, 0.028), (0.010, 0.034), (0.0, 0.034)],
                  centro, (0, 0, 1), mats["bronce"], segments=14),
        lib.box(nombre + "_manija", (0.036, 0.007, 0.006), (x, y, z + 0.038), mats["bronce"], bevel=0.002),
    ]


def tanque_horizontal(nombre, ancho, fondo, alto, z0, mats, arriba=True, nervios=44):
    """Tanque plástico a lo ancho del núcleo, con pestaña y nervaduras verticales."""
    signo = 1 if arriba else -1
    seccion = lib.rounded_section(fondo / 2, 0.0, alto, top=fondo * 0.32, bottom=0.004, steps=4)
    perfil = [(y, z0 + signo * z) for y, z in seccion]
    piezas = [
        lib.prism_x(nombre, perfil, -ancho / 2, ancho / 2, mats["plastico"], bevel=0.004),
        lib.box(nombre + "_pestana", (ancho + 0.012, fondo + 0.014, 0.012),
                (0, 0, z0 + signo * 0.006), mats["plastico"], bevel=0.002),
    ]
    medio = z0 + signo * alto * 0.40
    piezas.append(lib.box(nombre + "_cordon", (ancho - 0.02, fondo + 0.010, 0.006), (0, 0, medio), mats["plastico"]))
    for indice in range(nervios):
        x = -ancho / 2 + ancho * (indice + 0.5) / nervios
        piezas.append(lib.box(f"{nombre}_nervio_{indice}", (0.0045, fondo + 0.011, alto * 0.74),
                              (x, 0, z0 + signo * alto * 0.38), mats["plastico"]))
    return piezas


def cabezal(nombre, ancho, fondo, z, mats, arriba=True, pestanas=38):
    """Placa de aluminio engrapada al tanque."""
    signo = 1 if arriba else -1
    piezas = [lib.box(nombre, (ancho + 0.034, fondo + 0.026, 0.010), (0, 0, z + signo * 0.005),
                      mats["marco"], bevel=0.002)]
    for indice in range(pestanas):
        x = -ancho / 2 + ancho * (indice + 0.5) / pestanas
        for lado in (-1, 1):
            piezas.append(lib.box(f"{nombre}_grapa_{indice}_{lado}", (ancho / pestanas * 0.62, 0.004, 0.013),
                                  (x, lado * (fondo / 2 + 0.012), z + signo * 0.0155), mats["marco"]))
    return piezas


def oreja(nombre, x, z, lado, fondo, mats):
    """Soporte de montaje con cartela y dos bujes pasantes."""
    piezas = []
    puntos = [(x - lado * 0.105, z + 0.012), (x + lado * 0.012, z + 0.012),
              (x + lado * 0.012, z + 0.040), (x - lado * 0.055, z + 0.078),
              (x - lado * 0.105, z + 0.078)]
    piezas.append(lib.prism_y(nombre + "_cartela", puntos, -fondo / 2 - 0.016, -fondo / 2 - 0.004,
                              mats["plastico"], bevel=0.002))
    for indice, (dx, dz) in enumerate(((0.0, 0.028), (-0.078, 0.060))):
        centro = (x + lado * dx, -fondo / 2 - 0.012, z + dz)
        piezas.append(lib.tube(f"{nombre}_buje_{indice}", 0.014, 0.0065, 0.022, centro, (0, 1, 0),
                               mats["marco"], segments=18))
        piezas.append(lib.cylinder(f"{nombre}_paso_{indice}", 0.0066, 0.018, centro, (0, 1, 0),
                                   mats["sombra"], segments=12))
    return piezas


def canal_lateral(nombre, x, alto, fondo, lado, mats):
    """Canal lateral de aluminio con sus dos juntas de dilatación."""
    piezas = [lib.box(nombre, (0.012, fondo + 0.012, alto), (x + lado * 0.006, 0, 0), mats["marco"], bevel=0.002)]
    for cara in (-1, 1):
        piezas.append(lib.box(f"{nombre}_ala_{cara}", (0.024, 0.003, alto),
                              (x - lado * 0.006, cara * (fondo / 2 + 0.0045), 0), mats["marco"]))
        for tercio in (-1, 1):
            piezas.append(lib.box(f"{nombre}_junta_{cara}_{tercio}", (0.025, 0.0036, 0.004),
                                  (x - lado * 0.006, cara * (fondo / 2 + 0.0047), tercio * alto / 6),
                                  mats["sombra"]))
    return piezas


def radiador_bhtb4763002(mats, panal):
    ancho, alto, fondo = 30.75 * PULGADA, 36 * PULGADA, 2.25 * PULGADA
    piezas = [nucleo("panal", ancho, alto, fondo, panal)]
    for lado in (-1, 1):
        piezas += canal_lateral(f"canal_{lado}", lado * ancho / 2, alto, fondo, lado, mats)

    arriba, abajo = alto / 2, -alto / 2
    tanque_fondo, tanque_alto = fondo + 0.022, 0.082
    piezas += cabezal("cabezal_superior", ancho, fondo, arriba, mats, True)
    piezas += cabezal("cabezal_inferior", ancho, fondo, abajo, mats, False)
    piezas += tanque_horizontal("tanque_superior", ancho + 0.012, tanque_fondo, tanque_alto,
                                arriba + 0.010, mats, True)
    piezas += tanque_horizontal("tanque_inferior", ancho + 0.012, tanque_fondo, tanque_alto * 0.86,
                                abajo - 0.010, mats, False)

    frente = -tanque_fondo / 2 + 0.004
    eje = arriba + 0.010 + tanque_alto * 0.60
    for indice, (x, tapa, radio) in enumerate(((-0.262, "tapa_negra", 0.037), (-0.158, "tapa_negra", 0.037),
                                               (0.208, "tapa_azul", 0.041), (0.306, "tapa_negra", 0.036))):
        piezas += boca(f"boca_superior_{indice}", (x, frente, eje), (0, -1, 0), radio, 0.062, mats, tapa)
    piezas += boca("boca_inferior", (-0.268, frente, abajo - 0.010 - tanque_alto * 0.5), (0, -1, 0),
                   0.036, 0.066, mats, "tapa_azul")

    for lado in (-1, 1):
        piezas += oreja(f"oreja_{lado}", lado * (ancho / 2 + 0.004), arriba + 0.010, lado, tanque_fondo, mats)
    cima = arriba + 0.010 + tanque_alto
    piezas += grifo("grifo", (ancho / 2 - 0.045, 0.0, cima - 0.002), mats)
    piezas.append(lib.lathe("sensor", [(0.010, 0.0), (0.010, 0.012), (0.007, 0.014), (0.007, 0.024), (0.0, 0.024)],
                            (-ancho / 2 + 0.05, 0.0, cima - 0.002), (0, 0, 1), mats["bronce"], segments=12))
    piezas.append(lib.cylinder("sensor_tapa", 0.011, 0.018, (-ancho / 2 + 0.05, 0.0, cima + 0.028), (0, 0, 1),
                               mats["tapa_azul"], segments=14, chamfer=0.002))
    piezas.append(lib.cylinder("marca", 0.0075, 0.004, (0.0, frente - 0.006, eje + 0.012), (0, 1, 0),
                               mats["verde"], segments=14))
    piezas.append(lib.lathe("desague", [(0.009, 0.0), (0.009, 0.016), (0.012, 0.016), (0.012, 0.024), (0.0, 0.024)],
                            (ancho / 2 - 0.07, 0.0, abajo - 0.010 - tanque_alto * 0.86), (0, 0, -1),
                            mats["tapa_negra"], segments=12))
    return lib.join("radiador_bhtb4763002", piezas, origin=(0, 0, 0))


def tanque_vertical(nombre, x, lado, alto, fondo, grosor, material, mats, nervios=0):
    """Tanque lateral (flujo cruzado) hecho como sección redondeada extruida en Z."""
    seccion = lib.rounded_section(fondo / 2, 0.0, grosor, top=fondo * 0.34, bottom=0.004, steps=4)
    perfil = [(x + lado * z, y) for y, z in seccion]
    piezas = [lib.prism_z(nombre, perfil, -alto / 2, alto / 2, material, bevel=0.004)]
    for indice in range(nervios):
        z = -alto / 2 + alto * (indice + 0.5) / nervios
        piezas.append(lib.box(f"{nombre}_nervio_{indice}", (grosor * 0.62, fondo + 0.010, 0.0045),
                              (x + lado * grosor * 0.33, 0, z), material))
    return piezas


def intercooler(mats, panal):
    ancho, alto, fondo = 0.76, 0.60, 0.062
    piezas = [nucleo("panal_intercooler", ancho, alto, fondo, panal, paso=0.0125, horizontal=True)]
    for signo in (-1, 1):
        piezas.append(lib.box(f"placa_{signo}", (ancho + 0.01, fondo + 0.008, 0.012),
                              (0, 0, signo * (alto / 2 + 0.006)), mats["marco"], bevel=0.002))
        for lado in (-1, 1):
            piezas.append(lib.box(f"soporte_{signo}_{lado}", (0.05, 0.012, 0.045),
                                  (lado * ancho * 0.30, fondo / 2 + 0.002, signo * (alto / 2 + 0.028)),
                                  mats["marco"], bevel=0.003))
    for lado in (-1, 1):
        x = lado * ancho / 2
        secciones = []
        for z, grosor, hondo in ((-alto / 2 - 0.012, 0.050, fondo + 0.012), (-alto * 0.2, 0.075, fondo + 0.02),
                                 (alto * 0.18, 0.105, fondo + 0.034), (alto / 2 + 0.012, 0.118, fondo + 0.04)):
            anillo = lib.rounded_section(hondo / 2, 0.0, grosor, top=hondo * 0.42, bottom=0.004, steps=5)
            secciones.append((z, [(x + lado * g, y) for y, g in anillo]))
        cuerpo = lib.loft(f"tanque_{lado}", [(z, [(px, py) for px, py in anillo]) for z, anillo in secciones],
                          mats["fundido"], sharp=50)
        # `loft` extiende en Y; aquí las secciones están en XY y avanzan en Z.
        for vertice in cuerpo.data.vertices:
            px, pz, py = vertice.co.x, vertice.co.y, vertice.co.z
            vertice.co = (px, py, pz)
        cuerpo.data.flip_normals()
        piezas.append(cuerpo)
        centro = (x + lado * 0.062, -fondo / 2 - 0.012, alto / 2 - 0.085)
        piezas.append(lib.lathe(f"cuello_{lado}", [(0.058, 0.0), (0.058, 0.012), (0.049, 0.018), (0.049, 0.070),
                                                    (0.053, 0.076), (0.049, 0.082), (0.049, 0.092)],
                                centro, (0, -1, 0), mats["fundido"], segments=28))
        piezas.append(lib.lathe(f"tapa_{lado}", [(0.058, 0.060), (0.061, 0.064), (0.061, 0.100), (0.056, 0.106),
                                                  (0.0, 0.106)], centro, (0, -1, 0), mats["tapa_roja"], segments=28))
    return lib.join("intercooler", piezas, origin=(0, 0, 0))


def radiador_flujo_cruzado(mats, panal):
    ancho, alto, fondo = 0.86, 0.70, 0.048
    piezas = [nucleo("panal_cruzado", ancho, alto, fondo, panal, paso=0.0125, horizontal=True)]
    for signo in (-1, 1):
        piezas.append(lib.box(f"canal_{signo}", (ancho + 0.01, fondo + 0.012, 0.014),
                              (0, 0, signo * (alto / 2 + 0.007)), mats["marco"], bevel=0.002))
        for lado in (-1, 1):
            piezas.append(lib.cylinder(f"perno_{signo}_{lado}", 0.011, 0.034,
                                       (lado * ancho * 0.36, 0, signo * (alto / 2 + 0.028)), (0, 0, 1),
                                       mats["tapa_negra"], segments=14, chamfer=0.003))
    for lado in (-1, 1):
        x = lado * ancho / 2
        piezas.append(lib.box(f"cabezal_{lado}", (0.010, fondo + 0.026, alto + 0.03),
                              (x + lado * 0.005, 0, 0), mats["marco"], bevel=0.002))
        piezas += tanque_vertical(f"tanque_{lado}", x + lado * 0.010, lado, alto + 0.03, fondo + 0.020, 0.070,
                                  mats["plastico"], mats, nervios=30)
        centro = (x + lado * 0.046, -fondo / 2 - 0.008, lado * (alto / 2 - 0.09))
        piezas += boca(f"boca_{lado}", centro, (0, -1, 0), 0.030, 0.070, mats, "tapa_roja")
    return lib.join("radiador_flujo_cruzado", piezas, origin=(0, 0, 0))


def textura_aletas():
    """Mosaico de las aletas onduladas que quedan entre dos tubos (el tubo va en u, las ondas en v)."""
    ancho, alto, ondas = 32, 64, 4
    altura = [[0.0] * ancho for _ in range(alto)]
    for fila in range(alto):
        fase = (ondas * fila / alto) % 1.0
        cresta = 1.0 - abs(fase - 0.5) * 2.0
        for columna in range(ancho):
            borde = math.sin(math.pi * (columna + 0.5) / ancho)
            altura[fila][columna] = cresta * (0.55 + 0.45 * borde)
    color, normal = [], []
    for fila in range(alto):
        fila_color, fila_normal = [], []
        for columna in range(ancho):
            h = altura[fila][columna]
            dy = altura[(fila + 1) % alto][columna] - altura[(fila - 1) % alto][columna]
            nx, ny, nz = 0.0, -dy * 2.6, 1.0
            largo = math.sqrt(nx * nx + ny * ny + nz * nz)
            fila_normal.append((0.5, ny / largo * 0.5 + 0.5, nz / largo * 0.5 + 0.5, 1.0))
            tono = 0.16 + 0.50 * h * h
            fila_color.append((tono, tono * 1.005, tono * 1.02, 1.0))
        color.append(fila_color)
        normal.append(fila_normal)
    base = lib.image_from_pixels("aletas_color", ancho, alto, color)
    relieve = lib.image_from_pixels("aletas_normal", ancho, alto, normal, colorspace="Non-Color")
    return lib.textured_material("aletas_aluminio", base, relieve, metallic=0.55, roughness=0.5)


PASO_ALETAS = 0.0032   # separación entre aletas
GROSOR_TUBO = 0.0022
HUNDIDO_ALETAS = 0.0014


def nucleo_tubos(nombre, frente, largo, fondo, tubos, mats, aletas):
    """Núcleo de tubos planos (a lo largo de Z) con aletas entre ellos.

    Ocupa exactamente `frente` x `fondo` x `largo`: las aletas dan el frente y
    el largo, y la nariz de cada tubo llega a las dos caras del espesor.
    """
    paso = frente / tubos
    bloque = lib.box(nombre + "_aletas", (frente, fondo - 2 * HUNDIDO_ALETAS, largo), (0, 0, 0), aletas)
    malla = bloque.data
    uv = malla.uv_layers.new(name="UVMap")
    for poligono in malla.polygons:
        frontal = abs(poligono.normal.y) > 0.9
        for indice in poligono.loop_indices:
            x, _, z = malla.vertices[malla.loops[indice].vertex_index].co
            uv.data[indice].uv = ((x + frente / 2) / paso, z / (4 * PASO_ALETAS)) if frontal else (0.5, 0.0)

    seccion = lib.rounded_section(GROSOR_TUBO / 2, -fondo / 2, fondo / 2, top=GROSOR_TUBO / 2,
                                  bottom=GROSOR_TUBO / 2, steps=2)
    puntos = len(seccion)
    vertices, caras = [], []
    for indice in range(tubos):
        x = -frente / 2 + paso * (indice + 0.5)
        base = len(vertices)
        vertices += [(x + px, py, -largo / 2) for px, py in seccion]
        vertices += [(x + px, py, largo / 2) for px, py in seccion]
        caras += [(base + i, base + (i + 1) % puntos, base + puntos + (i + 1) % puntos, base + puntos + i)
                  for i in range(puntos)]
    haz = lib.mesh_object(nombre + "_tubos", vertices, caras, mats["tubo"], sharp=50)
    return lib.join(nombre, [bloque, haz])


def tanque_plastico(nombre, x0, x1, fondo, alto, z0, signo, mats, nervios=30):
    """Tanque de plástico de x0 a x1, con pestaña, cordón y nervaduras."""
    largo, centro = x1 - x0, (x0 + x1) / 2
    seccion = lib.rounded_section(fondo / 2, 0.0, alto, top=min(fondo * 0.34, alto * 0.45), bottom=0.004, steps=4)
    perfil = [(y, z0 + signo * z) for y, z in seccion]
    piezas = [
        lib.prism_x(nombre, perfil, x0, x1, mats["plastico"], bevel=0.004),
        lib.box(nombre + "_pestana", (largo + 0.010, fondo + 0.014, 0.012), (centro, 0, z0 + signo * 0.006),
                mats["plastico"], bevel=0.002),
        lib.box(nombre + "_cordon", (largo - 0.02, fondo + 0.009, 0.005), (centro, 0, z0 + signo * alto * 0.46),
                mats["plastico"]),
    ]
    for indice in range(nervios):
        x = x0 + largo * (indice + 0.5) / nervios
        piezas.append(lib.box(f"{nombre}_nervio_{indice}", (0.004, fondo + 0.010, alto * 0.70),
                              (x, 0, z0 + signo * alto * 0.38), mats["plastico"]))
    return piezas


def conexion_aceite(nombre, centro, mats, radio=0.017):
    """Racor del enfriador de aceite: tuerca hexagonal y tapón rojo de transporte."""
    return [
        lib.lathe(nombre + "_base", [(radio * 1.5, 0.0), (radio * 1.5, 0.004), (radio * 1.18, 0.006)],
                  centro, (0, -1, 0), mats["plastico"], segments=20),
        lib.lathe(nombre + "_tuerca", [(radio * 1.18, 0.004), (radio * 1.18, 0.016), (radio * 0.92, 0.018),
                                       (radio * 0.92, 0.024), (radio * 0.6, 0.024)],
                  centro, (0, -1, 0), mats["acero"], segments=6, sharp=20),
        lib.lathe(nombre + "_tapon", [(radio * 0.62, 0.020), (radio * 0.70, 0.026), (radio * 0.70, 0.032),
                                      (radio * 0.5, 0.036), (0.0, 0.036)],
                  centro, (0, -1, 0), mats["tapa_roja"], segments=16),
    ]


def tapon(nombre, centro, radio, mats):
    """Boca ciega: disco de plástico con aro."""
    return [lib.lathe(nombre, [(radio * 1.12, 0.0), (radio * 1.12, 0.010), (radio, 0.014), (radio, 0.020),
                               (radio * 0.86, 0.022), (radio * 0.80, 0.017), (0.0, 0.017)],
                      centro, (0, -1, 0), mats["tapa_negra"], segments=28)]


def ojal(nombre, x, z, fondo, mats, radio=0.013):
    """Ojal de fijación con casquillo de aluminio pasante."""
    return [
        lib.cylinder(nombre, radio * 1.7, fondo * 0.62, (x, 0, z), (0, 1, 0), mats["plastico"], segments=20,
                     chamfer=0.003),
        lib.tube(nombre + "_casquillo", radio, radio * 0.52, fondo * 0.66, (x, 0, z), (0, 1, 0), mats["marco"],
                 segments=18),
        lib.cylinder(nombre + "_paso", radio * 0.53, fondo * 0.60, (x, 0, z), (0, 1, 0), mats["sombra"],
                     segments=12),
    ]


def bloque_reticulado(nombre, x0, x1, z0, z1, fondo, mats, celdas=(3, 4)):
    """Bloque de apoyo aligerado con retícula de nervios."""
    ancho, alto = x1 - x0, z1 - z0
    centro = ((x0 + x1) / 2, 0, (z0 + z1) / 2)
    piezas = [lib.box(nombre, (ancho, fondo, alto), centro, mats["plastico"], bevel=0.003),
              lib.box(nombre + "_hueco", (ancho - 0.008, fondo + 0.001, alto - 0.008), centro, mats["sombra"])]
    columnas, filas = celdas
    for indice in range(columnas + 1):
        x = x0 + 0.003 + (ancho - 0.006) * indice / columnas
        piezas.append(lib.box(f"{nombre}_v{indice}", (0.003, fondo + 0.003, alto - 0.002), (x, 0, centro[2]),
                              mats["plastico"]))
    for indice in range(filas + 1):
        z = z0 + 0.003 + (alto - 0.006) * indice / filas
        piezas.append(lib.box(f"{nombre}_h{indice}", (ancho - 0.002, fondo + 0.003, 0.003), (centro[0], 0, z),
                              mats["plastico"]))
    return piezas


def radiador_plastico(spec, mats, aletas):
    """Radiador de núcleo de aluminio y tanques plásticos descrito por `spec`.

    Se arma con los tubos a lo largo de Z (tanque `a` en +Z, `b` en -Z). En los
    de flujo cruzado el conjunto se gira al final: `a` queda a la derecha y `b`
    a la izquierda. Las posiciones `pos` van de -0.5 a 0.5 a lo largo del tanque,
    tal como se ve el radiador montado (izquierda-derecha o abajo-arriba).
    """
    cruzado = spec["flujo"] == "cruzado"
    ancho, alto, fondo = spec["nucleo"]
    largo, frente = (ancho, alto) if cruzado else (alto, ancho)

    def a_lo_largo(pos):
        return (-pos if cruzado else pos) * frente

    nucleo = nucleo_tubos("nucleo", frente, largo, fondo, spec["tubos"], mats, aletas)
    piezas = []
    for lado in (-1, 1):
        piezas += canal_lateral(f"canal_{lado}", lado * frente / 2, largo, fondo, lado, mats)
    for indice, sello in enumerate(spec.get("sellos", ())):
        # Burlete de goma sobre el canal; `lado` 1 es arriba (o derecha en flujo vertical).
        lado = -sello["lado"] if cruzado else sello["lado"]
        piezas.append(lib.box(f"sello_{indice}", (0.016, fondo * 0.45, largo * sello.get("largo", 0.6)),
                              (lado * (frente / 2 + 0.020), fondo * 0.12, 0), mats["goma"], bevel=0.003))

    for clave, signo in (("a", 1), ("b", -1)):
        tanque = spec["tanques"][clave]
        z0 = signo * largo / 2
        t_alto, t_fondo = tanque["alto"], fondo + tanque.get("sobrefondo", 0.020)
        inicio, fin = tanque.get("extremos", (0.0, 0.0))
        if cruzado:
            inicio, fin = fin, inicio
        x0, x1 = -frente / 2 - 0.006 - inicio, frente / 2 + 0.006 + fin
        piezas += cabezal(f"cabezal_{clave}", frente, fondo, z0, mats, signo > 0,
                          pestanas=max(12, round(frente / 0.024)))
        piezas += tanque_plastico(f"tanque_{clave}", x0, x1, t_fondo, t_alto, z0 + signo * 0.010, signo, mats,
                                  nervios=max(8, round((x1 - x0) / 0.026)))
        cara = -t_fondo / 2 + 0.004
        for numero, pieza in enumerate(tanque.get("piezas", ())):
            nombre = f"{pieza['tipo']}_{clave}_{numero}"
            x = a_lo_largo(pieza["pos"])
            z = z0 + signo * (0.010 + t_alto * pieza.get("altura", 0.5))
            if pieza["tipo"] == "boca":
                piezas += boca(nombre, (x, cara, z), (0, -1, 0), pieza["radio"], pieza.get("largo", 0.058), mats,
                               pieza.get("tapa", "tapa_azul"))
            elif pieza["tipo"] == "aceite":
                piezas += conexion_aceite(nombre, (x, cara - 0.004, z), mats, pieza.get("radio", 0.017))
            elif pieza["tipo"] == "tapon":
                piezas += tapon(nombre, (x, cara - 0.003, z), pieza["radio"], mats)
            elif pieza["tipo"] == "ojal":
                piezas += ojal(nombre, x, z, t_fondo, mats, pieza.get("radio", 0.013))
            elif pieza["tipo"] == "bloque":
                medio = pieza.get("largo", 0.05) / 2
                piezas += bloque_reticulado(nombre, x - medio, x + medio, min(z0 + signo * 0.012, z0 + signo * (0.010 + t_alto)),
                                            max(z0 + signo * 0.012, z0 + signo * (0.010 + t_alto)), t_fondo + 0.006,
                                            mats, pieza.get("celdas", (3, 4)))
            elif pieza["tipo"] == "grifo":
                # Purga hacia fuera del tanque, con la manija visible de frente.
                punta = z0 + signo * (0.010 + t_alto)
                piezas.append(lib.lathe(nombre, [(0.008, 0.0), (0.008, 0.010), (0.0055, 0.012), (0.0055, 0.026),
                                                 (0.0, 0.026)], (x, 0.0, punta - signo * 0.002), (0, 0, signo),
                                        mats["bronce"], segments=12))
                piezas.append(lib.box(nombre + "_manija", (0.006, 0.030, 0.006), (x, 0.0, punta + signo * 0.020),
                                      mats["bronce"], bevel=0.002))
    cuerpo = lib.join("cuerpo", piezas)
    if cruzado:
        giro = Matrix.Rotation(math.pi / 2, 4, "Y")
        for objeto in (nucleo, cuerpo):
            objeto.data.transform(giro)
            objeto.data.update()
    return [nucleo, cuerpo]


# Medidas del núcleo tal como figuran en el catálogo; lo demás sale de la foto del repuesto.
CATALOGO = {
    "radiador-21146403": {
        "sku": "21146403", "catalogo": "40 1/2 x 34 3/16 x 2 3/4″", "flujo": "vertical",
        "nucleo": (40.5 * PULGADA, (34 + 3 / 16) * PULGADA, 2.75 * PULGADA), "tubos": 92,
        "tanques": {
            "a": {"alto": 0.058, "extremos": (0.022, 0.022), "piezas": [
                {"tipo": "boca", "pos": -0.375, "radio": 0.033, "altura": 0.52},
                {"tipo": "ojal", "pos": -0.515, "altura": 0.45}, {"tipo": "ojal", "pos": 0.515, "altura": 0.45},
            ]},
            "b": {"alto": 0.100, "extremos": (0.022, 0.022), "piezas": [
                {"tipo": "tapon", "pos": -0.375, "radio": 0.032, "altura": 0.55},
                {"tipo": "tapon", "pos": -0.295, "radio": 0.018, "altura": 0.62},
                {"tipo": "tapon", "pos": -0.225, "radio": 0.030, "altura": 0.50},
                {"tipo": "tapon", "pos": -0.120, "radio": 0.030, "altura": 0.50},
                {"tipo": "aceite", "pos": -0.013, "radio": 0.019, "altura": 0.50},
                {"tipo": "aceite", "pos": 0.310, "radio": 0.019, "altura": 0.50},
                {"tipo": "boca", "pos": 0.410, "radio": 0.033, "altura": 0.52},
                {"tipo": "ojal", "pos": -0.515, "altura": 0.5}, {"tipo": "ojal", "pos": 0.515, "altura": 0.5},
            ]},
        },
    },
    "radiador-81061016515": {
        "sku": "81061016515", "catalogo": "42 x 37 x 1 1/2", "flujo": "cruzado",
        "nucleo": (42 * PULGADA, 37 * PULGADA, 1.5 * PULGADA), "tubos": 93,
        "tanques": {
            "a": {"alto": 0.048, "sobrefondo": 0.026, "extremos": (0.030, 0.070), "piezas": [
                {"tipo": "boca", "pos": 0.43, "radio": 0.029, "largo": 0.064, "altura": 0.55},
                {"tipo": "bloque", "pos": 0.535, "largo": 0.066, "celdas": (4, 3)},
            ]},
            "b": {"alto": 0.048, "sobrefondo": 0.026, "extremos": (0.030, 0.070), "piezas": [
                {"tipo": "boca", "pos": -0.43, "radio": 0.029, "largo": 0.064, "altura": 0.55},
                {"tipo": "bloque", "pos": 0.535, "largo": 0.066, "celdas": (4, 3)},
            ]},
        },
    },
    "radiador-bhtd5292": {
        "sku": "BHTD5292", "catalogo": "1.194 x 0.668 x 0.05", "flujo": "cruzado",
        "nucleo": (1.194, 0.668, 0.050), "tubos": 72,
        "sellos": [{"lado": 1, "largo": 0.52}, {"lado": -1, "largo": 0.52}],
        "tanques": {
            "a": {"alto": 0.056, "extremos": (0.050, 0.030), "piezas": [
                {"tipo": "tapon", "pos": 0.27, "radio": 0.027, "altura": 0.50},
                {"tipo": "boca", "pos": -0.36, "radio": 0.034, "largo": 0.064, "altura": 0.55},
                {"tipo": "ojal", "pos": -0.545, "altura": 0.45}, {"tipo": "ojal", "pos": 0.515, "altura": 0.45},
            ]},
            "b": {"alto": 0.056, "extremos": (0.020, 0.040), "piezas": [
                {"tipo": "boca", "pos": 0.36, "radio": 0.034, "largo": 0.064, "altura": 0.55},
                {"tipo": "bloque", "pos": -0.33, "largo": 0.110, "celdas": (3, 2)},
                {"tipo": "ojal", "pos": 0.53, "altura": 0.45},
            ]},
        },
    },
    "radiador-3a058080003": {
        "sku": "3A058080003", "catalogo": "35 3/4″ x 2″ 3/16″ x 38 1/2″", "flujo": "cruzado",
        "nucleo": (38.5 * PULGADA, 35.75 * PULGADA, (2 + 3 / 16) * PULGADA), "tubos": 75,
        "sellos": [{"lado": 1, "largo": 0.62}, {"lado": -1, "largo": 0.62}],
        "tanques": {
            "a": {"alto": 0.066, "extremos": (0.024, 0.024), "piezas": [
                {"tipo": "boca", "pos": 0.385, "radio": 0.026, "largo": 0.060, "altura": 0.50, "tapa": "tapa_gris"},
                {"tipo": "aceite", "pos": 0.12, "altura": 0.42}, {"tipo": "aceite", "pos": -0.24, "altura": 0.42},
                {"tipo": "tapon", "pos": -0.36, "radio": 0.030, "altura": 0.52},
                {"tipo": "ojal", "pos": 0.505, "altura": 0.40, "radio": 0.010},
                {"tipo": "ojal", "pos": -0.505, "altura": 0.40, "radio": 0.010},
            ]},
            "b": {"alto": 0.052, "extremos": (0.024, 0.024), "piezas": [
                {"tipo": "boca", "pos": 0.385, "radio": 0.026, "largo": 0.060, "altura": 0.50, "tapa": "tapa_gris"},
                {"tipo": "grifo", "pos": -0.33},
                {"tipo": "ojal", "pos": -0.505, "altura": 0.45, "radio": 0.010},
            ]},
        },
    },
}


def radiador_de_catalogo(nombre):
    def construir_modelo(mats, _panal):
        return radiador_plastico(CATALOGO[nombre], mats, textura_aletas())
    return construir_modelo


MODELOS = {
    "radiador-bhtb4763002": radiador_bhtb4763002,
    "intercooler": intercooler,
    "radiador-flujo-cruzado": radiador_flujo_cruzado,
    **{nombre: radiador_de_catalogo(nombre) for nombre in CATALOGO},
}


def construir(nombre):
    lib.reset()
    mats = materiales()
    return MODELOS[nombre](mats, textura_panal())
