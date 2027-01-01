"""Custom Comedy Cast for ep02_animation_backchodi (fresh outfits, zero repeats!)."""
import crew
from hero import P, E, F, INK

NEW_OUTFITS = {
    "adi_hoodie":      ("#238b96", "#165c64", "#22293a", False, False),
    "monty_bomber":    ("#df9e2c", "#2d2a32", "#2c3448", False, False),
    "desimummy_saree": ("#c43868", None,      "#8e2248", True,  False),
}

NEW_PEOPLE = {
    "adi":       dict(skin="#e3a87b", hair="#1c1419", style="flick", wear="adi_hoodie",      size=1.00, wide=1.00),
    "monty":     dict(skin="#c98c60", hair="#221218", style="cap",   wear="monty_bomber",    size=1.04, wide=1.05),
    "desimummy": dict(skin="#e6b07c", hair="#26131d", style="bun",   wear="desimummy_saree", size=1.10, wide=1.04),
}

_PREV_HEAD = crew.head
_PREV_TORSO = crew.torso


def _bc_head(c, expr, mouth_, look, blink, tilt, hx=0, hy=0, turn=0):
    s = _PREV_HEAD(c, expr, mouth_, look, blink, tilt, hx, hy, turn)
    nm = c.get("name", "")
    extra = ""
    if nm == "adi":
        # Orange creator headphones resting cleanly around head + anime headband vibe
        extra = (
            P("M796,315 C805,155 1085,155 1094,315", "none", 11, "#f07828")
            + E(794, 348, 22, 34, "#f07828", 4)
            + E(1096, 348, 22, 34, "#f07828", 4)
            + E(794, 348, 10, 18, "#262834", 2)
            + E(1096, 348, 10, 18, "#262834", 2)
        )
    elif nm == "monty":
        # Cool dark tinted sunglasses + backward cap brim
        extra = (
            P("M836,288 h88 l-8,46 h-72Z", "#1e1f28", 3)
            + P("M966,288 h88 l-8,46 h-72Z", "#1e1f28", 3)
            + P("M924,298 h42 M812,294 l24,4 M1054,298 l24,-4", "none", 5, "#111")
            + P("M848,296 l26,12 M978,296 l26,12", "none", 3, "#8ce8ff", 0.7)
            + P("M1045,212 L1140,224 L1132,246 L1042,232Z", "#e84a38", 3)
        )
    elif nm == "desimummy":
        # Traditional bindi + gold jhumkas
        extra = (
            E(945, 272, 8, 8, "#b81d2c", 2)
            + E(798, 396, 10, 13, "#f2c042", 2.5)
            + E(1092, 396, 10, 13, "#f2c042", 2.5)
        )
    if not extra:
        return s
    idx = s.rfind("</g>")
    if idx != -1:
        return s[:idx] + f'<g transform="translate({turn},0)">{extra}</g>' + s[idx:]
    return s


def _bc_torso(c, wear):
    s = _PREV_TORSO(c, wear)
    nm = c.get("name", "")
    if nm == "adi":
        # Hoodie drawstrings & lightning emblem
        s += (
            P("M912,510 l-6,84 M978,510 l6,84", "none", 5, "#f4f6f8")
            + P("M952,585 l-20,38 h18 l-12,38 l34,-48 h-20Z", "#ffd84d", 2.5)
        )
    elif nm == "monty":
        # Zipper bomber jacket stripes
        s += (
            P("M945,500 v320", "none", 5, "#232530")
            + P("M825,525 l28,280 M1065,525 l-28,280", "none", 6, "#f7efe0", 0.75)
        )
    elif nm == "desimummy":
        # Gold saree pallu border
        s += P("M1136,534 L758,686", "none", 10, "#e5b844", 0.9)
    return s


def register():
    crew.OUTFITS.update(NEW_OUTFITS)
    crew.PEOPLE.update(NEW_PEOPLE)
    crew.head = _bc_head
    crew.torso = _bc_torso
    return list(NEW_PEOPLE.keys())
