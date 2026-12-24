"""Iluminación de estudio y render con Cycles para vistas previas y portadas."""

import math

import bpy
from mathutils import Vector


def _look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _area_light(name, location, target, power, size, color=(1.0, 1.0, 1.0)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.size = size
    data.color = color
    light = bpy.data.objects.new(name, data)
    light.location = location
    bpy.context.scene.collection.objects.link(light)
    _look_at(light, target)
    return light


def bounds():
    low, high = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            point = obj.matrix_world @ Vector(corner)
            low = Vector(map(min, low, point))
            high = Vector(map(max, high, point))
    return low, high


def _encuadrar(camera, piezas, center, margin):
    """Acerca la cámara hasta que las piezas llenan el cuadro y deja `margin` de aire."""
    bpy.context.view_layer.update()
    esquinas = [valor for obj in piezas for corner in obj.bound_box for valor in obj.matrix_world @ Vector(corner)]
    ajustada, _ = camera.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), esquinas)
    ajustada = Vector(ajustada)
    hacia_delante = camera.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
    profundidad = (center - ajustada).dot(hacia_delante)
    camera.location = ajustada - hacia_delante * profundidad * (margin - 1)


def render(path, direction=(-0.55, -1.0, 0.32), size=(1200, 1200), samples=96, lens=85,
           margin=1.16, floor=True, background=(1.0, 1.0, 1.0), transparent=False, ortho=False, rapido=False):
    """Fotografía de estudio del contenido de la escena sobre un fondo liso.

    `margin` es el aire alrededor de la pieza: con 1 toca los bordes del cuadro.
    Con `ortho` la cámara no tiene perspectiva y devuelve cómo pasar de metros a
    píxeles, para poder acotar la imagen (pensado para una vista frontal cuadrada).
    `rapido` deja de muestrear antes las zonas que ya están limpias (para tandas largas).
    """
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    piezas = [obj for obj in scene.objects if obj.type == "MESH"]
    low, high = bounds()
    center = (low + high) / 2
    radius = (high - low).length / 2

    scene.render.resolution_x, scene.render.resolution_y = size  # el encuadre depende del formato
    scene.render.resolution_percentage = 100
    camera_data = bpy.data.cameras.new("camara")
    camera_data.lens = lens
    camera_data.sensor_width = 36
    camera = bpy.data.objects.new("camara", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    aspect = size[0] / size[1]
    field = 2 * math.atan(18 / lens) * min(1.0, aspect)
    distance = radius * margin / math.sin(field / 2)
    escala = None
    if ortho:
        extent = high - low
        escala = max(extent.x, extent.z) * margin
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = escala
        distance = radius * 6
    camera.location = center + Vector(direction).normalized() * distance
    camera_data.clip_end = distance * 4
    _look_at(camera, center)
    if not ortho:
        _encuadrar(camera, piezas, center, margin)

    span = radius * 2
    _area_light("principal", center + Vector((-1.1, -1.6, 1.5)) * span, center, 95 * span * span, span * 1.6)
    relleno = _area_light("relleno", center + Vector((1.7, -1.0, 0.5)) * span, center, 32 * span * span,
                          span * 2.2, (0.92, 0.96, 1.0))
    contra = _area_light("contra", center + Vector((0.6, 1.6, 1.3)) * span, center, 60 * span * span, span * 1.4)
    # Solo la luz principal alumbra el suelo: así la pieza deja una única sombra, corta y suave,
    # en vez de la sombra larga hacia la cámara que proyectaría el contraluz.
    iluminadas = bpy.data.collections.new("iluminadas")
    for obj in piezas:
        iluminadas.objects.link(obj)
    for luz in (relleno, contra):
        luz.light_linking.receiver_collection = iluminadas

    world = bpy.data.worlds.new("estudio")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (*background, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.22

    if floor:
        mesh = bpy.data.meshes.new("suelo")
        extent = span * 30
        mesh.from_pydata([(-extent, -extent, low.z), (extent, -extent, low.z), (extent, extent, low.z),
                          (-extent, extent, low.z)], [], [(0, 1, 2, 3)])
        ground = bpy.data.objects.new("suelo", mesh)
        scene.collection.objects.link(ground)
        ground.is_shadow_catcher = True

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    if rapido:
        scene.cycles.max_bounces = 4
        scene.cycles.adaptive_threshold = 0.06
        scene.cycles.adaptive_min_samples = 6
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)

    if not transparent:
        from PIL import Image

        image = Image.open(path).convert("RGBA")
        canvas = Image.new("RGBA", image.size, tuple(round(c * 255) for c in background) + (255,))
        canvas.alpha_composite(image)
        canvas.convert("RGB").save(path)
    if ortho:
        pixeles = size[0] / escala
        return {"centro": (center.x, center.z), "pixeles_por_metro": pixeles, "bajo": (low.x, low.z),
                "alto": (high.x, high.z)}
    return None
