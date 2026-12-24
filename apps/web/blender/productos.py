"""Modelo 3D de cada producto del catálogo a partir de su ficha y sus medidas.

    python productos.py 5733 5742 --salida carpeta   # construye y exporta algunos

El núcleo mide exactamente lo que dice el catálogo y queda como objeto `nucleo` para poder
comprobarlo en el GLB. Tanques, tomas y soportes siguen la foto de cada repuesto; sus cotas
son estimadas. Las fichas están en `fichas.py` y las medidas salen de `medidas.py`.
"""

import math
import re

import bpy  # noqa: F401  (antes que lib: bmesh solo existe con Blender cargado)
import numpy as np

import enfriadores
import lib
import medidas
import nucleos
import sdf
from fichas import FICHAS
from nucleos import Lado

PASO_REJILLA = 0.0036
COLORES = set(nucleos.COLORES)
MM = 0.001


# --- Lectura de la ficha ---------------------------------------------------------------------

def leer_tanque(texto):
    """Convierte la descripción de un tanque en una lista de piezas (diccionarios)."""
    piezas = []
    for trozo in texto.split(";"):
        partes = trozo.split()
        if not partes:
            continue
        pieza = {"tipo": partes[0], "numeros": []}
        for parte in partes[1:]:
            if parte in COLORES or parte in ("abierta", "brida", "negro", "blanco"):
                pieza["tapa" if "color" in pieza else "color"] = parte
            elif parte in ("frente", "fuera", "arriba", "abajo", "diagonal"):
                pieza["hacia"] = parte
            elif re.fullmatch(r"[rlo]-?[\d.]+", parte):
                pieza[parte[0]] = float(parte[1:]) * MM
            elif "," in parte:
                pieza.setdefault("puntos", []).append(tuple(float(v) for v in parte.split(",")))
            elif ":" in parte:
                a, b = parte.split(":")
                pieza.setdefault("perfil", []).append((float(a), float(b) * MM))
            else:
                pieza["numeros"].append(float(parte))
        if pieza["numeros"]:
            pieza["pos"] = pieza["numeros"][0]
        piezas.append(pieza)
    return piezas


# --- Tanques -------------------------------------------------------------------------------------

class Tanque:
    """Un tanque con sus tomas y soportes, pegado a un borde del núcleo."""

    def __init__(self, clave, ancho, alto, fondo, texto, mats, ficha):
        self.lado, self.mats, self.fondo = Lado(clave, ancho, alto), mats, fondo
        self.clave, self.ficha = clave, ficha
        self.piezas = leer_tanque(texto)
        tipos = {p["tipo"] for p in self.piezas}
        self.aire = ficha["familia"] == "intercooler"
        acabado = ficha.get("acabado")
        self.de_metal = (self.aire or "metal" in tipos) and "plastico" not in tipos and acabado != "plastico"
        if self.de_metal:
            self.material = mats[acabado] if acabado in ("pintado", "negro", "grafito") else mats["colada" if self.aire else "chapa"]
        else:
            self.material = mats["plastico"]
        self.liso = "liso" in tipos or self.de_metal
        perfil = next((p["perfil"] for p in self.piezas if p["tipo"] == "perfil"), [(0, 0.050), (1, 0.050)])
        self.vuelo = 0.004 if self.aire else 0.009          # el tanque pasa un poco del núcleo
        self.w0 = 0.005 if self.aire else 0.011             # canto de la placa colectora
        self.medio_largo = self.lado.largo / 2 + self.vuelo
        largo = self.lado.largo
        self.g = sdf.perfil([((u - 0.5) * largo, max(w, 0.010)) for u, w in perfil])
        self.gmax = max(w for _, w in perfil)
        sobra = 0.004 if self.aire else 0.010
        self.hd = lambda u: fondo / 2 + sobra + (0.11 * np.clip(self.g(u) - 0.03, 0, 0.09) if self.aire else 0.0)
        self.campos, self.tomas = [], []

    # Geometría del cuerpo -----------------------------------------------------------------------

    def cuerpo(self, p):
        u, w, y = self.lado.uwy(p)
        g, h = self.g(u), self.hd(u)
        k = np.minimum(0.55 * h, 0.62 * g) if self.de_metal else np.minimum(0.42 * h, 0.5 * g)
        d = sdf.smax((np.abs(y) - h) * 0.98, (w - g) * 0.94, np.maximum(k, 0.004))
        d = sdf.smax(d, np.abs(u) - self.medio_largo, 0.014 if self.de_metal else 0.008)
        return np.maximum(d, self.w0 - 0.003 - w).astype(np.float32)

    def u_de(self, pieza):
        return self.lado.pos(pieza["pos"])

    def direccion(self, hacia):
        sitio = {"frente": (0, -1, 0), "arriba": (0, 0, 1), "abajo": (0, 0, -1)}.get(hacia)
        if sitio:
            return np.array(sitio, float)
        fuera = np.array(self.lado.d(0, 1), float)
        return fuera if hacia == "fuera" else (fuera * 0.75 + np.array([0, -1.0, 0])) / math.hypot(0.75, 1.0)

    def construir(self):
        salida = [self.placa_colectora()]
        for indice, pieza in enumerate(self.piezas):
            pieza["nombre"] = f"{pieza['tipo']}_{self.clave}_{indice}"
            hacer = getattr(self, "pieza_" + pieza["tipo"], None)
            if hacer:
                salida += hacer(pieza) or []
        campo = sdf.union(self.cuerpo, *self.campos, k=0.013 if self.de_metal else 0.006) if self.campos else self.cuerpo
        for toma in self.tomas:
            campo = sdf.resta(campo, toma)
        self.campo = campo
        bajo, alto = self.limites()
        extra = 2600 * max(0.35, min(1.2, self.lado.largo)) + 800 * len(self.tomas) + 250 * len(self.campos)
        cuerpo = sdf.malla(f"tanque_{self.clave}", campo, bajo, alto, PASO_REJILLA, self.material, triangulos=int(extra))
        if self.tomas:
            hondo = sdf.union(*self.tomas)
            sdf.pintar(cuerpo, (self.mats["sombra"], lambda c: hondo(c) < -0.0035))
        salida.append(cuerpo)
        if not self.liso:
            salida.append(self.nervios())
        return salida

    def limites(self):
        bajo, alto = self.lado.limites((-self.medio_largo - 0.01, self.medio_largo + 0.01), (0.0, self.gmax + 0.012),
                                       (-self.fondo / 2 - 0.03, self.fondo / 2 + 0.03))
        for a, b in getattr(self, "cajas", []):
            bajo, alto = np.minimum(bajo, a), np.maximum(alto, b)
        return bajo, alto

    def ampliar(self, puntos, margen):
        puntos = np.array(puntos, float)
        self.cajas = getattr(self, "cajas", []) + [(puntos.min(0) - margen, puntos.max(0) + margen)]

    def placa_colectora(self):
        """Placa donde entran los tubos; en los plásticos, con sus pestañas engrapadas."""
        m, L = self.medio_largo, self.lado
        h = self.fondo / 2 + (0.0045 if self.aire else 0.0135)
        mat = self.material if self.de_metal else self.mats["marco"]
        placa = L.caja(f"colector_{self.clave}", (-m - 0.002, m + 0.002), (-0.001, self.w0), (-h, h), mat, bevel=0.0015)
        if self.de_metal:
            return placa
        partes = [placa]
        cuenta = max(10, round(2 * m / 0.021))
        for i in range(cuenta):
            u = -m + 2 * m * (i + 0.5) / cuenta
            medio = m / cuenta * 0.68
            for cara in (-1, 1):
                partes.append(L.caja(f"grapa_{i}_{cara}", (u - medio, u + medio), (self.w0 - 0.001, self.w0 + 0.0085),
                                     sorted((cara * (h - 0.003), cara * h)), mat))
        return lib.join(f"colector_{self.clave}", partes)

    def nervios(self):
        """Costillas de refuerzo que abrazan el tanque de plástico."""
        L, vertices, caras = self.lado, [], []
        cuenta = max(6, round(2 * self.medio_largo / 0.024))
        grosor, alto = 0.0020, 0.0026
        for i in range(cuenta):
            u = -self.medio_largo + 2 * self.medio_largo * (i + 0.5) / cuenta
            if any(abs(u - uu) < rr for uu, rr in self.libres()):
                continue
            g, h = float(self.g(u)), float(self.hd(u))
            r = min(0.42 * h, 0.5 * g) * 0.75
            linea = [(-h, self.w0 + 0.006), (-h, g - r)]
            linea += [(-h + r - r * math.cos(a), g - r + r * math.sin(a)) for a in (0.5, 1.05)]
            linea += [(-h + r, g), (h - r, g)]
            linea += [(h - r + r * math.cos(a), g - r + r * math.sin(a)) for a in (1.05, 0.5)]
            linea += [(h, g - r), (h, self.w0 + 0.006)]
            base = len(vertices)
            for j, (y, w) in enumerate(linea):
                ny, nw = (np.sign(y), 0.0) if j in (0, 1, len(linea) - 1, len(linea) - 2) else (y / h * 0.7, 0.8)
                fuera = (y + ny * alto, w + nw * alto)
                dentro = (y - ny * 0.002, w - nw * 0.002)
                for du in (-grosor, grosor):
                    vertices += [L.p(u + du, fuera[1], fuera[0]), L.p(u + du, dentro[1], dentro[0])]
            for j in range(len(linea) - 1):
                a, b = base + j * 4, base + (j + 1) * 4
                caras += [(a, a + 2, b + 2, b), (a + 1, a, b, b + 1), (a + 2, a + 3, b + 3, b + 2)]
            caras += [(base, base + 1, base + 3, base + 2)]
            fin = base + (len(linea) - 1) * 4
            caras += [(fin, fin + 2, fin + 3, fin + 1)]
        obj = lib.mesh_object(f"nervios_{self.clave}", vertices, caras, self.material, recalc=False, sharp=30)
        _orientar_nervios(obj.data, cuenta_caras=3 * 9 + 2)
        return obj

    def libres(self):
        zonas = []
        for p in self.piezas:
            if p["tipo"] in ("boca", "tapon", "bloque", "aceite") and "pos" in p:
                zonas.append((self.u_de(p), max(p.get("r", 0.02), p.get("l", 0.0) / 2 if p["tipo"] == "bloque" else 0.0) + 0.004))
        return zonas

    # Tomas -----------------------------------------------------------------------------------------

    def _remate(self, nombre, punta, eje, radio, color):
        """Cordón y tapa (o boca abierta) en la punta de una toma."""
        eje = np.array(eje, float) / np.linalg.norm(eje)
        punta = np.array(punta, float)
        partes = [nucleos.anillo(nombre + "_cordon", tuple(punta - eje * (0.030 if color not in ("abierta", None) else 0.010)), tuple(eje), radio,
                                 self.mats, self.material)]
        if color == "brida":
            partes += [lib.lathe(nombre + "_brida", [(radio - 0.004, -0.010), (radio * 1.42, -0.010), (radio * 1.42, 0.0), (radio - 0.004, 0.0)],
                                 tuple(punta), tuple(eje), self.material, segments=32, sharp=40)]
        if color in ("abierta", "brida", None):
            dentro, fuera = punta - eje * 0.034, punta + eje * 0.02
            self.tomas.append(sdf.cilindro(tuple(dentro), tuple(fuera), radio - 0.0036))
        else:
            partes.append(nucleos.tapa(nombre + "_tapa", tuple(punta), tuple(eje), radio, {"negro": "negra", "blanco": "blanca"}.get(color, color),
                                       self.mats))
        return partes

    def pieza_boca(self, p):
        u, radio, largo = self.u_de(p), p.get("r", 0.030), p.get("l", 0.050)
        g, h = float(self.g(u)), float(self.hd(u))
        hacia = p.get("hacia", "frente")
        w = p.get("o", max(self.w0 + radio * 0.92, g * 0.52))
        eje = self.direccion(hacia)
        dentro = np.array(self.lado.p(u, w, 0.0))
        if hacia == "frente":
            salida = h + largo
        elif hacia == "diagonal":
            salida = h * 0.75 + largo + 0.010
        elif hacia == "fuera":
            salida = max(g - w, 0.0) + largo
        else:                                   # arriba o abajo
            if self.lado.vertical:
                salida = max(self.medio_largo - u if hacia == "arriba" else self.medio_largo + u, 0.0) + largo
            else:
                salida = max(g - w, 0.0) + largo
        if w + radio > g and hacia == "frente":         # la toma asoma del tanque: base que la abraza
            self.campos.append(sdf.cilindro(tuple(dentro + (0, h * 0.75, 0)), tuple(dentro - (0, h + 0.004, 0)), radio * 1.12, 0.006))
            self.ampliar([dentro], radio * 1.3 + 0.01)
        punta = dentro + eje * salida
        self.campos.append(sdf.cilindro(tuple(dentro), tuple(punta), radio, 0.0015))
        self.ampliar([dentro, punta], radio + 0.012)
        partes = self._remate(p["nombre"], punta, eje, radio, p.get("color"))
        if not self.de_metal and hacia == "frente":
            base = np.array(self.lado.p(u, w, -h))
            partes.append(lib.lathe(p["nombre"] + "_base", [(radio, 0.012), (radio + 0.0045, 0.010), (radio + 0.0065, 0.0), (radio + 0.0065, -0.004)],
                                    tuple(base), (0, -1, 0), self.material, segments=30))
        return partes

    def pieza_via(self, p):
        """Tubo colado que nace en el tanque y gira hacia la manguera."""
        radio = p.get("r", 0.042)
        puntos = [self.punto_via(q) for q in p["puntos"]]
        inicio = np.array(puntos[0])
        curva = sdf.curva_suave(puntos, 8)
        eje = curva[-1] - curva[-2]
        eje /= np.linalg.norm(eje)
        recto = curva[-1] + eje * 0.020                    # tramo recto donde agarra la manguera
        u, w, y = self.lado.uwy(inicio[None, :])
        # La garganta empieza ancha dentro del tanque y se cierra hasta el radio de la toma.
        self.campos.append(sdf.tubo_curvo([tuple(c) for c in curva], radio * 1.03, radio, pasos=1))
        self.campos.append(sdf.cilindro(tuple(curva[-1] - eje * 0.004), tuple(recto), radio))
        plano = sdf.semiespacio(tuple(recto), tuple(eje))
        cerca = sdf.esfera(tuple(recto), radio * 1.9)
        self.tomas.append(lambda q, plano=plano, cerca=cerca: np.maximum(-plano(q), cerca(q)))
        self.ampliar(list(curva) + [recto], radio + 0.012)
        return self._remate(p["nombre"], recto, eje, radio, p.get("color"))

    def punto_via(self, q):
        fuera, a_lo_largo, frente = q
        return self.lado.p(self.lado.pos(a_lo_largo / 100), fuera * MM, -frente * MM)

    def pieza_tapon(self, p):
        u, radio = self.u_de(p), p.get("r", 0.012)
        w = max(self.w0 + radio * 1.15, float(self.g(u)) * 0.5)
        c = self.lado.p(u, w, -float(self.hd(u)) + 0.003)
        return [lib.lathe(p["nombre"], [(radio * 1.14, 0.0), (radio * 1.14, 0.009), (radio * 1.02, 0.013), (radio * 1.02, 0.018), (radio * 0.88, 0.020),
                                        (radio * 0.80, 0.015), (0.0, 0.015)], c, (0, -1, 0), self.mats["tapa_negra"], segments=24)]

    def pieza_aceite(self, p):
        import radiadores
        u = self.u_de(p)
        c = self.lado.p(u, max(0.030, float(self.g(u)) * 0.45), -float(self.hd(u)))
        partes = radiadores.conexion_aceite(p["nombre"], c, self.mats)
        if p.get("color") in COLORES:
            partes.append(nucleos.tapa(p["nombre"] + "_tapa", (c[0], c[1] - 0.040, c[2]), (0, -1, 0), 0.0135, p["color"], self.mats, largo=0.018))
        return partes

    # Soportes ---------------------------------------------------------------------------------------

    def pieza_ojal(self, p):
        u = min(max(self.u_de(p), -self.medio_largo - 0.012), self.medio_largo + 0.012)
        interior = abs(u) < self.medio_largo - 0.03
        g = float(self.g(u))
        w = g + 0.010 if interior else g * 0.5
        x, _, z = self.lado.p(u, w)
        return nucleos.ojal(p["nombre"], x, z, self.fondo + 0.02, self.mats)

    def pieza_bloque(self, p):
        """Apoyo reticulado de plástico sobre la cara exterior del tanque."""
        u, medio = self.u_de(p), p.get("l", 0.05) / 2
        g, h = float(self.g(u)), self.fondo / 2 + 0.013
        w0, w1 = self.w0 + 0.004, g + 0.013
        L, partes = self.lado, []
        partes.append(L.caja(p["nombre"], (u - medio, u + medio), (w0, w1 - 0.002), (-h + 0.004, h - 0.004), self.mats["sombra"]))
        columnas = max(2, round(2 * medio / 0.017))
        for i in range(columnas + 1):
            uu = u - medio + 2 * medio * i / columnas
            partes.append(L.caja(f"{p['nombre']}_v{i}", (uu - 0.0014, uu + 0.0014), (w0, w1), (-h, h), self.mats["plastico"]))
        filas = max(2, round((w1 - w0) / 0.017))
        for i in range(filas + 1):
            ww = w0 + (w1 - w0) * i / filas
            partes.append(L.caja(f"{p['nombre']}_h{i}", (u - medio - 0.0014, u + medio + 0.0014), (ww - 0.0014, ww + 0.0014), (-h, h), self.mats["plastico"]))
        return [lib.join(p["nombre"], partes)]

    def pieza_gancho(self, p):
        """Oreja de fijación: sale del tanque hasta la distancia `o` del núcleo."""
        u, w = self.u_de(p), p.get("o", 0.04)
        dentro_u = min(max(u, -self.medio_largo + 0.02), self.medio_largo - 0.02)
        g, h = float(self.g(dentro_u)), float(self.hd(dentro_u))
        fuera_del_cuerpo = abs(u) > self.medio_largo - 0.004 or w > g + 0.004
        L = self.lado
        if fuera_del_cuerpo:
            if abs(u - dentro_u) < 0.012 and w > g:
                ancla = (u, max(g - 0.012, 0.004))
            else:
                ancla = (dentro_u, min(w, g * 0.7))
            a, b = L.p(*ancla), L.p(u, w)
            y0 = -h * 0.35 - 0.003
            return nucleos.oreja(p["nombre"], (a[0], a[2]), (b[0], b[2]), 0.0145, y0, y0 + 0.007, self.material, self.mats)
        c = L.p(u, w, -h)
        self.campos.append(sdf.cilindro(L.p(u, w, -h * 0.4), L.p(u, w, -h - 0.007), 0.0135, 0.002))
        self.ampliar([c], 0.024)
        return [lib.lathe(p["nombre"], [(0.0062, 0.0), (0.0062, 0.0074), (0.0, 0.0074)], c, (0, -1, 0), self.mats["sombra"], segments=14)]

    def pieza_pie(self, p):
        """Espiga con goma en la punta del tanque."""
        extremo = 1 if p["pos"] > 0.5 else -1
        interior = 0.02 < p["pos"] < 0.98
        w = p.get("o", 0.02)
        L = self.lado
        if interior:
            u = self.u_de(p)
            g = float(self.g(u))
            a, eje = L.p(u, g - 0.002), L.d(0, 1)
        else:
            a, eje = L.p(extremo * (self.medio_largo - 0.004), w), L.d(extremo, 0)
        return [lib.lathe(p["nombre"], [(0.012, 0.0), (0.012, 0.008), (0.0075, 0.011), (0.0075, 0.020)], a, eje, self.material, segments=18),
                lib.lathe(p["nombre"] + "_goma", [(0.0075, 0.014), (0.0125, 0.015), (0.0130, 0.022), (0.0125, 0.034), (0.0085, 0.038), (0.0, 0.038)], a, eje,
                          self.mats["goma"], segments=18)]

    def pieza_placa(self, p):
        """Chapa de montaje: a lo largo de todo el tanque o solo en un tramo."""
        L, m = self.lado, self.medio_largo
        h = float(self.hd(0)) if self.aire else self.fondo / 2 + 0.010
        if "pos" in p:
            u, medio = self.u_de(p), 0.040
            g = float(self.g(u))
            zona, borde = (u - medio, u + medio), g + 0.030
        else:
            zona, borde = (-m - 0.012, m + 0.012), self.gmax * 0.62 + 0.012
        a, b = L.p(zona[0], 0.004), L.p(zona[1], borde)
        x0, x1, z0, z1 = min(a[0], b[0]), max(a[0], b[0]), min(a[2], b[2]), max(a[2], b[2])
        y = h * 0.55 if "pos" not in p else 0.0
        partes = [nucleos.chapa_perforada(p["nombre"], sdf.rectangulo_redondo(x0, x1, z0, z1, 0.012, 4), y - 0.003, y + 0.003, self.material)]
        for t in ((0.12, 0.5, 0.88) if "pos" not in p else (0.25, 0.75)):
            cu = zona[0] + (zona[1] - zona[0]) * t
            c = L.p(cu, borde - 0.013, y)
            partes.append(lib.cylinder(f"{p['nombre']}_agujero_{t}", 0.0058, 0.0066, c, (0, 1, 0), self.mats["sombra"], segments=14))
        return partes

    def pieza_poste(self, p):
        """Perfil de aluminio que corre por fuera del tanque y sirve de apoyo."""
        u0, u1 = (self.lado.pos(v) for v in p["numeros"][:2])
        w = self.gmax * 0.35 + 0.006 if self.aire else self.gmax + 0.014
        L, h = self.lado, float(self.hd(0))
        partes = [L.caja(p["nombre"], (u0, u1), (w - 0.013, w + 0.013), (h - 0.004, h + 0.018), self.mats["marco"], bevel=0.003)]
        for u in (u0 + 0.016, u1 - 0.016):
            partes.append(lib.cylinder(f"{p['nombre']}_{u:.2f}", 0.0065, 0.025, L.p(u, w, h + 0.007), (0, 1, 0), self.mats["sombra"], segments=14))
        return partes

    def pieza_almohadilla(self, p):
        u, medio = self.u_de(p), p.get("l", 0.1) / 2
        g = float(self.g(u))
        return [self.lado.caja(p["nombre"], (u - medio, u + medio), (g - 0.002, g + 0.014), (-self.fondo * 0.30, self.fondo * 0.30), self.mats["goma"],
                               bevel=0.004)]

    # Accesorios ---------------------------------------------------------------------------------------

    def pieza_grifo(self, p):
        u = min(max(self.u_de(p), -self.medio_largo + 0.02), self.medio_largo - 0.02)
        a, eje = self.lado.p(u, float(self.g(u)) - 0.002), self.lado.d(0, 1)
        punta = np.array(a) + np.array(eje) * 0.026
        cruz = self.lado.d(0.017, 0)
        return [lib.lathe(p["nombre"], [(0.009, 0.0), (0.009, 0.008), (0.0058, 0.010), (0.0058, 0.026), (0.0, 0.026)], a, eje, self.mats["bronce"], segments=14),
                nucleos.barra(p["nombre"] + "_manija", punta - cruz, punta + np.array(cruz), 0.0034, self.mats["bronce"], 8)]

    def pieza_sensor(self, p):
        u = min(max(self.u_de(p), -self.medio_largo + 0.016), self.medio_largo - 0.016)
        a = self.lado.p(u, float(self.g(u)) - 0.002)
        eje = self.lado.d(0, 1)
        return [lib.lathe(p["nombre"], [(0.0125, 0.0), (0.0125, 0.009), (0.0085, 0.010), (0.0085, 0.017)], a, eje, self.mats["bronce"], segments=6, sharp=20),
                lib.lathe(p["nombre"] + "_ficha", [(0.0085, 0.012), (0.0095, 0.014), (0.0095, 0.032), (0.0070, 0.035), (0.0, 0.035)], a, eje,
                          self.mats["tapa_negra"], segments=16)]

    def pieza_filtro(self, p):
        """Cuello de llenado con su tapa a presión."""
        u = self.u_de(p)
        g = float(self.g(u))
        eje = np.array(self.lado.d(0, 1)) if not self.lado.vertical else np.array([self.lado.signo * 0.55, 0, 0.835])
        a = np.array(self.lado.p(u, g * 0.6))
        punta = a + eje * (g * 0.4 + 0.030)
        self.campos.append(sdf.cilindro(tuple(a), tuple(punta), 0.021, 0.002))
        self.ampliar([a, punta], 0.034)
        color = p.get("color")
        mat = self.mats["tapa_" + color] if color in COLORES else self.mats["inox"]
        return [lib.lathe(p["nombre"], [(0.026, -0.010), (0.031, -0.009), (0.032, -0.004), (0.031, 0.004), (0.025, 0.008), (0.012, 0.010), (0.0, 0.010)],
                          tuple(punta), tuple(eje), mat, segments=30)]

    def pieza_vaso(self, p):
        """Vaso de expansión montado a lo largo del tanque."""
        u, medio = self.u_de(p), p.get("l", 0.4) / 2
        L, g = self.lado, float(self.g(u))
        if p.get("color") == "blanco":
            return self._vaso_de_dos_tonos(p, u, medio, g)
        w0, w1, h = g + 0.004, g + 0.125, self.fondo * 0.5 + 0.026
        a, b = np.array(L.p(u - medio, w0, 0)), np.array(L.p(u + medio, w1, 0))
        centro, tamano = (a + b) / 2, np.abs(b - a)
        tamano[1] = 2 * h
        campo = sdf.caja(tuple(centro), tuple(tamano), 0.028)
        cuello = np.array(L.p(u + medio * 0.55, w1 - 0.02))
        eje = np.array(L.d(0, 1))
        campo = sdf.union(campo, sdf.cilindro(tuple(cuello), tuple(cuello + eje * 0.048), 0.027, 0.002), k=0.012)
        bajo, alto = centro - tamano / 2 - 0.06, centro + tamano / 2 + 0.06
        partes = [sdf.malla(p["nombre"], campo, bajo, alto, 0.0045, self.material, triangulos=2600)]
        partes.append(L.caja(p["nombre"] + "_costura", (u - medio - 0.003, u + medio + 0.003), ((w0 + w1) / 2 - 0.0025, (w0 + w1) / 2 + 0.0025),
                             (-h - 0.003, h + 0.003), self.material, bevel=0.001))
        punta = cuello + eje * 0.052
        partes.append(lib.lathe(p["nombre"] + "_tapa", [(0.030, -0.020), (0.036, -0.018), (0.037, 0.004), (0.033, 0.010), (0.0, 0.011)], tuple(punta), tuple(eje),
                                self.mats["tapa_negra"], segments=14, sharp=20))
        for uu in (u - medio * 0.7, u + medio * 0.7):
            partes.append(L.caja(f"{p['nombre']}_pata_{uu:.2f}", (uu - 0.016, uu + 0.016), (g - 0.006, w0 + 0.012), (-0.014, 0.014), self.material, bevel=0.003))
        return partes

    def _vaso_de_dos_tonos(self, p, u, medio, g):
        """Vaso MAN sobre el tanque superior: embudo negro con canales y cubierta clara con lóbulos."""
        L, negro, claro = self.lado, self.mats["plastico"], self.mats["natural"]
        z = lambda w: L.borde + g + w  # noqa: E731
        h, nombre = 0.056, p["nombre"]
        contorno = [(u - medio * 0.70, z(-0.006)), (u + medio * 0.70, z(-0.006)), (u + medio * 0.74, z(0.045)), (u + medio * 0.95, z(0.100)),
                    (u - medio * 0.95, z(0.100)), (u - medio * 0.74, z(0.045))]
        embudo = sdf.inter(sdf.poligono(contorno, (0, 2), 0.006), lambda q: np.abs(q[..., 1]) - 0.030, k=0.010)
        canales = [sdf.caja((u + medio * f, 0, z(0.056)), (medio * 0.27, 2 * h - 0.012, 0.100), 0.014) for f in (-0.51, -0.17, 0.17, 0.51)]
        campo = sdf.union(embudo, *canales, k=0.006)
        partes = [sdf.malla(nombre + "_embudo", campo, (u - medio, -h, z(-0.010)), (u + medio, h, z(0.112)), 0.0042, negro, triangulos=3600)]
        base = sdf.caja((u, 0, z(0.122)), (2 * medio, 2 * h, 0.046), 0.013)
        lobulos = [sdf.caja((u + medio * f, 0, z(0.143)), (medio * 0.24, 2 * h - 0.014, 0.050), 0.013) for f in (-0.78, -0.47, -0.16, 0.16, 0.47, 0.78)]
        campo, cuello, eje = sdf.union(base, *lobulos, k=0.007), np.array((u - medio * 0.93, 0, z(0.138))), np.array((-0.45, 0, 0.893))
        if p.get("tapa"):
            campo = sdf.union(campo, sdf.cilindro(tuple(cuello - eje * 0.02), tuple(cuello + eje * 0.026), 0.024, 0.002), k=0.008)
            partes.append(lib.lathe(nombre + "_tapa", [(0.027, 0.012), (0.034, 0.014), (0.034, 0.042), (0.028, 0.048), (0.0, 0.049)], tuple(cuello), tuple(eje),
                                    self.mats["tapa_" + p["tapa"]], segments=9, sharp=20))
        partes.append(sdf.malla(nombre, campo, (u - medio - 0.03, -h - 0.006, z(0.092)), (u + medio + 0.006, h + 0.006, z(0.176)), 0.0036, claro, triangulos=6000))
        partes.append(lib.box(nombre + "_costura", (2 * medio + 0.012, 2 * h + 0.010, 0.006), (u, 0, z(0.102)), claro, bevel=0.0015, segments=1))
        return partes

    def pieza_vaso_lateral(self, p):
        L, u = self.lado, self.u_de(p)
        g = float(self.g(u))
        a = np.array(L.p(u, g + 0.040))
        arriba = np.array((0, 0, 1.0))
        campo = sdf.union(sdf.elipsoide(tuple(a), (0.055, self.fondo * 0.75, 0.075)), sdf.cilindro(tuple(a), tuple(a + arriba * 0.098), 0.024, 0.002), k=0.016)
        return [sdf.malla(p["nombre"], campo, a - (0.07, 0.07, 0.09), a + (0.07, 0.07, 0.115), 0.0045, self.mats["plastico"], triangulos=1300),
                lib.lathe(p["nombre"] + "_tapa", [(0.026, -0.016), (0.032, -0.014), (0.033, 0.006), (0.029, 0.010), (0.0, 0.011)], tuple(a + arriba * 0.100), (0, 0, 1),
                          self.mats["tapa_negra"], segments=14, sharp=20)]


def _orientar_nervios(malla, cuenta_caras):
    """Cada nervio es una tira cerrada: sus caras miran en contra del centro del nervio."""
    n = len(malla.polygons)
    centros = np.empty(n * 3)
    normales = np.empty(n * 3)
    malla.polygons.foreach_get("center", centros)
    malla.polygons.foreach_get("normal", normales)
    centros, normales = centros.reshape(-1, cuenta_caras, 3), normales.reshape(-1, cuenta_caras, 3)
    vuelta = ((centros - centros.mean(axis=1, keepdims=True)) * normales).sum(axis=2).reshape(-1) < 0
    for i in np.nonzero(vuelta)[0]:
        malla.polygons[int(i)].flip()
    malla.update()


# --- Marcos y laterales ----------------------------------------------------------------------------

def laterales(ficha, ancho, alto, fondo, mats, horizontal, tanques):
    """Cierres del núcleo en los dos bordes que no llevan tanque, con sus soportes."""
    piezas = []
    claves = ("sup", "inf") if horizontal else ("izq", "der")
    marco, aire = ficha.get("marco"), ficha["familia"] == "intercooler"
    acabado = ficha.get("acabado")
    if marco in ("negro", "ranuras", "esquinas"):
        mat, grueso = mats["negro"], 0.020
    elif marco == "cartelas":
        mat, grueso = mats["grafito"], 0.018
    elif marco:
        mat, grueso = mats["chapa"], 0.018
    elif aire:
        mat, grueso = (mats[acabado] if acabado in ("negro", "grafito") else mats["tubo"]), 0.010
    else:
        mat, grueso = mats["marco"], 0.011
    for clave in claves:
        L = Lado(clave, ancho, alto)
        m, h = L.largo / 2, fondo / 2
        # Canal en U: alma por fuera y dos alas que abrazan el núcleo.
        partes = [L.caja(f"canal_{clave}", (-m, m), (0.0, grueso * 0.32), (-h - 0.004, h + 0.004), mat, bevel=0.001)]
        for cara in (-1, 1):
            y = sorted((cara * (h + 0.0015), cara * (h + 0.0045)))
            partes.append(L.caja(f"ala_{clave}_{cara}", (-m, m), (-0.012, grueso * 0.32), y, mat))
            if grueso > 0.012:
                partes.append(L.caja(f"ceja_{clave}_{cara}", (-m, m), (0.0, grueso), sorted((cara * (h + 0.001), cara * (h + 0.0045))), mat))
            elif not aire:
                for tercio in (-1, 1):                 # cortes de dilatación
                    partes.append(L.caja(f"junta_{clave}_{cara}_{tercio}", (tercio * m / 3 - 0.0018, tercio * m / 3 + 0.0018), (-0.0122, grueso * 0.33),
                                         sorted((cara * (h + 0.0012), cara * (h + 0.0048))), mats["sombra"]))
        if marco == "ranuras":
            for i in range(7):
                u = -m + 2 * m * (i + 0.5) / 7
                partes.append(L.caja(f"ranura_{clave}_{i}", (u - 0.024, u + 0.024), (0.006, 0.013), (-h - 0.0049, h + 0.0049), mats["sombra"]))
        piezas += partes
        if ficha.get("sellos"):
            s = m * ficha["sellos"]
            piezas.append(L.caja(f"sello_{clave}", (-s, s), (grueso * 0.3, grueso * 0.3 + 0.016), (-h * 0.1, h * 0.65), mats["goma"], bevel=0.003))
        if ficha.get("soportes"):
            for lado in (-1, 1):
                u = lado * m * ficha["soportes"]
                a, b = L.p(u, 0.0), L.p(u, grueso + 0.030)
                piezas += nucleos.oreja(f"soporte_{clave}_{lado}", (a[0], a[2]), (b[0], b[2]), 0.016, -0.004, 0.004, mat, mats)
        if marco in ("cartelas", "esquinas") or ficha.get("esquinas"):
            for lado in (-1, 1):
                salida = tanques[lado].gmax if tanques else 0.05
                a = L.p(lado * (m - 0.085), grueso * 0.4)
                b = L.p(lado * (m + salida * 0.75), grueso * 0.4)
                c = L.p(lado * (m + salida * 0.75), -0.055)
                y = -h - 0.0055
                piezas.append(lib.prism_y(f"cartela_{clave}_{lado}", [(q[0], q[2]) for q in (a, b, c)], y - 0.003, y, mat))
        if ficha.get("apoyos") and clave == "inf":
            for lado in (-1, 1):
                c = L.p(lado * m * 0.72, grueso * 0.32)
                piezas.append(lib.lathe(f"apoyo_{lado}", [(0.022, 0.0), (0.022, 0.006), (0.013, 0.010), (0.013, 0.026), (0.0165, 0.030), (0.0165, 0.040), (0.0, 0.042)],
                                        c, L.d(0, 1), mats["goma"], segments=20))
        if ficha.get("asas") and clave == "sup":
            for lado in (-1, 1):
                a, b = np.array(L.p(lado * m * 0.62, 0.0)), np.array(L.p(lado * m * 0.40, 0.0))
                arriba = np.array(L.d(0, 0.040))
                piezas += [nucleos.barra(f"asa_{lado}_{k}", tuple(q), tuple(q + arriba), 0.005, mat) for k, q in enumerate((a, b))]
                piezas.append(nucleos.barra(f"asa_{lado}", tuple(a + arriba), tuple(b + arriba), 0.005, mat))
        if ficha.get("pestana"):
            piezas.append(L.caja(f"pestana_{clave}", (-m, m), (0.0, 0.014), (h - 0.002, h + 0.002), mat))
    if marco == "placas":
        for clave in claves:
            L = Lado(clave, ancho, alto)
            m = L.largo / 2
            piezas.append(L.caja(f"placa_{clave}", (-m * 0.96, m * 0.96), (0.004, 0.034), (fondo / 2 - 0.001, fondo / 2 + 0.003), mat, bevel=0.001))
    # Flejes: cruzan los tubos por delante y por detrás.
    for i, t in enumerate(tuple(ficha.get("fajas", ())) + tuple(ficha.get("barras", ()))):
        largo = (alto if horizontal else ancho) + 2 * grueso * 0.3
        c = (t - 0.5) * (ancho if horizontal else alto)
        fleje = mats["negro"] if marco == "negro" else mat
        for cara in (-1, 1):
            y = cara * (fondo / 2 + 0.0027)
            medida, centro = ((0.020, 0.003, largo), (c, y, 0)) if horizontal else ((largo, 0.003, 0.020), (0, y, c))
            piezas.append(lib.box(f"faja_{i}_{cara}", medida, centro, fleje, bevel=0.0008, segments=1))
    return piezas


# --- Productos ---------------------------------------------------------------------------------------

def con_tanques(numero, ficha, medida, mats):
    ancho, alto, fondo = (v * MM for v in medida)
    horizontal = ficha["tubos"] == "h"
    claves = ("izq", "der") if horizontal else ("sup", "inf")
    frente = alto if horizontal else ancho
    aire = ficha["familia"] == "intercooler"
    if aire:
        tubos = ficha["cantidad"]
        grosor = min(0.0078, frente / tubos * 0.40)
        nucleo = nucleos.nucleo(ancho, alto, fondo, tubos, mats, horizontal, grosor=grosor, paso_aletas=0.0040, hundido=0.0022)
    else:
        tubos = round(frente / (ficha.get("paso", 10) * MM))
        nucleo = nucleos.nucleo(ancho, alto, fondo, tubos, mats, horizontal)
    tanques = [Tanque(clave, ancho, alto, fondo, ficha[k], mats, ficha) for clave, k in zip(claves, "ab")]
    piezas = []
    for tanque in tanques:
        piezas += tanque.construir()
    piezas += laterales(ficha, ancho, alto, fondo, mats, horizontal, {-1: tanques[0], 1: tanques[1]})
    return nucleo, piezas, tubos


def construir(numero):
    """Arma el producto y devuelve sus datos para la web (medidas del núcleo, tubos…)."""
    numero = str(numero)
    ficha, producto = FICHAS[numero], medidas.productos()[numero]
    lib.reset()
    mats = nucleos.materiales()
    medida, texto = medidas.nucleo_mm(producto, ficha.get("orientacion", "A"))
    datos = {"sku": producto["sku"], "familia": ficha["familia"]}
    if ficha["familia"] in ("radiador", "intercooler"):
        nucleo, piezas, tubos = con_tanques(numero, ficha, medida, mats)
        datos["tubos"] = tubos
    elif ficha["familia"] == "condensador":
        medida = medida or (ficha["largo"], ficha["alto"], ficha["espesor"])
        nucleo, piezas = enfriadores.condensador(ficha, medida, mats)
        datos["tubos"] = ficha["cantidad"]
    elif ficha["familia"] == "placas":
        nucleo, piezas = None, enfriadores.placas(ficha, mats)
    else:
        nucleo, piezas = None, enfriadores.especial(ficha, mats)
    if texto:
        datos.update(catalogo=texto, nucleo_mm=[round(v, 3) for v in medida])
        if numero in medidas.CORRECCIONES:
            datos["nota"] = medidas.CORRECCIONES[numero][0]
        nucleo.name = "nucleo"
    elif nucleo:
        piezas.append(nucleo)
    lib.join("cuerpo", piezas)
    return datos
