"""Example custom background showing how to add a brand-new painted scene per story beat."""
import math
import bg


def chai_stall_night(t, o):
    # 1. Night sky + low-contrast distant silhouette layer
    s = bg.sky("#0b1830", "#1e3b55")
    s += bg.E(1040, 130, 56, 56, "#f7e8a8", 0, 0.92)
    s += bg.E(1058, 122, 46, 46, "#11243f", 0, 1.0)
    for x in (110, 290, 880, 1110):
        s += bg.block(x, 490, 140, 190, "#172c44", rows=2, cols=2, roof=True)

    # 2. Ground road + perspective lines
    s += bg.rect(0, 490, 1280, 230, "#242230", 0)
    s += bg.P("M0,565 Q640,545 1280,565", "none", 3, "#120508", 0.7)
    s += bg.ticks(7, 45, (0, 500, 1280, 720), 0.22)

    # 3. Stall structure + warm diagonal light cone (mood contrast!)
    s += bg.glow(540, 390, 340, "#ffbe55", 0.48)
    s += bg.rect(340, 250, 420, 270, "#5e3628", 4)
    s += bg.rect(340, 250, 420, 270, "#2a120d", 0, 0.28)
    # Slanted corrugated roof
    s += bg.poly([(300, 260), (790, 235), (760, 200), (330, 220)], "#8a422c", 4)
    # Glowing counter window + chalkboard menu prop
    s += bg.rect(380, 300, 340, 120, "#ffd884", 3)
    s += bg.rect(380, 415, 340, 105, "#4a2a1e", 3)
    s += bg.rect(810, 280, 125, 165, "#1f3528", 4)
    s += bg.text(872, 330, "CHAI", 28, "#f7f3df", -3)
    s += bg.text(872, 370, "Rs 10", 26, "#ffd36a", -3)
    s += bg.text(872, 410, "SAMOSA", 20, "#f7f3df", -3)

    # 4. Hanging bulb + animated steam on ones!
    s += bg.lamp(550, 265, "#ffd86a")
    s += bg.rect(470, 378, 56, 38, "#8c8f96", 3)  # steel kettle
    for k in range(3):
        drift = math.sin(t * 2.8 + k * 2.1) * 10
        rise = (t * 22 + k * 20) % 52
        s += bg.E(498 + drift, 368 - rise, 11 + rise * 0.14, 8, "#ffffff", 0, max(0.05, 0.42 - rise / 140))

    # 5. Wooden bench + contact shadow
    s += bg.shadow(640, 560, 240)
    s += bg.bench(140, 555, 0.85, "#6b4428")

    # 6. Foreground dark silhouette vignette
    front = bg.vignette(0.45)
    return s, front


def register(SCENES):
    SCENES["chai_stall_night"] = chai_stall_night
