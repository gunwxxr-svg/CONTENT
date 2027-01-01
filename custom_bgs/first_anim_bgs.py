"""5 Painted 16:9 Backgrounds for ep03_my_first_animation (red protagonist story, zero top bars)."""
import math
import bg
from bg import P, F, E, rect, poly, text, ticks, stains, glow, sky, vignette, INK

W, H = 1280, 720


def spotlight_confession_stage(t, o):
    # Vertically striped studio backdrop + dramatic round spotlight on floor
    s = rect(0, 0, W, H, "#2a2d36", 0)
    for x in range(0, W, 32):
        s += rect(x, 0, 14, 520, "#23262e", 0, 0.55)
    s += rect(0, 520, W, 200, "#383b45", 3)
    s += ticks(31, 18, (0, 525, W, H), 0.3)
    # Dramatic white-gold spotlight cone from ceiling
    s += poly([(510, 0), (770, 0), (960, 585), (320, 585)], "#fff6dc", 0, 0.22)
    s += E(640, 585, 320, 56, "#f7eecf", 0, 0.85)
    s += E(640, 585, 250, 42, "#fffdf5", 0, 0.55)
    s += glow(640, 420, 290, "#fff2c6", 0.16)
    return s, vignette(0.58)


def midnight_lazy_desk(t, o):
    pulse = 0.65 + 0.35 * math.sin(t * 3.5)
    s = rect(0, 0, W, H, "#1a1f33", 0)
    s += stains(19, 8, "#262f4f", (0, 0, W, H), 0.32)
    s += rect(0, 520, W, 200, "#2e2226", 4)
    # Window with crescent moon & lazy clouds
    s += rect(75, 85, 210, 250, "#0c1228", 4, 1, "#4a5b88")
    s += E(155, 165, 30, 30, "#faeeb8", 0)
    s += rect(75, 205, 210, 8, "#4a5b88", 2) + rect(176, 85, 8, 250, "#4a5b88", 2)
    # Spinning ceiling fan blades
    ang = t * 6.0
    s += rect(634, 0, 12, 55, "#3b4254", 3)
    s += E(640, 60, 24, 12, "#556078", 3)
    dx = math.cos(ang) * 145
    s += P(f"M{640-dx:.0f},62 L{640+dx:.0f},62", "none", 9, "#6d7894")
    # Messy study desk, monitor with blank project, crumpled paper
    s += rect(360, 462, 540, 32, "#61412b", 4)
    s += rect(380, 494, 24, 128, "#3e2718", 3) + rect(856, 494, 24, 128, "#3e2718", 3)
    s += rect(465, 282, 265, 162, "#121722", 5, 1, "#54d6ff")
    s += rect(580, 444, 34, 18, "#3a4052", 3)
    s += text(597, 348, "LAYER 1", 21, "#66f5ff", 0)
    s += text(597, 386, "0% DONE", 20, "#ff687d", 0)
    s += glow(600, 360, 240, "#4cd8ff", 0.14 * pulse)
    # Calendar on wall + empty chai cup + notebook
    s += rect(960, 120, 195, 180, "#f2ead8", 4, 1, INK)
    s += rect(960, 120, 195, 42, "#d93a32", 3, 1, INK)
    s += text(1058, 148, "365 DAYS", 20, "#ffffff", 0)
    s += text(1058, 222, "KAL", 34, INK, -3) + text(1058, 264, "PAKKA!", 22, "#c83228", 2)
    s += rect(770, 430, 36, 32, "#e89238", 3)
    # Crumpled paper balls on floor
    for px, py in ((290, 565), (960, 580), (1035, 555)):
        s += E(px, py, 16, 13, "#ebe4d2", 3)
    return s, vignette(0.36)


def school_backbench_doodles(t, o):
    s = rect(0, 0, W, H, "#e8d8b0", 0)
    s += stains(42, 7, "#d4bf8d", (0, 0, W, 520), 0.25)
    s += ticks(44, 16, (0, 0, W, 520), 0.22)
    s += rect(0, 520, W, 200, "#b89668", 4)
    # Blackboard
    s += rect(270, 65, 740, 285, "#234232", 6, 1, "#6b4226")
    s += text(640, 142, "CHAPTER 4: ALGEBRA", 28, "#f0f4e8", 0)
    s += text(640, 200, "x + y = NO CARTOONS", 21, "#ffd970", 0)
    s += P("M340,295 L490,260 L460,315 Z", "#ffffff", 2, "#8fd6a8", 0.45)
    # Backbench desks & comic doodle notebook
    for bx in (170, 520, 860):
        s += rect(bx, 455, 250, 26, "#8c5630", 4)
        s += rect(bx + 18, 481, 20, 115, "#5a351c", 3) + rect(bx + 212, 481, 20, 115, "#5a351c", 3)
    # Open notebook with doodle
    s += rect(565, 428, 150, 28, "#faf6eb", 3)
    s += rect(80, 110, 120, 160, "#87ceeb", 4, 1, "#6b4226")
    return s, vignette(0.24)


def rooftop_sky_confession(t, o):
    s = sky("#4fa8e8", "#bce3fa")
    # Slowly drifting clouds
    cshift = (t * 14.0) % 1600
    for cx, cy, sc in ((210, 140, 1.0), (680, 110, 1.2), (1090, 165, 0.9)):
        rx = ((cx + cshift) % 1560) - 160
        s += E(rx, cy, 78 * sc, 34 * sc, "#ffffff", 0, 0.92)
        s += E(rx - 44 * sc, cy + 12 * sc, 52 * sc, 24 * sc, "#ffffff", 0, 0.9)
        s += E(rx + 46 * sc, cy + 14 * sc, 55 * sc, 26 * sc, "#ffffff", 0, 0.9)
    # Far city skyline silhouettes
    for x, h in ((40, 170), (140, 230), (260, 145), (920, 210), (1040, 260), (1150, 180)):
        s += rect(x, 480 - h, 90, h, "#6b8db5", 2, 0.55)
    # Rooftop floor & warm terracotta parapet wall
    s += rect(0, 468, W, 52, "#d46f4d", 4)
    s += ticks(88, 14, (0, 470, W, 520), 0.3)
    s += rect(0, 520, W, 200, "#b59d84", 4)
    s += rect(1080, 395, 110, 73, "#8a6d5c", 4)  # water tank box prop
    return s, vignette(0.18)


def desi_living_room_chaos(t, o):
    s = rect(0, 0, W, H, "#f3dfb8", 0)
    s += stains(71, 8, "#dfc392", (0, 0, W, 520), 0.28)
    s += rect(0, 520, W, 200, "#8f6548", 4)
    # Framed family photo + wall clock
    s += rect(120, 110, 150, 115, "#e6f2ff", 5, 1, "#5c3b20")
    s += E(195, 165, 22, 22, "#f0b48a", 2)
    # Doorway glow on right
    s += rect(990, 130, 195, 390, "#4a2c1c", 5)
    s += rect(1010, 150, 155, 370, "#ffcf7d", 0, 0.45)
    # Living room sofa + teapoy
    s += rect(340, 370, 540, 155, "#b84438", 5)
    s += rect(320, 415, 50, 110, "#913026", 4) + rect(850, 415, 50, 110, "#913026", 4)
    s += rect(495, 550, 230, 26, "#5e3c24", 4)
    s += E(610, 542, 26, 12, "#ffffff", 2)
    return s, vignette(0.25)


def register(scenes: dict):
    scenes.update({
        "spotlight_confession_stage": spotlight_confession_stage,
        "midnight_lazy_desk": midnight_lazy_desk,
        "school_backbench_doodles": school_backbench_doodles,
        "rooftop_sky_confession": rooftop_sky_confession,
        "desi_living_room_chaos": desi_living_room_chaos,
    })
