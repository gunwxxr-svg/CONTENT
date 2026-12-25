---
name: blender-camera-cinematics
description: Cinematic camera animation rigs for Blender 5.3 reels and product showcases - slow-zoom, dolly-rotate, crane-shot, turntable, dynamic-full-loop (speed-ramped), and perfect-loop (360 seamless). Use for animated camera shots, push-ins, reveals, or looping reels.
license: MIT
metadata:
  author: video-studio-pro-upgrade
  adapted_from: kevinbadi/blender-skills + EL4CTEO/blender-skills
  version: "1.0.0"
---

# Blender Camera Cinematics (5.3)

Reusable, deterministic camera animation rigs built with `TRACK_TO` targets and Blender 5.x channelbag fcurve controls. All renders save inside the active project (`projects/<slug>/renders/`), never to Desktop.

## Available Camera Rigs

| Rig | Best For | Motion Feel | Key Interpolation |
|---|---|---|---|
| `slow-zoom` | Hero detail / alley push-in | Dolly forward + subtle focal compression (35 -> 65 mm) | `BEZIER` (smooth ease) |
| `dolly-rotate` | Dynamic product/prop reveal | Moves forward + orbits `60-90 deg` simultaneously | `BEZIER` |
| `crane-shot` | Dramatic reveal | Starts low (`-0.2 m`), rises & pulls back | `BEZIER` |
| `turntable` | Classic 360 showcase | Orbits `EMPTY` pivot `0 -> 360 deg` | `LINEAR` or `BEZIER` |
| `perfect-loop` | Infinite loop / web / reel | Orbits `0 -> 360 deg` keyframed at `N + 1` | `LINEAR` (mandatory) |
| `dynamic-full-loop` | Multi-angle marketing loop | Speed-ramped Z orbit + X tilt (slow linger + fast whip) | `BEZIER` (`AUTO`) |

## Core Rig Builder (Blender 5.3 Safe)

Always build via `bpy.data` + `TRACK_TO` constraint (works headless and via MCP):

```python
import bpy, math

def build_tracked_cam(name, cam_loc, target_loc, lens=35.0, col_name="CAM_Rig"):
    col = bpy.data.collections.get(col_name) or bpy.data.collections.new(col_name)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    tgt_data = None
    tgt = bpy.data.objects.new(f"{name}_Target", tgt_data)
    tgt.empty_display_type = "PLAIN_AXES"
    tgt.location = target_loc
    col.objects.link(tgt)

    cam_data = bpy.data.cameras.new(f"{name}_Data")
    cam_data.lens = lens
    cam_data.sensor_fit = "AUTO"  # For 9:16 portrait reels, verify horizontal framing with look/preview
    cam = bpy.data.objects.new(name, cam_data)
    cam.location = cam_loc
    col.objects.link(cam)

    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = tgt
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    bpy.context.scene.camera = cam
    return cam, tgt
```

## Blender 5.x FCurve Helper (Channelbags!)

In Blender 5.0+, `action.fcurves` was replaced by `action.layers[0].strips[0].channelbags`:

```python
def set_action_interpolation(obj, interp="BEZIER", easing="AUTO"):
    if not obj.animation_data or not obj.animation_data.action:
        return
    action = obj.animation_data.action
    for layer in action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = interp
                        if interp == "BEZIER":
                            kp.easing = easing
```

## Rig Recipes

### 1. Alley / Scene Push-In (`slow-zoom`)
- Start wide (`lens=28-35 mm`), push forward smoothly (`BEZIER`), optionally tighten lens (`35 -> 50 mm`) and lower camera height slightly for dramatic immersion.
- Keep vertical lines straight for architecture/alleys: keep camera & target Z close or use `cam.data.shift_y` instead of steep upward pitch.

### 2. `dolly-rotate` & `crane-shot`
- Parent `cam` to `tgt` (`cam.parent = tgt`) when orbiting around `tgt`, or animate `cam.location` + `tgt.location` independently for linear crane/dolly moves.
- Always call `bpy.context.view_layer.update()` after parenting or changing constraints.

### 3. `perfect-loop` (Seamless 360)
- Render frames `1 .. TOTAL_FRAMES`.
- Keyframe `tgt.rotation_euler[2] = 0` at `frame=1`, and `math.radians(360)` at `frame=TOTAL_FRAMES + 1` (one frame past end!).
- Set `LINEAR` interpolation via `set_action_interpolation(tgt, interp="LINEAR")` — `BEZIER` stutters at the seam.
- Keep distance, height, and lens completely static.

### 4. `dynamic-full-loop` (Speed Ramp)
- Cluster keyframes tightly for slow-motion hero lingering (`10 deg` over `30` frames), and space them sharply for whip transitions (`80 deg` over `15` frames).
- Combine Z orbit (`0 -> 360`) with subtle X tilt (`0 -> +15 -> -45 -> 0`) using `BEZIER`.

## Reel Aspect Ratio & Output Rules
- **Reels / Shorts (9:16):** `1080 x 1920`, `24` or `30 fps`, tighten `clip_start` / `clip_end` (`0.1` to `500.0` m) around scene bounds.
- **Render Frames First:** Render PNG sequence to `projects/<slug>/renders/<shot>/####.png` using `blender-rendering/scripts/render_batch.py`, then encode with `ffmpeg` (`-c:v libx264 -pix_fmt yuv420p`) or `blender-video-editing/scripts/vse_edit.py`.
- **Visual Check:** Inspect start, mid, and end frames via `read_file` before final encoding.
