#!/usr/bin/env python3
"""RelateFiles Short (ep03_arkhipov_short) — 1080x1920 vertical documentary w/ NEW Emerald Blazer Host, NO black bg, NO dot-grid, NO captions."""
import base64
import json
import math
import os
import subprocess
import sys
import urllib.parse
import urllib.request
import wave
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

W, H, FPS = 1080, 1920, 24


def fdur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", p], text=True).strip())


def synth_vo(full_text, out_mp3):
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    vid = "4b4ab9061658421489a402924cb38bb0"
    if api_key:
        for m in ("s2.1-pro-free", "s3-pro-free"):
            try:
                req = urllib.request.Request(
                    "https://api.fish.audio/v1/tts",
                    data=json.dumps({"text": full_text, "reference_id": vid, "format": "mp3"}).encode(),
                    method="POST",
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "model": m, "User-Agent": "rf-short/1.0"}
                )
                with urllib.request.urlopen(req, timeout=28) as r:
                    d = r.read()
                if len(d) > 3000:
                    open(out_mp3, "wb").write(d)
                    print("[VO OK]", m, len(d), flush=True)
                    return m
            except Exception as e:
                print("[VO WARN]", m, e, flush=True)
    subprocess.check_call([sys.executable, "-m", "edge_tts", "--voice", "hi-IN-MadhurNeural", "--rate=+2%", "--text", full_text, "--write-media", out_mp3])
    return "edge-tts"


def fetch_pd_photo(query, dst):
    try:
        u = f"https://en.wikipedia.org/w/api.php?action=query&titles={urllib.parse.quote(query)}&prop=pageimages&pithumbsize=900&format=json"
        req = urllib.request.Request(u, headers={"User-Agent": "RelateFilesDocBot/1.0 (https://youtube.com/@therelatefiles)"})
        res = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
        pages = res.get("query", {}).get("pages", {})
        for pg in pages.values():
            src = pg.get("thumbnail", {}).get("source")
            if src:
                req2 = urllib.request.Request(src, headers={"User-Agent": "RelateFilesDocBot/1.0"})
                open(dst, "wb").write(urllib.request.urlopen(req2, timeout=20).read())
                print("[PHOTO OK]", query, os.path.getsize(dst))
                return True
    except Exception as e:
        print("[PHOTO WARN]", query, e)
    Image.new("RGB", (800, 600), (42, 48, 56)).save(dst, "JPEG")
    return False


def build_audio(out_dir):
    LINES = [
        "27 October 1962 — samundar ki 590 feet gehraai mein ek aadmi ne poori duniya ko khatam hone se bacha liya.",
        "Cuban Missile Crisis ke dauran, American destroyers ne Soviet submarine B-59 par depth charges girane shuru kiye.",
        "Andar taapman 52 degree paar kar chuka tha, radio band tha, aur captain ko laga ki teesra vishwayuddh shuru ho chuka hai.",
        "Command room mein do seniors ne nuclear torpedo chalane ke liye Haan mein vote de diya — bas ek aakhri sign baaki tha.",
        "Lekin second-in-command Vasili Arkhipov ne akelapan aur dabav jhelkar shaanti se 'Na' kaha, jisse aaj bhi hum zinda hain."
    ]
    full_text = " ".join(LINES)
    raw_mp3 = os.path.join(out_dir, "vo_raw.mp3")
    vo_wav = os.path.join(out_dir, "vo.wav")
    synth_vo(full_text, raw_mp3)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", raw_mp3,
        "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse",
        "-ar", "48000", "-ac", "1", vo_wav
    ])
    dur = fdur(vo_wav)
    lens = [len(x) for x in LINES]
    tot = sum(lens)
    segs = []
    t = 0.0
    for i in range(len(LINES)):
        d = (lens[i] / tot) * dur
        segs.append({"idx": i, "start": round(t, 3), "end": round(t + d, 3), "dur": round(d, 3)})
        t += d
    total_dur = round(dur + 0.65, 3)
    segs[-1]["end"] = total_dur
    segs[-1]["dur"] = round(total_dur - segs[-1]["start"], 3)

    sr = 48000
    n = int(total_dur * sr)
    ts = np.arange(n) / sr
    drone = 0.09 * np.sin(2 * np.pi * 52 * ts) + 0.04 * np.sin(2 * np.pi * 78 * ts)
    for pt in range(1, int(total_dur), 3):
        i0 = int(pt * sr)
        ln = min(int(1.2 * sr), n - i0)
        tt = np.arange(ln) / sr
        drone[i0:i0+ln] += 0.22 * np.sin(2 * np.pi * 1320 * tt) * np.exp(-tt * 4.5)
    bed_wav = os.path.join(out_dir, "sonar_bed.wav")
    with wave.open(bed_wav, "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.column_stack([drone, drone]) * 32767).astype(np.int16).tobytes())

    mix = os.path.join(out_dir, "final_mix.m4a")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", vo_wav, "-i", bed_wav,
        "-filter_complex", f"[0:a]apad=whole_dur={total_dur},volume=1.15[v];[1:a]volume=0.45[b];[v][b]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[o]",
        "-map", "[o]", "-t", str(total_dur), "-c:a", "aac", "-b:a", "192k", mix
    ])
    return total_dur, segs, mix


def render_visual_chapter(kind, dur, sub_photo_b64, ark_photo_b64, out_mp4, fonts_css):
    nf = max(12, int(round(dur * FPS)))
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": W, "height": H})
        ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", out_mp4], stdin=subprocess.PIPE)
        for fi in range(nf):
            t = fi / FPS
            u = fi / max(1, nf - 1)
            if kind == "map_route":
                dash_off = max(0, int((1.0 - min(1.0, u * 1.4)) * 780))
                sw_ang = (t * 95) % 360
                sx = 540 + int(math.cos(math.radians(sw_ang)) * 380)
                sy = 960 + int(math.sin(math.radians(sw_ang)) * 380)
                ring_r = 180 + int((t * 180) % 260)
                svg = (
                    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{fonts_css}'
                    '<defs><radialGradient id="ocean" cx="50%" cy="48%" r="75%"><stop offset="0%" stop-color="#1b344d"/><stop offset="100%" stop-color="#0d1b2a"/></radialGradient></defs>'
                    f'<rect width="{W}" height="{H}" fill="url(#ocean)"/>'
                    f'<circle cx="540" cy="960" r="{ring_r}" fill="none" stroke="#ef4444" stroke-width="5" opacity="0.45"/>'
                    '<circle cx="540" cy="960" r="380" fill="none" stroke="#38bdf8" stroke-width="3" opacity="0.28"/>'
                    f'<path d="M540,960 L{sx},{sy}" stroke="#38bdf8" stroke-width="4" opacity="0.5"/>'
                    f'<path d="M180,440 Q380,490 420,660 Q480,820 540,960" fill="none" stroke="#f59e0b" stroke-width="10" stroke-dasharray="18 12" stroke-dashoffset="{dash_off}"/>'
                    '<circle cx="540" cy="960" r="22" fill="#ef4444" stroke="#ffffff" stroke-width="5"/>'
                    '<rect x="120" y="210" width="840" height="120" rx="20" fill="#7f1d1d" stroke="#fca5a5" stroke-width="3"/>'
                    '<text x="540" y="286" font-family="AntonF" font-size="56" text-anchor="middle" fill="#ffffff" letter-spacing="2">SARGASSO SEA - 590 FT DEEP</text>'
                    '<rect x="150" y="1500" width="780" height="150" rx="20" fill="#f3ebd3" stroke="#78350f" stroke-width="5"/>'
                    '<text x="540" y="1572" font-family="KhandF" font-size="56" font-weight="bold" text-anchor="middle" fill="#991b1b">SOVIET SUB B-59 BLOCKADE</text>'
                    '<text x="540" y="1626" font-family="AntonF" font-size="34" text-anchor="middle" fill="#1e293b" letter-spacing="2">OCTOBER 27, 1962 - NO RADIO CONTACT</text>'
                    '</svg>'
                )
            elif kind == "vox_collage":
                pan_y = -int(u * 35)
                svg = (
                    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{fonts_css}'
                    f'<rect width="{W}" height="{H}" fill="#efe5cc"/>'
                    f'<rect x="40" y="40" width="{W-80}" height="{H-80}" fill="none" stroke="#c8b896" stroke-width="4"/>'
                    '<rect x="115" y="220" width="850" height="110" rx="14" fill="#991b1b"/>'
                    '<text x="540" y="294" font-family="AntonF" font-size="58" text-anchor="middle" fill="#fef08a" letter-spacing="2">DECLASSIFIED ORDERS - 52C HULL</text>'
                    f'<g transform="translate(0,{pan_y}) rotate(-2.5 540 820)">'
                    '<rect x="125" y="430" width="830" height="680" rx="10" fill="#faf6ea" stroke="#44403c" stroke-width="6"/>'
                    f'<image href="data:image/jpeg;base64,{sub_photo_b64}" x="155" y="460" width="770" height="500" preserveAspectRatio="xMidYMid slice"/>'
                    '<circle cx="540" cy="435" r="22" fill="#dc2626" stroke="#111" stroke-width="4"/>'
                    '<text x="540" y="1055" font-family="AntonF" font-size="48" text-anchor="middle" fill="#1c1917">DESTROYER DEPTH CHARGES</text></g>'
                    '<rect x="135" y="1290" width="810" height="220" rx="14" fill="#fef08a" stroke="#b91c1c" stroke-width="6" transform="rotate(1.5 540 1400)"/>'
                    '<text x="540" y="1388" font-family="AntonF" font-size="52" text-anchor="middle" fill="#991b1b">"FIRE THE NUCLEAR TORPEDO"</text>'
                    '<text x="540" y="1458" font-family="KhandF" font-size="48" text-anchor="middle" fill="#1c1917">REQUIRED: 3 SENIOR SIGNATURES</text>'
                    '</svg>'
                )
            else:
                stamp_s = min(1.0, max(0.0, (u - 0.15) * 4.5))
                svg = (
                    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{fonts_css}'
                    f'<rect width="{W}" height="{H}" fill="#1a2634"/>'
                    '<rect x="100" y="210" width="880" height="190" rx="18" fill="#faf5e6" stroke="#44403c" stroke-width="5"/>'
                    '<text x="190" y="325" font-family="AntonF" font-size="52" fill="#1e293b">CAPTAIN SAVITSKY</text>'
                    '<rect x="690" y="255" width="230" height="100" rx="12" fill="#16a34a"/>'
                    '<text x="805" y="325" font-family="AntonF" font-size="56" text-anchor="middle" fill="#fff">YES</text>'
                    '<rect x="100" y="450" width="880" height="190" rx="18" fill="#faf5e6" stroke="#44403c" stroke-width="5"/>'
                    '<text x="190" y="565" font-family="AntonF" font-size="48" fill="#1e293b">OFFICER MASLENNIKOV</text>'
                    '<rect x="690" y="495" width="230" height="100" rx="12" fill="#16a34a"/>'
                    '<text x="805" y="565" font-family="AntonF" font-size="56" text-anchor="middle" fill="#fff">YES</text>'
                    '<rect x="100" y="740" width="880" height="620" rx="22" fill="#f3ebd3" stroke="#dc2626" stroke-width="8"/>'
                    f'<image href="data:image/jpeg;base64,{ark_photo_b64}" x="145" y="780" width="380" height="440" preserveAspectRatio="xMidYMid slice"/>'
                    '<text x="735" y="885" font-family="AntonF" font-size="56" text-anchor="middle" fill="#1c1917">VASILI ARKHIPOV</text>'
                    f'<g transform="translate(735,1080) scale({0.6 + 0.45*stamp_s}) rotate(-7)">'
                    '<rect x="-175" y="-75" width="350" height="150" rx="16" fill="#dc2626" stroke="#ffffff" stroke-width="6"/>'
                    '<text x="0" y="25" font-family="AntonF" font-size="88" text-anchor="middle" fill="#ffffff" letter-spacing="3">VETO: NO</text></g>'
                    '<rect x="140" y="1455" width="800" height="135" rx="18" fill="#b91c1c"/>'
                    '<text x="540" y="1542" font-family="KhandF" font-size="66" text-anchor="middle" fill="#fef08a">300 CRORE LIVES SAVED</text>'
                    '</svg>'
                )
            pg.set_content(f"<body style='margin:0;overflow:hidden'>{svg}</body>")
            ff.stdin.write(pg.screenshot())
        ff.stdin.close()
        ff.wait()
        br.close()


def main():
    os.makedirs("out/short_ep03", exist_ok=True)
    dur, segs, mix = build_audio("out/short_ep03")

    def fb64(name):
        return base64.b64encode(open(f"scripts/fonts/{name}", "rb").read()).decode("ascii")

    fonts_css = f'<style>@font-face{{font-family:"AntonF";src:url(data:font/ttf;base64,{fb64("Anton-Regular.ttf")});}}@font-face{{font-family:"KhandF";src:url(data:font/ttf;base64,{fb64("Khand-Bold.ttf")});}}</style>'

    p_sub = "out/short_ep03/b59.jpg"
    p_ark = "out/short_ep03/arkhipov.jpg"
    fetch_pd_photo("Soviet submarine B-59", p_sub)
    fetch_pd_photo("Vasily Arkhipov", p_ark)
    sub_b64 = base64.b64encode(open(p_sub, "rb").read()).decode("ascii")
    ark_b64 = base64.b64encode(open(p_ark, "rb").read()).decode("ascii")

    c0 = "out/short_ep03/c0_host_open.mp4"
    c4 = "out/short_ep03/c4_host_close.mp4"
    subprocess.check_call([sys.executable, "scripts/render_host_talking.py", "--plates-dir", "out/plates_v2", "--cam", "Cam_A_Desk_Front", "--out", c0, "--duration", str(segs[0]["dur"]), "--res-x", str(W), "--res-y", str(H), "--fps", str(FPS)])
    subprocess.check_call([sys.executable, "scripts/render_host_talking.py", "--plates-dir", "out/plates_v2", "--cam", "Cam_A_Desk_Front", "--out", c4, "--duration", str(segs[4]["dur"]), "--res-x", str(W), "--res-y", str(H), "--fps", str(FPS)])

    c1 = "out/short_ep03/c1_map.mp4"
    c2 = "out/short_ep03/c2_vox.mp4"
    c3 = "out/short_ep03/c3_vote.mp4"
    render_visual_chapter("map_route", segs[1]["dur"], sub_b64, ark_b64, c1, fonts_css)
    render_visual_chapter("vox_collage", segs[2]["dur"], sub_b64, ark_b64, c2, fonts_css)
    render_visual_chapter("vote_split", segs[3]["dur"], sub_b64, ark_b64, c3, fonts_css)

    lst = "out/short_ep03/list.txt"
    open(lst, "w").write("\n".join(f"file '{os.path.abspath(x)}'" for x in (c0, c1, c2, c3, c4)))
    raw_v = "out/short_ep03/raw_v.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw_v])
    final_mp4 = "out/short_ep03/relatefiles_short_arkhipov_1080x1920.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", raw_v, "-i", mix, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final_mp4])
    sfps = max(12.0 / dur, 0.2)
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", final_mp4, "-vf", f"fps={sfps:.4f},scale=270:-1,tile=4x3:margin=4:padding=4:color=0x11151f", "-frames:v", "1", "-q:v", "2", "out/short_ep03/contact_sheet.jpg"])
    print("RELATE FILES SHORT DONE ->", final_mp4, os.path.getsize(final_mp4))


if __name__ == "__main__":
    main()
