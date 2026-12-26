"""Render scenes to renders/scene_NN.mp4. Usage: Blender -b hanged_man.blend --python render_all.py -- [S01 S02 ...]"""
import bpy, sys
names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for sc in sorted(bpy.data.scenes, key=lambda s: s.name):
    if not names or sc.name in names:
        bpy.ops.render.render(animation=True, scene=sc.name); print("RENDERED", sc.name, sc.render.filepath, flush=True)
