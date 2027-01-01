"""5 Vibrant Desi Comedy Painted Backgrounds for ep02_animation_backchodi."""
import math
import bg
from bg import P, F, E, rect, poly, text, ticks, stains, glow, sky, vignette, shadow, INK

W, H = 1280, 720


def adi_creator_den(t, o):
    pulse = 0.65 + 0.35 * math.sin(t * 4.0)
    s = rect(0, 0, W, H, "#1c2238", 0)
    s += stains(11, 8, "#293354", (0, 0, W, H), 0.3)
    s += rect(0, 520, W, 200, "#2b2024", 4)
    # Moonlit window
    s += rect(70, 95, 220, 260, "#101830", 5, 1, "#4c5c88")
    s += E(145, 165, 28, 28, "#f7efc8", 0)
    s += rect(70, 222, 220, 10, "#4c5c88", 2) + rect(175, 95, 10, 260, "#4c5c88", 2)
    # Neon RGB led desk glow
    s += glow(720, 390, 260, "#2cf0ff", 0.18 * pulse)
    s += glow(980, 360, 200, "#ff4da6", 0.14 * pulse)
    # Corkboard with "DAY 1" sticky notes!
    s += rect(890, 80, 310, 210, "#9c6d42", 4, 1, "#4a2c16")
    s += rect(915, 105, 86, 82, "#ffe85e", 2, 1, "#a89020") + text(958, 152, "DAY 1", 20, INK, -4)
    s += rect(1020, 112, 92, 82, "#ff8eb8", 2, 1, "#a0305a") + text(1066, 158, "KAL SE!", 17, INK, 3)
    s += rect(950, 198, 110, 72, "#9cff8e", 2, 1, "#38882c") + text(1005, 240, "VIRAL!!", 20, INK, -2)
    # Creator desk + dual monitors
    s += rect(410, 468, 490, 28, "#563b28", 4)
    s += rect(430, 496, 26, 130, "#3b2618", 3) + rect(852, 496, 26, 130, "#3b2618", 3)
    s += rect(495, 290, 245, 152, "#151924", 5, 1, "#2cf0ff")
    s += rect(630, 442, 40, 26, "#3a4052", 3)
    s += text(618, 362, "NEW CHANNEL", 21, "#5cffd6", 0)
    s += text(618, 396, "LOADING...", 18, "#ffd24d", 0)
    # Steaming chai mug on desk
    s += rect(782, 434, 34, 34, "#e84a38", 3)
    for k in range(3):
        rise = (t * 28 + k * 14) % 42
        s += E(799 + math.sin(t * 4 + k) * 5, 424 - rise, 6, 4, "#ffffff", 0, max(0.05, 0.45 - rise / 90))
    return s, bg.vignette(0.4)


def tapri_dusk_addah(t, o):
    s = sky("#3d2864", "#ea7a42")
    s += glow(260, 260, 220, "#ffaa44", 0.3)
    s += rect(0, 520, W, 200, "#352826", 4)
    s += ticks(24, 14, (0, 530, W, H), 0.35)
    # Wooden tapri hut + board
    s += rect(40, 185, 390, 335, "#6b4328", 4)
    s += rect(20, 148, 430, 46, "#3d2214", 4)
    s += rect(880, 240, 290, 130, "#243b2c", 4, 1, "#ffd24d")
    s += text(1025, 294, "BRO TEA CORNER", 24, "#ffd24d", -2)
    s += text(1025, 336, "FREE GYAAN Rs 0", 20, "#ffffff", -2)
    # Warm swinging bulbs on ones
    for bx in (150, 310, 560, 780, 990):
        bop = 0.7 + 0.3 * math.sin(t * 5.0 + bx)
        s += glow(bx, 128, 52, "#ffd95e", 0.45 * bop)
        s += E(bx, 128, 10, 12, "#fff3a0", 2)
    s += rect(470, 455, 280, 26, "#784c2c", 3)  # wooden bench
    return s, bg.vignette(0.32)


def adi_3am_meltdown(t, o):
    blink_err = (int(t * 4) % 2) == 0
    s = rect(0, 0, W, H, "#24141c", 0)
    s += stains(31, 10, "#401824", (0, 0, W, H), 0.4)
    s += rect(0, 510, W, 210, "#331e24", 4)
    # Giant frantic 3:14 AM wall clock
    s += E(230, 185, 76, 76, "#f7f2e4", 5)
    s += P("M230,185 L230,136 M230,185 L270,196", "none", 6, "#c82828")
    s += text(230, 296, "3:14 AM", 28, "#ff6868", -3)
    # Crumpled paper storm + overheating laptop
    s += rect(350, 455, 580, 30, "#4f3224", 4)
    s += poly([(490, 455), (520, 315), (760, 315), (790, 455)], "#232838", 4)
    s += rect(526, 322, 228, 118, "#180c12", 3)
    s += text(640, 374, "0.2 FPS" if blink_err else "OUT OF RAM!", 28, "#ff4848" if blink_err else "#ffd24d", 0)
    # Steam waves rising from laptop!
    for i in range(4):
        sh = (t * 36 + i * 18) % 55
        s += P(f"M{560 + i*50},305 q-12,{-sh*0.5:.0f} 0,{-sh:.0f}", "none", 4, "#ff9050", max(0.1, 0.7 - sh/60))
    # Stack of cups
    for ci in range(4):
        s += rect(840 + ci * 12, 420 - ci * 22, 32, 26, "#f2ede2", 2)
    return s, bg.vignette(0.5)


def mummy_raid_doorway(t, o):
    s = rect(0, 0, W, H, "#f5d782", 0)
    s += rect(0, 520, W, 200, "#c8965c", 4)
    # Open doorway with dramatic comic sunburst rays!
    s += rect(140, 80, 330, 440, "#3b2316", 5)
    for k in range(12):
        ang = k * 30 + (t * 35) % 30
        rad = math.radians(ang)
        x2, y2 = 305 + math.cos(rad) * 520, 290 + math.sin(rad) * 520
        s += P(f"M305,290 L{x2:.0f},{y2:.0f}", "none", 16, "#ffea99", 0.35)
    # Funny wall calendar: "DHANIYA ALERT"
    s += rect(860, 120, 240, 185, "#ffffff", 4)
    s += rect(860, 120, 240, 50, "#c82d2d", 4)
    s += text(980, 155, "MUMMY LIST", 22, "#ffffff", 0)
    s += text(980, 224, "1. DHANIYA", 26, "#24141a", -2)
    s += text(980, 268, "2. AATA 5KG", 22, "#24141a", -2)
    return s, bg.vignette(0.25)


def hype_comeback_stage(t, o):
    s = sky("#0b0f24", "#1b1136")
    s += rect(0, 535, W, 185, "#14182e", 4)
    # Sweeping stage spotlights on ones
    sw1 = math.sin(t * 2.5) * 180
    sw2 = math.cos(t * 2.1) * 160
    s += bg.beam([(240, 0), (500 + sw1, 560), (740 + sw1, 560)], "#3ef7ff", 0.22)
    s += bg.beam([(1040, 0), (540 + sw2, 560), (780 + sw2, 560)], "#ffd34d", 0.22)
    s += glow(640, 320, 320, "#ff4da6", 0.24)
    # Neon sign: "AB SAHI TIME HAI!"
    s += rect(390, 96, 500, 92, "#121024", 4, 1, "#ffd34d")
    s += text(640, 155, "AB SAHI TIME HAI!", 36, "#ffd34d", 0)
    # Rising sparks on ones
    for i in range(10):
        px = 140 + ((i * 117) % 1000)
        py = 520 - ((t * 85 + i * 53) % 420)
        s += E(px, py, 5, 5, "#ffd34d" if i % 2 == 0 else "#5ef2ff", 0, 0.75)
    return s, bg.vignette(0.35)


def register(SCENES):
    SCENES["adi_creator_den"] = adi_creator_den
    SCENES["tapri_dusk_addah"] = tapri_dusk_addah
    SCENES["adi_3am_meltdown"] = adi_3am_meltdown
    SCENES["mummy_raid_doorway"] = mummy_raid_doorway
    SCENES["hype_comeback_stage"] = hype_comeback_stage
