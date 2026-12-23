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


def render(path, direction=(-0.55, -1.0, 0.32), size=(1200, 1200), samples=96, lens=85,
           margin=1.16, floor=True, background=(1.0, 1.0, 1.0), transparent=False):
    """Fotografía de estudio del contenido de la escena sobre un fondo liso."""
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    low, high = bounds()
    center = (low + high) / 2
    radius = (high - low).length / 2

    camera_data = bpy.data.cameras.new("camara")
    camera_data.lens = lens
    camera_data.sensor_width = 36
    camera = bpy.data.objects.new("camara", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    aspect = size[0] / size[1]
    field = 2 * math.atan(18 / lens) * min(1.0, aspect)
    distance = radius * margin / math.sin(field / 2)
    camera.location = center + Vector(direction).normalized() * distance
    camera_data.clip_end = distance * 4
    _look_at(camera, center)

    span = radius * 2
    _area_light("principal", center + Vector((-1.1, -1.6, 1.5)) * span, center, 95 * span * span, span * 1.6)
    _area_light("relleno", center + Vector((1.7, -1.0, 0.5)) * span, center, 32 * span * span, span * 2.2,
                (0.92, 0.96, 1.0))
    _area_light("contra", center + Vector((0.6, 1.6, 1.3)) * span, center, 60 * span * span, span * 1.4)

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
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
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
