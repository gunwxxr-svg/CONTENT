# Custom Per-Scene Backgrounds (`custom_bgs/`)

> **Hardtorelate Rule:** Every new scene gets its own **freshly painted custom background** matching the exact story mood & location — don't lazily recycle unrelated sets!

## 7 Mandatory Background Rules (from `studio/references/backgrounds.md`)
1. Flat fill + one hard-edged darker side; thin dark outline (`2–4 px`, thinner than characters).
2. One big light shape: diagonal spotlight, window beam, fire, or lamp glow.
3. Hand-made marks: slanted tick strokes (`ticks`), brick hints, faint stains, speckle.
4. Slightly crooked perspective; floor lines vanish toward a center point.
5. **At least 3 story props** that tell where we are + contact shadows.
6. Depth in layers: low-contrast far layer, middle set, dark foreground framing (`front`).
7. Paper grain over everything (`compose`).

## How To Add A New Background (Zero Changes To Core `bg.py`!)

Create `custom_bgs/<scene_name>.py` exporting `register(SCENES)`:

```python
import bg

def my_tea_stall(t, o):
    back = bg.sky("#a8e4f5", "#e8f6ff")
    # ... draw stall, kettle steam (moving on t!), bench, signage ...
    front = ""
    return back, front

def register(SCENES):
    SCENES["my_tea_stall"] = my_tea_stall
```

`scripts/render_episode.py` automatically loads every `*.py` file in `custom_bgs/`!
Preview any background alone before rendering an episode using the GitHub Actions `htr-render.yml` workflow (`mode: bg_preview`, `bg_names: my_tea_stall`).
