"""Utilidades de modelado para los modelos 3D de Radiadores Clau.

Se ejecuta con Blender como módulo de Python (`pip install bpy`). Convenciones:
X es el ancho, -Y es el frente, Z es la altura y las unidades son metros. Al
exportar a glTF el frente queda en +Z y la altura en +Y.
"""

import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

FUENTE = next((ruta for ruta in (
    "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
) if os.path.exists(ruta)), None)

_MATERIALS = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATERIALS.clear()


def material(name, color, metallic=0.0, roughness=0.5, emission=None, strength=1.0,
             coat=0.0, alpha=1.0):
    """Principled BSDF con los parámetros que glTF conserva."""
    if name in _MATERIALS:
        return _MATERIALS[name]
    mat = bpy.data.materials.new(name)
    bsdf = next(n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    rgba = (*color, 1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.surface_render_method = "BLENDED"
    mat.diffuse_color = rgba
    mat.metallic = metallic
    mat.roughness = roughness
    mat.use_backface_culling = True
    _MATERIALS[name] = mat
    return mat


def image_from_pixels(name, width, height, rgba_rows, colorspace="sRGB"):
    """Crea una imagen empaquetada a partir de filas RGBA en 0..1 (fila 0 abajo)."""
    image = bpy.data.images.new(name, width=width, height=height, alpha=True)
    image.colorspace_settings.name = colorspace
    flat = [channel for row in rgba_rows for pixel in row for channel in pixel]
    image.pixels.foreach_set(flat)
    image.pack()
    return image


def textured_material(name, base_image, normal_image=None, metallic=0.0, roughness=0.5,
                      normal_strength=1.0):
    mat = material(name, (1.0, 1.0, 1.0), metallic, roughness)
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    base = tree.nodes.new("ShaderNodeTexImage")
    base.image = base_image
    tree.links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
    if normal_image:
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = normal_image
        bump = tree.nodes.new("ShaderNodeNormalMap")
        bump.inputs["Strength"].default_value = normal_strength
        tree.links.new(tex.outputs["Color"], bump.inputs["Color"])
        tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mesh_object(name, verts, faces, mat=None, bevel=0.0, segments=2, sharp=35.0,
                recalc=True, cutters=()):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
    mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if mat:
        mesh.materials.append(mat)
    for cutter in cutters:
        cut = obj.modifiers.new("Corte", "BOOLEAN")
        cut.operation = "DIFFERENCE"
        cut.solver = "EXACT"
        cut.object = cutter
    if bevel > 0:
        mod = obj.modifiers.new("Bisel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(30)
        mod.harden_normals = False
        weighted = obj.modifiers.new("Normales", "WEIGHTED_NORMAL")
        weighted.keep_sharp = True
    else:
        mesh.set_sharp_from_angle(angle=math.radians(sharp))
    return obj


def box(name, size, loc, mat=None, bevel=0.0, segments=2):
    sx, sy, sz = (s / 2 for s in size)
    cx, cy, cz = loc
    verts = [(cx + dx * sx, cy + dy * sy, cz + dz * sz)
             for dz in (-1, 1) for dy in (-1, 1) for dx in (-1, 1)]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return mesh_object(name, verts, faces, mat, bevel, segments)


def _axis_frame(axis):
    axis = Vector(axis).normalized()
    helper = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(helper).normalized()
    v = axis.cross(u).normalized()
    return axis, u, v


def lathe(name, profile, loc=(0, 0, 0), axis=(1, 0, 0), mat=None, segments=28,
          sharp=35.0, arc=None):
    """Cuerpo de revolución. `profile` es una lista de (radio, posición en el eje)."""
    axis, u, v = _axis_frame(axis)
    origin = Vector(loc)
    start, sweep = arc if arc else (0.0, math.tau)
    closed = arc is None
    rings = segments if closed else segments + 1
    verts, faces, index = [], [], []
    for radius, along in profile:
        if radius <= 1e-9:
            index.append([len(verts)] * rings)
            verts.append(origin + axis * along)
            continue
        ring = []
        for step in range(rings):
            angle = start + sweep * step / segments
            ring.append(len(verts))
            verts.append(origin + axis * along + (u * math.cos(angle) + v * math.sin(angle)) * radius)
        index.append(ring)
    if not closed and profile[0] == profile[-1]:
        outline = index[:-1]
        faces.append([ring[0] for ring in outline])
        faces.append([ring[-1] for ring in outline])
    for a, b in zip(index, index[1:]):
        for step in range(segments):
            nxt = (step + 1) % rings if closed else step + 1
            quad = [a[step], a[nxt], b[nxt], b[step]]
            unique = []
            for vertex in quad:
                if vertex not in unique:
                    unique.append(vertex)
            if len(unique) >= 3:
                faces.append(unique)
    return mesh_object(name, verts, faces, mat, sharp=sharp)


def cylinder(name, radius, length, loc, axis=(1, 0, 0), mat=None, segments=24, chamfer=0.0):
    """Cilindro macizo centrado en `loc` a lo largo de `axis`."""
    half = length / 2
    c = min(chamfer, radius * 0.5, half)
    profile = [(0, -half)]
    if c:
        profile += [(radius - c, -half), (radius, -half + c), (radius, half - c), (radius - c, half)]
    else:
        profile += [(radius, -half), (radius, half)]
    profile.append((0, half))
    return lathe(name, profile, loc, axis, mat, segments)


def tube(name, outer, inner, length, loc, axis=(1, 0, 0), mat=None, segments=24):
    half = length / 2
    profile = [(inner, -half), (outer, -half), (outer, half), (inner, half), (inner, -half)]
    return lathe(name, profile, loc, axis, mat, segments)


def extrude(name, ring, vector, mat=None, bevel=0.0, segments=2, cutters=()):
    """Prisma: polígono 3D cerrado desplazado por `vector`."""
    vector = Vector(vector)
    count = len(ring)
    verts = [Vector(p) for p in ring] + [Vector(p) + vector for p in ring]
    faces = [list(range(count)), list(range(count, 2 * count))]
    faces += [(i, (i + 1) % count, count + (i + 1) % count, count + i) for i in range(count)]
    return mesh_object(name, verts, faces, mat, bevel, segments, cutters=cutters)


def prism_x(name, profile_yz, x0, x1, mat=None, bevel=0.0, segments=2, cutters=()):
    """Perfil lateral (y, z) extruido a lo ancho."""
    return extrude(name, [(x0, y, z) for y, z in profile_yz], (x1 - x0, 0, 0), mat, bevel, segments,
                   cutters)


def prism_y(name, profile_xz, y0, y1, mat=None, bevel=0.0, segments=2):
    return extrude(name, [(x, y0, z) for x, z in profile_xz], (0, y1 - y0, 0), mat, bevel, segments)


def prism_z(name, profile_xy, z0, z1, mat=None, bevel=0.0, segments=2):
    return extrude(name, [(x, y, z0) for x, y in profile_xy], (0, 0, z1 - z0), mat, bevel, segments)


def rounded_section(half_width, z0, z1, top=0.1, bottom=0.05, steps=5, taper=0.0, belt=None,
                    center=0.0):
    """Sección transversal (x, z) en rectángulo redondeado; `taper` estrecha el techo."""
    top = min(top, half_width, (z1 - z0) / 2)
    bottom = min(bottom, half_width, (z1 - z0) / 2)
    corners = [
        (-half_width + bottom, z0 + bottom, bottom, math.pi, 1.5 * math.pi),
        (half_width - bottom, z0 + bottom, bottom, 1.5 * math.pi, math.tau),
        (half_width - top, z1 - top, top, 0.0, 0.5 * math.pi),
        (-half_width + top, z1 - top, top, 0.5 * math.pi, math.pi),
    ]
    belt = z0 + (z1 - z0) * 0.45 if belt is None else belt
    points = []
    for cx, cz, radius, a0, a1 in corners:
        for step in range(steps + 1):
            angle = a0 + (a1 - a0) * step / steps
            x, z = cx + radius * math.cos(angle), cz + radius * math.sin(angle)
            if taper and z > belt:
                x *= 1 - taper * (z - belt) / (z1 - belt)
            points.append((x + center, z))
    return points


def loft(name, sections, mat=None, bevel=0.0, segments=2, caps=True, sharp=35.0):
    """Une secciones (y, [(x, z), ...]) con el mismo número de puntos."""
    count = len(sections[0][1])
    verts, faces = [], []
    for y, ring in sections:
        verts += [(x, y, z) for x, z in ring]
    for index in range(len(sections) - 1):
        a, b = index * count, (index + 1) * count
        faces += [(a + i, a + (i + 1) % count, b + (i + 1) % count, b + i) for i in range(count)]
    if caps:
        faces.append(list(range(count)))
        last = (len(sections) - 1) * count
        faces.append(list(range(last, last + count)))
    return mesh_object(name, verts, faces, mat, bevel, segments, sharp)


def panel(name, corners, mat, outward, thickness=0.0):
    """Lámina plana (vidrio, faro, placa). `outward` orienta la cara visible."""
    points = [Vector(p) for p in corners]
    normal = (points[1] - points[0]).cross(points[2] - points[0])
    outward = Vector(outward)
    if normal.dot(outward) < 0:
        points.reverse()
        normal = -normal
    if thickness:
        normal.normalize()
        return extrude(name, [p - normal * thickness for p in points], normal * thickness, mat)
    return mesh_object(name, points, [list(range(len(points)))], mat, recalc=False)


def text(name, body, size, loc, mat, facing="+x", depth=0.0, font_path=None, align="CENTER"):
    """Rótulo legible desde fuera sobre la cara que mira hacia `facing`."""
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    curve.size = size
    curve.extrude = depth
    curve.align_x = align
    curve.align_y = "CENTER"
    curve.resolution_u = 3
    if font_path:
        curve.font = bpy.data.fonts.load(font_path, check_existing=True)
    source = bpy.data.objects.new(name + "_curva", curve)
    bpy.context.scene.collection.objects.link(source)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(source.evaluated_get(depsgraph), depsgraph=depsgraph)
    bpy.data.objects.remove(source)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.clear()
    mesh.materials.append(mat)
    rotations = {
        "+x": (math.pi / 2, 0, math.pi / 2),
        "-x": (math.pi / 2, 0, -math.pi / 2),
        "+y": (math.pi / 2, 0, math.pi),
        "-y": (math.pi / 2, 0, 0),
    }
    obj.rotation_euler = rotations[facing]
    obj.location = loc
    bpy.context.view_layer.update()
    mesh.transform(obj.matrix_world)
    obj.matrix_world.identity()
    mesh.shade_flat()
    return obj


def apply_modifiers(obj):
    if not obj.modifiers:
        return obj
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph),
                                           preserve_all_data_layers=True, depsgraph=depsgraph)
    old = obj.data
    obj.modifiers.clear()
    obj.data = mesh
    bpy.data.meshes.remove(old)
    return obj


def join(name, objects, origin=None):
    """Fusiona objetos en una sola malla multimaterial y fija su origen."""
    objects = [apply_modifiers(o) for o in objects if o is not None]
    target = objects[0]
    if len(objects) > 1:
        with bpy.context.temp_override(active_object=target, object=target,
                                       selected_objects=objects,
                                       selected_editable_objects=objects):
            bpy.ops.object.join()
    target.name = name
    target.data.name = name
    if origin is not None:
        shift = Vector(origin)
        target.data.transform(Matrix.Translation(-shift))
        target.location = shift
    return target


def mirror_x(obj, name=None):
    """Copia reflejada respecto del plano YZ."""
    apply_modifiers(obj)
    mesh = obj.data.copy()
    for vertex in mesh.vertices:
        vertex.co.x = -vertex.co.x
    mesh.flip_normals()
    twin = bpy.data.objects.new(name or obj.name + "_esp", mesh)
    twin.location = (-obj.location.x, obj.location.y, obj.location.z)
    bpy.context.scene.collection.objects.link(twin)
    return twin


def remove(objects):
    for obj in objects:
        mesh = obj.data
        bpy.data.objects.remove(obj)
        if mesh and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def empty(name, loc):
    """Nodo vacío para marcar posiciones (faros, pilotos) en el glTF."""
    marker = bpy.data.objects.new(name, None)
    marker.location = loc
    bpy.context.scene.collection.objects.link(marker)
    return marker


def parent(children, name, loc=(0, 0, 0)):
    empty = bpy.data.objects.new(name, None)
    empty.location = loc
    bpy.context.scene.collection.objects.link(empty)
    for child in children:
        child.parent = empty
        child.location = Vector(child.location) - Vector(loc)
    return empty


def triangle_count():
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.evaluated_get(depsgraph).to_mesh()
        mesh.calc_loop_triangles()
        total += len(mesh.loop_triangles)
        obj.evaluated_get(depsgraph).to_mesh_clear()
    return total


def hornear_oclusion(objetos, muestras=24, alcance=0.9, suelo=None, piso=0.18, lisos=()):
    """Guarda en los vértices cuánta luz ambiente llega a cada rincón.

    glTF multiplica el color por ese valor, así que bajos, ranuras y pasos de rueda se
    oscurecen solos. `suelo` añade un plano temporal a esa altura mientras se calcula y
    `piso` es la luz mínima que conserva un rincón cerrado. Las chapas grandes tienen vértices
    solo en las esquinas y se oscurecerían enteras: sus materiales van en `lisos`.
    """
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = muestras
    mundo = scene.world or bpy.data.worlds.new("oclusion")
    scene.world = mundo
    mundo.light_settings.distance = alcance
    apoyo = box("suelo_oclusion", (60, 60, 0.01), (0, 0, suelo - 0.005)) if suelo is not None else None
    for obj in objetos:
        me = obj.data
        for previo in list(me.color_attributes):
            me.color_attributes.remove(previo)
        me.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="POINT")
        me.color_attributes.active_color_index = 0
        me.color_attributes.render_color_index = 0
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
        datos = me.color_attributes[0].data
        valores = [0.0] * (len(datos) * 4)
        datos.foreach_get("color", valores)
        for i in range(0, len(valores), 4):
            luz = piso + (1 - piso) * min(1.0, valores[i] * 1.12)
            valores[i] = valores[i + 1] = valores[i + 2] = luz
            valores[i + 3] = 1.0
        claros = {k for k, mat in enumerate(me.materials) if mat and mat.name in lisos}
        for cara in me.polygons:
            if cara.material_index in claros:
                for v in cara.vertices:
                    valores[v * 4:v * 4 + 3] = [max(0.94, valores[v * 4])] * 3
        datos.foreach_set("color", valores)
    if apoyo:
        remove([apoyo])


def quitar_uv_sin_textura():
    """Las coordenadas UV pesan en el GLB y solo sirven a las mallas con textura."""
    for obj in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        con_textura = any(n.type == "TEX_IMAGE" for r in obj.material_slots if r.material and r.material.use_nodes
                          for n in r.material.node_tree.nodes)
        if not con_textura:
            for capa in list(obj.data.uv_layers):
                obj.data.uv_layers.remove(capa)


def export_glb(path):
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_tangents=False,
        export_image_format="AUTO",
        export_vertex_color="ACTIVE",
    )
