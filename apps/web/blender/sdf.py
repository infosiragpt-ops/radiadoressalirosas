"""Modelado de superficies curvas con campos de distancia.

Un sólido es una función `f(p)` que devuelve la distancia con signo a su superficie
(negativa por dentro); `p` es un arreglo (..., 3) en metros. Las piezas se combinan
con uniones y cortes de borde redondeado, que es como salen las piezas fundidas y la
carrocería: sin aristas vivas ni parches. `malla` convierte el campo en una malla
ligera de Blender y le pone las normales exactas de la superficie.
"""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from scipy.interpolate import CubicSpline, PchipInterpolator
from skimage.measure import marching_cubes

import lib

F = np.float32


def _v(valores):
    return np.asarray(valores, dtype=F)


# --- Primitivas -----------------------------------------------------------------------

def caja(centro, tamano, radio=0.0):
    c, medio = _v(centro), _v(tamano) / 2 - radio

    def f(p):
        q = np.abs(p - c) - medio
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0) - radio
    return f


def esfera(centro, radio):
    c = _v(centro)
    return lambda p: np.linalg.norm(p - c, axis=-1) - radio


def elipsoide(centro, radios):
    c, r = _v(centro), _v(radios)

    def f(p):
        q = (p - c) / r
        k0 = np.linalg.norm(q, axis=-1)
        k1 = np.linalg.norm(q / r, axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    return f


def cilindro(a, b, radio, redondeo=0.0):
    a, b = _v(a), _v(b)
    eje = b - a
    largo = float(np.linalg.norm(eje))
    eje = eje / largo

    def f(p):
        q = p - a
        t = q @ eje
        d = np.linalg.norm(q - t[..., None] * eje, axis=-1) - radio + redondeo
        h = np.abs(t - largo / 2) - largo / 2 + redondeo
        return np.minimum(np.maximum(d, h), 0) + np.hypot(np.maximum(d, 0), np.maximum(h, 0)) - redondeo
    return f


def capsula(a, b, ra, rb=None):
    a, b = _v(a), _v(b)
    rb = ra if rb is None else rb
    eje = b - a
    n = float(eje @ eje)

    def f(p):
        t = np.clip(((p - a) @ eje) / n, 0, 1)
        return np.linalg.norm(p - a - t[..., None] * eje, axis=-1) - (ra + (rb - ra) * t)
    return f


def tubo_curvo(puntos, radio, radio_final=None, pasos=9, tangente_final=None):
    """Tubo macizo que sigue una curva suave por `puntos`."""
    curva = curva_suave(puntos, pasos, tangente_final)
    rf = radio if radio_final is None else radio_final
    radios = np.linspace(radio, rf, len(curva))
    tramos = [capsula(curva[i], curva[i + 1], radios[i], radios[i + 1]) for i in range(len(curva) - 1)]

    def f(p):
        d = tramos[0](p)
        for tramo in tramos[1:]:
            d = np.minimum(d, tramo(p))
        return d
    return f


def curva_suave(puntos, pasos=9, tangente_final=None):
    """Puntos de una curva que pasa por `puntos` (parámetro = longitud de cuerda)."""
    puntos = np.asarray(puntos, dtype=float)
    if len(puntos) == 2:
        return np.linspace(puntos[0], puntos[1], pasos + 1)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(puntos, axis=0), axis=1))])
    if tangente_final is not None:
        fin = np.asarray(tangente_final, dtype=float)
        curva = CubicSpline(t, puntos, bc_type=((2, np.zeros(3)), (1, fin / np.linalg.norm(fin))))
    else:
        curva = CubicSpline(t, puntos, bc_type="natural")
    return curva(np.linspace(0, t[-1], pasos * (len(puntos) - 1) + 1))


def semiespacio(punto, normal):
    """Todo lo que queda por detrás del plano (del lado contrario a `normal`)."""
    n = _v(normal) / np.linalg.norm(normal)
    d = float(_v(punto) @ n)
    return lambda p: p @ n - d


def perfil(x):
    """Interpolador monótono a partir de una lista [(posición, valor), ...]."""
    xs, ys = zip(*x)
    if len(xs) == 1:
        return lambda t: np.full_like(np.asarray(t, dtype=float), ys[0])
    if len(xs) == 2:
        return lambda t: np.interp(t, xs, ys)
    interpolador = PchipInterpolator(xs, ys)
    return lambda t: interpolador(np.clip(np.asarray(t, dtype=float), xs[0], xs[-1]))


def poligono(puntos, ejes=(1, 2), radio=0.0):
    """Distancia a un polígono 2D (extruido sin límite en el tercer eje)."""
    pts = [np.asarray(q, dtype=F) for q in puntos]

    def f(p):
        q = p[..., list(ejes)]
        d = np.full(q.shape[:-1], np.inf, dtype=F)
        dentro = np.zeros(q.shape[:-1], dtype=bool)
        for i, a in enumerate(pts):
            b = pts[i - 1]
            e, w = b - a, q - a
            t = np.clip((w @ e) / max(float(e @ e), 1e-12), 0, 1)
            r = w - t[..., None] * e
            d = np.minimum(d, np.einsum("...i,...i->...", r, r))
            c1 = q[..., 1] >= a[1]
            c2 = q[..., 1] < b[1]
            c3 = e[0] * w[..., 1] > e[1] * w[..., 0]
            dentro ^= (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        return np.where(dentro, -np.sqrt(d), np.sqrt(d)) - radio
    return f


# --- Combinaciones --------------------------------------------------------------------

def smin(a, b, k):
    if np.isscalar(k) and k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def union(*campos, k=0.0):
    def f(p):
        d = campos[0](p)
        for campo in campos[1:]:
            d = smin(d, campo(p), k)
        return d
    return f


def inter(*campos, k=0.0):
    def f(p):
        d = campos[0](p)
        for campo in campos[1:]:
            d = smax(d, campo(p), k)
        return d
    return f


def resta(campo, *cortes, k=0.0):
    def f(p):
        d = campo(p)
        for corte in cortes:
            d = smax(d, -corte(p), k)
        return d
    return f


def crecer(campo, distancia):
    return lambda p: campo(p) - distancia


def cascara(campo, grosor):
    """Pared de `grosor` metida hacia dentro de la superficie."""
    return lambda p: np.abs(campo(p) + grosor / 2) - grosor / 2


def espejo(campo, eje=0):
    def f(p):
        q = p.copy()
        q[..., eje] = np.abs(q[..., eje])
        return campo(q)
    return f


# --- Malla ------------------------------------------------------------------------------

def _gradiente(campo, puntos, h=4e-4):
    g = np.empty_like(puntos)
    for eje in range(3):
        d = np.zeros(3, dtype=puntos.dtype)
        d[eje] = h
        g[:, eje] = campo(puntos + d) - campo(puntos - d)
    largo = np.linalg.norm(g, axis=1, keepdims=True)
    return g / np.maximum(largo, 1e-12), largo[:, 0] / (2 * h)


def _campo_en_rejilla(campo, ejes, bloque=48):
    x, y, z = ejes
    salida = np.empty((len(x), len(y), len(z)), dtype=F)
    yy, zz = np.meshgrid(y, z, indexing="ij")
    for i in range(0, len(x), bloque):
        tramo = x[i:i + bloque]
        p = np.empty((len(tramo), len(y), len(z), 3), dtype=F)
        p[..., 0] = tramo[:, None, None]
        p[..., 1] = yy
        p[..., 2] = zz
        salida[i:i + bloque] = campo(p)
    return salida


def superficie(campo, bajo, alto, paso):
    """Vértices y triángulos de la superficie dentro de la caja [bajo, alto]."""
    bajo, alto = np.asarray(bajo, float), np.asarray(alto, float)
    cuentas = np.maximum(np.ceil((alto - bajo) / paso).astype(int), 2) + 1
    ejes = [np.linspace(bajo[i], bajo[i] + paso * (cuentas[i] - 1), cuentas[i], dtype=F) for i in range(3)]
    valores = _campo_en_rejilla(campo, ejes)
    vertices, caras, _, _ = marching_cubes(valores, 0.0, spacing=(paso,) * 3, allow_degenerate=False)
    return vertices + bajo, caras


def malla(nombre, campo, bajo, alto, paso, material=None, triangulos=None, simetria=False, filtro=None):
    """Objeto de Blender con la superficie de `campo`.

    `triangulos` es el máximo tras simplificar; con `simetria` se calcula solo x >= 0 y se
    refleja. `filtro(centros)` conserva las caras que cumplan (sirve para recortar lunas).
    """
    bajo, alto = list(bajo), list(alto)
    if simetria:
        bajo[0] = 0.0
    vertices, caras = superficie(campo, bajo, alto, paso)
    if filtro is not None:
        caras = caras[filtro(vertices[caras].mean(axis=1).astype(F))]
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(vertices.tolist(), [], caras.tolist())
    obj = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(me)
    if simetria:
        for v in bm.verts:
            if v.co.x < paso * 0.05:
                v.co.x = 0.0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=paso * 0.12)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    if triangulos:
        tope = triangulos / (2 if simetria else 1)
        actual = len(me.polygons)
        if actual > tope:
            mod = obj.modifiers.new("Simplificar", "DECIMATE")
            mod.ratio = tope / actual
            mod.use_collapse_triangulate = True
            lib.apply_modifiers(obj)
            me = obj.data
    if simetria:
        _reflejar(me)
    _afinar(me, campo, paso, simetria)
    if material:
        me.materials.clear()
        me.materials.append(material)
    return obj


def pintar(obj, *reglas):
    """Reparte materiales por zonas: cada regla es (material, máscara sobre los centros)."""
    me = obj.data
    centros = np.empty(len(me.polygons) * 3, dtype=F)
    me.polygons.foreach_get("center", centros)
    centros = centros.reshape(-1, 3)
    indices = np.zeros(len(me.polygons), dtype=np.int32)
    for material, mascara in reglas:
        me.materials.append(material)
        indices[mascara(centros)] = len(me.materials) - 1
    me.polygons.foreach_set("material_index", indices)
    return obj


def _reflejar(me):
    vertices = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", vertices)
    vertices = vertices.reshape(-1, 3)
    vertices[np.abs(vertices[:, 0]) < 1e-5, 0] = 0
    caras = np.array([c.vertices[:] for c in me.polygons])
    total = len(vertices)
    centro = vertices[:, 0] == 0
    reflejo = np.where(centro, np.arange(total), np.arange(total) + total)
    espejados = vertices * (-1, 1, 1)
    me.clear_geometry()
    me.from_pydata(np.concatenate([vertices, espejados]).tolist(), [],
                   np.concatenate([caras, reflejo[caras][:, ::-1]]).tolist())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me)
    bm.free()


def _afinar(me, campo, paso, simetria):
    """Lleva cada vértice a la superficie exacta y copia sus normales analíticas."""
    n = len(me.vertices)
    if not n:
        return
    co = np.empty(n * 3, dtype=F)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    evaluar = espejo(campo) if simetria else campo
    normales, _ = _gradiente(evaluar, co)
    for _ in range(2):
        normales, pendiente = _gradiente(evaluar, co)
        d = evaluar(co)[:, None] / np.maximum(pendiente, 0.3)[:, None]
        co = co - normales * np.clip(d, -paso * 0.6, paso * 0.6)
    if simetria:
        normales[np.abs(co[:, 0]) < 1e-5, 0] = 0
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    me.shade_smooth()
    normales_exactas(me, evaluar, paso)


def normales_exactas(me, campo, paso, limite=14.0):
    """Normales de la superficie analítica, separadas en los cantos.

    Cada esquina toma la normal medida un poco hacia el interior de su cara: así un canto
    se ve nítido en vez de arrastrar un degradado por toda la chapa plana.
    """
    n, bucles = len(me.vertices), len(me.loops)
    co = np.empty(n * 3, dtype=F)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    indices = np.empty(bucles, dtype=np.int64)
    me.loops.foreach_get("vertex_index", indices)
    inicio = np.empty(len(me.polygons), dtype=np.int64)
    cuenta = np.empty(len(me.polygons), dtype=np.int64)
    centros = np.empty(len(me.polygons) * 3, dtype=F)
    me.polygons.foreach_get("loop_start", inicio)
    me.polygons.foreach_get("loop_total", cuenta)
    me.polygons.foreach_get("center", centros)
    cara = np.repeat(np.arange(len(me.polygons)), cuenta)
    centros = centros.reshape(-1, 3)[cara]
    vertice, _ = _gradiente(campo, co)
    por_vertice = vertice[indices]
    hacia = centros - co[indices]
    largo = np.maximum(np.linalg.norm(hacia, axis=1, keepdims=True), 1e-9)
    dentro = co[indices] + hacia / largo * np.minimum(largo * 0.5, paso * 1.1)
    por_esquina, _ = _gradiente(campo, dentro)
    vivo = np.einsum("ij,ij->i", por_vertice, por_esquina) < math.cos(math.radians(limite))
    finales = np.where(vivo[:, None], por_esquina, por_vertice).astype(float)
    me.normals_split_custom_set(finales.tolist())


# --- Piezas apoyadas sobre una superficie --------------------------------------------------

def proyectar(campo, puntos, direccion, alcance=1.3, pasos=60):
    """Avanza cada punto en `direccion` hasta tocar la superficie. Devuelve puntos y normales."""
    p = np.asarray(puntos, dtype=np.float64).copy()
    d = np.asarray(direccion, dtype=np.float64)
    d = d / np.linalg.norm(d)
    avance = np.zeros(len(p))
    for _ in range(pasos):
        distancia = campo((p + avance[:, None] * d).astype(F)).astype(float)
        avance = np.clip(avance + distancia * 0.8, 0, alcance)
    p = p + avance[:, None] * d
    normales, _ = _gradiente(campo, p.astype(F))
    return p, normales.astype(float)


def cinta(nombre, campo, linea, direccion, ancho, material, realce=0.0008, cerrada=False, grosor=0.0):
    """Tira pegada a la superficie que sigue `linea` (puntos 3D que se proyectan)."""
    p, n = proyectar(campo, linea, direccion)
    total = len(p)
    tangente = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0) if cerrada else np.gradient(p, axis=0)
    tangente /= np.maximum(np.linalg.norm(tangente, axis=1, keepdims=True), 1e-9)
    lado = np.cross(n, tangente)
    lado /= np.maximum(np.linalg.norm(lado, axis=1, keepdims=True), 1e-9)
    if grosor:
        filas = [p + lado * ancho / 2 - n * 0.002, p + lado * ancho / 2 * 0.86 + n * grosor,
                 p - lado * ancho / 2 * 0.86 + n * grosor, p - lado * ancho / 2 - n * 0.002]
    else:
        filas = [p + lado * ancho / 2 + n * realce, p - lado * ancho / 2 + n * realce]
    vertices = np.concatenate(filas)
    caras = []
    for k in range(len(filas) - 1):
        for i in range(total if cerrada else total - 1):
            j = (i + 1) % total
            caras.append((k * total + i, k * total + j, (k + 1) * total + j, (k + 1) * total + i))
    obj = lib.mesh_object(nombre, vertices.tolist(), caras, material, recalc=False, sharp=50)
    _orientar(obj, n.mean(axis=0) if not cerrada else None, campo)
    return obj


def parche(nombre, campo, esquina, eje_u, eje_v, direccion, material, nu=24, nv=4, realce=0.001, contorno=None):
    """Rejilla de nu x nv pegada a la superficie: franjas y placas pintadas."""
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
    origen, eu, ev = (np.asarray(a, dtype=float) for a in (esquina, eje_u, eje_v))
    if contorno:
        puntos = np.array([contorno(a, b) for a, b in zip(u.ravel(), v.ravel())], dtype=float)
    else:
        puntos = origen + u.ravel()[:, None] * eu + v.ravel()[:, None] * ev
    p, n = proyectar(campo, puntos, direccion)
    p = p + n * realce
    caras = []
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            caras.append((a, a + 1, a + nv + 2, a + nv + 1))
    obj = lib.mesh_object(nombre, p.tolist(), caras, material, recalc=False)
    _orientar(obj, None, campo)
    obj.data.normals_split_custom_set_from_vertices(n.tolist())
    return obj


def pegar(obj, campo, direccion, realce=0.0008):
    """Proyecta los vértices de un objeto plano (un rótulo) sobre la superficie."""
    me = obj.data
    puntos = np.array([v.co[:] for v in me.vertices], dtype=float)
    p, n = proyectar(campo, puntos, direccion)
    for vertice, co in zip(me.vertices, p + n * realce):
        vertice.co = co
    me.update()
    return obj


def _orientar(obj, normal, campo):
    """Asegura que las caras miren hacia fuera de la superficie."""
    me = obj.data
    if not len(me.polygons):
        return
    centros = np.array([c.center[:] for c in me.polygons], dtype=F)
    caras = np.array([c.normal[:] for c in me.polygons], dtype=float)
    normales, _ = _gradiente(campo, centros)
    if (caras * normales).sum() < 0:
        me.flip_normals()


def rectangulo_redondo(x0, x1, z0, z1, radio, pasos=6):
    """Contorno 2D antihorario de un rectángulo de esquinas redondas."""
    radio = min(radio, (x1 - x0) / 2, (z1 - z0) / 2)
    puntos = []
    for cx, cz, a0 in ((x1 - radio, z0 + radio, -90), (x1 - radio, z1 - radio, 0),
                       (x0 + radio, z1 - radio, 90), (x0 + radio, z0 + radio, 180)):
        for i in range(pasos + 1):
            a = math.radians(a0 + 90 * i / pasos)
            puntos.append((cx + radio * math.cos(a), cz + radio * math.sin(a)))
    return puntos


def redondear(puntos, radio, pasos=5):
    """Redondea las esquinas de un polígono 2D. `radio` puede ser una lista por vértice."""
    total = len(puntos)
    radios = radio if isinstance(radio, (list, tuple)) else [radio] * total
    salida = []
    for i, (px, py) in enumerate(puntos):
        a, b, c = Vector(puntos[i - 1]), Vector((px, py)), Vector(puntos[(i + 1) % total])
        u, v = (a - b), (c - b)
        lu, lv = u.length, v.length
        u.normalize()
        v.normalize()
        angulo = math.acos(max(-1, min(1, u.dot(v))))
        corte = min(radios[i] / max(math.tan(angulo / 2), 1e-3), lu * 0.48, lv * 0.48)
        p0, p1 = b + u * corte, b + v * corte
        for k in range(pasos + 1):
            t = k / pasos
            q = p0 * (1 - t) ** 2 + b * (2 * t * (1 - t)) + p1 * t ** 2
            salida.append((q.x, q.y))
    return salida


def densificar(puntos, paso, cerrada=True):
    """Añade puntos a lo largo de una poligonal para que siga una superficie curva."""
    salida = []
    total = len(puntos)
    for i in range(total if cerrada else total - 1):
        a, b = np.asarray(puntos[i], float), np.asarray(puntos[(i + 1) % total], float)
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / paso)))
        salida += [tuple(a + (b - a) * k / n) for k in range(n)]
    if not cerrada:
        salida.append(tuple(np.asarray(puntos[-1], float)))
    return salida
