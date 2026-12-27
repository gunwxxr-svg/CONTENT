# Mixamo Free Documentary Host Animations Checklist

*(Mixamo requires Adobe login, so download these manually once with your free Adobe account and drop them into `animations/mixamo_fbx/`.)*

## Upload Your Character
1. Open [mixamo.com](https://www.mixamo.com) → **Upload Character**
2. Upload **`relatefiles_host_mixamo.fbx`** (from GitHub Actions Run `51971906356` artifact `relatefiles-character-51971906356`)
3. Confirm auto-rig markers (Chin, Wrists, Elbows, Knees, Groin) → **Next**

## Export Settings (For Every Clip)
- **Format:** `FBX Binary (.fbx)`
- **Skin:** `Without Skin`
- **Frames per Second:** `30`
- **Keyframe Reduction:** `None`

## Top Priority Clips to Download
### Sitting / Podcast Host Core
- `Sitting Talking` (download 2–3 variations if shown)
- `Sitting Idle`
- `Sitting Disbelief`
- `Sitting Thumbs Up` / `Sitting Nod`
- `Sitting Rubbing Arm` / `Sitting Victory`

### Standing / Upper-Body Explaining (`--upper-body-only` locks legs seated!)
- `Talking` (all variations: Talking 1, Talking 2, Talking At Watercooler)
- `Arguing` / `Yelling` (dramatic documentary hooks)
- `Pointing` / `Pointing Forward` / `Pointing Gesture`
- `Shrugging` / `Dismissing Gesture`
- `Thinking` / `Look Away Gesture`
- `Hand Raising` / `Acknowledging` / `Weight Shift`
- `Standing Idle` / `Happy Hand Gesture` / `Telling A Secret`
- `Sarcastic Head Nod` / `Hard Head Nod` / `Annoyed Head Shake`

## How To Retarget Into Blender
```bash
blender -b studio/relatefiles_studio.blend --python scripts/retarget_mocap.py -- \
  --target-rig Host_Desk_Rig \
  --input animations/mixamo_fbx \
  --upper-body-only \
  --out out/relatefiles_studio_with_mixamo.blend
```
