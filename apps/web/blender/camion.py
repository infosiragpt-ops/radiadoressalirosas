"""Tractocamión convencional de la portada, con todo su detalle.

Es un diseño propio, sin emblemas de ningún fabricante: capó largo con guardabarros
barridos, parrilla y parachoques cromados, dormitorio de techo alto, chimeneas,
filtros de aire exteriores y un furgón con sus herrajes. La carrocería se modela con
`sdf.py`; ruedas, herrajes y bastidor son geometría corriente de `lib.py`.
"""

import math

import bpy
import numpy as np
from mathutils import Matrix

import lib
import sdf

RADIO = 0.52
EJE_DELANTERO = 1.32
EJES_TRACTOR = (6.25, 7.55)
INICIO_FURGON = 6.05
LARGO_FURGON = 10.4
EJES_FURGON = (14.15, 15.45)


def materiales_extra(mats):
    """Materiales que solo usa este camión; se suman a los de `vehiculos.materiales`."""
    mats.update({
        "lente": lib.material("lente", (0.75, 0.80, 0.86), metallic=0.0, roughness=0.03, alpha=0.24),
        "luna": lib.material("luna", (0.035, 0.05, 0.06), metallic=0.0, roughness=0.03, alpha=0.52),
        "espejo": lib.material("espejo", (0.62, 0.68, 0.74), metallic=1.0, roughness=0.03),
        "tapizado": lib.material("tapizado", (0.17, 0.13, 0.10), roughness=0.85),
        "tablero": lib.material("tablero", (0.055, 0.055, 0.06), roughness=0.7),
        "ropa": lib.material("ropa", (0.03, 0.12, 0.30), roughness=0.9),
        "piel": lib.material("piel", (0.46, 0.25, 0.16), roughness=0.7),
        "azul_marino": lib.material("pintura_marina", (0.010, 0.045, 0.16), roughness=0.3, coat=1.0),
        "plata": lib.material("filete_plata", (0.86, 0.87, 0.88), roughness=0.3, coat=1.0),
        "junta": lib.material("junta", (0.012, 0.012, 0.014), roughness=0.9),
        "cinta_roja": lib.material("cinta_roja", (0.62, 0.02, 0.02), roughness=0.45),
        "cinta_blanca": lib.material("cinta_blanca", (0.88, 0.88, 0.88), roughness=0.45),
        "manguera_roja": lib.material("manguera_roja", (0.55, 0.02, 0.02), roughness=0.5),
        "manguera_azul": lib.material("manguera_azul", (0.02, 0.10, 0.48), roughness=0.5),
        "llanta": lib.material("llanta", (0.88, 0.89, 0.90), metallic=1.0, roughness=0.16),
    })
    return mats


# --- Ruedas -----------------------------------------------------------------------------

def _cubierta(nombre, centro, lado, ancho, mats, dibujo="direccion", radio=RADIO):
    """Neumático 11R22.5: hombros redondos, flancos con aros y dibujo en la banda."""
    m = ancho / 2
    r = radio
    surco = 0.013
    banda = []
    ranuras = {"direccion": (-0.50, -0.17, 0.17, 0.50), "traccion": (-0.30, 0.30)}[dibujo]
    x = -m * 0.74
    for c in ranuras:
        centro_r = c * m
        banda += [(r, x), (r, centro_r - 0.006), (r - surco, centro_r - 0.0035), (r - surco, centro_r + 0.0035)]
        x = centro_r + 0.006
    banda += [(r, x), (r, m * 0.74)]
    flanco = [(r * 0.567, m * 0.80), (r * 0.60, m * 0.93), (r * 0.66, m * 0.985), (r * 0.715, m * 1.0),
              (r * 0.722, m * 1.018), (r * 0.745, m * 1.018), (r * 0.752, m * 1.0), (r * 0.82, m * 0.985),
              (r * 0.90, m * 0.95), (r * 0.955, m * 0.90), (r * 0.985, m * 0.83)]
    contorno = [(a, -b) for a, b in flanco] + banda + [(a, b) for a, b in reversed(flanco)]
    segmentos = 64
    obj = lib.lathe(nombre, contorno, centro, (lado, 0, 0), mats["goma"], segments=segmentos, sharp=38)
    if dibujo == "traccion":
        # Tacos del hombro: se hunden tramos alternos de la banda exterior.
        me = obj.data
        c = np.array(centro)
        for v in me.vertices:
            d = np.array(v.co) - c
            rr = math.hypot(d[1], d[2])
            if rr > r * 0.982 and abs(d[0]) > m * 0.34:
                paso = int(round((math.atan2(d[2], d[1]) % math.tau) / math.tau * segmentos)) % 4
                if paso in (0, 1):
                    k = (r - 0.016) / rr
                    v.co.y, v.co.z = c[1] + d[1] * k, c[2] + d[2] * k
        me.set_sharp_from_angle(angle=math.radians(24))
    return obj


def _disco(nombre, centro, lado, ancho, mats, tipo, radio=RADIO):
    """Llanta de aluminio con diez ventanas, tuercas y tapa de buje."""
    m = ancho / 2
    aro = radio * 0.567
    eje = (lado, 0, 0)
    fondo = m * 0.30 if tipo == "direccion" else -m * 0.62
    piezas = []
    piezas.append(lib.lathe(nombre + "_aro", [
        (aro + 0.012, m * 0.80), (aro + 0.014, m * 0.90), (aro + 0.004, m * 0.93), (aro - 0.010, m * 0.88),
        (aro - 0.014, m * 0.74), (aro - 0.022, m * 0.60), (aro - 0.024, fondo + 0.012), (aro - 0.030, fondo - 0.02),
        (aro - 0.030, -m * 0.8), (aro + 0.012, -m * 0.8),
    ], centro, eje, mats["llanta"], segments=48, sharp=40))
    disco = lib.lathe(nombre + "_disco", [
        (aro - 0.026, fondo - 0.020), (aro - 0.026, fondo), (aro - 0.040, fondo + 0.012), (0.215, fondo + 0.024),
        (0.196, fondo + 0.030), (0.188, fondo + 0.036), (0.120, fondo + 0.036), (0.120, fondo + 0.004),
        (0.196, fondo + 0.006), (aro - 0.040, fondo - 0.012), (aro - 0.026, fondo - 0.020),
    ], centro, eje, mats["llanta"], segments=48, sharp=35)
    cortes = []
    for i in range(10):
        a = math.tau * (i + 0.5) / 10
        cortes.append(lib.cylinder(f"{nombre}_c{i}", 0.0245, 0.2, (centro[0] + lado * fondo, centro[1] + 0.232 * math.cos(a),
                                                                   centro[2] + 0.232 * math.sin(a)), eje, None, segments=16))
    corte = lib.join(nombre + "_cortes", cortes)
    mod = disco.modifiers.new("Ventanas", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", corte
    lib.apply_modifiers(disco)
    disco.data.set_sharp_from_angle(angle=math.radians(35))
    lib.remove([corte])
    piezas.append(disco)
    piezas.append(lib.lathe(nombre + "_tambor", [(aro - 0.034, -m * 0.8), (aro - 0.034, fondo - 0.05), (0.205, fondo - 0.035),
                                                 (0.0, fondo - 0.035)], centro, eje, mats["sombra"], segments=24))
    for i in range(10):
        a = math.tau * i / 10
        base = (centro[0] + lado * (fondo + 0.030), centro[1] + 0.1675 * math.cos(a), centro[2] + 0.1675 * math.sin(a))
        piezas.append(lib.lathe(f"{nombre}_tuerca{i}", [(0.0185, 0.0), (0.0185, 0.012), (0.0165, 0.016), (0.0155, 0.040),
                                                        (0.0100, 0.049), (0.0, 0.052)], base, eje, mats["cromo"], segments=10))
    if tipo == "direccion":
        buje = [(0.122, 0.0), (0.122, 0.030), (0.112, 0.040), (0.098, 0.046), (0.092, 0.075), (0.078, 0.090),
                (0.040, 0.098), (0.0, 0.100)]
    else:
        buje = [(0.122, 0.0), (0.122, 0.060), (0.110, 0.075), (0.104, 0.170), (0.092, 0.190), (0.050, 0.200),
                (0.0, 0.202)]
    piezas.append(lib.lathe(nombre + "_buje", buje, (centro[0] + lado * (fondo + 0.032), centro[1], centro[2]), eje,
                            mats["cromo"], segments=28))
    return piezas


def eje_simple(nombre, y, mats, via=1.03, ancho=0.31, radio=RADIO):
    piezas = []
    for lado in (-1, 1):
        centro = (lado * via, y, radio)
        piezas.append(_cubierta(f"{nombre}_g{lado}", centro, lado, ancho, mats, "direccion", radio))
        piezas += _disco(f"{nombre}_d{lado}", centro, lado, ancho, mats, "direccion", radio)
    piezas.append(lib.cylinder(nombre + "_viga", 0.055, via * 2 - 0.2, (0, y, radio), (1, 0, 0), mats["chasis"], segments=10))
    return lib.join(nombre, piezas, origin=(0, y, radio))


def eje_doble(nombre, y, mats, via=0.92, ancho=0.285, radio=RADIO):
    piezas = []
    for lado in (-1, 1):
        fuera, dentro = (lado * (via + 0.165), y, radio), (lado * (via - 0.165), y, radio)
        piezas.append(_cubierta(f"{nombre}_ge{lado}", fuera, lado, ancho, mats, "traccion", radio))
        piezas += _disco(f"{nombre}_de{lado}", fuera, lado, ancho, mats, "traccion", radio)
        m = ancho / 2
        r = radio
        piezas.append(lib.lathe(f"{nombre}_gi{lado}", [
            (r * 0.567, -m * 0.8), (r * 0.72, -m), (r * 0.90, -m * 0.95), (r * 0.985, -m * 0.83), (r, -m * 0.74), (r, m * 0.74),
            (r * 0.985, m * 0.83), (r * 0.90, m * 0.95), (r * 0.72, m), (r * 0.567, m * 0.8)], dentro, (lado, 0, 0),
            mats["goma"], segments=40))
        piezas.append(lib.lathe(f"{nombre}_ti{lado}", [(r * 0.567, -m * 0.8), (r * 0.5, -m * 0.4), (0, -m * 0.4)], dentro,
                                (lado, 0, 0), mats["sombra"], segments=16))
    piezas.append(lib.cylinder(nombre + "_viga", 0.075, via * 2, (0, y, radio), (1, 0, 0), mats["chasis"], segments=12))
    piezas.append(lib.lathe(nombre + "_diferencial", [(0.0, -0.17), (0.12, -0.16), (0.20, -0.06), (0.21, 0.03), (0.15, 0.13),
                                                      (0.0, 0.17)], (0, y, radio), (0, 1, 0), mats["chasis"], segments=18))
    return lib.join(nombre, piezas, origin=(0, y, radio))


def copiar_eje(original, nombre, y, radio=RADIO):
    """Otro eje con la misma malla: el GLB la guarda una sola vez."""
    obj = bpy.data.objects.new(nombre, original.data)
    obj.location = (0, y, radio)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# --- Campos de la carrocería ---------------------------------------------------------------

_BASE = sdf.perfil([(0.36, 0.50), (0.9, 0.60), (1.7, 0.74), (2.58, 0.875)])            # medio ancho del capó
_ALTO = sdf.perfil([(0.36, 1.845), (0.60, 1.90), (1.4, 1.965), (2.58, 2.035)])         # línea superior del capó
_ALETA = sdf.perfil([(0.40, 0.93), (0.55, 1.055), (0.80, 1.175), (1.12, 1.238), (1.42, 1.238), (1.75, 1.16),
                     (2.05, 0.98), (2.35, 0.76), (2.62, 0.62)])                         # lomo del guardabarros
_ALETA_X = sdf.perfil([(0.40, 1.085), (0.62, 1.185), (0.95, 1.235), (1.7, 1.24), (2.62, 1.22)])


def campo_capo(p):
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    corona = 0.055 * np.square(x / 0.8)
    capo = sdf.smax((x - _BASE(y)) * 0.99, (z - _ALTO(y) + corona) * 0.99, 0.20)
    nariz = (0.415 + (z - 0.9) * 0.05 + 0.055 * np.square(x / 0.55)) - y
    capo = sdf.smax(capo, nariz, 0.06)
    capo = np.maximum(capo, 0.93 - z)
    # Nervio central del capó: un relieve suave de 12 mm.
    relieve = 0.012 * np.clip(1 - x / 0.24, 0, 1) ** 0.5 * np.clip((y - 0.55) / 0.3, 0, 1)
    capo = np.where(z > 1.6, capo - relieve, capo)

    lomo = (z - _ALETA(y)) * 0.80
    lado = (x - _ALETA_X(y)) * 0.97
    aleta = sdf.smax(lomo, lado, 0.16)
    aleta = sdf.smax(aleta, 0.445 - y + 0.10 * np.square(x - 0.7), 0.10)
    bajo = np.where(y < 1.0, 0.70, 0.52)
    aleta = np.maximum(aleta, bajo - z)
    aleta = np.maximum(aleta, 0.40 - x)
    # Barquilla pintada donde se encaja cada faro.
    barquilla = sdf.smax(np.abs(x - 0.915) - 0.232 + 0.10 * np.clip(y - 0.62, 0, 1), np.abs(z - 1.085) - 0.118, 0.11)
    barquilla = sdf.smax(barquilla, np.maximum(0.44 - y, y - 1.05), 0.10)
    aleta = sdf.smin(aleta, barquilla, 0.10)
    d = sdf.smin(capo, aleta, 0.13)
    d = np.maximum(d, y - 2.56)
    paso = np.hypot(y - EJE_DELANTERO, z - RADIO) - 0.645
    paso = np.maximum(paso, 0.60 - x)
    d = sdf.smax(d, -paso, 0.012)
    # Hueco del motor visto por debajo.
    hueco = np.maximum(np.maximum(x - 0.42, z - 1.02), 0.52 - y)
    d = np.maximum(d, -hueco)
    boca = sdf.smax(np.abs(x) - 0.445, np.abs(z - 1.29) - 0.475, 0.10)      # vano de la parrilla
    d = np.maximum(d, -np.maximum(boca, y - 0.565))
    cuenca = np.maximum(np.maximum(np.abs(x - 0.915) - 0.195, np.abs(z - 1.085) - 0.085), y - 0.57)   # vano del faro
    return np.maximum(d, -cuenca).astype(np.float32)


_CAB_X = sdf.perfil([(0.9, 1.035), (1.95, 1.035), (2.5, 0.985), (2.95, 0.93)])
_TECHO = sdf.perfil([(2.66, 2.80), (2.80, 2.885), (3.0, 2.99), (3.3, 3.20), (3.7, 3.49), (4.15, 3.74), (4.6, 3.875),
                     (5.0, 3.925), (5.6, 3.935)])
_DORM_X = sdf.perfil([(0.9, 1.125), (3.0, 1.125), (3.5, 1.09), (4.0, 1.02)])
_ESTRECHA = sdf.perfil([(2.7, 1.0), (3.35, 0.92), (3.75, 0.35), (4.0, 0.0), (4.4, 0.0)])
PARABRISAS = ((2.50, 1.985), (2.80, 2.80))


def campo_cabina(p):
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    (y0, z0), (y1, z1) = PARABRISAS
    largo = math.hypot(y1 - y0, z1 - z0)
    ny, nz = -(z1 - z0) / largo, (y1 - y0) / largo
    frente_luna = (y - y0 - 0.050 * np.square(x)) * ny + (z - z0) * nz
    frente = np.maximum(frente_luna, (2.47 - y))
    frente = np.where(z < z0, 2.50 - y, frente)
    cabina = sdf.smax((x - _CAB_X(z)) * 0.995, frente, 0.13)
    cabina = sdf.smax(cabina, (z - 2.885 + 0.045 * np.square(x)) * 0.99, 0.13)
    cabina = np.maximum(np.maximum(cabina, y - 4.02), 0.965 - z)

    inclinacion = np.clip((y - 2.7) / 1.4, 0, 1)
    techo = (z - _TECHO(y) + 0.05 * np.square(x)) * (0.80 + 0.19 * inclinacion)
    dorm = sdf.smax((x - _DORM_X(z) + 0.165 * _ESTRECHA(y)) * 0.98, techo, 0.20)
    abajo = np.maximum(np.minimum(3.965 - y, 2.875 - z), 0.92 - z)
    dorm = sdf.smax(dorm, abajo, 0.05)
    dorm = sdf.smax(dorm, y - 5.56, 0.07)
    dorm = np.maximum(dorm, 2.72 - y)
    return sdf.smin(cabina, dorm, 0.05).astype(np.float32)


PUERTA = sdf.redondear([(2.60, 1.03), (3.88, 1.03), (3.88, 2.775), (3.02, 2.775), (2.66, 2.02)], [.05, .05, .09, .16, .12], 5)
VENTANA = sdf.redondear([(2.80, 1.985), (3.775, 1.985), (3.775, 2.665), (3.085, 2.665)], [.06, .05, .06, .14], 5)
VENTANA_DORM = sdf.rectangulo_redondo(4.38, 4.92, 2.05, 2.46, 0.09, 5)
LUNA_FRENTE = sdf.redondear([(0.020, 2.045), (0.895, 2.045), (0.835, 2.705), (0.020, 2.725)], [.02, .07, .07, .02], 5)


def carroceria(mats):
    piezas = []
    pintura = mats["naranja"]

    capo = sdf.malla("capo", campo_capo, (0, 0.33, 0.45), (1.30, 2.62, 2.12), 0.0125, pintura, triangulos=15000, simetria=True)
    sdf.pintar(capo, (mats["plastico"], lambda c: (np.hypot(c[:, 1] - EJE_DELANTERO, c[:, 2] - RADIO) < 0.652)
                      & (np.abs(c[:, 0]) < 1.238) | (np.abs(c[:, 0]) < 0.425) & (c[:, 2] < 1.03) & (c[:, 1] > 0.5)))
    piezas.append(capo)

    interior = sdf.inter(sdf.crecer(campo_cabina, -0.045), sdf.caja((0, 3.25, 2.10), (3, 1.45, 1.50)), k=0.02)
    ventana = sdf.inter(sdf.poligono(VENTANA), sdf.resta(sdf.caja((0, 3.2, 2.3), (4, 3, 3)), sdf.caja((0, 3.2, 2.3), (1.3, 3, 3))))
    # Los huecos del parabrisas se cortan a cada lado del parante central.
    frente = sdf.inter(sdf.espejo(sdf.poligono(LUNA_FRENTE, (0, 2))), sdf.caja((0, 2.62, 2.3), (4, 0.62, 3)))
    vacia = sdf.resta(campo_cabina, interior, ventana, frente, k=0.006)
    cabina = sdf.malla("cabina", vacia, (0, 2.40, 0.90), (1.20, 5.62, 4.02), 0.0135, pintura, triangulos=24000, simetria=True)
    sdf.pintar(cabina, (mats["tablero"], lambda c: interior(c) < 0.012))
    piezas.append(cabina)

    # Lunas: la misma superficie metida 14 mm, recortada algo más grande que el hueco.
    vidrio = sdf.crecer(campo_cabina, -0.014)
    lateral, delantera = sdf.poligono(VENTANA, radio=0.022), sdf.poligono(LUNA_FRENTE, (0, 2), radio=0.022)
    piezas.append(sdf.malla("lunas_laterales", vidrio, (0.7, 2.7, 1.9), (1.10, 3.86, 2.75), 0.02, mats["luna"],
                            simetria=False, triangulos=700, filtro=lambda c: (lateral(c) < 0) & (c[:, 0] > 0.8)))
    espejo_x(piezas[-1])
    piezas.append(sdf.malla("parabrisas", vidrio, (0, 2.42, 1.95), (1.0, 2.95, 2.80), 0.02, mats["luna"],
                            triangulos=900, filtro=lambda c: (delantera(c) < 0) & (c[:, 1] < 2.95)))
    espejo_x(piezas[-1])
    tres_d = lambda poli, x: [(x, a, b) for a, b in sdf.densificar(poli, 0.05)]  # noqa: E731
    for lado in (-1, 1):
        x = lado * 1.35
        hacia = (-lado, 0, 0)
        piezas.append(sdf.cinta(f"goma_ventana_{lado}", campo_cabina, tres_d(VENTANA, x), hacia, 0.034, mats["junta"],
                                cerrada=True, grosor=0.005))
        piezas.append(sdf.cinta(f"goma_dormitorio_{lado}", campo_cabina, tres_d(VENTANA_DORM, x), hacia, 0.030,
                                mats["cromo"], cerrada=True, grosor=0.006))
        piezas.append(sdf.cinta(f"junta_puerta_{lado}", campo_cabina, tres_d(PUERTA, x), hacia, 0.0095, mats["junta"],
                                cerrada=True, realce=0.0012))
        piezas.append(sdf.malla(f"luna_dormitorio_{lado}", sdf.inter(sdf.crecer(campo_cabina, 0.002), sdf.poligono(VENTANA_DORM),
                                                                     sdf.caja((lado * 1.1, 4.65, 2.25), (0.12, 0.7, 0.6))),
                                (min(lado * 1.0, lado * 1.16), 4.30, 1.95), (max(lado * 1.0, lado * 1.16), 5.0, 2.55), 0.016,
                                mats["vidrio"], triangulos=260))
        piezas.append(sdf.cinta(f"goma_parabrisas_{lado}", campo_cabina,
                                [(lado * a, 2.2, b) for a, b in sdf.densificar(LUNA_FRENTE, 0.05)], (0, 1, 0), 0.034,
                                mats["junta"], cerrada=True, grosor=0.005))
        # Unión cabina-dormitorio y tapa de maletero.
        piezas.append(sdf.cinta(f"fuelle_{lado}", campo_cabina, [(x, 3.985, z) for z in np.linspace(1.0, 2.84, 24)], hacia,
                                0.030, mats["junta"], realce=0.0015))
        maletero = sdf.rectangulo_redondo(4.18, 5.30, 1.08, 1.72, 0.06, 4)
        piezas.append(sdf.cinta(f"junta_maletero_{lado}", campo_cabina, tres_d(maletero, x), hacia, 0.009, mats["junta"],
                                cerrada=True, realce=0.0012))
        # Moldura cromada del paso de rueda.
        arco = [(x, EJE_DELANTERO + 0.662 * math.cos(a), RADIO + 0.662 * math.sin(a)) for a in np.linspace(0.02, math.pi - 0.22, 44)]
        piezas.append(sdf.cinta(f"moldura_rueda_{lado}", campo_capo, arco, hacia, 0.034, mats["cromo"], grosor=0.010))
        # Corte entre capó y cabina, y borde del capó.
        piezas.append(sdf.cinta(f"junta_capo_{lado}", campo_capo, [(lado * 1.4, 2.53, z) for z in np.linspace(0.72, 1.9, 26)],
                                hacia, 0.012, mats["junta"], realce=0.0012))
    piezas.append(sdf.cinta("junta_capo_arriba", campo_capo, [(x, 2.53, 2.3) for x in np.linspace(-0.82, 0.82, 36)], (0, 0, -1),
                            0.012, mats["junta"], realce=0.0012))
    piezas.append(lib.box("parante_central", (0.036, 0.016, 0.78), (0, 0, 0), mats["cromo"], bevel=0.005))
    parante = piezas[-1]
    (y0, z0), (y1, z1) = PARABRISAS
    angulo = math.atan2(y1 - y0, z1 - z0)
    parante.rotation_euler = (-angulo, 0, 0)
    parante.location = (0, (y0 + y1) / 2 - 0.022, (z0 + z1) / 2 - 0.004)
    aplicar(parante)
    return piezas


def aplicar(obj):
    bpy.context.view_layer.update()
    lib.apply_modifiers(obj)
    obj.data.transform(obj.matrix_world)
    obj.matrix_world.identity()
    return obj


def espejo_x(obj):
    """Duplica la malla al otro lado de x = 0."""
    me = obj.data
    v = np.array([a.co[:] for a in me.vertices])
    c = [tuple(f.vertices) for f in me.polygons]
    n = np.array([k.vector[:] for k in me.corner_normals])
    material = me.materials[0]
    total = len(v)
    otra = [tuple(i + total for i in reversed(f)) for f in c]
    me.clear_geometry()
    me.from_pydata(np.concatenate([v, v * (-1, 1, 1)]).tolist(), [], c + otra)
    bucle = 0
    normales = [tuple(a) for a in n]
    for f in c:
        normales += [tuple(a * (-1, 1, 1)) for a in reversed(n[bucle:bucle + len(f)])]
        bucle += len(f)
    me.shade_smooth()
    me.normals_split_custom_set(normales)
    me.materials.clear()
    me.materials.append(material)
    return obj


# --- Frente cromado ---------------------------------------------------------------------------

def parrilla(mats):
    piezas = []
    contorno = sdf.redondear([(-0.475, 0.80), (0.475, 0.80), (0.468, 1.80), (-0.468, 1.80)], [.05, .05, .13, .13], 7)
    hueco = sdf.poligono(contorno, (0, 2), radio=-0.052)
    borde = sdf.poligono(contorno, (0, 2))

    def frente(p):
        return 0.385 + (p[..., 2] - 0.9) * 0.05 + 0.055 * np.square(p[..., 0] / 0.55) - p[..., 1]

    marco = sdf.resta(sdf.inter(borde, frente, lambda p: p[..., 1] - 0.62, k=0.022), hueco, k=0.018)
    piezas.append(sdf.malla("marco_parrilla", marco, (0, 0.34, 0.77), (0.50, 0.65, 1.84), 0.0085, mats["cromo"],
                            triangulos=3000, simetria=True))
    piezas.append(lib.box("fondo_parrilla", (0.90, 0.02, 0.96), (0, 0.555, 1.29), mats["sombra"]))
    for i in range(19):
        x = -0.405 + 0.81 * i / 18
        y = 0.425 + 0.055 * (x / 0.55) ** 2
        barra = lib.box(f"barra_{i}", (0.0135, 0.050, 0.93), (0, 0, 0), mats["cromo"], bevel=0.0045, segments=1)
        barra.rotation_euler = (-0.05, 0, 0)
        barra.location = (x, y + 0.035, 1.30)
        piezas.append(aplicar(barra))
    for z in (1.02, 1.30, 1.58):
        piezas.append(lib.box(f"travesano_parrilla_{z}", (0.86, 0.02, 0.016), (0, 0.50 + (z - 1.3) * 0.05, z), mats["plastico"]))
    return piezas


def parachoques(mats):
    piezas = []

    def cuerpo(p):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
        cara = 0.030 + 0.035 * np.square(x / 1.2) + 0.09 * np.square(np.clip(z - 0.60, -1, 0) / 0.3) - y
        d = sdf.smax(cara, x - 1.245, 0.22)
        d = sdf.smax(d, np.abs(z - 0.565) - 0.225, 0.045)
        return np.maximum(d, y - 0.50).astype(np.float32)

    vacio = sdf.resta(cuerpo, sdf.inter(sdf.crecer(cuerpo, -0.018), lambda p: 0.045 - p[..., 1] + 0.05), k=0.004)
    faros = [sdf.cilindro((x, -0.2, 0.555), (x, 0.4, 0.555), 0.062) for x in (0.60, 0.79)]
    forma = sdf.resta(vacio, sdf.espejo(sdf.union(*faros)), k=0.010)
    piezas.append(sdf.malla("parachoques", forma, (0, -0.03, 0.31), (1.27, 0.52, 0.82), 0.011, mats["cromo"], triangulos=3600,
                            simetria=True))
    piezas.append(lib.box("fondo_parachoques", (2.2, 0.04, 0.36), (0, 0.20, 0.56), mats["sombra"]))
    piezas.append(lib.prism_y("faldon", [(-1.10, 0.27), (1.10, 0.27), (1.16, 0.37), (-1.16, 0.37)], 0.14, 0.42, mats["plastico"],
                              bevel=0.02))
    for x in (-0.79, -0.60, 0.60, 0.79):
        piezas.append(lib.lathe(f"antiniebla_{x}", [(0.063, 0.0), (0.066, 0.006), (0.060, 0.012), (0.056, 0.004), (0.052, -0.030),
                                                    (0.0, -0.040)], (x, 0.052, 0.555), (0, -1, 0), mats["cromo"], segments=28))
        piezas.append(lib.lathe(f"antiniebla_led_{x}", [(0.046, 0.0), (0.040, 0.006), (0.0, 0.010)], (x, 0.078, 0.555),
                                (0, -1, 0), mats["faro"], segments=20))
    piezas.append(lib.box("placa_marco", (0.36, 0.012, 0.19), (0, 0.022, 0.555), mats["plastico"], bevel=0.006))
    piezas.append(lib.box("placa", (0.335, 0.008, 0.165), (0, 0.016, 0.555), mats["cinta_blanca"], bevel=0.003))
    piezas.append(lib.text("placa_texto", "RC-2026", 0.105, (0, 0.0112, 0.545), mats["azul_marino"], "-y", font_path=lib.FUENTE))
    for x in (-0.36, 0.36):
        piezas.append(lib.lathe(f"remolque_{x}", [(0.036, 0.0), (0.036, 0.004), (0.024, 0.004), (0.024, -0.03), (0.0, -0.03)],
                                (x, 0.030, 0.555), (0, -1, 0), mats["sombra"], segments=18))
    return piezas


def faros(mats, marcas):
    piezas = []
    for lado in (-1, 1):
        cx = lado * 0.915

        def cuerpo(p, cx=cx, lado=lado):
            q = p.copy()
            q[..., 0] = (p[..., 0] - cx) * lado
            x, y, z = q[..., 0], q[..., 1], q[..., 2]
            cara = 0.375 + 0.10 * np.clip(x + 0.05, 0, 1) ** 1.5 + (z - 1.08) * 0.10 - y
            cola = np.clip((y - 0.36) / 0.40, 0, 1)
            d = sdf.smax(np.abs(x) - (0.225 - 0.05 * cola), np.abs(z - 1.085) - (0.112 - 0.035 * cola), 0.10)
            return sdf.smax(sdf.smax(d, cara, 0.030), y - 0.80, 0.14).astype(np.float32)

        ventana = sdf.caja((cx + lado * 0.004, 0.40, 1.085), (0.375, 0.24, 0.155), 0.045)
        hueco = sdf.inter(ventana, lambda p: p[..., 1] - 0.495)
        piezas.append(sdf.malla(f"faro_{lado}", sdf.resta(cuerpo, hueco, k=0.010), (cx - 0.25, 0.34, 0.94), (cx + 0.25, 0.83, 1.22),
                                0.0085, mats["cromo"], triangulos=2400))
        sdf.pintar(piezas[-1], (mats["plastico"], lambda c, h=hueco: h(c) < 0.003))
        for k, dx in enumerate((-0.088, 0.088)):
            x = cx + dx
            y = 0.432 + 0.035 * (1 if dx * lado > 0 else 0)
            piezas.append(lib.lathe(f"optica_{lado}_{k}", [(0.070, 0.0), (0.072, 0.010), (0.066, 0.012), (0.050, -0.018),
                                                           (0.040, -0.026)], (x, y, 1.085), (0, -1, 0), mats["cromo"], segments=30))
            piezas.append(lib.lathe(f"proyector_{lado}_{k}", [(0.042, -0.030), (0.040, -0.010), (0.030, 0.004), (0.016, 0.012),
                                                              (0.0, 0.014)], (x, y, 1.085), (0, -1, 0), mats["faro"], segments=22))
        for k in range(9):
            x = cx - 0.155 + 0.31 * k / 8
            avance = 0.10 * max((x - cx) * lado + 0.05, 0) ** 1.5
            piezas.append(lib.box(f"led_{lado}_{k}", (0.026, 0.012, 0.010), (x, 0.402 + avance, 1.020), mats["faro"]))
        piezas.append(sdf.malla(f"lente_{lado}", sdf.crecer(cuerpo, -0.005), (cx - 0.21, 0.34, 1.00), (cx + 0.21, 0.48, 1.17), 0.014,
                                mats["lente"], triangulos=420,
                                filtro=lambda c, v=ventana: (v(c) < 0.012) & (c[:, 1] < 0.465)))
        piezas.append(lib.box(f"intermitente_{lado}", (0.020, 0.13, 0.060), (cx + lado * 0.236, 0.50, 1.085), mats["ambar"],
                              bevel=0.008))
        marcas.append(lib.empty(f"luz_faro_{'d' if lado < 0 else 'i'}", (cx, 0.36, 1.085)))
    return piezas


# --- Accesorios de la cabina --------------------------------------------------------------------

def _tubo(nombre, puntos, radio, material, segmentos=10, pasos=6, tapas=True):
    """Tubo hueco a la vista que sigue una curva; `radio` puede ser una lista."""
    curva = sdf.curva_suave(puntos, pasos)
    radios = np.interp(np.linspace(0, 1, len(curva)), np.linspace(0, 1, len(np.atleast_1d(radio))), np.atleast_1d(radio))
    t = np.gradient(curva, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    normal = np.cross(t[0], (0.0, 0.0, 1.0) if abs(t[0][2]) < 0.9 else (1.0, 0.0, 0.0))
    normal /= np.linalg.norm(normal)
    vertices, caras = [], []
    for i, (c, tangente, r) in enumerate(zip(curva, t, radios)):
        normal = normal - tangente * (normal @ tangente)
        normal /= np.linalg.norm(normal)
        binormal = np.cross(tangente, normal)
        for k in range(segmentos):
            a = math.tau * k / segmentos
            vertices.append(tuple(c + (normal * math.cos(a) + binormal * math.sin(a)) * r))
        if i:
            b0, b1 = (i - 1) * segmentos, i * segmentos
            caras += [(b0 + k, b0 + (k + 1) % segmentos, b1 + (k + 1) % segmentos, b1 + k) for k in range(segmentos)]
    if tapas:
        caras.append(tuple(range(segmentos)))
        caras.append(tuple(range(len(vertices) - segmentos, len(vertices))))
    return lib.mesh_object(nombre, vertices, caras, material, sharp=50)


def accesorios(mats):
    piezas = []
    for lado in (-1, 1):
        L = lado
        # Filtro de aire exterior.
        base = (L * 1.075, 2.30, 1.36)
        piezas.append(lib.lathe(f"filtro_{L}", [
            (0.0, 0.0), (0.07, 0.0), (0.085, 0.02), (0.150, 0.05), (0.158, 0.075), (0.158, 0.10), (0.164, 0.105), (0.164, 0.125),
            (0.158, 0.13), (0.158, 0.46), (0.164, 0.465), (0.164, 0.485), (0.158, 0.49), (0.158, 0.52), (0.128, 0.545),
            (0.128, 0.575), (0.166, 0.585), (0.170, 0.60), (0.166, 0.625), (0.140, 0.665), (0.075, 0.695), (0.0, 0.702)],
            base, (0, 0, 1), mats["cromo"], segments=40, sharp=30))
        for k in range(4):
            piezas.append(lib.box(f"led_filtro_{L}_{k}", (0.010, 0.022, 0.045), (L * 1.234, 2.30, 1.55 + k * 0.065), mats["ambar"],
                                  bevel=0.003, segments=1))
        piezas.append(_tubo(f"codo_filtro_{L}", [(L * 1.05, 2.30, 1.42), (L * 0.96, 2.32, 1.36), (L * 0.82, 2.34, 1.42)], 0.062,
                            mats["cromo"], 14))
        # Retrovisor grande con brazo doble y espejo convexo.
        espejo = sdf.caja((L * 1.455, 2.62, 2.36), (0.20, 0.075, 0.46), 0.035)
        piezas.append(sdf.malla(f"retrovisor_{L}", espejo, (L * 1.455 - 0.12, 2.56, 2.10), (L * 1.455 + 0.12, 2.68, 2.62), 0.011,
                                mats["cromo"], triangulos=700))
        piezas.append(lib.box(f"cristal_retrovisor_{L}", (0.165, 0.004, 0.42), (L * 1.455, 2.6585, 2.36), mats["espejo"]))
        convexo = sdf.caja((L * 1.455, 2.62, 2.03), (0.18, 0.07, 0.15), 0.035)
        piezas.append(sdf.malla(f"convexo_{L}", convexo, (L * 1.455 - 0.11, 2.57, 1.94), (L * 1.455 + 0.11, 2.67, 2.12), 0.011,
                                mats["cromo"], triangulos=360))
        for z0, z1 in ((2.52, 2.62), (2.10, 2.16)):
            piezas.append(_tubo(f"brazo_{L}_{z0}", [(L * 0.98, 2.80, z0 - 0.02), (L * 1.20, 2.70, z0), (L * 1.455, 2.62, z0)],
                                0.013, mats["cromo"], 8))
        piezas.append(_tubo(f"soporte_{L}", [(L * 1.455, 2.62, 1.94), (L * 1.455, 2.62, 2.64)], 0.012, mats["cromo"], 8, 1))
        # Espejo del guardabarros.
        piezas.append(_tubo(f"pata_guarda_{L}", [(L * 1.10, 0.98, 1.20), (L * 1.13, 0.95, 1.40), (L * 1.13, 0.94, 1.50)], 0.009,
                            mats["cromo"], 7, 4))
        piezas.append(lib.lathe(f"guarda_{L}", [(0.0, -0.05), (0.05, -0.045), (0.082, -0.015), (0.086, 0.012), (0.0, 0.014)],
                                (L * 1.13, 0.94, 1.56), (0, 1, 0), mats["cromo"], segments=22))
        # Asideros, manilla y bisagras.
        piezas.append(_tubo(f"asidero_{L}", [(L * 1.04, 3.945, 1.24), (L * 1.095, 3.945, 1.26), (L * 1.105, 3.945, 1.34), (L * 1.105, 3.945, 1.85),
                                             (L * 1.10, 3.945, 2.36), (L * 1.085, 3.945, 2.44), (L * 1.03, 3.945, 2.46)], 0.0145,
                            mats["cromo"], 9, 3))
        piezas.append(lib.box(f"manilla_base_{L}", (0.014, 0.17, 0.060), (L * 1.040, 3.70, 1.80), mats["cromo"], bevel=0.006))
        piezas.append(_tubo(f"manilla_{L}", [(L * 1.045, 3.635, 1.80), (L * 1.076, 3.655, 1.80), (L * 1.076, 3.74, 1.80),
                                             (L * 1.045, 3.765, 1.80)], 0.0095, mats["cromo"], 8, 4))
        for z in (1.20, 1.78):
            piezas.append(lib.cylinder(f"bisagra_{L}_{z}", 0.012, 0.10, (L * 1.044, 2.625, z), (0, 0, 1), mats["cromo"],
                                       segments=10, chamfer=0.003))
        # Bocinas y luces del techo.
        piezas.append(lib.lathe(f"bocina_{L}", [(0.0, -0.34), (0.022, -0.33), (0.022, -0.12), (0.032, -0.05), (0.052, 0.02),
                                                (0.074, 0.045), (0.074, 0.052), (0.050, 0.034), (0.0, -0.02)],
                                (L * 0.62, 3.02, 3.155), (0, -1, 0.03), mats["cromo"], segments=22))
        piezas.append(lib.box(f"pie_bocina_{L}", (0.03, 0.09, 0.10), (L * 0.62, 3.12, 3.09), mats["cromo"], bevel=0.006))
        # Limpiaparabrisas.
        piezas.append(_tubo(f"limpia_{L}", [(L * 0.20, 2.462, 2.02), (L * 0.36, 2.505, 2.16), (L * 0.55, 2.565, 2.29)], 0.0065,
                            mats["plastico"], 6, 3))
        piezas.append(_tubo(f"escobilla_{L}", [(L * 0.30, 2.555, 2.30), (L * 0.55, 2.568, 2.30), (L * 0.80, 2.590, 2.29)], 0.0075,
                            mats["plastico"], 6, 3))
        # Molduras cromadas y luces de la parte baja.
        piezas.append(lib.box(f"zocalo_{L}", (0.028, 1.54, 0.075), (L * 1.128, 4.77, 0.965), mats["cromo"], bevel=0.008))
        for k in range(5):
            piezas.append(lib.box(f"led_zocalo_{L}_{k}", (0.012, 0.055, 0.022), (L * 1.144, 4.16 + k * 0.30, 0.965), mats["ambar"],
                                  bevel=0.004, segments=1))
        piezas.append(sdf.cinta(f"moldura_capo_{L}", campo_capo, [(L * 1.4, y, 1.615) for y in np.linspace(0.62, 2.10, 24)],
                                (-L, 0, 0), 0.022, mats["cromo"], grosor=0.006))
        for k in range(6):
            y = 1.62 + k * 0.085
            piezas.append(sdf.cinta(f"branquia_{L}_{k}", campo_capo,
                                    [(L * 1.4, y + 0.05 * t, 1.40 + 0.15 * t) for t in np.linspace(0, 1, 5)], (-L, 0, 0), 0.026,
                                    mats["cromo"], grosor=0.010))
        # Chimenea con protector perforado y codo.
        cx, cy = L * 1.03, 5.76
        piezas.append(lib.lathe(f"chimenea_{L}", [(0.062, 0.0), (0.062, 0.42), (0.098, 0.46), (0.098, 1.62), (0.066, 1.68), (0.066, 2.55)],
                                (cx, cy, 1.02), (0, 0, 1), mats["cromo"], segments=28))
        piezas.append(_tubo(f"codo_chimenea_{L}", [(cx, cy, 3.55), (cx, cy, 3.80), (cx + L * 0.02, cy + 0.05, 3.98),
                                                   (cx + L * 0.05, cy + 0.17, 4.10)], 0.066, mats["cromo"], 24, 6, tapas=False))
        piezas.append(_tubo(f"boca_chimenea_{L}", [(cx + L * 0.032, cy + 0.10, 4.035), (cx + L * 0.046, cy + 0.155, 4.088)], 0.0655,
                            mats["sombra"], 20, 1))
        piezas.append(lib.lathe(f"protector_{L}", [(0.114, 0.0), (0.118, 0.01), (0.118, 1.10), (0.114, 1.11)], (cx, cy, 1.52), (0, 0, 1),
                                mats["cromo"], segments=30, arc=(math.radians(-10 if L > 0 else 170) - 1.3, 2.6)))
    piezas.append(sdf.cinta("moldura_centro", campo_capo, [(0, y, 2.3) for y in np.linspace(0.62, 2.45, 26)], (0, 0, -1), 0.018,
                            mats["cromo"], grosor=0.007))
    # Visera cromada sobre el parabrisas.
    def visera(p):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
        cara = (y - 2.655 - 0.05 * np.square(x)) * -0.90 + (z - 2.80) * 0.42
        d = np.abs(cara) - 0.010
        d = sdf.smax(d, np.abs(z - 2.785 + 0.02 * np.square(x)) - 0.085, 0.012)
        return sdf.smax(d, x - 0.955, 0.02).astype(np.float32)
    piezas.append(sdf.malla("visera", visera, (0, 2.54, 2.66), (1.0, 2.84, 2.92), 0.0085, mats["cromo"], triangulos=2600, simetria=True))
    for i in range(5):
        x = (i - 2) * 0.36
        punto, normal = sdf.proyectar(campo_cabina, [(x, 3.02, 4.2)], (0, 0, -1), alcance=2.0)
        piezas.append(lib.lathe(f"galibo_{i}", [(0.036, 0.0), (0.036, 0.012), (0.030, 0.030), (0.016, 0.044), (0.0, 0.048)],
                                tuple(punto[0] - normal[0] * 0.004), tuple(normal[0]), mats["ambar"], segments=16))
    piezas.append(_tubo("antena", [(-0.96, 3.10, 2.92), (-0.99, 3.12, 3.4), (-1.03, 3.20, 3.95)], 0.004, mats["plastico"], 5, 3))
    return piezas


def interior(mats):
    """Tablero, volante, asientos y conductor: se ven a través de las lunas."""
    piezas = [
        lib.box("tablero", (1.80, 0.42, 0.30), (0, 2.80, 1.83), mats["tablero"], bevel=0.05, segments=3),
        lib.box("visor_tablero", (0.62, 0.20, 0.10), (0.42, 2.78, 1.99), mats["tablero"], bevel=0.03, segments=2),
        lib.box("respaldo_cabina", (1.86, 0.03, 1.3), (0, 3.93, 2.05), mats["tablero"]),
    ]
    for x in (-0.46, 0.46):
        piezas.append(lib.box(f"asiento_{x}", (0.50, 0.50, 0.16), (x, 3.42, 1.60), mats["tapizado"], bevel=0.05, segments=3))
        respaldo = lib.box(f"respaldo_{x}", (0.48, 0.14, 0.66), (0, 0, 0), mats["tapizado"], bevel=0.05, segments=3)
        respaldo.rotation_euler = (-0.16, 0, 0)
        respaldo.location = (x, 3.68, 1.98)
        piezas.append(aplicar(respaldo))
        piezas.append(lib.box(f"cabezal_{x}", (0.28, 0.10, 0.17), (x, 3.76, 2.40), mats["tapizado"], bevel=0.04, segments=2))
    # Conductor, a la izquierda del camión (x positivo).
    x = 0.46
    piel, ropa = mats["piel"], mats["ropa"]
    torso = sdf.union(sdf.capsula((x, 3.52, 1.76), (x, 3.58, 2.10), 0.165, 0.185), sdf.capsula((x - 0.17, 3.57, 2.17), (x + 0.17, 3.57, 2.17), 0.075),
                      sdf.capsula((x - 0.21, 3.56, 2.15), (x - 0.25, 3.36, 1.93), 0.060, 0.050), sdf.capsula((x - 0.25, 3.36, 1.93), (x - 0.17, 3.13, 2.00), 0.048, 0.040),
                      sdf.capsula((x + 0.21, 3.56, 2.15), (x + 0.25, 3.36, 1.93), 0.060, 0.050), sdf.capsula((x + 0.25, 3.36, 1.93), (x + 0.17, 3.13, 2.00), 0.048, 0.040), k=0.06)
    piezas.append(sdf.malla("torso", torso, (x - 0.36, 3.05, 1.55), (x + 0.36, 3.82, 2.32), 0.02, ropa, triangulos=1300))
    cabeza = sdf.union(sdf.elipsoide((x, 3.50, 2.42), (0.082, 0.102, 0.125)), sdf.capsula((x, 3.54, 2.22), (x, 3.52, 2.36), 0.055),
                       sdf.capsula((x - 0.17, 3.11, 2.01), (x - 0.16, 3.07, 2.05), 0.038), sdf.capsula((x + 0.17, 3.11, 2.01), (x + 0.16, 3.07, 2.05), 0.038), k=0.03)
    piezas.append(sdf.malla("cabeza", cabeza, (x - 0.24, 3.0, 1.94), (x + 0.24, 3.66, 2.58), 0.014, piel, triangulos=900))
    gorra = sdf.union(sdf.inter(sdf.elipsoide((x, 3.51, 2.455), (0.094, 0.112, 0.115)), sdf.semiespacio((x, 3.5, 2.455), (0, 0, -1)), k=0.01),
                      sdf.inter(sdf.elipsoide((x, 3.40, 2.462), (0.080, 0.115, 0.012)), sdf.semiespacio((x, 3.47, 2.46), (0, 1, 0))), k=0.012)
    piezas.append(sdf.malla("gorra", gorra, (x - 0.12, 3.24, 2.42), (x + 0.12, 3.66, 2.60), 0.010, mats["naranja"], triangulos=700))
    volante = lib.lathe("volante", [(0.205 + 0.014 * math.cos(a), 0.014 * math.sin(a)) for a in np.linspace(0, math.tau, 9)],
                        (0, 0, 0), (0, 0, 1), mats["tablero"], segments=26)
    radios = [lib.box(f"radio_{k}", (0.40, 0.03, 0.012), (0, 0, -0.01), mats["tablero"]) for k in range(2)]
    radios[1].data.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))
    volante = lib.join("volante", [volante, *radios])
    volante.rotation_euler = (0.62, 0, 0)
    volante.location = (x, 3.06, 1.99)
    piezas.append(aplicar(volante))
    return piezas


# --- Bastidor, depósitos y quinta rueda -------------------------------------------------------------

def bastidor(mats):
    piezas = []
    for lado in (-1, 1):
        L = lado
        perfil = [(L * 0.40, 0.80), (L * 0.48, 0.80), (L * 0.48, 1.07), (L * 0.40, 1.07)]
        piezas.append(lib.prism_y(f"larguero_{L}", perfil, 0.45, 8.20, mats["chasis"]))
        # Depósito de aluminio pulido con cinchos y peldaños.
        piezas.append(lib.lathe(f"deposito_{L}", [(0.0, -0.80), (0.27, -0.80), (0.325, -0.785), (0.335, -0.76), (0.335, 0.76),
                                                  (0.325, 0.785), (0.27, 0.80), (0.0, 0.80)], (L * 0.90, 3.62, 0.685), (0, 1, 0),
                                mats["llanta"], segments=48, sharp=30))
        for y in (3.02, 3.62, 4.22):
            piezas.append(lib.tube(f"cincho_{L}_{y}", 0.342, 0.332, 0.05, (L * 0.90, y, 0.685), (0, 1, 0), mats["cromo"], segments=40))
        piezas.append(lib.lathe(f"tapa_deposito_{L}", [(0.05, 0.0), (0.05, 0.03), (0.044, 0.036), (0.0, 0.036)],
                                (L * 1.10, 3.16, 0.935), (L * 0.62, 0, 0.78), mats["cromo"], segments=18))
        for z, x in ((0.50, 1.245), (0.80, 1.225)):
            piezas.append(lib.box(f"peldano_{L}_{z}", (0.115, 0.62, 0.026), (L * (x - 0.02), 3.34, z), mats["aluminio"], bevel=0.006))
            for y in (3.06, 3.62):
                piezas.append(lib.box(f"pata_peldano_{L}_{z}_{y}", (0.06, 0.022, 0.05), (L * 1.16, y, z), mats["aluminio"]))
        # Caja de baterías y cajón de herramientas.
        for nombre, y0, y1, x1 in (("baterias", 2.60, 2.80, 1.20), ("cajon", 4.50, 5.42, 1.18)):
            piezas.append(lib.box(f"{nombre}_{L}", (x1 - 0.52, y1 - y0, 0.50), (L * (x1 + 0.52) / 2, (y0 + y1) / 2, 0.665), mats["aluminio"],
                                  bevel=0.02, segments=2))
        piezas.append(lib.box(f"tapa_cajon_{L}", (0.012, 0.80, 0.40), (L * 1.184, 4.96, 0.665), mats["llanta"], bevel=0.004))
        for y in (4.72, 5.20):
            piezas.append(lib.box(f"cierre_{L}_{y}", (0.016, 0.05, 0.075), (L * 1.193, y, 0.80), mats["cromo"], bevel=0.004))
        # Guardabarros traseros y faldillas.
        for y in EJES_TRACTOR:
            piezas.append(lib.lathe(f"aleta_trasera_{L}_{y}", [(0.605, min(L * 0.60, L * 1.24)), (0.620, min(L * 0.60, L * 1.24)),
                                                             (0.620, max(L * 0.60, L * 1.24)), (0.605, max(L * 0.60, L * 1.24)),
                                                             (0.605, min(L * 0.60, L * 1.24))], (0, y, RADIO), (1, 0, 0), mats["cromo"],
                                    segments=20, arc=(math.radians(212), math.radians(116)), sharp=50))
        piezas.append(lib.box(f"faldilla_{L}", (0.62, 0.012, 0.62), (L * 0.93, 8.28, 0.62), mats["goma"]))
        piezas.append(lib.box(f"contrapeso_{L}", (0.62, 0.018, 0.05), (L * 0.93, 8.28, 0.33), mats["cromo"], bevel=0.004))
        for y in EJES_TRACTOR:
            piezas.append(lib.lathe(f"fuelle_{L}_{y}", [(0.0, 0.0), (0.085, 0.0), (0.12, 0.03), (0.105, 0.075), (0.12, 0.12), (0.085, 0.16), (0.0, 0.16)],
                                    (L * 0.44, y + 0.34, 0.63), (0, 0, 1), mats["goma"], segments=16))
        piezas.append(lib.box(f"ballesta_{L}", (0.085, 1.30, 0.05), (L * 0.44, EJE_DELANTERO, 0.66), mats["chasis"]))
        piezas.append(lib.cylinder(f"calderin_{L}", 0.12, 0.72, (L * 0.28, 5.05, 0.72), (0, 1, 0), mats["aluminio"], segments=18, chamfer=0.03))
    piezas.append(lib.box("motor_bajo", (0.62, 1.7, 0.34), (0, 1.5, 0.78), mats["chasis"], bevel=0.05))
    piezas.append(lib.cylinder("cardan", 0.055, 3.6, (0, 4.4, 0.66), (0, 1, 0.02), mats["chasis"], segments=12))
    for y in (2.6, 3.8, 5.0, 5.75, 6.9, 8.1):
        piezas.append(lib.box(f"travesano_{y}", (0.86, 0.10, 0.18), (0, y, 0.93), mats["chasis"]))
    piezas.append(lib.box("pasarela", (0.86, 0.62, 0.022), (0, 5.88, 1.085), mats["aluminio"]))
    piezas.append(lib.lathe("quinta_rueda", [(0.0, -0.035), (0.44, -0.035), (0.47, -0.015), (0.47, 0.02), (0.44, 0.035), (0.0, 0.035)],
                            (0, 6.86, 1.15), (0, 0, 1), mats["chasis"], segments=30))
    piezas.append(lib.box("barra_luces", (1.9, 0.05, 0.12), (0, 8.24, 0.98), mats["cromo"], bevel=0.01))
    for x in (-0.80, -0.62, 0.62, 0.80):
        piezas.append(lib.lathe(f"piloto_tractor_{x}", [(0.052, 0.0), (0.050, 0.012), (0.0, 0.018)], (x, 8.264, 0.98), (0, 1, 0),
                                mats["piloto"], segments=18))
    # Mangueras de aire y corriente hacia el furgón.
    for x, clave in ((-0.16, "manguera_roja"), (0.0, "goma"), (0.16, "manguera_azul")):
        puntos = []
        for k in range(73):
            t = k / 72
            y = 5.56 + 0.47 * t
            z = 1.95 - 0.52 * math.sin(math.pi * t) * 0.8
            a = t * math.tau * 9
            puntos.append((x + 0.030 * math.cos(a), y, z + 0.030 * math.sin(a)))
        piezas.append(_tubo(f"manguera_{x}", puntos, 0.0065, mats[clave], 5, 1))
    return piezas


# --- Rotulación del tractor -----------------------------------------------------------------------------

def rotulos(mats):
    piezas = []
    for lado in (-1, 1):
        hacia = (-lado, 0, 0)

        def franja(z0a, z0b, z1a, z1b, y0, y1, lado=lado):
            """Franja entre dos curvas que suben hacia atrás."""
            def punto(u, v):
                y = y0 + (y1 - y0) * u
                s = u ** 2.6 * (2.4 - 1.4 * u)
                bajo, alto = z0a + (z0b - z0a) * s, z1a + (z1b - z1a) * s
                return (lado * 1.4, y, bajo + (alto - bajo) * v)
            return punto

        piezas.append(sdf.parche(f"franja_a_{lado}", campo_cabina, (0, 0, 0), (0, 0, 0), (0, 0, 0), hacia, mats["azul_marino"], 70, 8,
                                 0.0010, franja(1.005, 1.20, 1.30, 2.96, 2.605, 5.49)))
        piezas.append(sdf.parche(f"franja_b_{lado}", campo_cabina, (0, 0, 0), (0, 0, 0), (0, 0, 0), hacia, mats["plata"], 70, 2,
                                 0.0014, franja(1.325, 3.02, 1.355, 3.10, 2.605, 5.49)))
        letras = lib.text(f"puerta_{lado}", "RADIADORES CLAU", 0.118, (lado * 1.4, 3.22, 1.72), mats["plata"],
                          "+x" if lado > 0 else "-x", font_path=lib.FUENTE)
        piezas.append(sdf.pegar(letras, campo_cabina, hacia, 0.0014))
        web = lib.text(f"puerta_web_{lado}", "radiadoresclau.com", 0.066, (lado * 1.4, 3.22, 1.605), mats["plata"],
                       "+x" if lado > 0 else "-x", font_path=lib.FUENTE)
        piezas.append(sdf.pegar(web, campo_cabina, hacia, 0.0014))
    return piezas


# --- Furgón ------------------------------------------------------------------------------------------------

def furgon(mats, inicio, largo, color="furgon", rotulo="RADIADORES CLAU", ejes=EJES_FURGON, cinta=True):
    """Semirremolque furgón con remaches, cinta reflectante, patas, faldones y puertas."""
    piezas, marcas = [], []
    fin, centro, medio = inicio + largo, inicio + largo / 2, 1.29
    bajo, alto = 1.24, 4.05

    contorno = sdf.redondear([(-medio, inicio), (medio, inicio), (medio, fin), (-medio, fin)], [.16, .16, .02, .02], 7)
    piezas.append(lib.prism_z("furgon", contorno, bajo, alto, mats[color], bevel=0.0))
    for nombre, z, h, s in (("zocalo", 1.29, 0.14, 0.012), ("cornisa", 4.005, 0.12, 0.012)):
        borde = sdf.redondear([(-medio - s, inicio - s), (medio + s, inicio - s), (medio + s, fin + 0.004), (-medio - s, fin + 0.004)],
                              [.17, .17, .02, .02], 7)
        piezas.append(lib.prism_z(f"furgon_{nombre}", borde, z - h / 2, z + h / 2, mats["aluminio"]))
    for lado in (-1, 1):
        x = lado * (medio + 0.0035)
        for i in range(8):
            y = inicio + 0.35 + (largo - 0.7) * i / 7
            piezas.append(lib.box(f"junta_{lado}_{i}", (0.004, 0.035, 2.58), (x, y, 2.65), mats[color]))
        if cinta:
            tramos = 34
            for i in range(tramos):
                y0 = inicio + 0.2 + (largo - 0.3) * i / tramos
                piezas.append(lib.panel(f"reflectante_{lado}_{i}", [
                    (lado * (medio + 0.0135), y0, 1.262), (lado * (medio + 0.0135), y0 + (largo - 0.3) / tramos * 0.99, 1.262),
                    (lado * (medio + 0.0135), y0 + (largo - 0.3) / tramos * 0.99, 1.312), (lado * (medio + 0.0135), y0, 1.312)],
                    mats["cinta_roja" if i % 2 else "cinta_blanca"], (lado, 0, 0)))
        for i in range(5):
            y = inicio + largo * (i + 0.5) / 5
            for z in (1.335, 4.035):
                piezas.append(lib.box(f"lateral_{lado}_{i}_{z}", (0.018, 0.085, 0.030), (lado * (medio + 0.018), y, z), mats["ambar"], bevel=0.005,
                                      segments=1))
        # Franjas de la marca: suben hacia atrás y rematan la caja.
        cara = lado * (medio + 0.0062)
        for clave, y0, ancho, sube in (("franja_naranja", 0.665, 0.115, 0.16), ("franja_azul", 0.80, 0.21, 0.16)):
            a, b = inicio + largo * y0, inicio + largo * (y0 + ancho)
            c = largo * sube
            piezas.append(lib.panel(f"franja_{clave}_{lado}", [(cara, a, 1.365), (cara, min(b, fin - 0.03), 1.365),
                                                               (cara, min(b + c, fin - 0.03), 3.94), (cara, min(a + c, fin - 0.05), 3.94)],
                                    mats[clave], (lado, 0, 0)))
        if rotulo:
            z, donde = "+x" if lado > 0 else "-x", inicio + largo * 0.36
            piezas.append(lib.text(f"rotulo_{lado}", rotulo, 0.80, (lado * (medio + 0.0065), donde, 3.05), mats["franja_azul"], z, font_path=lib.FUENTE))
            piezas.append(lib.text(f"rotulo_b_{lado}", "Radiadores · Intercoolers · Enfriadores", 0.300,
                                   (lado * (medio + 0.0065), donde, 2.42), mats["franja_naranja"], z, font_path=lib.FUENTE))
            piezas.append(lib.text(f"rotulo_c_{lado}", "radiadoresclau.com", 0.300, (lado * (medio + 0.0065), donde, 1.93), mats["franja_azul"], z,
                                   font_path=lib.FUENTE))
        # Bajos.
        piezas.append(lib.box(f"larguero_furgon_{lado}", (0.12, largo - 1.2, 0.22), (lado * 0.52, centro + 0.5, 1.13), mats["chasis"]))
        for y in (inicio + 2.75,):
            piezas.append(lib.box(f"pata_{lado}", (0.13, 0.13, 0.62), (lado * 0.88, y, 0.92), mats["chasis"], bevel=0.01))
            piezas.append(lib.box(f"pata_baja_{lado}", (0.095, 0.095, 0.36), (lado * 0.88, y, 0.50), mats["aluminio"]))
            piezas.append(lib.box(f"zapata_{lado}", (0.24, 0.26, 0.03), (lado * 0.88, y, 0.31), mats["chasis"], bevel=0.006))
        faldon = [(inicio + 3.35, 0.46), (ejes[0] - 0.92, 0.46), (ejes[0] - 0.78, 1.22), (inicio + 3.0, 1.22)]
        x0, x1 = sorted((lado * 1.245, lado * 1.262))
        piezas.append(lib.prism_x(f"faldon_{lado}", faldon, x0, x1, mats[color], bevel=0.004))
        piezas.append(lib.box(f"faldilla_furgon_{lado}", (0.62, 0.012, 0.62), (lado * 0.94, ejes[-1] + 0.66, 0.66), mats["goma"]))
        piezas.append(lib.box(f"deslizador_{lado}", (0.10, ejes[-1] - ejes[0] + 1.5, 0.16), (lado * 0.50, sum(ejes) / len(ejes), 0.98), mats["chasis"]))
        for y in ejes:
            piezas.append(lib.box(f"ballesta_furgon_{lado}_{y}", (0.085, 0.95, 0.05), (lado * 0.50, y, 0.70), mats["chasis"]))
    for i in range(12):
        piezas.append(lib.box(f"vigueta_{i}", (2.5, 0.06, 0.09), (0, inicio + 0.5 + (largo - 1) * i / 11, 1.20), mats["chasis"]))
    piezas.append(lib.box("travesano_patas", (1.7, 0.06, 0.06), (0, inicio + 2.75, 0.98), mats["chasis"]))
    # Puertas traseras.
    y = fin + 0.004
    piezas.append(lib.box("junta_puertas", (0.018, 0.010, 2.60), (0, y, 2.65), mats["plastico"]))
    for lado in (-1, 1):
        for x in (0.30, 0.92):
            piezas.append(lib.cylinder(f"falleba_{lado}_{x}", 0.015, 2.62, (lado * x, y + 0.032, 2.65), (0, 0, 1), mats["cromo"], segments=10))
            for z in (1.50, 2.2, 3.1, 3.8):
                piezas.append(lib.box(f"guia_{lado}_{x}_{z}", (0.06, 0.04, 0.05), (lado * x, y + 0.02, z), mats["aluminio"]))
            piezas.append(lib.box(f"palanca_{lado}_{x}", (0.34, 0.016, 0.028), (lado * (x - 0.12), y + 0.05, 1.86), mats["cromo"]))
        for z in (1.6, 2.3, 3.0, 3.7):
            piezas.append(lib.box(f"bisagra_puerta_{lado}_{z}", (0.12, 0.03, 0.07), (lado * 1.24, y + 0.012, z), mats["aluminio"]))
        piezas.append(lib.box(f"piloto_{lado}", (0.34, 0.03, 0.12), (lado * 1.02, y + 0.012, 1.20), mats["piloto"], bevel=0.01))
        marcas.append(lib.empty(f"luz_piloto_{'d' if lado < 0 else 'i'}", (lado * 1.02, y + 0.05, 1.20)))
        piezas.append(lib.box(f"poste_{lado}", (0.09, 0.09, 0.62), (lado * 0.72, fin - 0.08, 0.86), mats["chasis"]))
    piezas.append(lib.box("marco_trasero", (2.5, 0.10, 0.16), (0, fin - 0.05, 1.20), mats["chasis"]))
    piezas.append(lib.box("antiempotramiento", (2.34, 0.10, 0.12), (0, fin - 0.06, 0.56), mats["cinta_roja"], bevel=0.02))
    return piezas, marcas


# --- Conjunto ---------------------------------------------------------------------------------------------------

def construir(mats):
    materiales_extra(mats)
    marcas = []
    piezas = carroceria(mats) + parrilla(mats) + parachoques(mats) + faros(mats, marcas) + accesorios(mats)
    piezas += interior(mats) + bastidor(mats) + rotulos(mats)
    remolque, marcas_remolque = furgon(mats, INICIO_FURGON, LARGO_FURGON)
    delantero = eje_simple("rueda_1", EJE_DELANTERO, mats)
    motriz = eje_doble("rueda_2", EJES_TRACTOR[0], mats)
    ruedas = [delantero, motriz] + [copiar_eje(motriz, f"rueda_{n}", y)
                                    for n, y in ((3, EJES_TRACTOR[1]), (4, EJES_FURGON[0]), (5, EJES_FURGON[1]))]
    lib.join("carroceria", piezas + remolque, origin=(0, 0, 0))
    return ruedas + marcas + marcas_remolque
