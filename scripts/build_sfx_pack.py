"""Generate a reusable copyright-free Foley SFX pack using ffmpeg synthesis.

No external downloads or licenses needed. Outputs 44.1 kHz mono WAV files to assets/sfx/.
Drop your own custom .wav/.mp3 SFX files into assets/sfx/ anytime to override or extend.

Usage:
  python3 scripts/build_sfx_pack.py --out assets/sfx
"""
import argparse
import os
import subprocess

SFX_RECIPES = {
    # Signature Zack D camera whip-pan whoosh
    "whoosh_whip.wav": [
        "-f", "lavfi", "-i", "anoisesrc=color=pink:duration=0.45:amplitude=0.7",
        "-af", "bandpass=f=650:width_type=h:w=900,afade=t=in:st=0:d=0.14,afade=t=out:st=0.18:d=0.27,volume=0.9"
    ],
    # Outline highlight / floating number pop
    "pop_ui.wav": [
        "-f", "lavfi", "-i", "sine=frequency=520:duration=0.12",
        "-af", "asetrate=44100*1.45,aresample=44100,afade=t=in:st=0:d=0.008,afade=t=out:st=0.03:d=0.09,volume=0.65"
    ],
    # Switch / button / shutter click
    "click_switch.wav": [
        "-f", "lavfi", "-i", "anoisesrc=color=white:duration=0.05:amplitude=0.9",
        "-af", "highpass=f=1800,lowpass=f=6500,afade=t=out:st=0.004:d=0.046,volume=0.75"
    ],
    # Dramatic impact / drop thud
    "impact_thud.wav": [
        "-f", "lavfi", "-i", "sine=frequency=110:duration=0.55",
        "-af", "asetrate=44100*0.72,aresample=44100,lowpass=f=220,afade=t=in:st=0:d=0.005,afade=t=out:st=0.04:d=0.5,volume=1.0"
    ],
    # Suspense tension riser
    "riser_tension.wav": [
        "-f", "lavfi", "-i", "anoisesrc=color=brown:duration=2.2:amplitude=0.6",
        "-af", "highpass=f=200,lowpass=f=1800,afade=t=in:st=0:d=2.0,afade=t=out:st=2.05:d=0.15,volume=0.7"
    ],
    # Soft fire / crackle bed (loopable)
    "fire_crackle.wav": [
        "-f", "lavfi", "-i", "anoisesrc=color=brown:duration=4.0:amplitude=0.35",
        "-af", "highpass=f=350,lowpass=f=2600,tremolo=f=14:d=0.65,volume=0.55"
    ],
    # Emotional heartbeat double-thump
    "heartbeat.wav": [
        "-f", "lavfi", "-i", "aevalsrc='0.7*sin(2*PI*55*t)*exp(-18*mod(t,0.95))+0.45*sin(2*PI*48*t)*exp(-20*mod(t+0.68,0.95))':s=44100:d=3.8",
        "-af", "lowpass=f=160,volume=0.95"
    ],
    # Discovery / payoff subtle chime
    "ding_reveal.wav": [
        "-f", "lavfi", "-i", "sine=frequency=1046.5:duration=0.9",
        "-af", "afade=t=in:st=0:d=0.01,afade=t=out:st=0.05:d=0.85,volume=0.4"
    ],
    # Macro letter / paper rustle
    "paper_rustle.wav": [
        "-f", "lavfi", "-i", "anoisesrc=color=white:duration=0.35:amplitude=0.35",
        "-af", "bandpass=f=2800:width_type=h:w=1800,tremolo=f=22:d=0.6,afade=t=in:st=0:d=0.05,afade=t=out:st=0.15:d=0.2,volume=0.55"
    ],
    # Subtle room tone bed
    "room_tone.wav": [
        "-f", "lavfi", "-i", "anoisesrc=color=pink:duration=6.0:amplitude=0.03",
        "-af", "lowpass=f=420,volume=0.6"
    ],
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build procedural CC0 Foley SFX pack with ffmpeg")
    parser.add_argument("--out", default="assets/sfx", help="Output directory")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing files")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    for name, recipe in SFX_RECIPES.items():
        path = os.path.join(args.out, name)
        if os.path.exists(path) and not args.overwrite:
            print(f"SKIP {name} (already exists)")
            continue
        cmd = ["ffmpeg", "-y", "-v", "error", *recipe, "-ar", "44100", "-ac", "1", path]
        subprocess.check_call(cmd)
        print(f"OK   {name} ({os.path.getsize(path):,} bytes)")


if __name__ == "__main__":
    main()
