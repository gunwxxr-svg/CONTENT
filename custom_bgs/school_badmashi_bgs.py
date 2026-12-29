"""5+ Brand-new richly detailed painted backgrounds for 'School Mein Badmashi' —
packed with LIVE background gags ('chull') running on ones (24 fps):
  - narrator_room_v2      : Red's studio + warm beam + drifting dust + peeking wall gecko gag!
  - school_gate_morning   : Govt High School gate + flapping CROW animal + auto-rickshaw + sneaking kid!
  - backbench_chaos_class : Classroom + spinning fan + flying PAPER AIRPLANE + background chit-pass/poke gags!
  - principal_office_boss : Dark wood Principal lair + trophies + steaming chai + ticking clock + peeking student!
  - corridor_punishment   : Diagonal school corridor + murga shadows + swaying notice + peeking peon w/ duster!
  - chalk_insert          : Dramatic speed-line close-up insert with spinning chalk projectile!
"""
import math
import bg
from bg import P, F, E, rect, poly, text, ticks, stains, speckle, beam, glow, sky, vignette, shadow, INK

W, H = 1280, 720


def _crow(x, y, t, scale=1.0):
    """Animated SVG crow animal flapping / bobbing head mischievously."""
    flap = math.sin(t * 9.0) * 14
    bob = math.sin(t * 3.5) * 3
    return (
        f'<g transform="translate({x:.1f},{y + bob:.1f}) scale({scale})">'
        + P(f"M-16,-6 Q-48,{flap - 22:.1f} -62,{flap + 4:.1f} Q-30,6 -12,6Z", "#1e1f28", 3)
        + E(0, 0, 26, 17, "#242632", 3)
        + E(22, -14, 15, 13, "#242632", 3)
        + poly([(34, -17), (52, -12), (35, -7)], "#e0a030", 2)  # yellow beak
        + E(25, -17, 4.5, 4.5, "#fff", 1.5)
        + E(26, -17, 2.0, 2.0, INK, 0)
        + P("M-6,14 v11 M6,14 v11 M-12,25 h12 M0,25 h12", "none", 3, "#d88a28")
        + "</g>"
    )


def _gecko(x, y, t):
    """Tiny funny lizard peeking from behind a photo frame (classic background 'chull'!)."""
    peek = max(0.0, math.sin(t * 1.4 - 0.6)) * 22
    wiggle = math.sin(t * 7.0) * 4
    return (
        f'<g transform="translate({x + peek:.1f},{y:.1f})">'
        + P(f"M-28,6 Q-10,{wiggle:.1f} 8,0", "none", 5, "#6aa84f")
        + E(12, 0, 14, 9, "#78b85c", 2.5)
        + E(26, -2, 9, 7, "#78b85c", 2.5)
        + E(28, -5, 3, 3, "#fff", 1) + E(29, -5, 1.4, 1.4, INK, 0)
        + P("M12,-9 l-6,-9 M12,9 l-6,9 M22,-7 l-2,-8 M22,7 l-2,8", "none", 2.5, "#5a9442")
        + "</g>"
    )


def _paper_plane(t):
    """Flying paper airplane looping continuously across the classroom overhead."""
    p = (t * 0.34) % 1.0
    x = -120 + p * 1540
    y = 195 + math.sin(p * math.pi * 2.5) * 48 - p * 40
    ang = math.cos(p * math.pi * 2.5) * 14
    return (
        f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f})">'
        + poly([(0, 0), (-58, -20), (-36, 4)], "#faf6ee", 2.5)
        + poly([(0, 0), (-36, 4), (-52, 22)], "#dfd8c6", 2.5)
        + P("M-68,-4 Q-108,2 -140,14", "none", 2, "#ffffff", 0.45)
        + "</g>"
    )


def _peeking_kid(x, y, t, col="#e8b080", hair="#2a1510", speed=1.9, phase=0.0):
    """Cheeky background student popping head out from behind a door/wall and ducking back!"""
    wave = math.sin(t * speed + phase)
    shift = max(0.0, min(1.0, (wave + 0.2) * 1.4)) * 46
    return (
        f'<g transform="translate({x + shift:.1f},{y:.1f})">'
        + E(0, 0, 28, 25, col, 3)
        + P("M-27,-4 Q0,-34 27,-4 Q8,-14 -27,-4Z", hair, 3)
        + E(-8, -2, 7.5, 8.5, "#fff", 2) + E(10, -2, 7.5, 8.5, "#fff", 2)
        + E(-5, -2, 2.8, 2.8, INK, 0) + E(13, -2, 2.8, 2.8, INK, 0)
        + P("M-8,12 Q2,18 12,11", "none", 2.5)
        + "</g>"
    )


def narrator_room_v2(t, o):
    back, _ = bg.scene("narrator", t)
    # Add living dust motes floating inside warm spotlight beam + tiny peeking gecko!
    extra = _gecko(452, 185, t)
    for k in range(10):
        px = 520 + ((k * 73 + t * 14) % 580)
        py = 90 + ((k * 53 + math.sin(t * 1.5 + k) * 35) % 480)
        extra += E(px, py, 2.5 + (k % 2), 2.5 + (k % 2), "#fff9c4", 0, 0.35 + 0.25 * math.sin(t * 3 + k))
    # Subtle hanging wall photo sway
    return back + extra, ""


def school_gate_morning(t, o):
    s = sky("#8cd7f5", "#e8f7ff")
    # Drifting soft morning clouds
    s += bg.cloud(((t * 16 + 180) % 1500) - 160, 110, 0.95, "#ffffff", 0.88)
    s += bg.cloud(((t * 11 + 820) % 1500) - 160, 165, 0.7, "#ffffff", 0.72)

    # Low-contrast distant village roofs & trees
    s += bg.bush(160, 440, 1.4, "#7ca86e")
    s += bg.bush(1100, 435, 1.5, "#74a068")
    for bx in (40, 220, 990, 1150):
        s += bg.block(bx, 455, 110, 150, "#c89c8a", rows=2, cols=2, roof=True)

    # Bright sunlit school building behind gate
    s += rect(300, 215, 680, 275, "#f0d6a8", 3)
    s += F("M300,215 H980 L980,490 L790,490 Z", "#000", 0.14)
    s += rect(275, 192, 730, 32, "#9a4630", 3)
    s += rect(415, 130, 450, 62, "#f4f0e4", 4)
    s += text(640, 171, "GOVT. HIGH SCHOOL", 32, "#8a2420")
    for wx in (350, 460, 760, 870):
        s += bg.window(wx, 275, 76, 86, "#9ee4f2", "#6e442c", bars=True)

    # Road & sidewalk + diagonal golden morning rays
    s += rect(0, 480, W, 240, "#a88d7c", 0)
    s += bg.road(525, "#78626e")
    s += ticks(12, 42, (0, 485, W, 720), 0.25)
    s += beam([(0, 0), (260, 0), (760, 720), (340, 720)], "#fff5b8", 0.18)

    # Iron school gate + boundary brick wall
    s += rect(0, 380, 390, 120, "#d48a70", 3)
    s += rect(890, 380, 390, 120, "#d48a70", 3)
    s += rect(370, 320, 48, 185, "#c47458", 4)
    s += rect(862, 320, 48, 185, "#c47458", 4)
    # Iron bars
    for gx in range(436, 855, 32):
        s += P(f"M{gx},355 V500 M{gx-4},360 L{gx},340 L{gx+4},360", "none", 4, "#24242c")
    s += P("M420,390 H860 M420,468 H860", "none", 5, "#24242c")

    # Noticeboard prop on left pillar
    s += rect(100, 395, 220, 92, "#244a38", 3)
    s += text(210, 434, "DISCIPLINE", 22, "#f4f2d8")
    s += text(210, 464, "IS LIFE!", 22, "#ffdf6a")

    # Distant auto-rickshaw rolling across background road ("chull"!)
    ax = ((t * 95 + 150) % 1580) - 160
    s += (
        f'<g transform="translate({ax:.1f},510) scale(0.75)">'
        + poly([(-52, 0), (-48, -42), (32, -42), (48, 0)], "#e8b82c", 3)
        + rect(-44, -36, 62, 24, "#26404a", 2)
        + rect(-46, -24, 92, 24, "#287a38", 3)
        + E(-28, 4, 13, 13, "#222", 2) + E(28, 4, 13, 13, "#222", 2)
        + "</g>"
    )

    # Flapping CROW perched on the right school gate pillar!
    s += _crow(888, 298, t, 0.92)
    # Sneaking background kid peeking behind left wall!
    s += _peeking_kid(322, 366, t, "#e8a87c", "#261410", speed=2.2, phase=0.5)

    front = vignette(0.18)
    return s, front


def backbench_chaos_class(t, o):
    s = bg.interior("#c8d8b0", "#c4a87c", "#120508", 500, "#dce4ca", "planks")
    # Diagonal bright window beam across chalkboard & benches
    s += beam([(0, 120), (240, 180), (960, 720), (500, 720)], "#fff7b8", 0.24)
    s += stains(4, 5, "#5c6a42", (0, 60, W, 480), 0.12)
    s += ticks(9, 48, (0, 60, W, 500), 0.22)

    # Windows on left wall + flapping crow outside!
    s += bg.window(60, 130, 150, 210, "#9be2f4", "#6e462a", bars=True)
    s += _crow(120, 240, t * 1.1, 0.65)

    # Crooked green chalkboard + Hindi/Hinglish joke line
    s += '<g transform="rotate(-1.5 640 245)">'
    s += bg.blackboard(340, 135, 580, 225, ("CH.4: DISCIPLINE", "NO BADMASHI!"))
    s += "</g>"

    # Noticeboard + clock with ticking hand
    s += bg.noticeboard(975, 145, 240, 170)
    ang_m = (t * 65) % 360
    s += E(1180, 88, 34, 34, "#f4ebd2", 5)
    s += f'<g transform="translate(1180,88) rotate({ang_m:.1f})">{P("M0,0 V-24","none",3.5)}</g>'
    s += P("M1180,88 l14,8", "none", 4)

    # Spinning ceiling fan ON ONES!
    s += bg.fan(640, 32, t * 1.8)

    # Two mischievous background students poking / passing a secret chit ("CHULL"!)
    poke = math.sin(t * 6.5) * 14
    s += (
        # Left backbencher reaching over to poke neighbor
        '<g transform="translate(260,468) scale(0.82)">'
        + E(0, -18, 28, 25, "#e0a070", 3)
        + P("M-26,-24 Q0,-52 26,-24Z", "#221412", 3)
        + E(-8, -20, 7, 7, "#fff", 2) + E(9, -20, 7, 7, "#fff", 2)
        + E(-5, -20, 2.5, 2.5, INK, 0) + E(12, -20, 2.5, 2.5, INK, 0)
        + P(f"M18,2 L{68 + poke:.1f},-10", "none", 7, "#e0a070")
        + rect(-26, 6, 52, 44, "#f6f2ea", 3)
        + "</g>"
        # Right neighbor getting poked + annoyed shake
        + f'<g transform="translate(358,{468 + abs(poke)*0.25:.1f}) scale(0.82)">'
        + E(0, -18, 28, 25, "#f0c09a", 3)
        + P("M-26,-24 Q0,-50 26,-24Z", "#361816", 3)
        + P("M-12,-24 l10,6 M12,-24 l-10,6", "none", 3)
        + E(-7, -14, 6, 5, "#fff", 1.5) + E(9, -14, 6, 5, "#fff", 1.5)
        + rect(-26, 6, 52, 44, "#f6f2ea", 3)
        + "</g>"
    )

    # Flying paper airplane swooping across whole class!
    s += _paper_plane(t)

    # Wooden benches foreground/midground
    s += bg.bench(145, 515, 0.92, "#9a6834")
    s += bg.bench(725, 515, 0.92, "#9a6834")
    # Floating chalk dust specks
    for k in range(12):
        cx = 360 + ((k * 47 + t * 18) % 520)
        cy = 150 + ((k * 31 + t * 10) % 210)
        s += E(cx, cy, 2.2, 2.2, "#ffffff", 0, 0.35)

    front = vignette(0.22)
    return s, front


def principal_office_boss(t, o):
    s = bg.interior("#7a4648", "#4e3028", "#120508", 515, "#5c3234", "planks")
    # Dramatic red-curtain office mood + ominous diagonal window shaft
    s += rect(0, 0, 145, 515, "#6e1c24", 3)
    s += rect(1135, 0, 145, 515, "#6e1c24", 3)
    s += beam([(220, 0), (460, 0), (920, 720), (540, 720)], "#ffd890", 0.20)
    s += ticks(21, 50, (0, 60, W, 500), 0.28)

    # Frosted office door on right with CHEEKY PEEKING STUDENT ("chull"!)
    s += bg.door(960, 165, 145, 350, "#5c3420")
    s += _peeking_kid(968, 290, t, "#f0b88a", "#261212", speed=2.6, phase=1.2)

    # Stern giant framed portrait of Principal on back wall + red glare
    s += bg.picture(535, 95, 210, 165, "#f0dec0", "#422414")
    s += E(640, 178, 38, 36, "#dfa376", 3)
    s += P("M616,184 Q640,168 664,184", "none", 6, "#5c5a60")
    s += E(626, 172, 9, 8, "#fff", 2) + E(654, 172, 9, 8, "#fff", 2)

    # Towering trophy shelf on left
    s += bg.shelf_cabinet(165, 165, 195, 350, "#4a221c")
    for tx, ty in ((208, 226), (265, 226), (318, 226)):
        s += poly([(tx - 16, ty - 34), (tx + 16, ty - 34), (tx + 9, ty), (tx - 9, ty)], "#f2be32", 2.5)
        s += rect(tx - 12, ty, 24, 12, "#8c5a20", 2)

    # Heavy boss wooden desk + register + brass bell + steaming chai cup!
    s += bg.shadow(640, 560, 310)
    s += bg.table(345, 430, 590, 140, "#4d281a")
    s += rect(410, 405, 120, 26, "#a82c2c", 3)  # thick discipline register
    s += E(790, 422, 22, 16, "#e8be3a", 3)     # brass desk bell
    # Steaming chai cup on desk (moving steam on ones!)
    s += rect(840, 396, 36, 34, "#f4efe4", 3)
    for k in range(3):
        drift = math.sin(t * 3.0 + k * 2.0) * 7
        rise = (t * 20 + k * 18) % 44
        s += E(858 + drift, 390 - rise, 8 + rise * 0.12, 6, "#fff5e0", 0, max(0.05, 0.45 - rise / 100))

    # Ticking ominous wall clock
    ang_s = (t * 140) % 360
    s += E(865, 145, 42, 42, "#f4ead2", 6)
    s += f'<g transform="translate(865,145) rotate({ang_s:.1f})">{P("M0,0 V-30","none",3,"#c82424")}</g>'
    s += P("M865,145 l-18,-10", "none", 4)

    # Overhead warm intimidating desk lamp
    s += bg.lamp(640, 62, "#ffca58")
    front = vignette(0.36)
    return s, front


def corridor_punishment(t, o):
    s = bg.interior("#b8c8aa", "#8c9c82", "#120508", 510, "#dce4d2", "tiles")
    s += beam([(120, 0), (340, 0), (960, 720), (540, 720)], "#fff2b0", 0.22)
    s += ticks(33, 45, (0, 60, W, 500), 0.22)

    # Corridor doors & warning sign
    s += bg.door(190, 195, 140, 315, "#5c7a7c")
    s += rect(170, 140, 180, 44, "#c82e2e", 3)
    s += text(260, 170, "SILENCE!", 24, "#fff6d8")

    # Swaying notice sheet taped on wall ("chull"!)
    sway = math.sin(t * 2.8) * 5
    s += f'<g transform="translate(520,175) rotate({sway:.1f})">'
    s += rect(0, 0, 140, 175, "#f4edd4", 3)
    s += text(70, 52, "RULES:", 22, "#a82420")
    s += P("M22,82 H118 M22,110 H118 M22,138 H96", "none", 4, "#3a3a3a")
    s += "</g>"

    # Stairs on right side + Peeking Peon with duster!
    for i in range(6):
        s += rect(920 + i * 38, 465 - i * 38, 220, 42, "#9a8a74", 3)
    s += _peeking_kid(865, 290, t, "#c6895a", "#5c5a60", speed=1.7, phase=0.2)

    # Giant comical warning shadow on floor (dramatic punishment vibe)
    s += shadow(580, 565, 220)
    s += shadow(820, 565, 180)
    front = vignette(0.24)
    return s, front


def chalk_insert(t, o):
    """High-energy impact cutaway insert with flying chalk missile & radial burst lines!"""
    s, _ = bg.speedburst(t, {"color": o.get("color", "#e85430")})
    p = min(1.0, (t * 2.4) % 1.0)
    cx = 160 + p * 840
    cy = 380 - math.sin(p * math.pi) * 110
    s += (
        f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({p*540:.1f})">'
        + rect(-62, -16, 124, 32, "#f8f6f0", 5)
        + rect(38, -16, 24, 32, "#e0dcd0", 3)
        + "</g>"
    )
    # Speed streaks trailing behind chalk
    for k in range(5):
        sy = 330 + k * 24
        s += P(f"M{cx - 80 - k*20:.1f},{sy} h-120", "none", 4, "#ffffff", 0.65)
    return s, ""


def register(SCENES):
    SCENES.update(
        narrator_room_v2=narrator_room_v2,
        school_gate_morning=school_gate_morning,
        backbench_chaos_class=backbench_chaos_class,
        principal_office_boss=principal_office_boss,
        corridor_punishment=corridor_punishment,
        chalk_insert=chalk_insert,
    )
