"""Headless Blender smoke test for GitHub Actions.

Creates a vertical (9:16) lit 3D scene and renders a single PNG to renders/smoke_test.png.
Usage: blender -b --python blender/smoke_test.py
"""
import math
import os
import bpy

OUT_DIR = os.path.abspath("renders")
os.makedirs(OUT_DIR, exist_ok=True)
OUT_FILE = os.path.join(OUT_DIR, "smoke_test.png")

print(f"Blender version: {bpy.app.version_string}", flush=True)

# Clean default scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Render settings (vertical short aspect ratio, fast CPU Cycles render)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = OUT_FILE

# Dark studio world
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.02, 0.03, 0.05, 1.0)
    bg.inputs[1].default_value = 0.6

# Floor plane
bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
floor = bpy.context.active_object
floor_mat = bpy.data.materials.new("FloorMat")
floor_mat.use_nodes = True
floor_bsdf = floor_mat.node_tree.nodes.get("Principled BSDF")
if floor_bsdf:
    floor_bsdf.inputs["Base Color"].default_value = (0.06, 0.07, 0.09, 1.0)
    floor_bsdf.inputs["Roughness"].default_value = 0.35
floor.data.materials.append(floor_mat)

# Hero cube rotated slightly
bpy.ops.mesh.primitive_cube_add(size=1.4, location=(0.0, 0.0, 0.7))
cube = bpy.context.active_object
cube.rotation_euler = (0.0, 0.0, math.radians(32.0))
bevel = cube.modifiers.new("Bevel", "BEVEL")
bevel.width = 0.08
bevel.segments = 3
cube_mat = bpy.data.materials.new("HeroMat")
cube_mat.use_nodes = True
cube_bsdf = cube_mat.node_tree.nodes.get("Principled BSDF")
if cube_bsdf:
    cube_bsdf.inputs["Base Color"].default_value = (0.95, 0.32, 0.14, 1.0)
    cube_bsdf.inputs["Metallic"].default_value = 0.25
    cube_bsdf.inputs["Roughness"].default_value = 0.28
cube.data.materials.append(cube_mat)

# 3-point area lighting
def add_area_light(name, loc, target, energy, size, color):
    light_data = bpy.data.lights.new(name=name, type="AREA")
    light_data.energy = energy
    light_data.size = size
    light_data.color = color
    light_obj = bpy.data.objects.new(name=name, object_data=light_data)
    scene.collection.objects.link(light_obj)
    light_obj.location = loc
    direction = (
        target[0] - loc[0],
        target[1] - loc[1],
        target[2] - loc[2],
    )
    from mathutils import Vector
    light_obj.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()

add_area_light("Key", (3.5, -3.5, 4.0), (0, 0, 0.7), 320.0, 2.5, (1.0, 0.92, 0.82))
add_area_light("Rim", (-3.5, 3.0, 3.2), (0, 0, 0.8), 260.0, 2.0, (0.35, 0.65, 1.0))

# Camera aiming at hero
cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 50.0
cam_obj = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam_obj)
cam_obj.location = (0.0, -5.2, 2.0)
from mathutils import Vector
cam_obj.rotation_euler = (Vector((0, 0, 0.75)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam_obj

# Render single frame
bpy.ops.render.render(write_still=True)
print(f"SMOKE_TEST_OK -> {OUT_FILE}", flush=True)
