"""Custom school characters extending Red's exact skeleton in studio/scripts/crew.py.

Adds:
  - principal : Stern balding principal (brown suit, red tie, thick round spectacles, bushy grey mustache)
  - rocky     : Classic backbencher badmash (spiky hair, red headband, popped-collar school uniform)
  - peon      : Sleepy school peon / Kaka (khaki uniform, peaked cap, grey mustache)

Any new script character or role can be registered in custom_chars/*.py via register(PEOPLE, OUTFITS, HOOKS).
"""
import crew
from hero import P, E, F, INK

EXTRA_OUTFITS = {
    "principal_suit": ("#5c3d2e", "#3d271c", "#2d282c", False, False),
    "rocky_school":   ("#faf5ea", "#c83232", "#2e3558", False, False),
    "peon_khaki":     ("#b5a068", "#7c683c", "#6c5d3a", False, False),
}

EXTRA_PEOPLE = {
    "principal": dict(skin="#dfa376", hair="#565258", style="bald", wear="principal_suit", size=1.16, wide=1.16),
    "rocky":     dict(skin="#c98b60", hair="#1f1116", style="cap",  wear="rocky_school",   size=1.02, wide=1.04),
    "peon":      dict(skin="#c6895a", hair="#6a6566", style="bald", wear="peon_khaki",     size=1.06, wide=1.10),
}

# Patch crew.head() cleanly once so our custom characters get crisp detailed glasses, mustaches, ties, caps & headbands!
_ORIG_HEAD = crew.head
_ORIG_TORSO = crew.torso


def _custom_head(c, expr, mouth_, look, blink, tilt, hx=0, hy=0, turn=0):
    s = _ORIG_HEAD(c, expr, mouth_, look, blink, tilt, hx, hy, turn)
    nm = c.get("name", "")
    extra = ""
    if nm == "principal":
        # Thick round principal spectacles + bushy grey mustache + forehead wrinkle lines
        extra = (
            P("M852,316 a38,34 0 1,0 76,0 a38,34 0 1,0 -76,0", "none", 7, "#1a1418")
            + P("M958,316 a38,34 0 1,0 76,0 a38,34 0 1,0 -76,0", "none", 7, "#1a1418")
            + P("M928,314 h30 M852,312 l-46,-10 M1034,312 l46,-10", "none", 6, "#1a1418")
            # Bushy stern grey mustache
            + P("M866,386 Q904,352 942,374 Q978,352 1018,386 Q978,402 942,390 Q904,402 866,386Z", "#68666e", 4)
            # Side grey tufts
            + E(812, 290, 22, 34, "#74727a", 3)
            + E(1078, 290, 22, 34, "#74727a", 3)
            # Angry forehead vein creases
            + P("M915,244 q30,-10 60,0 M924,258 q22,-6 44,0", "none", 3)
        )
    elif nm == "rocky":
        # Spiky hair silhouette + bold red badmash headband + band-aid on cheek
        extra = (
            P("M800,290 L820,168 L875,210 L908,136 L952,200 L995,134 L1030,206 L1085,168 L1095,295Z", "#1e1015", 4)
            + P("M796,262 Q945,222 1094,262 L1092,290 Q945,252 798,290Z", "#c82d2d", 4)
            # Headband flying tails
            + P("M1088,274 L1145,256 L1132,286 L1152,302 L1088,288Z", "#c82d2d", 4)
            # Classic mischievous cheek bandage
            + P("M842,388 l32,-12 l7,18 l-32,12Z", "#f4dec4", 2)
        )
    elif nm == "peon":
        # Khaki peaked peon cap + neat salt-pepper mustache
        extra = (
            P("M804,256 Q945,152 1086,256 L1076,274 Q945,232 814,274Z", "#7d6b3f", 4)
            + P("M780,268 Q945,242 1110,268 Q945,288 780,268Z", "#2b2218", 4)
            + E(945, 214, 14, 14, "#d4a63a", 3)  # brass cap badge
            + P("M886,386 Q916,364 942,378 Q970,364 1002,386 Q970,394 942,388 Q914,394 886,386Z", "#5c5a60", 3)
        )
    if not extra:
        return s
    # Inject inside the head's translate/rotate group right before its closing </g>
    idx = s.rfind("</g>")
    if idx != -1:
        return s[:idx] + f'<g transform="translate({turn},0)">{extra}</g>' + s[idx:]
    return s


def _custom_torso(c, wear):
    s = _ORIG_TORSO(c, wear)
    nm = c.get("name", "")
    if nm == "principal":
        # White shirt V + crimson tie + jacket lapels + gold buttons
        s += (
            P("M902,482 L945,568 L988,482Z", "#f6f2e8", 3)
            + P("M934,504 h22 l12,118 -23,32 -23,-32Z", "#a8242c", 4)
            + P("M866,482 L928,588 L900,598 L832,502Z", "#422a20", 3)
            + P("M1024,482 L962,588 L990,598 L1058,502Z", "#422a20", 3)
            + E(945, 678, 8, 8, "#d4a63a", 2)
            + E(945, 718, 8, 8, "#d4a63a", 2)
        )
    elif nm == "rocky":
        # Cool open collar + school badge
        s += (
            P("M916,498 h20 l8,98 -18,22 -18,-22Z", "#3058a8", 3)
            + P("M996,554 h30 v32 l-15,12 -15,-12Z", "#c83232", 3)
        )
    elif nm == "peon":
        # Brass pocket buttons + utility belt
        s += (
            P("M836,690 Q945,708 1054,690 v22 Q945,730 836,712Z", "#3a2818", 3)
            + P("M926,694 h38 v20 h-38Z", "#d4a63a", 3)
            + E(884, 575, 22, 18, "#9c8854", 3)
            + E(1006, 575, 22, 18, "#9c8854", 3)
        )
    return s


def register():
    crew.OUTFITS.update(EXTRA_OUTFITS)
    crew.PEOPLE.update(EXTRA_PEOPLE)
    crew.head = _custom_head
    crew.torso = _custom_torso
    return list(EXTRA_PEOPLE.keys())
