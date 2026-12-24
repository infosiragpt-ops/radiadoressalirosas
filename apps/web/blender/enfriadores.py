"""Condensadores, enfriadores de placas y piezas únicas del catálogo.

Son repuestos sin medidas publicadas (salvo algún condensador): su forma sigue la foto y
sus cotas son estimadas. Las piezas fundidas se arman con `Fundicion`, que junta placas,
resaltes, nervios y tubos en un solo campo de distancias.
"""

import math

import bpy  # noqa: F401  (antes que lib y mathutils)
import numpy as np
from mathutils import Matrix

import lib
import nucleos
import sdf
from nucleos import Lado, anillo, barra, tapa

MM = 0.001
FRENTE = (0, -1, 0)


# --- Condensadores -----------------------------------------------------------------------------

def _curva(nombre, puntos, radio, mat, segmentos=10, pasos=5):
    from camion import _tubo
    return _tubo(nombre, puntos, radio, mat, segmentos, pasos)


def condensador(ficha, medida, mats):
    ancho, alto, fondo = (v * MM for v in medida)
    negro = ficha.get("acabado") == "negro"
    nucleo = nucleos.nucleo(ancho, alto, fondo, ficha["cantidad"], mats, True, grosor=0.0024, paso_aletas=0.0030, hundido=0.0008,
                            negro=negro or ficha.get("negro_nucleo", False))
    mat = mats["negro"] if negro else mats["tubo"]
    radio = ficha.get("colector", 22) * MM / 2
    piezas = []
    for clave in ("izq", "der"):
        L = Lado(clave, ancho, alto)
        m = alto / 2 + 0.014
        punta = 0.026 if ficha.get("puntas") else 0.004
        piezas.append(lib.lathe(f"colector_{clave}", [(0.0, -m - punta), (radio * 0.62, -m - punta), (radio * 0.72, -m - punta * 0.5), (radio, -m), (radio, m),
                                                      (radio * 0.72, m + punta * 0.5), (radio * 0.62, m + punta), (0.0, m + punta)],
                                L.p(0, radio * 0.86), (0, 0, 1), mat, segments=22, sharp=40))
        if ficha.get("puntas"):
            for s in (-1, 1):
                piezas.append(tapa(f"punta_{clave}_{s}", L.p(s * (m + punta + 0.010), radio * 0.86), L.d(s, 0), radio * 0.6, "negra", mats, largo=0.022))
    for s in (-1, 1):
        piezas.append(lib.box(f"cierre_{s}", (ancho, fondo * 0.92, 0.0035), (0, 0, s * (alto / 2 + 0.00175)), mat, bevel=0.0008, segments=1))

    def pletina(nombre, clave, z, largo, mat, ancho_=0.013, sube=0.0, y=0.0):
        L = Lado(clave, ancho, alto)
        a, b = L.p(z, radio * 1.3), L.p(z + sube, radio * 1.7 + largo)
        return nucleos.oreja(nombre, (a[0], a[2]), (b[0], b[2]), ancho_, y - 0.0016, y + 0.0016, mat, mats, paso=0.0046)

    brazos, lengüetas = ficha.get("brazos"), ficha.get("lengüetas")
    medio = alto / 2
    if brazos:
        largo = 0.100 if brazos == "negro" else 0.040
        for clave in ("izq", "der"):
            for s, z in ((-1, -medio * 0.80), (1, medio * 0.80)):
                piezas += pletina(f"brazo_{clave}_{s}", clave, z, largo, mats["negro"], 0.013, 0.010 * s if brazos == "negro" else 0.0)
    if lengüetas == "esquinas":
        for clave, z in (("izq", medio + 0.004), ("der", medio + 0.004), ("izq", -medio - 0.004), ("der", -medio * 0.66)):
            piezas += pletina(f"lengueta_{clave}_{z:.2f}", clave, z, 0.016, mat, 0.012)
    elif lengüetas == "lados":
        for clave in ("izq", "der"):
            for z in (medio * 0.38, -medio * 0.42):
                piezas += pletina(f"lengueta_{clave}_{z:.2f}", clave, z, 0.030, mat, 0.013)
    elif lengüetas == "mercedes":
        for clave in ("izq", "der"):
            L = Lado(clave, ancho, alto)
            piezas += pletina(f"lengueta_{clave}", clave, medio - 0.012, 0.040, mat, 0.016)
            a, b = L.p(-medio + 0.055, radio * 0.4 - 0.030), L.p(-medio - 0.030, radio * 2 + 0.055)
            x0, x1 = sorted((a[0], b[0]))
            z0, z1 = sorted((a[2], b[2]))
            piezas.append(nucleos.chapa_perforada(f"escuadra_{clave}", sdf.rectangulo_redondo(x0, x1, z0, z1, 0.008, 3), -fondo / 2 - 0.006, -fondo / 2 - 0.003, mat))
            piezas.append(lib.cylinder(f"escuadra_paso_{clave}", 0.008, 0.0036, L.p(-medio, radio * 2 + 0.034, -fondo / 2 - 0.0046), (0, 1, 0), mats["sombra"], segments=16))

    for i, texto in enumerate(ficha.get("tomas", "").split(";")):
        partes = texto.split()
        if not partes:
            continue
        tipo, clave, numeros = partes[0], partes[1], [float(v) for v in partes[2:] if v.replace(".", "").isdigit()]
        L = Lado(clave, ancho, alto)
        z = L.pos(numeros[0])
        fino = 0.0065
        if tipo == "codo":
            s = 1 if numeros[0] > 0.5 else -1
            puntos = [L.p(z, radio), L.p(z, radio * 2 + 0.014), L.p(z + s * 0.004, radio * 2 + 0.024), L.p(z + s * 0.030, radio * 2 + 0.026)]
            piezas.append(_curva(f"codo_{i}", puntos, fino, mat))
            piezas.append(lib.lathe(f"racor_{i}", [(0.0105, -0.012), (0.0105, 0.0), (0.0085, 0.001), (0.0, 0.001)], puntos[-1], L.d(s, 0), mats["acero"], segments=6, sharp=20))
            piezas.append(tapa(f"tapa_{i}", np.array(puntos[-1]) + np.array(L.d(s * 0.016, 0)), L.d(s, 0), 0.0098, "celeste" if not negro else "negra", mats, largo=0.017))
        elif "fuera" in partes:
            piezas.append(barra(f"tubo_{i}", L.p(z, radio), L.p(z, radio * 2 + 0.085), fino * 1.25, mat, 14))
            piezas.append(anillo(f"cordon_{i}", L.p(z, radio * 2 + 0.074), L.d(0, 1), fino * 1.25, mats, mat))
        else:
            z1 = L.pos(numeros[1])
            fuera = radio * 2 + 0.020
            puntos = [L.p(z, radio), L.p(z, fuera * 0.85), L.p(z - 0.02, fuera), L.p((z + z1) / 2, fuera + 0.006), L.p(z1, fuera), L.p(z1 - 0.012, fuera + 0.03)]
            piezas.append(_curva(f"tubo_{i}", puntos, fino * 0.9, mat, pasos=8))
            piezas.append(lib.box(f"grapa_{i}", (0.030, 0.012, 0.040), L.p(z * 0.55, radio * 2 + 0.010), mat, bevel=0.002, segments=1))
            piezas.append(lib.lathe(f"racor_{i}", [(0.0105, -0.008), (0.0105, 0.014), (0.0, 0.014)], puntos[-1], L.d(-0.4, 1), mats["acero"], segments=6, sharp=20))
    return nucleo, piezas


# --- Enfriadores de placas -----------------------------------------------------------------------

def silueta(tipo, L, A):
    if tipo == "estadio":
        return sdf.rectangulo_redondo(-L / 2, L / 2, -A / 2, A / 2, A / 2 - 1e-4, 9)
    if tipo == "barco":
        corte = 0.40 * A
        return sdf.redondear([(-L / 2, -A * 0.17), (-L / 2 + corte, -A / 2), (L / 2 - corte, -A / 2), (L / 2, -A * 0.17), (L / 2, A * 0.17), (L / 2 - corte, A / 2),
                              (-L / 2 + corte, A / 2), (-L / 2, A * 0.17)], 0.010, 3)
    return sdf.rectangulo_redondo(-L / 2, L / 2, -A / 2, A / 2, A * 0.21, 6)


def pila(nombre, contorno, y0, placas, paso, mat, hondo):
    """Paquete de placas soldadas: anillos que entran y salen a lo largo de Y."""
    c = np.array(contorno)
    medio = np.abs(c).max(axis=0)
    dentro = c * (medio - hondo) / medio
    n = len(c)
    vertices, caras = [], []

    def anillo_en(forma, y):
        vertices.extend((x, y, z) for x, z in forma)

    for i in range(placas):
        y = y0 + paso * i
        anillo_en(c, y)
        anillo_en(c, y + paso * 0.44)
        if i < placas - 1:
            anillo_en(dentro, y + paso * 0.50)
            anillo_en(dentro, y + paso * 0.94)
    total = len(vertices) // n
    for k in range(total - 1):
        for j in range(n):
            a, b = k * n + j, k * n + (j + 1) % n
            caras.append((a, b, b + n, a + n))
    caras.append(tuple(range(n)))
    caras.append(tuple(range((total - 1) * n, total * n)))
    return lib.mesh_object(nombre, vertices, caras, mat, sharp=38), y0 + paso * (placas - 1) + paso * 0.44


def rombo(cx, cz, radio, giro, holgura=1.0):
    """Contorno de brida de dos pernos."""
    grande, chico, lejos = radio * 1.42 * holgura, 0.0085 * holgura, radio * 1.42 + 0.0125
    puntos = []
    for lado in (0, math.pi):
        a = giro + lado
        px, pz = cx + lejos * math.cos(a), cz + lejos * math.sin(a)
        puntos += [(px + chico * math.cos(a + t), pz + chico * math.sin(a + t)) for t in np.linspace(-1.05, 1.05, 6)]
        b = a + math.pi / 2
        puntos += [(cx + grande * math.cos(b + t), cz + grande * math.sin(b + t)) for t in np.linspace(-0.62, 0.62, 7)]
    return puntos, [(cx + lejos * math.cos(giro + s), cz + lejos * math.sin(giro + s)) for s in (0, math.pi)]


def toma_de_placa(nombre, partes, L, A, y, mat, mats, contorno):
    lugar = partes[0]
    r = next(float(p[1:]) * MM for p in partes if p[0] == "r" and p[1:].isdigit())
    largo = next((float(p[1:]) * MM for p in partes if p[0] == "l" and p[1:].isdigit()), 0.012)
    color = next((p for p in partes if p in nucleos.COLORES), None)
    tipo = next((p for p in partes[1:] if p in ("agujero", "brida", "rombo", "domo", "torre", "abierta")), "tapada")
    if lugar in ("e", "w"):
        x, z = (L / 2 - (A * 0.46 if contorno != "barco" else A * 0.36)) * (1 if lugar == "e" else -1), 0.0
    else:
        margen = max(min(r + 0.010, A * 0.27), A * 0.215)
        x, z = (L / 2 - margen) * (1 if "e" in lugar else -1), (A / 2 - margen) * (1 if "n" in lugar else -1)
    if tipo == "tapada" and lugar not in ("e", "w"):
        r = min(r, abs(z) - 0.0115)               # dos tapas en el mismo canto no se tocan
    piezas, c = [], (x, y, z)

    def disco(radio, prof=0.0004):
        return lib.cylinder(f"{nombre}_hueco{radio:.4f}", radio, 0.0016, (x, y - prof, z), FRENTE, mats["sombra"], segments=24)

    if tipo == "agujero":
        piezas += [lib.lathe(nombre, [(r + 0.0035, -0.002), (r + 0.0035, 0.0012), (r, 0.0012), (r, -0.002)], c, FRENTE, mat, segments=26, sharp=40), disco(r)]
    elif tipo == "abierta":
        piezas.append(lib.lathe(nombre, [(r + 0.0085, -0.001), (r + 0.0085, 0.003), (r + 0.003, 0.005), (r + 0.003, largo), (r, largo), (r, 0.002)], c, FRENTE, mat, segments=34, sharp=40))
        piezas.append(lib.lathe(nombre + "_rosca", [(r - 0.0005, 0.0005 + 0.0016 * k + (0.0008 if j else 0)) if j else (r - 0.0020, 0.0005 + 0.0016 * k) for k in range(5) for j in (0, 1)],
                                c, FRENTE, mat, segments=26, sharp=20))
        piezas.append(disco(r - 0.001, 0.0008))
    elif tipo == "brida":
        fuera = r + 0.014
        piezas.append(lib.lathe(nombre, [(fuera, -0.001), (fuera, 0.007), (fuera - 0.001, 0.008), (r, 0.008), (r, 0.0)], c, FRENTE, mat, segments=36, sharp=35))
        piezas.append(disco(r, 0.0008))
        for k in range(6):
            a = math.tau * (k + 0.5) / 6
            piezas.append(lib.cylinder(f"{nombre}_perno{k}", 0.0027, 0.002, (x + (r + 0.0072) * math.cos(a), y - 0.0078, z + (r + 0.0072) * math.sin(a)), FRENTE,
                                       mats["sombra"], segments=10))
    elif tipo in ("rombo", "torre"):
        giro = {"nw": -0.30, "se": -0.30, "ne": 0.30, "sw": 0.30}.get(lugar, math.pi / 2 - 0.25 if tipo == "rombo" else 0.55)
        alto = 0.007
        base = y
        if tipo == "torre":                      # cuello fundido que levanta la brida
            base = y - 0.034
            piezas.append(lib.loft(nombre + "_cuello", [(yy, [(x + q * math.cos(t), z + q * math.sin(t)) for t in np.linspace(0, math.tau, 24, endpoint=False)])
                                                        for yy, q in ((base, r * 1.42), (y - 0.022, r * 1.20), (y - 0.008, r * 1.30), (y + 0.001, r * 1.55))], mat))
        forma, pernos = rombo(x, z, r, giro)
        if tipo == "rombo" and lugar not in ("e", "w"):          # que la brida no se salga de la placa
            q = np.array(forma)
            tope = np.array([L / 2 - 0.004, A / 2 - 0.004])
            mueve = np.minimum(tope - q.max(0), 0) + np.maximum(-tope - q.min(0), 0)
            x, z = x + mueve[0], z + mueve[1]
            forma, pernos = rombo(x, z, r, giro)
        piezas.append(lib.prism_y(nombre, forma, base - alto, base + 0.001, mat, bevel=0.0012, segments=1))
        for k, (px, pz) in enumerate(pernos):
            piezas.append(lib.cylinder(f"{nombre}_perno{k}", 0.0038, 0.0014, (px, base - alto, pz), FRENTE, mats["sombra"], segments=14))
        if color:
            if color == "amarilla":
                forma, _ = rombo(x, z, r, giro, 1.12)
                piezas.append(lib.prism_y(nombre + "_tapa", forma, base - alto - 0.006, base - alto + 0.001, mats["tapa_" + color], bevel=0.002, segments=2))
                piezas.append(lib.cylinder(nombre + "_centro", r * 0.36, 0.0012, (x, base - alto - 0.006, z), FRENTE, mats["sombra"], segments=16))
            else:
                piezas.append(lib.lathe(nombre + "_tapa", [(r * 1.28, 0.0), (r * 1.28, 0.005), (r * 1.18, 0.008), (r * 0.86, 0.008), (r * 0.80, 0.005), (0.0, 0.005)],
                                        (x, base - alto, z), FRENTE, mats["tapa_" + color], segments=30, sharp=40))
                a = giro - 0.9
                forma = [(x + r * 1.1 * math.cos(a - 0.22), z + r * 1.1 * math.sin(a - 0.22)), (x + r * 1.95 * math.cos(a - 0.20), z + r * 1.95 * math.sin(a - 0.20)),
                         (x + r * 1.95 * math.cos(a + 0.20), z + r * 1.95 * math.sin(a + 0.20)), (x + r * 1.1 * math.cos(a + 0.22), z + r * 1.1 * math.sin(a + 0.22))]
                piezas.append(lib.prism_y(nombre + "_lengueta", forma, base - alto - 0.0035, base - alto - 0.0005, mats["tapa_" + color], bevel=0.0008, segments=1))
        else:
            piezas.append(lib.lathe(nombre + "_labio", [(r + 0.003, -0.001), (r + 0.003, 0.0018), (r, 0.0018), (r, -0.004)], (x, base - alto, z), FRENTE, mat, segments=26, sharp=40))
            piezas.append(lib.cylinder(nombre + "_hueco", r, 0.0014, (x, base - alto, z), FRENTE, mats["sombra"], segments=24))
    elif tipo == "domo":
        piezas.append(lib.lathe(nombre, [(r * 1.75, -0.001), (r * 1.70, 0.001), (r * 1.25, 0.004), (r * 1.05, 0.010), (r * 0.78, 0.0165), (r * 0.40, 0.019), (0.0, 0.0195)],
                                c, FRENTE, mat, segments=30, sharp=60))
    else:
        piezas.append(lib.lathe(nombre, [(r + 0.0075, -0.001), (r + 0.0075, 0.003), (r + 0.002, 0.006), (r + 0.002, largo * 0.55)], c, FRENTE, mat, segments=30, sharp=40))
        piezas.append(tapa(nombre + "_tapa", (x, y - largo, z), FRENTE, r, color or "negra", mats, largo=largo * 0.72))
    return piezas


METALES = {"acero": "inox", "cobre": "cobre", "bronce": "bronce_viejo", "oro": "oro"}


def placas(ficha, mats):
    L, A = ficha["largo"] * MM, ficha["ancho"] * MM
    mat = mats[METALES[ficha["metal"]]]
    contorno = silueta(ficha["contorno"], L, A)
    fondo = ficha["placas"] * ficha["paso"] * MM
    cuerpo, fin = pila("placas", contorno, -fondo / 2, ficha["placas"], ficha["paso"] * MM, mat, 0.0055 if ficha.get("abierto") else 0.0016)
    y = -fondo / 2
    piezas = [cuerpo]
    # Tapa delantera embutida.
    menor = (np.array(contorno) * ((np.array([L, A]) / 2 - 0.006) / (np.array([L, A]) / 2))).tolist()
    piezas.append(lib.prism_y("tapa_placas", menor, y - 0.0016, y + 0.0005, mat, bevel=0.0010, segments=1))
    y -= 0.0016
    zona = L / 2 - 0.05
    if ficha.get("hoyuelos"):
        nx, nz = ficha["hoyuelos"]
        puntos = []
        for i in range(nx):
            for j in range(nz):
                x = -zona + 2 * zona * (i + 0.5) / nx + (zona / nx * 0.5 if j % 2 else -zona / nx * 0.5) * 0.5
                puntos.append((x * 0.86, (-A / 2 + 0.013) + (A - 0.026) * (j + 0.5) / nz))
        for k, (x, z) in enumerate(puntos):
            piezas.append(lib.lathe(f"hoyuelo_{k}", [(0.0032, 0.0), (0.0022, 0.0011), (0.0, 0.0015)], (x, y, z), FRENTE, mat, segments=8, sharp=80))
    if ficha.get("bridas") == "barco" or ficha.get("refuerzos"):
        corte = L / 2 - (0.052 if ficha.get("bridas") else 0.070)
        c = np.array(menor)
        for s in (-1, 1):
            lado = [tuple(q) for q in c if q[0] * s > corte]
            z_borde = A / 2 - 0.006
            if len(lado) > 2:
                lado = sorted(lado, key=lambda q: math.atan2(q[1], (q[0] * s - corte + 1e-6)))
                forma = [(s * corte, -z_borde * 0.96), *lado, (s * corte, z_borde * 0.96)]
                forma.append((s * (corte + 0.006), 0.0))
                piezas.append(lib.prism_y(f"brida_{s}", forma, y - 0.0045, y + 0.0005, mat, bevel=0.0010, segments=1))
                for z in (-A * 0.33, A * 0.33):
                    if ficha.get("bridas"):
                        piezas.append(lib.cylinder(f"brida_paso_{s}_{z}", 0.0040, 0.0012, (s * (corte + 0.020), y - 0.0047, z), FRENTE, mats["sombra"], segments=14))
        y -= 0.0045
    elif ficha.get("bridas") == "ovalo":
        for s in (-1, 1):
            cx = s * (L / 2 - A * 0.30)
            forma = [(cx + 0.044 * math.cos(t), 0.052 * math.sin(t)) for t in np.linspace(0, math.tau, 30, endpoint=False)]
            piezas.append(lib.prism_y(f"ovalo_{s}", forma, y - 0.005, y + 0.0005, mat, bevel=0.0012, segments=1))
            for z in (-0.034, 0.034):
                piezas.append(lib.cylinder(f"ovalo_paso_{s}_{z}", 0.0044, 0.0012, (cx + s * 0.010, y - 0.0052, z), FRENTE, mats["sombra"], segments=14))
        y -= 0.005
    for k, texto in enumerate(ficha["tomas"].split(";")):
        partes = texto.split()
        piezas += toma_de_placa(f"toma_{k}", partes, L, A, y, mat, mats, ficha["contorno"])
    base = ficha.get("base")
    if base == "orejas":
        for s in (-1, 1):
            for t in (-1, 1):
                a, b = (s * L * 0.40, t * A * 0.36), (s * (L / 2 + 0.004), t * (A / 2 + 0.006))
                piezas += nucleos.oreja(f"oreja_{s}_{t}", a, b, 0.013, fin - 0.001, fin + 0.005, mat, mats, paso=0.0045)
        piezas.append(lib.prism_y("base", contorno, fin - 0.0005, fin + 0.005, mat, bevel=0.001, segments=1))
    elif base == "culata":
        m, n = L / 2 + 0.026, A / 2 + 0.024
        forma = sdf.redondear([(-m, -n * 0.45), (-m * 0.80, -n), (m * 0.78, -n), (m, -n * 0.35), (m * 0.98, n * 0.50), (m * 0.86, n * 1.05), (m * 1.02, n * 1.55), (m * 0.86, n * 2.15),
                               (m * 0.42, n * 2.05), (m * 0.30, n * 1.10), (-m * 0.55, n), (-m, n * 0.40)], 0.014, 4)
        placa_mat = mats["chapa"]
        piezas.append(lib.prism_y("culata", forma, fin - 0.0005, fin + 0.004, placa_mat, bevel=0.0008, segments=1))
        pasos = [(-m * 0.90, -n * 0.45, 4), (-m * 0.62, -n * 0.88, 4), (0.0, -n * 0.88, 4), (m * 0.62, -n * 0.88, 4), (m * 0.90, -n * 0.25, 4), (-m * 0.88, n * 0.35, 4),
                 (-m * 0.35, n * 0.86, 4), (m * 0.10, n * 0.88, 4), (m * 0.50, n * 1.85, 4), (m * 0.70, n * 1.62, 11), (m * 0.90, n * 1.25, 9), (m * 0.55, n * 1.15, 4)]
        for k, (x, z, r) in enumerate(pasos):
            piezas.append(lib.cylinder(f"culata_paso_{k}", r * MM, 0.0056, (x, fin + 0.00175, z), FRENTE, mats["sombra"], segments=18))
    if ficha.get("soporte"):
        arriba = ficha["soporte"] == "ne"
        a = (L / 2 - 0.030, A * 0.40) if arriba else (L * 0.44, 0.0)
        b = (L / 2 - 0.016, A / 2 + 0.024) if arriba else (L / 2 + 0.040, A * 0.28)
        piezas += nucleos.oreja("soporte", a, b, 0.013, fin - 0.002, fin + 0.003, mat, mats)
    if ficha.get("vista") == "canto":            # se fotografía de canto, con las bridas hacia arriba
        unida = lib.join("placas", piezas)
        giro = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], dtype=float)
        unida.data.transform(Matrix(giro.tolist()).to_4x4())
        unida.data.update()
        return [unida]
    return piezas


# --- Piezas fundidas --------------------------------------------------------------------------------------

class Fundicion:
    """Pieza de colada: volúmenes que se funden entre sí y agujeros que se ven oscuros.

    Coordenadas en milímetros sobre el plano de la foto (x derecha, z arriba); `y` negativo
    sale hacia quien mira. Los rebajes solo afectan a lo que ya estaba puesto, así que los
    nervios y torretas que se agregan después quedan dentro del hueco.
    """

    def __init__(self, mat, mats, k=7):
        self.mat, self.mats, self.k = mat, mats, k * MM
        self.pasos, self.huecos, self.puntos = [], [], []

    def _m(self, *v):
        return tuple(c * MM for c in v)

    def marca(self, *puntos, margen=0):
        for p in puntos:
            q = np.array(p, float)
            self.puntos += [q - margen, q + margen]

    def _losa(self, contorno, y0, y1, radio, k):
        plano = sdf.poligono([self._m(*q) for q in sdf.redondear(contorno, radio, 4)], (0, 2))
        a, b = y0 * MM, y1 * MM
        return lambda p: sdf.smax(plano(p), np.maximum(a - p[..., 1], p[..., 1] - b), k)

    def placa(self, contorno, y0, y1, radio=6, borde=1.5):
        self.pasos.append(("+", self._losa(contorno, y0, y1, radio, borde * MM * 2)))
        self.marca(*[(x, y, z) for x, z in contorno for y in (y0, y1)])

    def vaciado(self, contorno, y0, y1, radio=6):
        self.pasos.append(("-", self._losa(contorno, y0, y1, radio, 0.004)))

    def ventana(self, contorno, radio=6):
        self.pasos.append(("-", sdf.poligono([self._m(*q) for q in sdf.redondear(contorno, radio, 4)], (0, 2))))

    def oscuro(self, contorno, y0, y1, radio=5):
        """Hueco cuyo interior se pinta oscuro."""
        self.huecos.append(self._losa(contorno, y0, y1, radio, 0.0005))

    def resalte(self, x, z, r, y, fondo=0, hueco=0, hondo=14):
        """Torreta redonda hasta la altura `y`, con agujero opcional."""
        self.pasos.append(("+", sdf.cilindro(self._m(x, fondo, z), self._m(x, y, z), r * MM, 0.0012)))
        self.marca((x, y, z), (x, fondo, z), margen=r)
        if hueco:
            self.agujero((x, y - 4, z), (x, y + hondo, z), hueco)

    def agujero(self, a, b, r):
        self.huecos.append(sdf.cilindro(self._m(*a), self._m(*b), r * MM))

    def nervio(self, a, b, ancho=5):
        self.pasos.append(("+", sdf.capsula(self._m(*a), self._m(*b), ancho * MM / 2)))
        self.marca(a, b, margen=ancho)

    def tubo(self, a, b, r, redondeo=2):
        self.pasos.append(("+", sdf.cilindro(self._m(*a), self._m(*b), r * MM, redondeo * MM)))
        self.marca(a, b, margen=r)

    def volumen(self, campo, *puntos, margen=0):
        self.pasos.append(("+", campo))
        self.marca(*puntos, margen=margen)

    def solido(self, p):
        d = self.pasos[0][1](p)
        for signo, campo in self.pasos[1:]:
            d = sdf.smin(d, campo(p), self.k) if signo == "+" else sdf.smax(d, -campo(p), 0.003)
        return d

    def malla(self, nombre, paso=2.6, triangulos=11000):
        campo = sdf.resta(self.solido, *self.huecos) if self.huecos else self.solido
        puntos = np.array(self.puntos) * MM
        obj = sdf.malla(nombre, campo, puntos.min(0) - 0.012, puntos.max(0) + 0.012, paso * MM, self.mat, triangulos=triangulos)
        if self.huecos:
            hondo = sdf.union(*self.huecos)
            sdf.pintar(obj, (self.mats["sombra"], lambda c: (np.abs(hondo(c)) < 0.0014) & (self.solido(c) < -0.0024)))
        self.campo = campo
        return obj


def _perno(nombre, x, y, z, r, mats, mat="acero"):
    return [lib.lathe(nombre, [(r * 1.5, 0.0), (r * 1.5, 0.0012), (r * 1.02, 0.0012), (r * 1.02, r * 1.1), (r * 0.9, r * 1.25), (0.0, r * 1.25)], (x * MM, y * MM, z * MM), FRENTE,
                      mats[mat], segments=6, sharp=20)]


def _borde_con_orejas(f, contorno, orejas, y, fondo, alto_borde, ancho_borde=9, radio=8):
    """Pestaña perimetral con torretas de perno."""
    f.placa(contorno, y, fondo, radio)
    c = np.array(contorno, float)
    centro = c.mean(0)
    dentro = centro + (c - centro) * (1 - 2 * ancho_borde / np.ptp(c, axis=0))
    f.vaciado([tuple(q) for q in dentro], y - 5, y + alto_borde, radio)
    for x, z in orejas:
        f.resalte(x, z, 10, y, fondo, 4.2)


def cortar(obj, altura):
    """Divide los triángulos que cruzan un plano horizontal."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, altura), plane_no=(0, 0, 1))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(obj.data)
    bm.free()


def bidon(ficha, mats):
    rosado = ficha["cuerpo"] == "rosado"
    base = lib.material("bidon", (0.92, 0.16, 0.47) if rosado else (0.022, 0.023, 0.026), roughness=0.22, coat=0.4)
    claro = mats["natural"]
    # Silueta de frente: hombro caído hacia la boca (izquierda) y asa a la derecha.
    forma = [(-92, 0), (92, 0), (96, 60), (96, 236), (78, 288), (40, 302), (-6, 290), (-34, 292), (-92, 218)]
    contorno = [(x * MM, z * MM) for x, z in sdf.redondear(forma, [16, 16, 30, 40, 26, 22, 14, 14, 34], 7)]
    plano = sdf.poligono(contorno, (0, 2))
    asa = sdf.poligono([(x * MM, z * MM) for x, z in sdf.redondear([(-2, 236), (50, 180), (68, 190), (64, 252), (44, 272), (8, 270)], 13, 6)], (0, 2))
    grueso = sdf.perfil([(0.0, 0.058), (0.17, 0.060), (0.235, 0.040), (0.30, 0.024)])

    def campo(p):
        d = sdf.smax(plano(p), np.abs(p[..., 1]) - grueso(p[..., 2]), 0.034)
        return sdf.smax(d, -asa(p), 0.022).astype(np.float32)

    cuello = sdf.cilindro((-0.058, 0, 0.26), (-0.058, 0, 0.318), 0.0205, 0.002)
    todo = sdf.union(campo, cuello, k=0.022)
    obj = sdf.malla("bidon", todo, (-0.11, -0.075, -0.012), (0.11, 0.075, 0.33), 0.0032, base, triangulos=9000)
    if rosado:
        cortar(obj, 0.212)                        # nivel del líquido: un corte recto en la malla
        sdf.pintar(obj, (claro, lambda c: c[:, 2] > 0.212))
    piezas = [obj]
    color = mats["tapa_negra" if ficha["tapa"] == "negra" else "tapa_roja"]
    piezas.append(lib.lathe("tapa_bidon", [(0.0245, -0.024), (0.0250, -0.022), (0.0250, -0.002), (0.0235, 0.002), (0.0, 0.0025)], (-0.058, 0, 0.330), (0, 0, 1), color, segments=36, sharp=40))
    for i in range(30):
        a = math.tau * i / 30
        piezas.append(lib.box(f"estria_{i}", (0.0016, 0.0016, 0.017), (-0.058 + 0.0252 * math.cos(a), 0.0252 * math.sin(a), 0.317), color))
    # Etiqueta propia, sin marcas de terceros.
    fondo = lib.material("etiqueta_a", (0.90, 0.62, 0.02) if rosado else (0.70, 0.03, 0.03), roughness=0.5)
    banda = lib.material("etiqueta_b", (0.55, 0.02, 0.24) if rosado else (0.80, 0.80, 0.80), roughness=0.5)
    letra = lib.material("etiqueta_letra", (0.012, 0.02, 0.05) if rosado else (0.9, 0.9, 0.9), roughness=0.5)
    clara = lib.material("etiqueta_clara", (0.93, 0.93, 0.93) if rosado else (0.05, 0.05, 0.06), roughness=0.5)

    def zona(x0, x1, z0, z1):
        return lambda u, v: ((x0 + (x1 - x0) * u) * MM, -0.12, (z0 + (z1 - z0) * v) * MM)

    piezas.append(sdf.parche("etiqueta", todo, (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 1, 0), fondo, 24, 20, 0.0005, zona(-74, 78, 26, 172)))
    piezas.append(sdf.parche("etiqueta_banda", todo, (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 1, 0), banda, 24, 12, 0.0009, zona(-74, 78, 26, 98)))
    for texto, alto, z, mat in (("REFRIGERANTE", 0.0195, 0.146, letra), ("ANTICONGELANTE", 0.0150, 0.120, letra), ("50/50", 0.034, 0.075, clara),
                                ("LISTO PARA USAR", 0.0120, 0.049, clara), ("1 GALÓN", 0.0120, 0.033, clara)):
        piezas.append(sdf.pegar(lib.text("rotulo_" + texto[:4], texto, alto, (0.002, -0.12, z), mat, "-y", font_path=lib.FUENTE), todo, (0, 1, 0), 0.0013))
    return piezas


def carcasa_tubular(ficha, mats):
    f = Fundicion(mats["pintado"], mats, 8)
    f.tubo((-105, 0, 0), (105, 0, 0), 47, 5)
    for s in (-1, 1):
        f.tubo((s * 100, 0, 0), (s * 114, 0, 0), 55, 4)
        for a in (0.7, 2.44, 3.84, 5.58):
            f.tubo((s * 98, 53 * math.cos(a), 53 * math.sin(a)), (s * 116, 53 * math.cos(a), 53 * math.sin(a)), 9)
    marco = [(6, -62), (22, -70), (78, -58), (88, -40), (84, 40), (96, 62), (78, 66), (62, 52), (30, 52), (14, 68), (-4, 60), (4, 34)]
    f.placa(marco, -66, -20, 7)
    for x, z in ((8, 56), (82, 56), (10, -60), (66, -52)):
        f.resalte(x, z, 10, -67, -40, 5)
    for x in (12, 64):
        f.agujero((x, -72, 24), (x, -30, 24), 13)
    f.oscuro([(30, 44), (47, 44), (52, -28), (26, -28)], -80, -34, 4)
    for x in (8, 66):
        f.oscuro([(x - 9, 0), (x + 9, 0), (x + 9, -40), (x - 9, -40)], -80, -44, 5)
    piezas = [f.malla("carcasa", 2.6, 12000)]
    bronce = mats["bronce_viejo"]
    for s in (-1, 1):
        piezas.append(lib.lathe(f"cono_{s}", [(0.046, 0.0), (0.045, 0.006), (0.031, 0.030), (0.029, 0.036), (0.029, 0.066), (0.0312, 0.069), (0.029, 0.072), (0.029, 0.078), (0.026, 0.078),
                                              (0.026, 0.05)], (s * 0.113, 0, 0), (s, 0, 0), bronce, segments=36, sharp=40))
        piezas.append(lib.cylinder(f"cono_hueco_{s}", 0.026, 0.002, (s * 0.166, 0, 0), (1, 0, 0), mats["sombra"], segments=24))
    for x in (0.012, 0.064):
        piezas.append(lib.lathe(f"tapon_{x}", [(0.017, 0.0), (0.017, 0.004), (0.013, 0.006), (0.009, 0.006), (0.008, 0.001), (0.0, 0.001)], (x, -0.066, 0.024), FRENTE,
                                mats["tapa_roja"], segments=26, sharp=40))
    return piezas


def carcasa_filtro(ficha, mats):
    f = Fundicion(mats["colada"], mats, 6)
    contorno = [(-280, -120), (250, -168), (282, -60), (262, 150), (180, 168), (150, 150), (-150, 158), (-270, 128)]
    orejas = [(-268, 112), (-200, 144), (-120, 150), (-30, 150), (60, 148), (150, 148), (225, 152), (258, 100), (272, 10), (276, -80), (244, -158), (150, -152), (60, -146), (-30, -138),
              (-120, -132), (-210, -126), (-272, -106), (-276, 0)]
    _borde_con_orejas(f, contorno, orejas, -26, 10, 26, 12)
    for x, z, r, h, y in ((-196, 20, 26, 11, -30), (128, 30, 30, 15, -34), (-196, 20, 38, 0, -14), (128, 30, 44, 0, -16), (-40, 92, 12, 5, -22), (52, 88, 12, 6, -24),
                          (-150, 96, 10, 5, -20), (20, -86, 13, 6, -22), (94, -62, 11, 5, -20), (-96, -60, 10, 5, -18), (164, 100, 11, 5, -20)):
        f.resalte(x, z, r, y, 0, h, 18)
    f.tubo((-10, -8, 110), (110, -14, 40), 17)
    for x in (-110, -52):
        f.tubo((x, 4, -40), (x, 4, 130), 24)
    f.nervio((-268, -8, -44), (170, -8, -62), 8)
    f.nervio((-268, -6, -30), (150, -6, -44), 5)
    for x in (-180, -60, 60):
        f.nervio((x, -5, -60), (x - 20, -5, -124), 6)
        f.nervio((x, -5, -60), (x + 34, -5, -96), 5)
    f.volumen(sdf.cilindro((0.208, 0.0, 0.018), (0.208, -0.030, 0.018), 0.044, 0.003), (208, -30, 18), margen=44)
    f.agujero((208, -40, 18), (208, -4, 18), 36)
    f.ventana([(166, -120), (252, -132), (262, -48), (176, -40)], 34)
    f.ventana([(-12, 116), (34, 114), (34, 138), (-12, 140)], 6)
    f.resalte(-238, 78, 20, -20, 0, 9, 16)
    return [f.malla("carcasa", 3.4, 16000)]


def carcasa_enfriador(ficha, mats):
    f = Fundicion(mats["colada"], mats, 6)
    contorno = [(-190, -80), (-170, -100), (150, -104), (176, -78), (176, 40), (130, 92), (60, 100), (-176, 100), (-190, 84)]
    orejas = [(-180, 90), (-100, 96), (-18, 98), (62, 98), (128, 86), (172, 34), (176, -30), (166, -84), (90, -100), (10, -100), (-80, -98), (-150, -94), (-184, -40), (-184, 24)]
    _borde_con_orejas(f, contorno, orejas, -20, 10, 20, 9)
    f.tubo((-150, -10, -88), (-150, -10, 40), 17)
    f.resalte(-150, 44, 21, -34, 0, 9)
    f.tubo((-34, -10, -82), (92, -22, 12), 13)
    f.placa([(62, 70), (56, -34), (176, -34), (182, 2), (140, 34), (112, 62)], -40, 0, 8)
    f.vaciado([(74, 48), (70, -20), (160, -22), (156, 6), (112, 38)], -44, -12, 6)
    f.resalte(124, 12, 23, -46, 0, 13, 30)
    f.resalte(176, -8, 16, -44, 0, 8, 30)
    f.tubo((150, -26, -28), (150, -26, -116), 11)
    f.tubo((150, -26, -104), (150, -26, -122), 14)
    for x, z, r, h, y in ((-36, -36, 13, 5, -24), (44, 34, 12, 6, -24), (42, -76, 16, 0, -20), (88, -74, 12, 5, -22), (-184, -62, 12, 0, -18), (44, 62, 9, 4, -20)):
        f.resalte(x, z, r, y, 0, h)
    piezas = [f.malla("carcasa", 2.8, 15000)]
    piezas += _perno("tornillo", 42, -20, -76, 0.011, mats)
    for x, y, z, eje in ((-198, -8, -64, (-1, 0, 0)), (150, -26, -124, (0, 0, -1))):
        piezas.append(lib.lathe(f"racor_{x}", [(0.011, 0.0), (0.011, 0.012), (0.008, 0.013), (0.008, 0.022), (0.0, 0.022)], (x * MM, y * MM, z * MM), eje, mats["bronce"], segments=6, sharp=20))
    return piezas


def enfriador_bloques(ficha, mats):
    piezas = [lib.box("cuerpo_enfriador", (0.300, 0.056, 0.106), (0, 0, 0), mats["chapa"], bevel=0.003, segments=2)]
    for i in range(6):
        piezas.append(lib.box(f"canto_{i}", (0.300, 0.0575, 0.0022), (0, 0, -0.044 + i * 0.0176), mats["marco"]))
    piezas.append(lib.box("placa_frontal", (0.298, 0.003, 0.102), (0, -0.029, 0), mats["chapa"], bevel=0.001, segments=1))
    for s in (-1, 1):
        f = Fundicion(mats["colada"], mats, 3)
        c = [(s * 146, -58), (s * 182, -58), (s * 186, -30), (s * 186, 30), (s * 182, 58), (s * 146, 58)]
        f.placa(c, -34, 34, 4, 2)
        f.agujero((s * 166, -42, 4), (s * 166, -20, 4), 6.5)
        piezas.append(f.malla(f"bloque_{s}", 2.4, 1600))
        x = s * 0.166
        piezas.append(lib.lathe(f"tuerca_{s}", [(0.0155, 0.0), (0.0155, 0.014), (0.0125, 0.016)], (x, 0, 0.058), (0, 0, 1), mats["acero"], segments=6, sharp=20))
        piezas.append(lib.lathe(f"espiga_{s}", [(0.0105, 0.014), (0.0105, 0.030), (0.0085, 0.034), (0.0085, 0.052), (0.0105, 0.055), (0.0085, 0.059), (0.0085, 0.066), (0.006, 0.066), (0.006, 0.05), (0, 0.05)],
                                (x, 0, 0.058), (0, 0, 1), mats["acero"], segments=22, sharp=30))
        piezas.append(lib.lathe(f"tuerca_baja_{s}", [(0.0155, 0.0), (0.0155, 0.012), (0.0125, 0.014)], (x, 0, -0.058), (0, 0, -1), mats["acero"], segments=6, sharp=20))
        piezas.append(_curva(f"codo_{s}", [(x, 0, -0.070), (x, 0, -0.084), (x + 0.005, -0.002, -0.094), (x + 0.018, -0.004, -0.096), (x + 0.030, -0.004, -0.096)], 0.0105, mats["acero"], 16))
        piezas.append(lib.lathe(f"rosca_{s}", [(0.0125, 0.0), (0.0125, 0.012), (0.0105, 0.013), (0.0105, 0.026), (0.007, 0.026), (0.007, 0.012), (0, 0.012)], (x + 0.026, -0.004, -0.096), (1, 0, 0),
                                mats["acero"], segments=18, sharp=30))
    return piezas


def enfriador_anular(ficha, mats):
    mat = mats["bronce_viejo"]
    cuadro = sdf.poligono(sdf.rectangulo_redondo(-0.078, 0.0, -0.078, 0.072, 0.016, 6), (0, 2))

    def planta(p):
        return sdf.smin(cuadro(p), np.hypot(p[..., 0] - 0.004, p[..., 2]) - 0.076, 0.030)

    def cuerpo(p):
        y = p[..., 1]
        d = sdf.smax(planta(p), np.abs(y) - 0.021, 0.010)
        for yy in (-0.006, 0.008):
            d = np.maximum(d, -(np.maximum(np.abs(planta(p)) - 0.0022, np.abs(y - yy) - 0.0016)))
        r = np.hypot(p[..., 0] - 0.004, p[..., 2])
        d = sdf.smin(d, np.hypot(np.maximum(np.abs(r - 0.046) - 0.017, 0), np.maximum(-0.021 - y, 0)) - 0.0065, 0.004)
        d = sdf.smax(d, -np.maximum(np.abs(r - 0.047) - 0.010, y + 0.0215), 0.007)
        return sdf.smax(d, 0.0195 - r, 0.004).astype(np.float32)

    ranuras = [sdf.poligono([(0.004 + r * math.cos(t), r * math.sin(t)) for r, ts in ((0.029, np.linspace(a, a + 0.6, 5)), (0.0385, np.linspace(a + 0.6, a, 5))) for t in ts], (0, 2), 0.0022)
               for a in (-0.15, 2.95)]
    corte = sdf.inter(sdf.union(*ranuras), lambda p: p[..., 1] + 0.004)
    obj = sdf.malla("anular", sdf.resta(cuerpo, corte, k=0.002), (-0.092, -0.034, -0.09), (0.092, 0.03, 0.09), 0.0016, mat, triangulos=14000)
    sdf.pintar(obj, (mats["sombra"], lambda c: (corte(c) < 0.0012) & (c[:, 1] > -0.018)))
    piezas = [obj]
    for z in (0.050, -0.050):
        piezas.append(lib.lathe(f"tubo_{z}", [(0.0165, 0.0), (0.0165, 0.040), (0.0180, 0.0425), (0.0165, 0.045), (0.0165, 0.056), (0.0145, 0.056), (0.0145, 0.02)], (-0.072, 0.002, z), (-1, 0, 0.02), mat,
                                segments=28, sharp=40))
        piezas.append(lib.cylinder(f"tubo_hueco_{z}", 0.0145, 0.002, (-0.108, 0.002, z), (1, 0, 0), mats["sombra"], segments=20))
    return piezas


def enfriador_par(ficha, mats):
    piezas = []
    inox = mats["inox"]
    # Izquierda: enfriador cerrado sobre su placa de fijación.
    x = -0.092
    placa = sdf.redondear([(-150, 118), (-118, 124), (-36, 118), (-30, 90), (-36, 60), (-34, -118), (-148, -124), (-156, -70), (-146, -40), (-146, 60), (-158, 88)], 8, 3)
    piezas.append(lib.prism_y("placa_izq", [(a * MM, b * MM) for a, b in placa], 0.010, 0.014, inox, bevel=0.0008, segments=1))
    cont = [(a + x, b) for a, b in sdf.rectangulo_redondo(-0.052, 0.052, -0.112, 0.112, 0.016, 5)]
    c = np.array(cont) - (x, 0)
    cuerpo, _ = pila("pila_izq", c, -0.024, 13, 0.0026, inox, 0.0014)
    cuerpo.data.transform(Matrix.Translation((x, 0, 0)))
    piezas.append(cuerpo)
    for dx in (-0.031, 0.031):
        for z in (-0.088, 0.088):
            piezas.append(lib.lathe(f"embutido_{dx}_{z}", [(0.0145, 0.0004), (0.0130, 0.0012), (0.0115, 0.0003), (0.0, 0.0001)], (x + dx, -0.0245, z), FRENTE, inox, segments=26, sharp=80))
    piezas.append(lib.box("etiqueta", (0.020, 0.0006, 0.042), (x + 0.004, -0.0246, 0.0), mats["blanco"]))
    # Derecha: el otro lado, con las cuatro bocas tapadas y los hoyuelos.
    x = 0.092
    placa = sdf.redondear([(26, 124), (120, 118), (150, 128), (152, 100), (134, 86), (134, -20), (150, -30), (158, -52), (140, -110), (130, -126), (60, -120), (28, -92), (26, -70), (44, -50), (44, 60), (30, 84)], 8, 3)
    piezas.append(lib.prism_y("placa_der", [(a * MM, b * MM) for a, b in placa], -0.004, 0.001, inox, bevel=0.0008, segments=1))
    trasera, _ = pila("pila_der", c, 0.001, 13, 0.0026, inox, 0.0014)
    trasera.data.transform(Matrix.Translation((x, 0, 0)))
    piezas.append(trasera)
    for dx in (-0.031, 0.031):
        for z in (-0.088, 0.088):
            piezas.append(lib.lathe(f"tapon_{dx}_{z}", [(0.0175, 0.0), (0.0175, 0.004), (0.0145, 0.006), (0.0100, 0.006), (0.0090, 0.003), (0.0, 0.003)], (x + dx, -0.004, z), FRENTE,
                                    mats["tapa_roja"], segments=28, sharp=40))
            s = -1 if z > 0 else 1
            forma = [(x + dx - 0.004, z + s * 0.016), (x + dx + 0.004, z + s * 0.016), (x + dx + 0.010, z + s * 0.031), (x + dx - 0.010, z + s * 0.031)]
            piezas.append(lib.prism_y(f"lengueta_{dx}_{z}", forma, -0.0065, -0.0045, mats["tapa_roja"], bevel=0.0006, segments=1))
    for i in range(5):
        for j in range(9):
            if (i + j) % 2 == 0:
                piezas.append(lib.lathe(f"hoyuelo_{i}_{j}", [(0.0046, 0.0), (0.0034, 0.0014), (0.0, 0.0019)], (x - 0.026 + i * 0.013, -0.004, -0.048 + j * 0.012), FRENTE, inox, segments=10, sharp=80))
    for a, b in ((-150, 108), (-42, 108), (-150, -114), (-152, -60), (36, 112), (142, 116), (36, -84), (128, -114), (146, -46)):
        piezas.append(lib.cylinder(f"paso_{a}_{b}", 0.0042, 0.0062, (a * MM, 0.012 if a < 0 else -0.0015, b * MM), FRENTE, mats["sombra"], segments=14))
    return piezas


def enfriador_cilindro(ficha, mats):
    m, r, mat = ficha["largo"] / 2, 46, mats["teal"]
    f = Fundicion(mat, mats, 8)
    f.tubo((-m + 12, 0, 0), (m - 34, 0, 0), r, 3)
    f.volumen(sdf.elipsoide(((-m + 22) * MM, 0, 0), (0.040, 0.050, 0.050)), (-m + 22, 0, 0), margen=52)
    f.tubo((-m + 50, 0, 0), (-m + 56, 0, 0), r + 7, 2)
    f.tubo((m - 42, 0, 0), (m - 36, 0, 0), r + 7, 2)
    f.volumen(sdf.capsula(((m - 40) * MM, 0, 0), ((m - 8) * MM, 0, 0), 0.040, 0.014), (m - 6, 0, 0), margen=20)
    f.tubo((-m + 16, 0, 20), (-m + 6, 0, 86), 17)
    f.tubo((m - 14, 0, 0), (m + 14, 0, 0), 13)
    f.tubo((m * 0.36, 0, -30), (m * 0.36, 0, -56), 17)
    f.tubo((m * 0.36, 0, -54), (m * 0.36, 0, -60), 27)
    piezas = [f.malla("cilindro", 3.0, 9000)]
    piezas.append(tapa("tapa_izq", ((-m + 4) * MM, 0, 0.104), (-0.15, 0, 1), 0.0175, "roja", mats, largo=0.026))
    piezas.append(tapa("tapa_der", ((m + 28) * MM, 0, 0), (1, 0, 0), 0.0135, "roja", mats, largo=0.024))
    piezas.append(lib.lathe("purga", [(0.007, 0.0), (0.007, 0.010), (0.010, 0.010), (0.010, 0.018), (0.0, 0.018)], ((-m + 34) * MM, 0, -0.047), (0, 0, -1), mats["acero"], segments=6, sharp=20))
    return piezas


def enfriador_capsula(ficha, mats):
    mat = mats["verde_motor"]
    planta = sdf.poligono(sdf.rectangulo_redondo(-0.205, 0.205, -0.056, 0.056, 0.0555, 9), (0, 1))
    abocinado = sdf.perfil([(-0.055, 0.010), (-0.030, 0.0), (0.075, -0.006)])

    def cuerpo(p):
        return sdf.smax(planta(p) - abocinado(p[..., 2]), np.abs(p[..., 2] - 0.010) - 0.066, 0.045).astype(np.float32)

    pestana = sdf.inter(sdf.crecer(planta, 0.020), sdf.caja((0, 0, -0.054), (1, 1, 0.008)), k=0.004)
    cuello = [sdf.cilindro((s * 0.15, 0, 0.000), (s * 0.218, 0, 0.000), 0.036, 0.003) for s in (-1, 1)]
    todo = sdf.union(cuerpo, pestana, *cuello, k=0.014)
    piezas = [sdf.malla("capsula", todo, (-0.24, -0.09, -0.066), (0.24, 0.09, 0.09), 0.0034, mat, triangulos=8000)]
    junta = [(x * 1.055, y * 1.16) for x, y in sdf.rectangulo_redondo(-0.212, 0.212, -0.064, 0.064, 0.0635, 9)]
    piezas.append(lib.prism_z("junta", junta, -0.064, -0.057, mats["goma"], bevel=0.002, segments=1))
    for s in (-1, 1):
        piezas.append(lib.lathe(f"boca_{s}", [(0.0285, 0.0), (0.0285, 0.022), (0.0300, 0.0245), (0.0285, 0.027), (0.0285, 0.032), (0.0255, 0.032), (0.0255, 0.004)], (s * 0.214, 0, 0), (s, 0, 0),
                                mats["inox"], segments=32, sharp=40))
        piezas.append(lib.cylinder(f"boca_hueco_{s}", 0.0255, 0.002, (s * 0.222, 0, 0), (1, 0, 0), mats["sombra"], segments=24))
    return piezas


def enfriador_kit(ficha, mats):
    negro = mats["negro"]
    piezas = [lib.lathe("tubo_kit", [(0.0, -0.232), (0.030, -0.232), (0.037, -0.226), (0.039, -0.218), (0.041, -0.216), (0.041, -0.206), (0.039, -0.204), (0.0375, -0.200), (0.0375, 0.188),
                                     (0.039, 0.192), (0.041, 0.194), (0.041, 0.204), (0.039, 0.206), (0.038, 0.214), (0.030, 0.220), (0.0, 0.220)], (0, 0, 0), (1, 0, 0), negro, segments=40, sharp=35)]
    piezas.append(lib.lathe("purga", [(0.006, 0.0), (0.006, 0.010), (0.009, 0.010), (0.009, 0.017), (0, 0.017)], (-0.231, 0, 0), (-1, 0, 0), mats["bronce"], segments=6, sharp=20))
    for z in (-0.016, 0.018):
        piezas.append(lib.lathe(f"salida_{z}", [(0.0135, 0.0), (0.0135, 0.014), (0.0155, 0.016), (0.0155, 0.021), (0.0125, 0.023), (0.0125, 0.029), (0.0105, 0.029), (0.0105, 0.01), (0.0, 0.01)],
                                (0.219, 0, z), (1, 0, 0), mats["bronce"], segments=24, sharp=30))
    for x in (-0.150, 0.110):
        f = Fundicion(negro, mats, 5)
        f.placa([(x * 1000 - 24, 26), (x * 1000 + 24, 26), (x * 1000 + 15, 74), (x * 1000 - 15, 74)], -15, 15, 5)
        f.volumen(sdf.caja((x, -0.004, 0.084), (0.100, 0.046, 0.013), 0.005), (x * 1000, -4, 84), margen=54)
        piezas.append(f.malla(f"soporte_{x}", 2.4, 2200))
        piezas.append(lib.box(f"brida_{x}", (0.102, 0.048, 0.0035), (x, -0.004, 0.0915), mats["chapa"], bevel=0.0012, segments=1))
        piezas.append(lib.lathe(f"tapon_{x}", [(0.016, 0.0), (0.016, 0.004), (0.012, 0.006), (0.008, 0.006), (0.007, 0.001), (0.0, 0.001)], (x, -0.004, 0.093), (0, 0, 1), mats["tapa_roja"],
                                segments=26, sharp=40))
        for dx in (-0.036, 0.036):
            piezas.append(lib.cylinder(f"paso_{x}_{dx}", 0.0055, 0.0012, (x + dx, -0.004, 0.0934), (0, 0, 1), mats["sombra"], segments=14))
    piezas.append(lib.box("etiqueta", (0.05, 0.0008, 0.010), (-0.02, -0.0375, 0.0), mats["blanco"]))
    return piezas


def _tanque_suelto(texto, largo, fondo, mats, z, clave="sup", **ficha):
    from productos import Tanque
    tanque = Tanque(clave, largo, 0.0, fondo, texto, mats, {"familia": "radiador", **ficha})
    objetos = tanque.construir()
    for obj in objetos:
        obj.data.transform(Matrix.Translation((0, 0, z)))
    return objetos


def vaso_man(ficha, mats):
    piezas = _tanque_suelto("perfil 0:34 .3:40 .5:44 .7:40 1:34; ojal .03; ojal .97; aceite .5", 0.80, 0.050, mats, 0.0)
    negro, blanco = mats["plastico"], mats["natural"]
    embudo = [(-0.190, 0.036), (0.200, 0.036), (0.245, 0.118), (-0.245, 0.118)]
    f = sdf.inter(sdf.poligono(embudo, (0, 2), 0.004), lambda p: np.abs(p[..., 1]) - 0.026, k=0.012)
    piezas.append(sdf.malla("embudo", f, (-0.26, -0.04, 0.025), (0.26, 0.04, 0.13), 0.004, negro, triangulos=1800))
    for i in range(9):
        x = -0.176 + i * 0.044
        piezas.append(lib.box(f"costilla_{i}", (0.004, 0.062, 0.074), (x, 0, 0.078), negro))
    cuerpo = sdf.caja((0.0, 0, 0.180), (0.560, 0.110, 0.118), 0.024)
    onda = lambda p: cuerpo(p) + 0.0045 * np.clip(np.cos(p[..., 0] / 0.0085), 0.2, 1) * (np.abs(p[..., 1]) > 0.030)  # noqa: E731
    lomo = sdf.caja((0.03, 0, 0.245), (0.40, 0.060, 0.05), 0.018)
    cuello = sdf.cilindro((-0.24, 0, 0.200), (-0.306, 0, 0.214), 0.026, 0.003)
    piezas.append(sdf.malla("vaso", sdf.union(onda, lomo, cuello, k=0.016), (-0.33, -0.075, 0.105), (0.30, 0.075, 0.285), 0.0036, blanco, triangulos=9000))
    piezas.append(lib.box("costura", (0.572, 0.122, 0.006), (0.0, 0, 0.180), blanco, bevel=0.002, segments=1))
    piezas.append(lib.lathe("tapa_vaso", [(0.030, -0.006), (0.034, -0.004), (0.034, 0.020), (0.028, 0.026), (0.0, 0.027)], (-0.306, 0, 0.214), (-1, 0, 0.21), mats["tapa_verde"], segments=9, sharp=20))
    piezas.append(lib.lathe("boquilla", [(0.013, 0.0), (0.013, 0.020), (0.017, 0.020), (0.017, 0.034), (0.0, 0.034)], (0.20, 0, 0.262), (0, 0, 1), mats["tapa_negra"], segments=18, sharp=35))
    return piezas


def panal(ficha, mats):
    ancho, alto, fondo = (ficha[k] * MM for k in ("largo", "alto", "espesor"))
    piezas = [nucleos.nucleo(ancho, alto, fondo, ficha["cantidad"], mats, True, grosor=0.0078, paso_aletas=0.0040, hundido=0.0022)]
    for clave in ("izq", "der"):
        L = Lado(clave, ancho, alto)
        piezas.append(L.caja(f"colector_{clave}", (-alto / 2 - 0.012, alto / 2 + 0.012), (0.0, 0.0035), (-fondo / 2 - 0.008, fondo / 2 + 0.008), mats["marco"], bevel=0.0008))
        for cara in (-1, 1):
            piezas.append(L.caja(f"ala_{clave}_{cara}", (-alto / 2 - 0.012, alto / 2 + 0.012), (0.0, 0.020), sorted((cara * (fondo / 2 + 0.005), cara * (fondo / 2 + 0.008))), mats["marco"]))
    for clave in ("sup", "inf"):
        piezas.append(Lado(clave, ancho, alto).caja(f"cierre_{clave}", (-ancho / 2, ancho / 2), (0.0, 0.003), (-fondo / 2, fondo / 2), mats["marco"]))
    return piezas


def tinas(ficha, mats):
    return (_tanque_suelto("liso; perfil 0:26 .08:58 .9:60 .94:34 1:24; boca .1 r32 l40 abierta diagonal; ojal .98", 0.70, 0.058, mats, 0.21)
            + _tanque_suelto("perfil 0:40 .3:54 .5:44 .7:56 1:38; boca .09 r28 l40 abierta; bloque .62 l40; ojal 0; ojal 1", 0.74, 0.056, mats, 0.05)
            + _tanque_suelto("liso; perfil 0:20 .25:28 .42:62 .78:60 .86:30 1:20; boca .72 r28 l36 abierta", 0.78, 0.056, mats, -0.11))


def _enfriador_plano(nombre, cx, cz, y, largo, alto, placas_, mats, giro=0.0):
    c = sdf.rectangulo_redondo(-largo / 2, largo / 2, -alto / 2, alto / 2, 0.026, 6)
    obj, fin = pila(nombre, c, 0.0, placas_, 0.0026, mats["inox"], 0.0012)
    tapa_ = lib.prism_y(nombre + "_tapa", c, -0.0015, 0.0005, mats["inox"], bevel=0.0008, segments=1)
    return obj, tapa_, Matrix.Translation((cx, y, cz)) @ Matrix.Rotation(giro, 4, "Y")


def enfriador_doble(ficha, mats):
    piezas = []

    def armar(nombre, cx, cz, y, giro, bocas):
        obj, tapa_, m = _enfriador_plano(nombre, cx, cz, y, 0.300, 0.176, 17, mats, giro)
        grupo = [obj, tapa_]
        for k, (x, z, r, l, ancho) in enumerate(bocas):
            grupo.append(lib.lathe(f"{nombre}_brida{k}", [(ancho, 0.0), (ancho, l), (ancho - 0.001, l + 0.001), (r, l + 0.001), (r, l - 0.006)], (x, 0, z), FRENTE, mats["inox"], segments=36, sharp=35))
            grupo.append(lib.lathe(f"{nombre}_tapon{k}", [(r + 0.001, l + 0.0006), (r + 0.001, l + 0.004), (r - 0.002, l + 0.005), (r - 0.004, l + 0.005), (r - 0.005, l - 0.002), (0.0, l - 0.002)],
                                   (x, 0, z), FRENTE, mats["tapa_amarilla"], segments=30, sharp=40))
            if ancho > r + 0.006:
                for a in (0.6, 2.7, 4.8):
                    grupo.append(lib.cylinder(f"{nombre}_p{k}_{a}", 0.0032, 0.001, (x + (ancho - 0.006) * math.cos(a), -l - 0.0012, z + (ancho - 0.006) * math.sin(a)), FRENTE, mats["sombra"], segments=12))
        for g in grupo:
            g.data.transform(m)
        return grupo

    piezas += armar("delantero", -0.050, -0.060, -0.060, -0.06, [(-0.132, 0.062, 0.021, 0.012, 0.033), (0.128, -0.052, 0.021, 0.012, 0.033)])
    piezas += armar("trasero", 0.075, 0.070, 0.020, 0.05, [(-0.118, 0.060, 0.013, 0.008, 0.017), (0.112, -0.040, 0.013, 0.008, 0.017)])
    chapa = mats["chapa"]
    for x, z0, z1, a in ((-0.046, 0.040, 0.184, 0.05), (0.190, -0.080, 0.150, -0.10)):
        piezas += nucleos.oreja(f"chapa_{x}", (x, z0), (x + a * 0.25, z1), 0.020, 0.012, 0.016, chapa, mats)
    return piezas


def enfriador_barra(ficha, mats):
    largo, a = 0.46, 0.066
    piezas = [nucleos.nucleo(largo, a, a, 6, mats, True, grosor=0.0045, paso_aletas=0.0034, hundido=0.0025)]
    for i in range(7):
        piezas.append(lib.box(f"barra_{i}", (largo, a + 0.001, 0.0032), (0, 0, -a / 2 + a * i / 6), mats["chapa"]))
    piezas.append(lib.box("tapa_frontal", (largo, 0.003, a + 0.003), (0, -a / 2 - 0.0015, 0), mats["chapa"], bevel=0.0008, segments=1))
    piezas.append(lib.box("etiqueta", (0.046, 0.0006, 0.026), (0.14, -a / 2 - 0.0034, 0.0), mats["blanco"]))
    for s in (-1, 1):
        x = s * (largo / 2 + 0.024)
        piezas.append(lib.box(f"cabezal_{s}", (0.050, a + 0.008, a + 0.022), (x, 0, 0.004), mats["colada"], bevel=0.004, segments=2))
        piezas.append(lib.box(f"pie_{s}", (0.070, a + 0.008, 0.008), (s * (largo / 2 + 0.076), 0, -a / 2 - 0.004), mats["colada"], bevel=0.003, segments=2))
        for y in (-0.018, 0.018):
            piezas.append(lib.cylinder(f"pie_paso_{s}_{y}", 0.0068, 0.0085, (s * (largo / 2 + 0.088), y, -a / 2 - 0.004), (0, 0, 1), mats["sombra"], segments=16))
        cara = s * (largo / 2 + 0.049)
        piezas.append(lib.lathe(f"tuerca_{s}", [(0.026, 0.0), (0.026, 0.011), (0.024, 0.013), (0.0165, 0.013), (0.0165, 0.002)], (cara, 0, 0.010), (s, 0, 0), mats["chapa"], segments=8, sharp=20))
        piezas.append(lib.cylinder(f"tuerca_hueco_{s}", 0.0165, 0.002, (cara + s * 0.004, 0, 0.010), (1, 0, 0), mats["sombra"], segments=22))
    return piezas


def enfriador_voith(ficha, mats):
    f = Fundicion(mats["colada"], mats, 6)
    f.placa([(-150, -74), (150, -74), (156, 14), (-156, 14)], -52, 60, 10, 4)
    f.placa([(-166, 4), (166, 4), (166, 20), (-166, 20)], -60, 66, 5)
    f.placa([(-186, 92), (-150, 98), (-118, 98), (-96, 72), (-60, 54), (60, 54), (96, 72), (118, 98), (150, 98), (186, 92), (188, 62), (160, 26), (-160, 26), (-188, 62)], -62, 50, 9)
    f.vaciado([(-92, 100), (92, 100), (60, 66), (-60, 66)], -50, 60, 8)
    for i in range(7):
        x = -126 + i * 42
        f.tubo((x, -58, 6), (x, -58, 24), 8)
        f.nervio((x, -54, 24), (x, -56, 46), 7)
    for x in (-68, 68):
        f.resalte(x, 60, 23, -68, 0, 15, 40)
    for x, z in ((-172, 82), (172, 82), (-104, 82), (104, 82), (-30, 58), (30, 58), (-6, 58)):
        f.resalte(x, z, 9, -65, -20, 4.5)
    for x in (-150, 0, 150):
        f.nervio((x, -54, -70), (x, -54, 0), 10)
    f.placa([(-20, -92), (20, -92), (20, -66), (-20, -66)], -50, -10, 6)
    piezas = [f.malla("voith", 3.0, 14000)]
    for x, y in ((-104, 0), (104, 0), (-128, 30), (-80, 30), (80, 30), (128, 30), (-30, 40), (0, 40), (30, 40)):
        alto = 98 if abs(x) > 60 else 66
        piezas.append(lib.lathe(f"tornillo_{x}_{y}", [(0.0095, 0.0), (0.0095, 0.002), (0.0065, 0.002), (0.0065, 0.009), (0.0, 0.0095)], (x * MM, y * MM, alto * MM), (0, 0, 1), mats["negro"], segments=6, sharp=20))
    return piezas


def carcasa_filtro_cilindro(ficha, mats):
    f = Fundicion(mats["colada"], mats, 6)
    contorno = [(-160, 60), (-150, 84), (60, 92), (170, 60), (172, -76), (150, -96), (70, -110), (50, -84), (-110, -90), (-126, -50), (-158, 0)]
    orejas = [(-154, 20), (-140, 76), (-90, 84), (-30, 88), (30, 88), (164, 40), (168, 0), (168, -44), (152, -88), (62, -106), (0, -86), (-60, -86), (-112, -80), (-150, 46)]
    _borde_con_orejas(f, contorno, orejas, -18, 14, 18, 9)
    f.placa([(-140, 74), (38, 80), (34, 10), (-136, 6)], -26, 0, 12)
    f.tubo((112, -26, -84), (112, -26, 118), 46, 4)
    f.tubo((112, -26, 100), (112, -26, 152), 50, 3)
    f.tubo((112, -26, 112), (112, -26, 118), 53, 1)
    f.agujero((112, -26, 158), (112, -26, 40), 43)
    f.resalte(-112, -22, 31, -30, 0)
    f.vaciado([(-112 + 25 * math.cos(t), -22 + 25 * math.sin(t)) for t in np.linspace(0, math.tau, 16, endpoint=False)], -36, -24, 1)
    for a in (0.5, 1.55, 2.6, 3.65, 4.7, 5.75):
        f.nervio((-112, -26, -22), (-112 + 26 * math.cos(a), -26, -22 + 26 * math.sin(a)), 5)
    f.resalte(-112, -22, 9, -34, 0, 4)
    f.tubo((22, -20, -34), (96, -34, -96), 12)
    f.tubo((92, -34, -92), (106, -36, -106), 16)
    for x, z, r in ((-46, -40, 13), (-10, -58, 10), (-70, -62, 9), (30, -52, 9)):
        f.resalte(x, z, r, -22, 0, r * 0.4)
    f.nervio((-60, -8, -80), (40, -8, 0), 6)
    f.nervio((-120, -8, 6), (-30, -8, -80), 6)
    return [f.malla("carcasa", 2.8, 16000)]


def tapa_filtro_brazo(ficha, mats):
    f = Fundicion(mats["colada"], mats, 9)
    a, b = np.array((-130.0, -10.0, 150.0)), np.array((-20.0, -6.0, -60.0))
    d = (b - a) / np.linalg.norm(b - a)
    f.tubo(tuple(a), tuple(a + d * 110), 40, 5)
    f.tubo(tuple(a + d * 34), tuple(a + d * 46), 46, 2)
    f.tubo(tuple(a - d * 26), tuple(a), 34, 5)
    f.tubo(tuple(a - d * 40), tuple(a - d * 26), 13)
    f.volumen(sdf.capsula(tuple(a * MM + d * 0.10), tuple(b * MM), 0.036, 0.026), tuple(a), tuple(b), margen=46)
    caja = [(-36, -34), (170, -34), (178, 44), (158, 56), (-20, 56), (-40, 40)]
    f.placa(caja, -30, 44, 10)
    f.vaciado([(-22, -20), (160, -20), (164, 38), (150, 44), (-14, 44), (-26, 32)], -36, 30, 9)
    for x, z in ((-32, 48), (50, 58), (120, 58), (172, 48), (174, -28), (100, -36), (20, -36), (-36, -26)):
        f.resalte(x, z, 9, -32, 10, 4)
    for x in (10, 128):
        f.resalte(x, -14, 17, -31, 20, 8)
    f.placa([(-40, -66), (4, -72), (18, -34), (-40, -30)], -30, 30, 9)
    f.placa([(126, -70), (176, -68), (174, -32), (126, -32)], -30, 30, 9)
    f.agujero((-18, -44, -52), (-18, -10, -52), 11)
    f.agujero((152, -44, -52), (152, -10, -52), 10)
    n = np.array((d[2], 0, -d[0]))
    for i in range(7):
        c = a + d * (118 + i * 16) - n * 30
        f.nervio(tuple(c), tuple(c + n * 22 + d * 8), 5)
    f.nervio(tuple(a + d * 104 - n * 40), tuple(a + d * 226 - n * 32), 7)
    f.tubo((-24, -24, 58), (-24, -24, 82), 10)
    piezas = [f.malla("tapa_brazo", 2.9, 15000)]
    interior = [(x * MM, z * MM) for x, z in sdf.redondear([(-21, -19), (159, -19), (163, 37), (149, 43), (-13, 43), (-25, 31)], 9, 4)]
    piezas.append(lib.prism_y("junta", interior, 0.027, 0.0285, mats["negro"]))
    piezas.append(_curva("cable", [(-0.024, -0.024, 0.078), (-0.022, -0.026, 0.098), (0.004, -0.03, 0.104), (0.020, -0.03, 0.098), (0.032, -0.03, 0.112)], 0.0016, mats["goma"], 6))
    piezas.append(lib.box("ficha", (0.012, 0.008, 0.018), (0.033, -0.03, 0.121), mats["tapa_negra"], bevel=0.002, segments=1))
    return piezas


def tapa_filtro(ficha, mats):
    f = Fundicion(mats["colada"], mats, 8)
    f.placa([(-150, -40), (-150, 74), (-130, 96), (96, 100), (120, 84), (120, 0), (70, -36)], -12, 14, 12)
    f.volumen(sdf.caja((-0.030, -0.020, 0.032), (0.200, 0.080, 0.092), 0.030), (-30, -20, 32), margen=104)
    f.tubo((-170, -14, 58), (-120, -14, 52), 15)
    f.placa([(-150, -92), (-100, -96), (-88, -40), (-150, -34)], -14, 14, 10)
    a, b = (28, -62, -56), (104, 0, -64)
    f.tubo(a, b, 62, 5)
    f.tubo((52, -42, -58), (62, -34, -59), 67, 3)
    f.agujero((22, -67, -55), (80, -20, -61), 54)
    f.placa([(56, 20), (108, 10), (100, 78), (70, 80)], -44, 0, 9)
    f.placa([(100, -80), (150, -74), (150, 0), (104, 6)], -14, 14, 10)
    f.resalte(-78, 0, 17, -46, 0, 8)
    f.resalte(-112, -10, 11, -30, 0, 4)
    for x, z in ((-140, 82), (-66, 100), (16, 98), (96, 92), (112, 22), (152, -66), (-112, -86), (-146, 4), (-52, -28), (10, -26)):
        f.resalte(x, z, 12, -18, 10, 5)
    for x in (-60, 20):
        f.nervio((x, -40, 74), (x + 6, -14, 96), 8)
    return [f.malla("tapa", 2.9, 15000)]


def especial(ficha, mats):
    return globals()[ficha["forma"]](ficha, mats)
