#!/usr/bin/env python3
"""Modern Bhapa pure code-drawn 2D vector animation renderer (720x1280 @ 30fps).

Uses ONLY scripts/toon/kit.py + pure vector SVG scenes/props (ZERO PNG cutouts!).
Supports fast parallel GitHub Cloud sharding:
  python3 build_video.py --shard 0 --shards 6 --timings timings.json --out seg_00.mp4
  python3 build_video.py --assemble --shards 6 --timings timings.json --audio audio_mix.wav --out final.mp4
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOON_DIR = ROOT / 'animation-style' / 'scripts' / 'toon'
if str(TOON_DIR) not in sys.path:
    sys.path.insert(0, str(TOON_DIR))

kit = None


def _ensure_kit():
    global kit
    if kit is None:
        import kit as _k
        kit = _k
    return kit

W, H = 720, 1280
FPS = 30
INK = '#120508'
CYAN = '#d9f6fd'
TITLE_TEXT = 'POV- Dhanda & Aujla enter your city'


def esc(s: str) -> str:
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def p_svg(d: str, f: str = 'none', w: float = 5, col: str = INK) -> str:
    return f'<path d="{d}" fill="{f}" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'


def title_bar(text: str = TITLE_TEXT) -> str:
    return (
        '<g>'
        '<rect x="52" y="138" width="616" height="58" rx="12" fill="rgba(68,68,74,0.68)"/>'
        f'<text x="360" y="177" font-family="DejaVu Sans, sans-serif" font-weight="700" font-size="28" '
        f'text-anchor="middle" fill="#ffffff">{esc(text)}</text>'
        '</g>'
    )


def comic_badge(x: float, y: float, text: str, bg: str = '#ffde38', fg: str = '#120508', scale: float = 1.0, rot: float = 0.0) -> str:
    bw = max(140, len(text) * 20 + 46)
    return (
        f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({scale:.3f})">'
        f'<rect x="{-bw/2}" y="-30" width="{bw}" height="60" rx="14" fill="{bg}" stroke="{INK}" stroke-width="6"/>'
        f'<text x="0" y="11" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="30" '
        f'text-anchor="middle" fill="{fg}">{esc(text)}</text>'
        '</g>'
    )


def speech_bubble(x: float, y: float, text: str, w: int = 340, tail_x: int = -40) -> str:
    return (
        f'<g transform="translate({x:.1f},{y:.1f})">'
        f'<path d="M{-w/2},-46 h{w} a18,18 0 0 1 18,18 v52 a18,18 0 0 1 -18,18 '
        f'h{-w/2 + tail_x + 40} l{-24},34 l2,-34 h{-w/2 - tail_x - 16} a18,18 0 0 1 -18,-18 v-52 a18,18 0 0 1 18,-18Z" '
        f'fill="#ffffff" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
        f'<text x="0" y="9" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="25" '
        f'text-anchor="middle" fill="{INK}">{esc(text)}</text>'
        '</g>'
    )


def sparkle_star(x: float, y: float, r: float, col: str = '#ffe033') -> str:
    pts = []
    for i in range(8):
        a = i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.34
        pts.append(f'{x + math.cos(a)*rr:.1f},{y + math.sin(a)*rr:.1f}')
    return f'<polygon points="{" ".join(pts)}" fill="{col}" stroke="{INK}" stroke-width="3"/>'


def draw_lambo(x: float, y: float, scale: float = 1.0, wheels_rot: float = 0.0) -> str:
    wheel = lambda wx: (
        f'<g transform="translate({wx},0) rotate({wheels_rot:.1f})">'
        f'<circle r="44" fill="#1f2128" stroke="{INK}" stroke-width="6"/>'
        f'<circle r="24" fill="#cbd5e1" stroke="{INK}" stroke-width="4"/>'
        f'<path d="M-22,0 h44 M0,-22 v44 M-15,-15 l30,30 M15,-15 l-30,30" stroke="{INK}" stroke-width="4"/>'
        '</g>'
    )
    return (
        f'<g transform="translate({x:.1f},{y:.1f}) scale({scale:.3f})">'
        # shadow
        '<ellipse cx="0" cy="40" rx="260" ry="22" fill="#9cc2cf"/>'
        # sleek red body
        + p_svg('M-240,-10 L-220,-58 L-80,-86 L20,-132 L135,-124 L218,-62 L248,-24 L236,16 L-232,16 Z', '#e11d38', 7)
        # rear wing
        + p_svg('M-252,-72 L-198,-72 L-192,-54 L-246,-54 Z', '#1a1b22', 5)
        # dark tinted windshield
        + p_svg('M-64,-82 L22,-120 L122,-112 L176,-64 L-64,-64 Z', '#1e293b', 5)
        # glossy highlight
        + '<path d="M-20,-108 L108,-102 L146,-70 L32,-70 Z" fill="rgba(255,255,255,0.25)"/>'
        # sharp LED headlights
        + p_svg('M178,-52 L228,-42 L212,-28 L170,-34 Z', '#fef08a', 4)
        # side intake
        + p_svg('M-110,-48 L-28,-48 L-48,-12 L-120,-12 Z', '#111827', 4)
        # gold rims wheels
        + wheel(-142) + wheel(146)
        + '</g>'
    )


def draw_lv_shoe(x: float, y: float, scale: float = 1.0, rot: float = 0.0) -> str:
    return (
        f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({scale:.3f})">'
        '<ellipse cx="0" cy="48" rx="95" ry="15" fill="#a8c9d6"/>'
        # chunky sole
        + p_svg('M-90,14 h180 q14,2 14,16 q0,14 -16,16 h-174 q-16,-2 -16,-16 q0,-16 12,-16Z', '#f8fafc', 6)
        # luxury brown/gold upper
        + p_svg('M-84,14 L-76,-48 Q-38,-60 -12,-34 L18,-18 Q62,-16 90,14 Z', '#4c3222', 6)
        # crisp white collar & laces
        + p_svg('M-60,-46 L-18,-36 L14,-20 L-6,-10 L-58,-30 Z', '#e2e8f0', 4)
        + '<text x="-26" y="4" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="30" fill="#facc15" stroke="#120508" stroke-width="1.5">LV</text>'
        + '</g>'
    )


def draw_rabb_cloud(x: float, y: float, t: float) -> str:
    bob = math.sin(t * 2.5) * 6
    return (
        f'<g transform="translate({x:.1f},{y + bob:.1f})">'
        # golden light beams down
        '<polygon points="-130,30 130,30 260,720 -260,720" fill="rgba(255,232,120,0.22)"/>'
        # fluffy white cloud
        + p_svg('M-130,20 q-42,-16 -22,-54 q18,-32 62,-20 q24,-46 78,-36 q46,-28 84,8 q48,-6 52,38 q30,22 0,50 q-18,16 -46,14 h-218 q-20,-2 -14,-10 Z', '#ffffff', 6)
        # golden halo badge
        + '<ellipse cx="0" cy="-16" rx="52" ry="14" fill="none" stroke="#f59e0b" stroke-width="8"/>'
        + '<text x="0" y="28" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="22" text-anchor="middle" fill="#b45309">RABB DA HATH</text>'
        + '</g>'
    )


def draw_dj_booth(x: float, y: float, pulse: float = 0.0) -> str:
    sp = 1.0 + 0.08 * pulse
    speaker = lambda sx: (
        f'<g transform="translate({sx},{y}) scale({sp:.3f})">'
        + p_svg('M-46,-195 h92 v195 h-92Z', '#2d313c', 6)
        + f'<circle cx="0" cy="-136" r="24" fill="#111827" stroke="{INK}" stroke-width="5"/>'
        + f'<circle cx="0" cy="-64" r="34" fill="#111827" stroke="{INK}" stroke-width="5"/>'
        + '<circle cx="0" cy="-64" r="11" fill="#64748b"/>'
        '</g>'
    )
    return (
        speaker(-255 + x)
        + speaker(255 + x)
        + f'<g transform="translate({x},{y})">'
        + p_svg('M-135,-118 h270 v118 h-270Z', '#9ca3af', 6)
        + p_svg('M-148,-126 h296 v22 h-296Z', '#d1d5db', 5)
        + f'<circle cx="-72" cy="-132" r="24" fill="#1f2937" stroke="{INK}" stroke-width="4"/>'
        + f'<circle cx="72" cy="-132" r="24" fill="#1f2937" stroke="{INK}" stroke-width="4"/>'
        + '</g>'
    )


def draw_truss(f: int, strobe: bool = False) -> str:
    cols = ['#ef4444', '#facc15', '#38bdf8', '#22c55e']
    lights = []
    for i, lx in enumerate([165, 295, 425, 555]):
        c = cols[(i + f // 5) % 4] if strobe else '#fef08a'
        alpha = 0.25 if strobe else 0.14
        lights.append(
            f'<polygon points="{lx-22},325 {lx+22},325 {lx+135},980 {lx-135},980" fill="{c}" opacity="{alpha}"/>'
            + p_svg(f'M{lx-24},298 h48 v30 h-48Z', '#1f2937', 5)
            + f'<ellipse cx="{lx}" cy="328" rx="16" ry="7" fill="{c}"/>'
        )
    return (
        '<g>'
        + p_svg('M92,255 h536 v42 h-536Z', '#e2e8f0', 6)
        + p_svg('M92,255 h42 v725 h-42Z', '#cbd5e1', 6)
        + p_svg('M586,255 h42 v725 h-42Z', '#cbd5e1', 6)
        + ''.join(lights)
        + '</g>'
    )


def draw_crowd_silhouette(y: float = 1090, bounce: float = 0.0) -> str:
    heads = []
    for i in range(11):
        cx = 20 + i * 68
        dy = math.sin(i * 1.4 + bounce * 0.45) * 9
        heads.append(f'<circle cx="{cx}" cy="{y + dy:.1f}" r="42" fill="#0b0c12"/>')
        heads.append(f'<ellipse cx="{cx}" cy="{y + 62 + dy:.1f}" rx="48" ry="60" fill="#0b0c12"/>')
    return f'<rect x="0" y="{y + 20}" width="720" height="320" fill="#050608"/>' + ''.join(heads)


def draw_confetti(f: int, count: int = 28) -> str:
    cols = ['#f43f5e', '#facc15', '#38bdf8', '#22c55e', '#a855f7', '#fb923c']
    out = []
    for i in range(count):
        hx = ((math.sin(i * 127.1) * 43758.5) % 1.0)
        hy = ((math.sin(i * 311.7) * 19341.2) % 1.0)
        x = (hx * 720 + math.sin(f * 0.14 + i) * 28) % 720
        y = (hy * 1280 + f * (11 + (i % 5) * 3.5)) % 1280
        rot = (f * 9 + i * 40) % 360
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="16" height="9" rx="2" fill="{cols[i % 6]}" transform="rotate({rot} {x:.1f} {y:.1f})"/>')
    return ''.join(out)


def draw_time_card(text: str = 'One Beat Later...') -> str:
    # Classic Modern Bhapa SpongeBob-style patterned cutaway card
    flowers = []
    for fy in range(90, 1250, 210):
        for fx in range(80, 700, 190):
            ox = fx + (60 if (fy // 210) % 2 else 0)
            flowers.append(
                f'<circle cx="{ox}" cy="{fy}" r="42" fill="none" stroke="#9d4edd" stroke-width="10" opacity="0.55"/>'
                f'<circle cx="{ox+18}" cy="{fy-12}" r="18" fill="none" stroke="#38bdf8" stroke-width="6" opacity="0.45"/>'
            )
    parts = text.split()
    mid = len(parts) // 2 + 1
    l1, l2 = ' '.join(parts[:mid]), ' '.join(parts[mid:])
    return (
        '<rect width="720" height="1280" fill="#c084fc"/>'
        + ''.join(flowers)
        + f'<text x="360" y="595" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="84" '
        f'text-anchor="middle" fill="#fde047" stroke="#120508" stroke-width="12" paint-order="stroke">{esc(l1)}</text>'
        + f'<text x="360" y="705" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="84" '
        f'text-anchor="middle" fill="#fde047" stroke="#120508" stroke-width="12" paint-order="stroke">{esc(l2)}</text>'
    )


def draw_end_card(t: float) -> str:
    bob1 = math.sin(t * 5.0) * 6
    bob2 = math.sin(t * 5.0 + 1.2) * 6
    bob3 = math.sin(t * 5.0 + 2.4) * 6
    h_dhanda = kit.head('dhanda', {**kit.BASE, 'expr': 'happy', 'mouth': 'smile', 'tilt': math.sin(t * 4) * 4}, 0)
    h_karan = kit.head('karan', {**kit.BASE, 'expr': 'happy', 'mouth': 'smile', 'tilt': -math.sin(t * 4) * 4}, 0)
    h_woman = kit.head('punjabi_woman', {**kit.BASE, 'expr': 'happy', 'mouth': 'smile', 'tilt': math.sin(t * 4 + 1) * 4}, 0)
    return (
        '<rect width="720" height="1280" fill="#d9f6fd"/>'
        # Top pill: FOLLOW FOR MORE!
        '<rect x="76" y="130" width="568" height="68" rx="14" fill="rgba(70,74,82,0.75)"/>'
        '<text x="360" y="177" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="40" '
        'text-anchor="middle" fill="#ffffff" stroke="#120508" stroke-width="6" paint-order="stroke">FOLLOW FOR MORE!</text>'
        # Red circle avatar icon
        '<circle cx="360" cy="340" r="108" fill="#f41c44" stroke="#120508" stroke-width="6"/>'
        # stylized skull/turban emblem
        + p_svg('M308,308 q52,-56 104,0 q14,22 -6,34 h-92 q-20,-12 -6,-34Z', '#1f2937', 5)
        + p_svg('M318,334 q42,-16 84,0 v38 q0,28 -42,32 q-42,-4 -42,-32Z', '#f1f5f9', 5)
        + p_svg('M324,344 h28 v18 h-28Z M368,344 h28 v18 h-28Z', '#111827', 3)
        + p_svg('M298,402 q62,-26 124,0 v34 q-62,18 -124,0Z', '#1f2937', 5)
        # Chunky red-outlined MODERN BHAPA logo
        + '<text x="360" y="572" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="80" '
        'text-anchor="middle" fill="#ffffff" stroke="#f41c44" stroke-width="26" stroke-linejoin="round" paint-order="stroke">MODERN</text>'
        + '<text x="360" y="678" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="112" '
        'text-anchor="middle" fill="#ffffff" stroke="#f41c44" stroke-width="28" stroke-linejoin="round" paint-order="stroke">BHAPA</text>'
        # Cast heads bouncing happily at the bottom!
        + f'<g transform="translate(165,{1130 + bob1:.1f}) scale(0.76)">{h_dhanda}</g>'
        + f'<g transform="translate(360,{1135 + bob2:.1f}) scale(0.78)">{h_karan}</g>'
        + f'<g transform="translate(555,{1130 + bob3:.1f}) scale(0.76)">{h_woman}</g>'
    )


def render_frame_svg(f: int, timings: dict) -> str:
    _ensure_kit()
    t = f / FPS
    scenes = timings['scenes']
    cur = scenes[-1]
    for s in scenes:
        if s['start'] <= t < s['end']:
            cur = s
            break
    sid = cur['id']
    lt = t - cur['start']
    dur = max(0.2, cur['end'] - cur['start'])
    # Modern Bhapa snappy step-animation clock (~15 distinct steps/sec!)
    st = math.floor(lt * 15) / 15.0
    beat_p = max(0.0, math.sin(t * (98.0 / 60.0) * math.pi)) ** 4

    # Default pale cyan backdrop
    bg = CYAN
    body = ''

    if sid == 'time_card':
        body = draw_time_card('One Beat Later...')
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="display:block">{body}</svg>'

    if sid == 'end_card':
        body = draw_end_card(lt)
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="display:block">{body}</svg>'

    if sid == 'intro_lv':
        # Speed lines + Red Lambo zooms in from left -> Dhanda & Karan hop out swaggering!
        slide = max(0.0, 1.0 - lt / 0.85)
        car_x = 360 - slide * 680
        speed_lines = ''
        if slide > 0.05:
            speed_lines = ''.join(f'<line x1="{40+i*90}" y1="{660+i*42}" x2="{220+i*90}" y2="{660+i*42}" stroke="#ffffff" stroke-width="8" opacity="0.7"/>' for i in range(6))
        body += speed_lines
        body += draw_lambo(car_x, 825, 0.92, wheels_rot=t * (420 if slide > 0.02 else 0))
        if lt > 0.65:
            pop_k = min(1.0, (lt - 0.65) / 0.35)
            body += draw_lv_shoe(360, 1020 - math.sin(lt * 4) * 8, 0.92 * pop_k, rot=-8 + math.sin(lt * 6) * 5)
            body += sparkle_star(235, 965, 22 + beat_p * 12)
            body += sparkle_star(485, 980, 18 + beat_p * 10)
            body += comic_badge(360, 290, 'LV DE SHOE!', '#facc15', '#120508', scale=0.85 + 0.15 * pop_k, rot=-3)
            # Dhanda + Karan standing proud & talking!
            body += kit.figure('dhanda', 195, 760, 0.95, 'point' if lt > 2.2 else 'talk', st)
            body += kit.figure('karan', 525, 760, 0.95, 'dance' if lt > 3.0 else 'talk', st, p={'flip': True})

    elif sid == 'chhori_react':
        # Slide in Punjabi woman -> dramatic reaction zoom close-up!
        if lt < 1.3:
            sx = 720 + (360 - 720) * min(1.0, lt / 0.35)
            body += draw_lambo(-60, 910, 0.72)
            body += kit.figure('punjabi_woman', sx, 940, 1.08, 'surprised', st)
            body += speech_bubble(360, 390, 'OYE HOYE!!', w=280, tail_x=0)
        else:
            # Classic Modern Bhapa big shocked close-up!
            z = 1.95 + 0.08 * math.sin(lt * 8)
            body += f'<g transform="translate(360,920) scale({z:.3f}) translate(-360,-640)">'
            body += kit.figure('punjabi_woman', 360, 940, 1.08, 'talk', st, p={'expr': 'surprised', 'mouth': ('o', 'open', 'wide')[int(st * 10) % 3]})
            body += '</g>'
            body += comic_badge(360, 285, 'WHO IS THAT?!', '#fb7185', '#ffffff', scale=1.0, rot=3)

    elif sid == 'ankhi_diler':
        # Rabb da hath golden sky cloud beaming onto Dhanda & Karan!
        body += draw_rabb_cloud(360, 265, st)
        body += sparkle_star(140, 480, 20 + beat_p * 12)
        body += sparkle_star(580, 480, 20 + beat_p * 12)
        # Dynamic push-in zoom
        z = 1.0 + 0.14 * (lt / dur)
        body += f'<g transform="translate(360,720) scale({z:.3f}) translate(-360,-720)">'
        body += kit.figure('dhanda', 200, 940, 1.08, 'point', st)
        body += kit.figure('karan', 520, 940, 1.08, 'talk', st, p={'flip': True})
        body += '</g>'
        body += comic_badge(360, 1085, 'JUST A DEMO!', '#22c55e', '#ffffff', scale=0.95 + 0.08 * beat_p, rot=-2)

    elif sid == 'yaari':
        # Golden friendship crown + Dhanda & Karan hyping each other up!
        z = 1.05 + 0.08 * math.sin(lt * 2.5)
        body += f'<g transform="translate(360,720) scale({z:.3f}) translate(-360,-720)">'
        body += kit.figure('dhanda', 210, 930, 1.06, 'clap' if lt < 2.2 else 'talk', st)
        body += kit.figure('karan', 510, 930, 1.06, 'talk' if lt < 2.2 else 'dance', st, p={'flip': True})
        # Glowing golden crown above them
        body += f'<g transform="translate(360,{450 + math.sin(lt*4)*10:.1f})">'
        body += p_svg('M-72,22 L-82,-42 L-36,-10 L0,-56 L36,-10 L82,-42 L72,22 Z', '#facc15', 6)
        body += '</g>'
        body += '</g>'
        body += sparkle_star(190, 410, 18 + beat_p * 12)
        body += sparkle_star(530, 410, 18 + beat_p * 12)
        body += comic_badge(360, 290, '100% ASLI YAARI', '#facc15', '#120508', scale=0.98, rot=-2)

    elif sid == 'industry_khauf':
        # Dramatic dark red-strobe concert stage: Industry artists freaking out!
        strobe = (int(t * 8) % 2) == 0
        bg = '#240f19' if strobe else '#171524'
        body += draw_truss(f, strobe=True)
        body += '<rect x="0" y="960" width="720" height="320" fill="#23252f"/>'
        body += draw_dj_booth(360, 980, pulse=beat_p)
        if lt < 2.8:
            # Ikky DJ + Diljit + Arjan + Shubh shocked & sweating!
            body += kit.figure('ikky', 360, 965, 0.85, 'surprised', st)
            body += kit.figure('diljit_black', 145, 975, 0.90, 'surprised', st)
            body += kit.figure('shubh', 575, 975, 0.90, 'surprised', st)
            body += comic_badge(360, 385, 'INDUSTRY KHAUF!', '#ef4444', '#ffffff', scale=1.0 + 0.1 * beat_p, rot=math.sin(t * 14) * 3)
        else:
            # Dhanda & Karan drop in from sides -> shock reaction zoom!
            body += kit.figure('dhanda', 175, 980, 0.98, 'jump', st)
            body += kit.figure('karan', 545, 980, 0.98, 'jump', st, p={'flip': True})
            body += kit.figure('arjan', 360, 975, 0.88, 'surprised', st)
            body += comic_badge(360, 370, 'GAME OVER!', '#facc15', '#120508', scale=1.05, rot=-3)
        body += draw_crowd_silhouette(1125, f)

    elif sid == 'map_flex':
        # Bright explosive Punjabi-Haryanvi crossover finale stage!
        bg = '#e0f7ff'
        body += draw_truss(f, strobe=True)
        body += '<rect x="0" y="960" width="720" height="320" fill="#2d313c"/>'
        body += draw_dj_booth(360, 975, pulse=beat_p)
        body += kit.figure('ikky', 360, 960, 0.78, 'dance', st)
        body += kit.figure('dhanda', 145, 985, 0.95, 'dance', st)
        body += kit.figure('karan', 575, 985, 0.95, 'dance', st, p={'flip': True})
        body += kit.figure('punjabi_woman', 255, 990, 0.72, 'clap', st)
        # Regional badges popping cleanly on the beat!
        regions = [
            (0.20, 175, 365, 'MAJHA', '#f97316', -5),
            (0.75, 545, 365, 'MALWA', '#eab308', 4),
            (1.30, 360, 445, 'DOABA', '#22c55e', -2),
            (1.85, 200, 525, 'DELHI', '#3b82f6', 4),
            (2.40, 520, 525, 'HARYANA', '#ef4444', -4),
        ]
        for cue, rx, ry, rname, rcol, rrot in regions:
            if lt >= cue:
                pk = min(1.0, (lt - cue) / 0.18)
                body += comic_badge(rx, ry, rname, rcol, '#ffffff', scale=0.65 + 0.35 * pk, rot=rrot)
        body += draw_confetti(f, 32)
        body += draw_crowd_silhouette(1135, f)

    # Persistent Modern Bhapa title bar on top (except time_card / end_card)
    body += title_bar()

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="display:block">'
        f'<rect width="{W}" height="{H}" fill="{bg}"/>{body}</svg>'
    )


def render_shard(shard: int, shards: int, timings: dict, out_mp4: Path) -> None:
    from playwright.sync_api import sync_playwright
    total = int(timings['total_frames'])
    base, rem = divmod(total, shards)
    start = shard * base + min(shard, rem)
    count = base + (1 if shard < rem else 0)
    end = start + count
    print(f'Rendering shard {shard}/{shards}: frames {start}..{end-1} ({count}f)', flush=True)

    ff = subprocess.Popen([
        'ffmpeg', '-y', '-v', 'error',
        '-f', 'image2pipe', '-framerate', str(FPS), '-i', '-',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
        '-pix_fmt', 'yuv420p', str(out_mp4),
    ], stdin=subprocess.PIPE)

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--no-sandbox'])
        pg = br.new_page(viewport={'width': W, 'height': H})
        for f in range(start, end):
            svg = render_frame_svg(f, timings)
            pg.set_content(f'<body style="margin:0;padding:0;overflow:hidden">{svg}</body>')
            ff.stdin.write(pg.screenshot(type='png'))
            if (f - start) % 45 == 0:
                print(f'  shard {shard}: {f - start + 1}/{count}', flush=True)
        br.close()
    ff.stdin.close()
    rc = ff.wait()
    if rc != 0:
        raise RuntimeError(f'ffmpeg shard {shard} failed with code {rc}')
    print(f'Shard {shard} done -> {out_mp4}', flush=True)


def assemble(shards: int, seg_dir: Path, audio_wav: Path, out_mp4: Path, sheet_jpg: Path) -> None:
    segs = [seg_dir / f'shard_{i:02d}.mp4' for i in range(shards)]
    for s in segs:
        if not s.is_file():
            raise FileNotFoundError(f'Missing shard: {s}')
    lst = seg_dir / 'concat.txt'
    lst.write_text(''.join(f"file '{s.resolve()}'\n" for s in segs), encoding='utf-8')
    silent = seg_dir / 'silent.mp4'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(silent)], check=True)
    subprocess.run([
        'ffmpeg', '-y', '-v', 'error',
        '-i', str(silent), '-i', str(audio_wav),
        '-map', '0:v', '-map', '1:a',
        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
        '-shortest', '-movflags', '+faststart', str(out_mp4),
    ], check=True)
    # Build quick 4x3 visual contact sheet
    subprocess.run([
        'ffmpeg', '-y', '-v', 'error', '-i', str(out_mp4),
        '-vf', 'fps=1/3,scale=240:-1,tile=4x4',
        '-frames:v', '1', str(sheet_jpg),
    ], check=True)
    print(f'ASSEMBLED -> {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB)', flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--timings', required=True)
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--shards', type=int, default=1)
    ap.add_argument('--out', required=True)
    ap.add_argument('--assemble', action='store_true')
    ap.add_argument('--seg-dir', default='seg')
    ap.add_argument('--audio', default='audio_mix.wav')
    ap.add_argument('--sheet', default='sheet.jpg')
    args = ap.parse_args()

    timings = json.loads(Path(args.timings).read_text(encoding='utf-8'))
    if args.assemble:
        assemble(args.shards, Path(args.seg_dir), Path(args.audio), Path(args.out), Path(args.sheet))
    else:
        render_shard(args.shard, args.shards, timings, Path(args.out))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
