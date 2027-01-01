#!/usr/bin/env python3
"""Render ExoticMxsic Ep02 using authentic scripts/toon/kit.py chibi code-drawn vector rigs!"""
import json, math, os, subprocess, sys
sys.path.insert(0, os.path.abspath("scripts/toon"))
import kit, karan_head, faces
from playwright.sync_api import sync_playwright

W, H = 720, 1280

def title_pill(text):
    return (
        f'<g><rect x="65" y="72" width="590" height="72" rx="18" fill="rgba(25,30,42,0.72)"/>'
        f'<text x="360" y="117" font-family="PoppinsCustom, BangersCustom, sans-serif" font-weight="bold" font-size="25" '
        f'text-anchor="middle" fill="#ffffff">{text}</text></g>'
    )

def caption_box(text):
    if not text: return ""
    return (
        f'<g><rect x="44" y="1088" width="632" height="74" rx="16" fill="rgba(14,18,28,0.84)" stroke="#ffffff" stroke-width="2.5"/>'
        f'<text x="360" y="1134" font-family="PoppinsCustom, BangersCustom, sans-serif" font-weight="bold" font-size="26" '
        f'text-anchor="middle" fill="#ffeb5c">{text}</text></g>'
    )

def speaker_eq(t, x=360, y=540, active=True):
    s = ""
    for i in range(9):
        bx = x - 144 + i * 36
        bh = 22 + abs(math.sin(t * 14 + i * 0.9)) * (95 if active else 25)
        s += f'<rect x="{bx}" y="{y - bh/2:.1f}" width="20" height="{bh:.1f}" rx="8" fill="#ff3e6c" opacity="0.28"/>'
    return s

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

def render_scene(t, meta):
    lines = meta["lines"]
    # Find active beat
    beat = lines[-1]
    for ln in lines:
        if t < ln["end"]:
            beat = ln; break
    bid = beat["id"]
    cap = beat["caption"] if t <= beat["vo_end"] + 0.1 else ""
    t_step = math.floor(t * 12.0) / 12.0  # stepped comic 12fps motion

    # Custom fresh outfits (never default palettes!)
    KARAN_HOODIE = {"shirt": "#9e233b", "pants": "#e2d9c8"}
    ARJAN_DENIM  = {"shirt": "#23487a", "trim": "#f2b705", "pants": "#384152"}
    KARAN_VIP    = {"shirt": "#f7f4ec", "pants": "#1b1f2b", "deco": "karan"}
    IKKY_TEAL    = {"shirt": "#14806e", "pants": "#1d2433", "deco": "zip", "trim": "#ffe45e"}
    SHUBH_FIRE   = {"shirt": "#e05226", "pants": "#20222b"}

    if bid == "b0":
        bg = f'<rect width="{W}" height="{H}" fill="#d9f6fd"/>' + speaker_eq(t_step, 360, 480)
        body = kit.figure("karan", 360, 960, 1.05, "sittalk", t_step, style=KARAN_HOODIE, p={"expr": "smug", "look": 0.25})
    elif bid == "b1":
        bg = f'<rect width="{W}" height="{H}" fill="#d9f6fd"/>'
        # Close-up split reaction
        body = (
            kit.figure("karan", 190, 965, 0.88, "idle", t_step, style=KARAN_HOODIE, p={"expr": "smug", "look": 0.7})
            + kit.figure("gurinder", 510, 990, 1.08, "talk", t_step, style=ARJAN_DENIM, p={"expr": "angry", "turn": -0.4, "look": -0.4})
        )
    elif bid == "b2":
        bg = f'<rect width="{W}" height="{H}" fill="#121629"/>'
        rot = math.sin(t * 8) * 3
        body = (
            f'<g transform="rotate({rot:.1f} 360 640)">'
            f'<rect x="70" y="510" width="580" height="250" rx="28" fill="#1e2545" stroke="#ff3e6c" stroke-width="6"/>'
            f'<text x="360" y="615" font-family="PoppinsCustom, BangersCustom, sans-serif" font-weight="bold" font-size="38" text-anchor="middle" fill="#ffd94d">ONE BEAT DROP LATER</text>'
            f'<text x="360" y="685" font-family="PoppinsCustom, BangersCustom, sans-serif" font-weight="bold" font-size="26" text-anchor="middle" fill="#63f5ff">134 BPM VIP PARTY</text></g>'
        )
        cap = ""
    elif bid == "b3":
        # VIP dark neon club set with sweeping beam!
        sw = math.sin(t_step * 4.5) * 140
        bg = (
            f'<rect width="{W}" height="{H}" fill="#1a1030"/>'
            f'<polygon points="120,0 {320+sw:.0f},1100 {540+sw:.0f},1100" fill="#ff4da6" opacity="0.18"/>'
            f'<polygon points="600,0 {180-sw:.0f},1100 {400-sw:.0f},1100" fill="#3cf2ff" opacity="0.18"/>'
            f'<rect x="0" y="910" width="{W}" height="370" fill="#110a22"/>'
        )
        body = (
            kit.figure("ikky", 150, 965, 0.78, "clap", t_step, style=IKKY_TEAL)
            + kit.figure("shubh", 570, 965, 0.78, "surprised", t_step, style=SHUBH_FIRE)
            + kit.figure("karan", 360, 985, 0.98, "dance", t_step, style=KARAN_VIP, p={"expr": "happy", "mouth": "smile"})
        )
    elif bid == "b4":
        bg = f'<rect width="{W}" height="{H}" fill="#d9f6fd"/>'
        # Flashing monitor: FREE TRIAL EXPIRED!
        blink = "#ff324a" if int(t * 6) % 2 == 0 else "#b81428"
        mon = (
            f'<rect x="130" y="250" width="460" height="190" rx="18" fill="#161b28" stroke="#111" stroke-width="6"/>'
            f'<rect x="148" y="268" width="424" height="154" rx="10" fill="{blink}"/>'
            f'<text x="360" y="334" font-family="PoppinsCustom, BangersCustom, sans-serif" font-weight="bold" font-size="34" text-anchor="middle" fill="#fff">FREE TRIAL EXPIRED</text>'
            f'<text x="360" y="384" font-family="PoppinsCustom, BangersCustom, sans-serif" font-weight="bold" font-size="22" text-anchor="middle" fill="#ffe66d">PROJECT NOT SAVED!</text>'
        )
        body = (
            mon
            + kit.figure("karan", 225, 985, 0.96, "angry", t_step, style=KARAN_VIP, p={"expr": "surprised", "mouth": "o"})
            + kit.figure("gurinder", 515, 980, 0.92, "clap", t_step, style=ARJAN_DENIM, p={"expr": "happy", "turn": -0.3})
        )
    else:
        # Clean End Card (STRICTLY EXOTIC MXSIC - never any external creator name!)
        bg = f'<rect width="{W}" height="{H}" fill="#d9f6fd"/>'
        k_head = f'<g transform="translate(215,965) scale(0.30) translate(-420,-450)">{karan_head.head("happy","smile",False,0.1,0)}</g>'
        a_head = f'<g transform="translate(505,965) scale(0.55) translate(-225,-220)">{faces.head("gurinder","happy","smile",False,-0.1,0)}</g>'
        body = (
            f'<rect x="110" y="190" width="500" height="62" rx="14" fill="rgba(45,52,68,0.68)"/>'
            f'<text x="360" y="231" font-family="PoppinsCustom, BangersCustom, sans-serif" font-weight="bold" font-size="30" text-anchor="middle" fill="#ffffff">FOLLOW FOR MORE!</text>'
            f'<circle cx="360" cy="410" r="105" fill="#e61e45" stroke="#111" stroke-width="6"/>'
            f'<circle cx="360" cy="410" r="34" fill="#181822" stroke="#fff" stroke-width="5"/>'
            f'<text x="360" y="610" font-family="BangersCustom, AntonCustom, sans-serif" letter-spacing="3" font-size="68" text-anchor="middle" fill="#e61e45" stroke="#e61e45" stroke-width="14" paint-order="stroke">EXOTIC</text>'
            f'<text x="360" y="610" font-family="BangersCustom, AntonCustom, sans-serif" letter-spacing="3" font-size="68" text-anchor="middle" fill="#ffffff">EXOTIC</text>'
            f'<text x="360" y="692" font-family="BangersCustom, AntonCustom, sans-serif" letter-spacing="3" font-size="76" text-anchor="middle" fill="#e61e45" stroke="#e61e45" stroke-width="14" paint-order="stroke">MXSIC</text>'
            f'<text x="360" y="692" font-family="BangersCustom, AntonCustom, sans-serif" letter-spacing="3" font-size="76" text-anchor="middle" fill="#ffffff">MXSIC</text>'
            + k_head + a_head
        )
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{get_font_css()}{bg}{body}</svg>'

    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{get_font_css()}{bg}{body}{title_pill("POV: Dost Ne Ek Loop Bana Liya")}{caption_box(cap)}</svg>'

def main():
    meta = json.load(open("build_audio/audio_meta.json"))
    dur = float(meta["duration"])
    fps = 30
    total = int(round(dur * fps))
    os.makedirs("final/qc", exist_ok=True)
    raw_mp4 = "final/toon_raw.mp4"
    out_mp4 = "final/exoticmxsic_ep02_one_hit_ego_1080x1920.mp4"

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": W, "height": H})
        ff = subprocess.Popen([
            "ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", raw_mp4
        ], stdin=subprocess.PIPE)
        last_png = None
        for fi in range(total):
            # Render stepped animation cleanly (every 2 frames @ 30fps -> 15fps crisp comic feel!)
            if fi % 2 == 0 or last_png is None:
                svg = render_scene(fi / fps, meta)
                pg.set_content(f"<body style='margin:0;overflow:hidden'>{svg}</body>")
                last_png = pg.screenshot()
            ff.stdin.write(last_png)
        ff.stdin.close()
        rc = ff.wait()
        br.close()
        if rc != 0: raise SystemExit(rc)

    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", raw_mp4, "-i", "build_audio/master_audio.wav",
        "-vf", "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4
    ])
    os.remove(raw_mp4)
    sfps = max(9.0 / max(dur, 1.0), 0.25)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", out_mp4,
        "-vf", f"fps={sfps:.4f},scale=270:-1,tile=3x3:margin=4:padding=4:color=0x101828",
        "-frames:v", "1", "-q:v", "2", "final/qc/ep02_contact_sheet.jpg"
    ])
    print("EXOTIC EP02 DONE ->", out_mp4, os.path.getsize(out_mp4))

if __name__ == "__main__":
    main()
