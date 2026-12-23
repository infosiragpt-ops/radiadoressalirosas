"""Camiones y bus de la portada.

Son vehículos genéricos, sin emblemas de fabricante: un tractocamión
convencional con furgón, un tractocamión de cabina avanzada con furgón y un bus
interprovincial de dos pisos. Cada eje se exporta como un objeto `rueda_N` con
el origen en su centro para que la web lo haga girar sobre el eje X. Los nodos
vacíos `luz_faro_*` y `luz_piloto_*` marcan dónde van los destellos.
"""

import math
import os

import lib

FUENTE = next((ruta for ruta in (
    "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
) if os.path.exists(ruta)), None)

RADIO = 0.52


def materiales():
    pintura = dict(roughness=0.3, coat=1.0)
    return {
        "naranja": lib.material("pintura_naranja", (0.86, 0.19, 0.02), **pintura),
        "blanco": lib.material("pintura_blanca", (0.86, 0.87, 0.88), **pintura),
        "azul": lib.material("pintura_azul", (0.012, 0.07, 0.24), **pintura),
        "furgon": lib.material("furgon_blanco", (0.84, 0.85, 0.86), roughness=0.42),
        "franja_naranja": lib.material("franja_naranja", (0.86, 0.19, 0.02), roughness=0.4),
        "franja_azul": lib.material("franja_azul", (0.012, 0.07, 0.24), roughness=0.4),
        "franja_blanca": lib.material("franja_blanca", (0.9, 0.9, 0.9), roughness=0.4),
        "vidrio": lib.material("vidrio", (0.10, 0.14, 0.19), metallic=0.9, roughness=0.07),
        "cromo": lib.material("cromo", (0.9, 0.9, 0.9), metallic=1.0, roughness=0.12),
        "aluminio": lib.material("aluminio_pulido", (0.78, 0.79, 0.8), metallic=1.0, roughness=0.3),
        "plastico": lib.material("plastico_oscuro", (0.03, 0.032, 0.036), roughness=0.55),
        "chasis": lib.material("chasis", (0.05, 0.052, 0.058), metallic=0.4, roughness=0.6),
        "goma": lib.material("goma", (0.016, 0.016, 0.018), roughness=0.82),
        "sombra": lib.material("hueco", (0.008, 0.008, 0.01), roughness=0.95),
        "faro": lib.material("faro", (1.0, 0.96, 0.86), emission=(1.0, 0.93, 0.78), strength=5.0),
        "piloto": lib.material("piloto", (0.6, 0.02, 0.01), emission=(1.0, 0.05, 0.02), strength=3.0),
        "ambar": lib.material("ambar", (0.9, 0.4, 0.02), emission=(1.0, 0.45, 0.03), strength=3.0),
    }


# --- Ruedas -----------------------------------------------------------------

def neumatico(nombre, x, y, lado, mats, ancho=0.30, estilo="direccion", radio=RADIO):
    """Rueda con llanta. `lado` (+1/-1) indica hacia dónde mira la cara exterior."""
    medio = ancho / 2
    eje = (lado, 0, 0)
    centro = (x, y, radio)
    aro = radio * 0.555
    piezas = [lib.lathe(nombre + "_goma", [
        (aro, -medio * 0.9), (radio * 0.87, -medio), (radio * 0.975, -medio * 0.9), (radio, -medio * 0.66),
        (radio, medio * 0.66), (radio * 0.975, medio * 0.9), (radio * 0.87, medio), (aro, medio * 0.9),
    ], centro, eje, mats["goma"], segments=20 if estilo == "interior" else 24)]
    piezas.append(lib.lathe(nombre + "_tambor", [(aro, -medio * 0.9), (aro - 0.03, -medio * 0.55), (0.0, -medio * 0.55)],
                            centro, eje, mats["sombra"], segments=12))
    if estilo == "interior":
        piezas.append(lib.lathe(nombre + "_fondo", [(aro, medio * 0.9), (aro - 0.03, medio * 0.5), (0.0, medio * 0.5)],
                                centro, eje, mats["sombra"], segments=12))
        return piezas
    if estilo == "direccion":
        perfil = [(aro, medio * 0.9), (aro - 0.014, medio * 0.72), (aro - 0.03, medio * 0.2), (0.21, medio * 0.34),
                  (0.15, medio * 0.62), (0.135, medio * 0.95), (0.09, medio * 1.08), (0.0, medio * 1.1)]
        tuercas, huecos = (0.172, medio * 0.6), (0.238, medio * 0.3)
    else:
        perfil = [(aro, medio * 0.9), (aro - 0.014, medio * 0.7), (aro - 0.035, -medio * 0.35), (0.20, -medio * 0.5),
                  (0.165, -medio * 0.3), (0.13, medio * 0.25), (0.115, medio * 0.5), (0.07, medio * 0.6),
                  (0.0, medio * 0.62)]
        tuercas, huecos = (0.182, -medio * 0.36), (0.236, -medio * 0.4)
    piezas.append(lib.lathe(nombre + "_llanta", perfil, centro, eje, mats["aluminio"], segments=24))
    for indice in range(8):
        angulo = math.tau * indice / 8
        punto = (x + lado * tuercas[1], y + tuercas[0] * math.cos(angulo), radio + tuercas[0] * math.sin(angulo))
        piezas.append(lib.cylinder(f"{nombre}_tuerca_{indice}", 0.013, 0.034, punto, eje, mats["cromo"], segments=6))
    for indice in range(5):
        angulo = math.tau * (indice + 0.5) / 5
        punto = (x + lado * huecos[1], y + huecos[0] * math.cos(angulo), radio + huecos[0] * math.sin(angulo))
        piezas.append(lib.cylinder(f"{nombre}_hueco_{indice}", 0.027, 0.03, punto, eje, mats["sombra"], segments=8))
    return piezas


def eje(nombre, y, mats, via=1.0, doble=False, estilo="direccion", radio=RADIO):
    piezas = []
    for lado in (-1, 1):
        if doble:
            piezas += neumatico(f"{nombre}_ext_{lado}", lado * (via + 0.16), y, lado, mats, 0.29, "traccion", radio)
            piezas += neumatico(f"{nombre}_int_{lado}", lado * (via - 0.16), y, lado, mats, 0.29, "interior", radio)
        else:
            piezas += neumatico(f"{nombre}_{lado}", lado * via, y, lado, mats, 0.31, estilo, radio)
    piezas.append(lib.cylinder(nombre + "_viga", 0.075, via * 2, (0, y, radio), (1, 0, 0), mats["chasis"], segments=10))
    return lib.join(nombre, piezas, origin=(0, y, radio))


def guardabarros(nombre, x0, x1, y, material, interior=0.60, exterior=0.655, inicio=158, barrido=206, z=RADIO):
    perfil = [(interior, x0), (exterior, x0), (exterior, x1), (interior, x1), (interior, x0)]
    return lib.lathe(nombre, perfil, (0, y, z), (1, 0, 0), material, segments=16,
                     arc=(math.radians(inicio), math.radians(barrido)), sharp=50)


# --- Lunas y luces ------------------------------------------------------------

def luna_inclinada(nombre, abajo, arriba, medio_ancho, mats, t0=0.06, t1=0.94, frente=True, separacion=0.012):
    """Luna sobre un plano del perfil lateral definido por dos puntos (y, z)."""
    (y0, z0), (y1, z1) = abajo, arriba
    dy, dz = y1 - y0, z1 - z0
    largo = math.hypot(dy, dz)
    ny, nz = (-dz / largo, dy / largo) if frente else (dz / largo, -dy / largo)
    esquinas = []
    for t, lados in ((t0, (-1, 1)), (t1, (1, -1))):
        for lado in lados:
            esquinas.append((lado * medio_ancho, y0 + dy * t + ny * separacion, z0 + dz * t + nz * separacion))
    return lib.panel(nombre, esquinas, mats["vidrio"], (0, ny, nz))


def luna_lateral(nombre, puntos, x, mats):
    lado = 1 if x > 0 else -1
    return lib.panel(nombre, [(x, y, z) for y, z in puntos], mats["vidrio"], (lado, 0, 0))


def lunas_laterales(nombre, puntos, medio_ancho, mats):
    return [luna_lateral(f"{nombre}_{lado}", puntos, lado * (medio_ancho + 0.007), mats) for lado in (-1, 1)]


def faros(piezas, marcas, mats, x, y, z, tamano=(0.26, 0.04, 0.16), material="faro", prefijo="luz_faro"):
    for lado in (-1, 1):
        piezas.append(lib.box(f"{prefijo}_lente_{lado}", tamano, (lado * x, y, z), mats[material], bevel=0.012))
        marcas.append(lib.empty(f"{prefijo}_{'d' if lado < 0 else 'i'}", (lado * x, y - 0.03 if material == "faro" else y + 0.03, z)))


# --- Remolque -----------------------------------------------------------------

def furgon(mats, inicio, largo, color, franja, ejes, rotulo=None, color_rotulo="franja_azul", doble=True,
           primera_rueda=4):
    """Semirremolque furgón. Devuelve (piezas, ruedas, marcas)."""
    piezas, marcas = [], []
    fin = inicio + largo
    centro = inicio + largo / 2
    medio = 1.29
    piezas.append(lib.box("furgon", (medio * 2, largo, 2.80), (0, centro, 2.65), mats[color], bevel=0.035))
    piezas.append(lib.box("furgon_zocalo", (medio * 2 + 0.02, largo + 0.01, 0.15), (0, centro, 1.31), mats["aluminio"],
                          bevel=0.01))
    piezas.append(lib.box("furgon_cornisa", (medio * 2 + 0.02, largo + 0.01, 0.07), (0, centro, 4.02), mats["aluminio"],
                          bevel=0.01))
    piezas.append(lib.box("furgon_franja", (medio * 2 + 0.008, largo - 0.12, 0.24), (0, centro, 1.66), mats[franja]))
    piezas.append(lib.box("furgon_franja_fina", (medio * 2 + 0.008, largo - 0.12, 0.05), (0, centro, 1.86),
                          mats["franja_azul" if franja != "franja_azul" else "franja_blanca"]))
    if rotulo:
        for lado, cara in ((1, "+x"), (-1, "-x")):
            piezas.append(lib.text(f"rotulo_{lado}", rotulo, 0.92, (lado * (medio + 0.004), centro, 3.06),
                                   mats[color_rotulo], cara, depth=0.0, font_path=FUENTE))
            piezas.append(lib.text(f"rotulo_web_{lado}", "radiadoresclau.com", 0.30,
                                   (lado * (medio + 0.004), centro, 2.30), mats["franja_naranja"], cara,
                                   depth=0.0, font_path=FUENTE))
    # Puertas traseras
    piezas.append(lib.box("puertas_junta", (0.016, 0.012, 2.62), (0, fin + 0.002, 2.65), mats["plastico"]))
    for x in (-0.86, -0.32, 0.32, 0.86):
        piezas.append(lib.cylinder(f"falleba_{x}", 0.016, 2.6, (x, fin + 0.02, 2.65), (0, 0, 1), mats["cromo"],
                                   segments=8))
    piezas.append(lib.box("marco_trasero", (2.5, 0.10, 0.16), (0, fin - 0.05, 1.20), mats["chasis"]))
    piezas.append(lib.box("antiempotramiento", (2.34, 0.10, 0.12), (0, fin - 0.06, 0.56), mats["chasis"], bevel=0.02))
    for lado in (-1, 1):
        piezas.append(lib.box(f"antiempotramiento_poste_{lado}", (0.09, 0.09, 0.62), (lado * 0.72, fin - 0.08, 0.87),
                              mats["chasis"]))
        piezas.append(lib.box(f"piloto_{lado}", (0.34, 0.03, 0.12), (lado * 1.02, fin + 0.006, 1.2), mats["piloto"]))
        marcas.append(lib.empty(f"luz_piloto_{'d' if lado < 0 else 'i'}", (lado * 1.02, fin + 0.04, 1.2)))
        piezas.append(lib.box(f"larguero_{lado}", (0.13, largo - 1.3, 0.24), (lado * 0.52, centro + 0.5, 1.12),
                              mats["chasis"]))
        piezas.append(lib.box(f"pata_{lado}", (0.12, 0.12, 0.72), (lado * 0.78, inicio + 2.55, 0.80), mats["chasis"]))
        piezas.append(lib.box(f"pata_base_{lado}", (0.26, 0.26, 0.04), (lado * 0.78, inicio + 2.55, 0.43),
                              mats["chasis"]))
        for indice in range(5):
            y = inicio + largo * (indice + 0.5) / 5
            piezas.append(lib.box(f"lateral_{lado}_{indice}", (0.012, 0.10, 0.045), (lado * (medio + 0.012), y, 1.31),
                                  mats["ambar"]))
    piezas.append(lib.box("travesano_patas", (1.6, 0.06, 0.06), (0, inicio + 2.55, 0.86), mats["chasis"]))
    centro_ejes = sum(ejes) / len(ejes)
    piezas.append(lib.box("bogie", (1.05, (ejes[-1] - ejes[0]) + 1.0, 0.28), (0, centro_ejes, 0.92), mats["chasis"]))
    for lado in (-1, 1):
        piezas.append(lib.box(f"faldilla_{lado}", (0.62, 0.02, 0.56), (lado * 0.94, ejes[-1] + 0.66, 0.62),
                              mats["goma"]))
    ruedas = [eje(f"rueda_{primera_rueda + indice}", y, mats, via=0.92 if doble else 1.04, doble=doble,
                  estilo="traccion") for indice, y in enumerate(ejes)]
    return piezas, ruedas, marcas


# --- Tractocamión convencional ------------------------------------------------

def camion_convencional(mats):
    pintura = mats["naranja"]
    piezas, marcas = [], []
    for lado in (-1, 1):
        piezas.append(lib.box(f"larguero_{lado}", (0.10, 7.4, 0.26), (lado * 0.43, 4.45, 0.93), mats["chasis"]))
    piezas.append(lib.box("parachoques", (2.46, 0.36, 0.34), (0, 0.18, 0.62), mats["cromo"], bevel=0.06, segments=3))
    piezas.append(lib.box("faldon", (2.30, 0.30, 0.18), (0, 0.22, 0.39), mats["plastico"], bevel=0.03))

    capo = [
        (0.30, lib.rounded_section(0.72, 0.74, 1.60, top=0.22, bottom=0.05)),
        (0.72, lib.rounded_section(0.86, 0.74, 1.74, top=0.26, bottom=0.05)),
        (1.50, lib.rounded_section(0.98, 0.80, 1.90, top=0.24, bottom=0.05)),
        (2.38, lib.rounded_section(1.07, 0.85, 2.03, top=0.18, bottom=0.05)),
    ]
    piezas.append(lib.loft("capo", capo, pintura, sharp=42))
    piezas.append(lib.box("parrilla_marco", (1.04, 0.06, 0.70), (0, 0.285, 1.15), mats["cromo"], bevel=0.02))
    piezas.append(lib.box("parrilla_fondo", (0.92, 0.03, 0.58), (0, 0.256, 1.15), mats["sombra"]))
    for indice in range(6):
        piezas.append(lib.box(f"parrilla_barra_{indice}", (0.92, 0.024, 0.026), (0, 0.246, 0.905 + indice * 0.098),
                              mats["cromo"]))

    for lado in (-1, 1):
        x0, x1 = sorted((lado * 0.78, lado * 1.235))
        piezas.append(guardabarros(f"guardabarros_{lado}", x0, x1, 1.30, pintura))
        piezas.append(lib.box(f"aleta_{lado}", (0.455, 0.44, 0.60), (lado * 1.0075, 0.56, 1.0), pintura, bevel=0.09,
                              segments=3))
        piezas.append(lib.box(f"estribo_{lado}", (0.14, 1.90, 0.52), (lado * 1.12, 3.0, 0.70), pintura, bevel=0.04))
        for indice, z in enumerate((0.62, 0.84)):
            piezas.append(lib.box(f"peldano_{lado}_{indice}", (0.03, 0.62, 0.05), (lado * 1.19, 2.9, z),
                                  mats["aluminio"]))
        piezas.append(lib.cylinder(f"tanque_{lado}", 0.31, 1.42, (lado * 0.93, 4.72, 0.72), (0, 1, 0), mats["cromo"],
                                   segments=22, chamfer=0.04))
        for y in (4.3, 5.14):
            piezas.append(lib.tube(f"cincho_{lado}_{y}", 0.318, 0.30, 0.06, (lado * 0.93, y, 0.72), (0, 1, 0),
                                   mats["plastico"], segments=22))
        piezas.append(lib.cylinder(f"escape_{lado}", 0.066, 2.75, (lado * 1.03, 5.44, 2.55), (0, 0, 1), mats["cromo"],
                                   segments=14))
        piezas.append(lib.box(f"deflector_{lado}", (0.05, 0.46, 2.5), (lado * 1.2, 5.46, 2.45), pintura, bevel=0.02))
        piezas.append(lib.box(f"espejo_{lado}", (0.07, 0.17, 0.44), (lado * 1.40, 2.50, 2.40), mats["plastico"],
                              bevel=0.02))
        for z in (2.24, 2.56):
            piezas.append(lib.box(f"espejo_brazo_{lado}_{z}", (0.30, 0.03, 0.03), (lado * 1.26, 2.50, z),
                                  mats["plastico"]))
        piezas.append(lib.box(f"faldilla_{lado}", (0.62, 0.02, 0.5), (lado * 0.94, 8.14, 0.64), mats["goma"]))
        piezas.append(lib.box(f"piloto_tractor_{lado}", (0.2, 0.03, 0.09), (lado * 0.5, 8.16, 0.95), mats["piloto"]))
    faros(piezas, marcas, mats, 1.0, 0.335, 1.04, (0.30, 0.03, 0.20))

    cabina = [(2.34, 0.85), (2.34, 2.00), (2.86, 2.93), (3.06, 2.98), (3.96, 2.98), (3.96, 0.85)]
    piezas.append(lib.prism_x("cabina", cabina, -1.13, 1.13, pintura, bevel=0.07, segments=3))
    piezas.append(luna_inclinada("parabrisas", (2.34, 2.00), (2.86, 2.93), 0.99, mats, 0.07, 0.92))
    piezas += lunas_laterales("ventana", [(2.66, 2.03), (3.80, 2.03), (3.80, 2.76), (3.04, 2.76)], 1.13, mats)
    piezas.append(lib.box("visera", (2.18, 0.40, 0.05), (0, 2.70, 2.985), mats["plastico"], bevel=0.02))

    dormitorio = [(3.96, 0.85), (3.96, 2.94), (3.02, 2.97), (4.42, 3.84), (5.26, 3.88), (5.26, 0.85)]
    piezas.append(lib.prism_x("dormitorio", dormitorio, -1.19, 1.19, pintura, bevel=0.09, segments=3))
    piezas += lunas_laterales("ventana_dormitorio", [(4.36, 2.16), (4.96, 2.16), (4.96, 2.64), (4.36, 2.64)], 1.19,
                              mats)
    for indice in range(5):
        piezas.append(lib.box(f"galibo_{indice}", (0.09, 0.04, 0.035), ((indice - 2) * 0.42, 3.30, 3.19),
                              mats["ambar"]))
    piezas.append(lib.cylinder("quinta_rueda", 0.5, 0.07, (0, 6.85, 1.13), (0, 0, 1), mats["chasis"], segments=20))
    piezas.append(lib.box("travesano", (1.0, 0.12, 0.2), (0, 8.1, 0.93), mats["chasis"]))

    ruedas = [eje("rueda_1", 1.30, mats, via=1.02), eje("rueda_2", 6.20, mats, via=0.92, doble=True),
              eje("rueda_3", 7.50, mats, via=0.92, doble=True)]
    remolque, ruedas_remolque, marcas_remolque = furgon(mats, 6.0, 10.4, "furgon", "franja_naranja", (14.2, 15.5),
                                                       rotulo="RADIADORES CLAU")
    lib.join("carroceria", piezas + remolque, origin=(0, 0, 0))
    return ruedas + ruedas_remolque + marcas + marcas_remolque


# --- Tractocamión de cabina avanzada -------------------------------------------

def camion_cabina_avanzada(mats):
    pintura = mats["blanco"]
    piezas, marcas = [], []
    for lado in (-1, 1):
        piezas.append(lib.box(f"larguero_{lado}", (0.10, 5.2, 0.26), (lado * 0.43, 3.5, 0.93), mats["chasis"]))
    piezas.append(lib.box("parachoques", (2.50, 0.50, 0.50), (0, 0.24, 0.55), mats["plastico"], bevel=0.07, segments=3))
    piezas.append(lib.box("parachoques_labio", (2.44, 0.12, 0.10), (0, 0.035, 0.80), pintura, bevel=0.03))
    faros(piezas, marcas, mats, 0.96, 0.0, 0.60, (0.38, 0.04, 0.15))

    cabina = [(0.10, 0.86), (0.02, 1.04), (0.02, 1.82), (0.17, 2.82), (0.34, 3.46), (0.62, 3.62), (2.30, 3.62),
              (2.30, 1.08), (2.02, 1.08), (2.02, 0.86)]
    piezas.append(lib.prism_x("cabina", cabina, -1.235, 1.235, pintura, bevel=0.08, segments=3))
    piezas.append(luna_inclinada("parabrisas", (0.02, 1.82), (0.17, 2.82), 1.09, mats, 0.05, 0.92))
    piezas.append(lib.box("parrilla", (1.72, 0.03, 0.64), (0, 0.012, 1.40), mats["sombra"], bevel=0.01))
    for indice in range(4):
        piezas.append(lib.box(f"parrilla_lama_{indice}", (1.66, 0.03, 0.05), (0, 0.0, 1.17 + indice * 0.15),
                              mats["plastico"], bevel=0.01))
    piezas.append(lib.box("emblema_base", (0.46, 0.02, 0.1), (0, -0.004, 1.775), mats["cromo"], bevel=0.01))
    piezas.append(lib.box("visera", (2.30, 0.34, 0.05), (0, 0.06, 2.93), mats["plastico"], bevel=0.02))
    piezas += lunas_laterales("ventana", [(0.42, 1.84), (1.36, 1.84), (1.36, 2.74), (0.54, 2.74)], 1.235, mats)
    piezas += lunas_laterales("ventana_trasera", [(1.52, 2.0), (2.02, 2.0), (2.02, 2.66), (1.52, 2.66)], 1.235, mats)
    aleron = [(0.60, 3.60), (2.20, 4.02), (2.30, 4.02), (2.30, 3.60)]
    piezas.append(lib.prism_x("aleron", aleron, -1.16, 1.16, pintura, bevel=0.05, segments=2))

    for lado in (-1, 1):
        x0, x1 = sorted((lado * 0.80, lado * 1.24))
        piezas.append(guardabarros(f"guardabarros_{lado}", x0, x1, 1.38, mats["plastico"], inicio=166, barrido=198))
        piezas.append(lib.box(f"peldanos_{lado}", (0.30, 0.46, 0.36), (lado * 1.07, 0.50, 0.78), mats["plastico"],
                              bevel=0.04))
        piezas.append(lib.box(f"deflector_{lado}", (0.05, 0.50, 2.45), (lado * 1.245, 2.52, 2.38), pintura, bevel=0.02))
        piezas.append(lib.box(f"faldon_{lado}", (0.10, 2.20, 0.56), (lado * 1.19, 3.25, 0.72), pintura, bevel=0.04))
        piezas.append(lib.box(f"espejo_{lado}", (0.08, 0.20, 0.70), (lado * 1.47, 0.03, 2.28), mats["plastico"],
                              bevel=0.03))
        for z in (2.0, 2.58):
            piezas.append(lib.box(f"espejo_brazo_{lado}_{z}", (0.26, 0.03, 0.03), (lado * 1.34, 0.03, z),
                                  mats["plastico"]))
        x0, x1 = sorted((lado * 0.60, lado * 1.24))
        piezas.append(guardabarros(f"guardabarros_trasero_{lado}", x0, x1, 5.05, mats["plastico"], interior=0.585,
                                   exterior=0.62, inicio=176, barrido=188))
        piezas.append(lib.box(f"piloto_tractor_{lado}", (0.2, 0.03, 0.09), (lado * 0.5, 6.06, 0.95), mats["piloto"]))
    for indice in range(3):
        piezas.append(lib.box(f"galibo_{indice}", (0.09, 0.04, 0.035), ((indice - 1) * 0.5, 0.42, 3.56), mats["ambar"]))
    piezas.append(lib.cylinder("quinta_rueda", 0.5, 0.07, (0, 4.55, 1.13), (0, 0, 1), mats["chasis"], segments=20))

    ruedas = [eje("rueda_1", 1.38, mats, via=1.03), eje("rueda_2", 5.05, mats, via=0.92, doble=True)]
    remolque, ruedas_remolque, marcas_remolque = furgon(mats, 2.95, 10.8, "azul", "franja_naranja", (10.5, 11.8, 13.1),
                                                       doble=False, primera_rueda=3)
    lib.join("carroceria", piezas + remolque, origin=(0, 0, 0))
    return ruedas + ruedas_remolque + marcas + marcas_remolque


# --- Bus interprovincial de dos pisos ------------------------------------------

def bus(mats):
    pintura = mats["blanco"]
    piezas, marcas = [], []
    medio, radio = 1.28, 0.50
    ejes = (2.75, 10.55, 11.9)
    cortes = [lib.cylinder(f"corte_{y}", 0.62, 3.2, (0, y, radio), (1, 0, 0), None, segments=28) for y in ejes]
    carroceria = [(0.44, 0.38), (0.07, 0.62), (0.0, 1.05), (0.10, 2.08), (0.40, 3.72), (0.80, 4.06), (13.45, 4.08),
                  (13.92, 3.78), (14.0, 1.0), (13.86, 0.40)]
    cuerpo = lib.prism_x("carroceria_bus", carroceria, -medio, medio, pintura, bevel=0.11, segments=3, cutters=cortes)
    lib.apply_modifiers(cuerpo)
    lib.remove(cortes)
    piezas.append(cuerpo)
    for y in ejes:
        piezas.append(lib.box(f"paso_rueda_{y}", (2.44, 1.32, 0.86), (0, y, 0.74), mats["sombra"]))

    piezas.append(luna_inclinada("parabrisas_inferior", (0.0, 1.05), (0.10, 2.08), 1.10, mats, 0.10, 0.96))
    piezas.append(luna_inclinada("parabrisas_superior", (0.10, 2.08), (0.40, 3.72), 1.12, mats, 0.14, 0.90))
    piezas.append(luna_inclinada("luneta", (14.0, 1.0), (13.92, 3.78), 1.06, mats, 0.50, 0.90, frente=False))
    piezas += lunas_laterales("ventanas_superiores", [(0.66, 2.44), (13.3, 2.44), (13.3, 3.44), (0.84, 3.44)], medio,
                              mats)
    piezas += lunas_laterales("ventanas_inferiores", [(3.7, 1.22), (9.55, 1.22), (9.55, 1.96), (3.7, 1.96)], medio, mats)
    piezas.append(luna_lateral("puerta", [(0.78, 0.6), (1.72, 0.6), (1.72, 2.0), (0.78, 2.0)], -(medio + 0.007), mats))
    piezas.append(luna_lateral("ventana_conductor", [(0.5, 1.2), (1.8, 1.2), (1.8, 1.98), (0.6, 1.98)], medio + 0.007,
                               mats))
    for lado in (-1, 1):
        x = lado * (medio + 0.004)
        for indice, (y0, y1) in enumerate(((0.9, 2.05), (3.45, 9.85), (12.6, 13.6))):
            piezas.append(lib.box(f"franja_{lado}_{indice}", (0.008, y1 - y0, 0.11), (x, (y0 + y1) / 2, 0.98),
                                  mats["franja_naranja"]))
            piezas.append(lib.box(f"zocalo_{lado}_{indice}", (0.008, y1 - y0, 0.50), (x, (y0 + y1) / 2, 0.66),
                                  mats["franja_azul"]))
        piezas.append(lib.box(f"franja_media_{lado}", (0.008, 12.9, 0.20), (x, 6.95, 2.22), mats["franja_azul"]))
        piezas.append(lib.box(f"franja_media_fina_{lado}", (0.008, 12.9, 0.045), (x, 6.95, 2.07),
                              mats["franja_naranja"]))
        piezas.append(lib.box(f"espejo_brazo_{lado}", (0.05, 0.62, 0.05), (lado * 1.33, 0.0, 3.02), mats["plastico"]))
        piezas.append(lib.box(f"espejo_{lado}", (0.08, 0.15, 0.42), (lado * 1.34, -0.28, 2.80), mats["plastico"],
                              bevel=0.03))
        piezas.append(lib.box(f"piloto_{lado}", (0.14, 0.03, 0.62), (lado * 1.02, 13.985, 1.42), mats["piloto"]))
        marcas.append(lib.empty(f"luz_piloto_{'d' if lado < 0 else 'i'}", (lado * 1.02, 14.03, 1.42)))
    piezas.append(lib.box("rejilla", (1.2, 0.03, 0.16), (0, 0.045, 0.62), mats["sombra"]))
    piezas.append(lib.box("letrero", (1.5, 0.02, 0.14), (0, 0.075, 2.03), mats["sombra"]))
    faros(piezas, marcas, mats, 0.93, 0.028, 0.84, (0.34, 0.04, 0.14))
    piezas.append(lib.box("climatizador", (1.7, 2.6, 0.16), (0, 6.6, 4.13), mats["furgon"], bevel=0.06))

    ruedas = [eje("rueda_1", ejes[0], mats, via=1.03, radio=radio),
              eje("rueda_2", ejes[1], mats, via=0.93, doble=True, radio=radio),
              eje("rueda_3", ejes[2], mats, via=1.03, radio=radio)]
    lib.join("carroceria", piezas, origin=(0, 0, 0))
    return ruedas + marcas


MODELOS = {
    "camion-convencional": camion_convencional,
    "camion-cabina-avanzada": camion_cabina_avanzada,
    "bus-interprovincial": bus,
}


def construir(nombre):
    lib.reset()
    return MODELOS[nombre](materiales())
