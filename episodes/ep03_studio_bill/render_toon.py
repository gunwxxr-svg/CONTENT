#!/usr/bin/env python3
"""Render ExoticMxsic Ep03 (ZERO top text/pills! Fresh recording booth + blackout comedy + EXOTIC MXSIC endcard)."""
import json, math, os, subprocess, sys
sys.path.insert(0, os.path.abspath("scripts/toon"))
import kit
from playwright.sync_api import sync_playwright

W, H = 720, 1280

def caption_box(text):
    if not text: return ""
    return (
        f'<g><rect x="40" y="1095" width="640" height="76" rx="16" fill="rgba(12,16,26,0.88)" stroke="#ffeb5c" stroke-width="3"/>'
        f'<text x="360" y="1142" font-family="PoppinsCustom, BangersCustom, sans-serif" font-weight="bold" font-size="25" '
        f'text-anchor="middle" fill="#ffffff">{text}</text></g>'
    )

FONT_CSS = ""
def get_font_css():
    global FONT_CSS
    if not FONT_CSS:
        import base64
        def b64(p): return base64.b64encode(open(p, "rb").read()).decode("ascii")
        b_b64 = b64(os.path.abspath("scripts/fonts/Bangers-Regular.ttf"))
        p_b64 = b64(os.path.abspath("scripts/fonts/Poppins-ExtraBold.ttf"))
        a_b64 = b64(os.path.abspath("scripts/fonts/Anton-Regular.ttf"))
        FONT_CSS = (
            f'<style>'
            f'@font-face{{font-family:"BangersCustom";src:url(data:font/ttf;base64,{b_b64});}}'
            f'@font-face{{font-family:"PoppinsCustom";src:url(data:font/ttf;base64,{p_b64});}}'
            f'@font-face{{font-family:"AntonCustom";src:url(data:font/ttf;base64,{a_b64});}}'
            f'</style>'
        )
    return FONT_CSS

def booth_bg(dark=False, pulse=0.0):
    wall = "#0c0f1a" if dark else "#1b243b"
    glass = "#080b12" if dark else "#121a2e"
    s = f'<rect width="{W}" height="{H}" fill="{wall}"/>'
    s += f'<rect x="75" y="170" width="570" height="440" rx="22" fill="{glass}" stroke="#3e4f78" stroke-width="6"/>'
    if not dark:
        s += f'<circle cx="360" cy="245" r="{75 + pulse*22:.0f}" fill="#ff3e6c" opacity="0.22"/>'
        s += '<rect x="275" y="210" width="170" height="48" rx="10" fill="#d9264e"/><text x="360" y="242" font-family="AntonCustom, sans-serif" font-size="26" text-anchor="middle" fill="#ffffff">ON AIR</text>'
    else:
        s += '<polygon points="210,1280 510,1280 410,480 310,480" fill="#fff7cc" opacity="0.16"/>'
        s += '<rect x="170" y="230" width="380" height="105" rx="16" fill="#2b0f18" stroke="#ff3e6c" stroke-width="4"/><text x="360" y="294" font-family="AntonCustom, sans-serif" font-size="42" text-anchor="middle" fill="#ff5470">POWER CUT! 0W</text>'
    s += '<rect x="352" y="540" width="16" height="440" fill="#4b556b"/><ellipse cx="360" cy="540" rx="34" ry="44" fill="#9ea8bf" stroke="#111" stroke-width="4"/>'
    return s

def render_scene(t, meta):
    lines = meta["lines"]
    beat = lines[-1]
    for ln in lines:
        if t < ln["end"]:
            beat = ln; break
    bid = beat["id"]
    cap = beat["caption"] if t <= beat["vo_end"] + 0.1 else ""
    ts = math.floor(t * 12.0) / 12.0
    pulse = abs(math.sin(ts * 10.0))

    CRIMSON_JKT = {"shirt": "#b3243e", "trim": "#ffd24d", "pants": "#1d2230"}
    COBALT_VEST = {"shirt": "#1c528c", "pants": "#2a2d38"}
    EMERALD_TEE = {"shirt": "#157a5c", "pants": "#1a1e28", "deco": "zip", "trim": "#5cffd6"}

    if bid == "b0":
        bg = booth_bg(False, pulse)
        body = kit.figure("karan", 360, 965, 1.05, "talk", ts, style=CRIMSON_JKT, p={"expr": "smug", "look": 0.15})
    elif bid == "b1":
        bg = booth_bg(False, pulse)
        body = (
            kit.figure("karan", 200, 965, 0.90, "idle", ts, style=CRIMSON_JKT, p={"expr": "surprised", "look": 0.6})
            + kit.figure("gurinder", 510, 980, 1.05, "talk", ts, style=COBALT_VEST, p={"expr": "angry", "turn": -0.4, "look": -0.4})
        )
    elif bid == "b2":
        bg = '<rect width="720" height="1280" fill="#13162b"/>'
        sc = 1.0 + 0.08 * pulse
        bg += f'<circle cx="360" cy="640" r="{220*sc:.0f}" fill="#ff3e6c" opacity="0.22"/><circle cx="360" cy="640" r="{145*sc:.0f}" fill="#4cd8ff" opacity="0.24"/>'
        body = kit.figure("karan", 360, 980, 1.10, "dance", ts, style=CRIMSON_JKT, p={"expr": "happy", "look": 0.0})
    elif bid == "b3":
        bg = booth_bg(True, 0.0)
        body = kit.figure("karan", 360, 975, 1.08, "idle", ts, style=CRIMSON_JKT, p={"expr": "surprised", "look": -0.3})
    elif bid == "b4":
        bg = booth_bg(True, 0.0)
        body = (
            kit.figure("karan", 215, 975, 0.92, "idle", ts, style=CRIMSON_JKT, p={"expr": "sad", "look": 0.5})
            + kit.figure("ikky", 505, 985, 1.02, "talk", ts, style=EMERALD_TEE, p={"expr": "smug", "turn": -0.45, "look": -0.5})
        )
    else:
        bg = '<rect width="720" height="1280" fill="#121826"/>'
        body = (
            '<circle cx="360" cy="480" r="105" fill="#ff3e6c" stroke="#111" stroke-width="6"/><circle cx="360" cy="480" r="34" fill="#121826"/>'
            '<text x="360" y="685" font-family="AntonCustom, sans-serif" font-size="68" text-anchor="middle" fill="#ffffff" stroke="#ff3e6c" stroke-width="3">EXOTIC MXSIC</text>'
            + kit.figure("karan", 255, 1020, 0.72, "talk", ts, style=CRIMSON_JKT, p={"expr": "happy"})
            + kit.figure("ikky", 465, 1020, 0.72, "talk", ts, style=EMERALD_TEE, p={"expr": "smug"})
        )
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{get_font_css()}{bg}{body}{caption_box(cap)}</svg>'

def main():
    meta = json.load(open("build_audio/audio_meta.json"))
    dur = float(meta["duration"])
    fps = 30
    total = int(round(dur * fps))
    os.makedirs("final/qc", exist_ok=True)
    raw_mp4, out_mp4 = "final/toon_raw.mp4", "final/exoticmxsic_ep03_studio_bill_1080x1920.mp4"
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": W, "height": H})
        ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", raw_mp4], stdin=subprocess.PIPE)
        last = None
        for fi in range(total):
            if fi % 2 == 0 or last is None:
                pg.set_content(f"<body style='margin:0;overflow:hidden'>{render_scene(fi/fps, meta)}</body>")
                last = pg.screenshot()
            ff.stdin.write(last)
        ff.stdin.close()
        if ff.wait() != 0: raise SystemExit(1)
        br.close()
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", raw_mp4, "-i", "build_audio/master_audio.wav", "-vf", "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4])
    os.remove(raw_mp4)
    sfps = max(9.0 / max(dur, 1.0), 0.25)
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", out_mp4, "-vf", f"fps={sfps:.4f},scale=270:-1,tile=3x3:margin=4:padding=4:color=0x101828", "-frames:v", "1", "-q:v", "2", "final/qc/ep03_contact_sheet.jpg"])
    print("EXOTIC EP03 DONE ->", out_mp4)

if __name__ == "__main__":
    main()
