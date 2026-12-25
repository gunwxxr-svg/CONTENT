"""Write the HyperFrames edit (edit/index.html + edit/compositions/captions.html) from segments.json and the Parakeet transcript."""
import json, re
from pathlib import Path
FPS, MAXW = 30, 3
segs, lines, tw = (json.loads(Path(p).read_text()) for p in ("segments.json", "lines.json", "audio/transcript.json"))
TOTAL = sum(s["frames"] for s in segs) / FPS

# script words carry the text, transcript words carry the time; matched by position (captions.md)
words, i = [], 0
for li, line in enumerate(lines):
    for w in line.split():
        t = tw[i]
        if w == "hanged" and t["text"].lower().startswith("hangman"):   # Parakeet merged "hanged man" into one word
            mid = (t["start"] + t["end"]) / 2
            words += [dict(text=w, start=t["start"], end=mid, line=li), dict(text="man.", start=mid, end=t["end"], line=li)]
            i += 1; continue
        if w == "man." and words and words[-1]["text"] == "man.": continue
        words.append(dict(text=w, start=t["start"], end=t["end"], line=li)); i += 1
assert i == len(tw), (i, len(tw))

groups, cur = [], []
for k, w in enumerate(words):
    cur.append(w); nxt = words[k + 1] if k + 1 < len(words) else None
    if not nxt or len(cur) == MAXW or w["text"][-1] in ",." or nxt["start"] - w["end"] >= .15 or nxt["line"] != w["line"]:
        groups.append(cur); cur = []
caps = []
for g, grp in enumerate(groups):
    start = max(.1, grp[0]["start"]); end = groups[g + 1][0]["start"] if g + 1 < len(groups) else min(TOTAL, grp[-1]["end"] + .3)
    text = re.sub(r"[.,]", "", " ".join(w["text"] for w in grp))
    caps.append(f'    <div id="cap-{g}" class="clip cap" data-start="{start:.3f}" data-duration="{end - start:.3f}" data-track-index="0"><span>{text}</span></div>')

Path("edit/compositions").mkdir(exist_ok=True)
Path("edit/compositions/captions.html").write_text(f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; }}
    /* Zack D style: white bold, black outline, hard switch on the word, no animation */
    .cap {{ position: absolute; left: 90px; right: 90px; top: 1190px; text-align: center; overflow: visible;
      font-family: "Open Sans", sans-serif; font-weight: 800; font-size: 76px; line-height: 1.1; color: #fff;
      -webkit-text-stroke: 10px #000; paint-order: stroke fill; text-shadow: 0 6px 14px rgba(0,0,0,.55); }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(caps)}
  </div>
  <script>
    window.__timelines["captions"] = gsap.timeline({{ paused: true }});
  </script>
</template>
""")

vids, t = [], 0
for n, s in enumerate(segs, 1):
    d = s["frames"] / FPS
    vids.append(f'      <video id="scene-{n:02d}" class="clip" src="assets/scene_{n:02d}.mp4" muted playsinline data-start="{t:.4f}" data-duration="{d:.4f}" data-track-index="1" style="z-index:{n}"></video>')
    t += d
bgm = [f'      <audio id="bgm-{s["n"]:02d}" class="clip" src="assets/bgm_{s["n"]:02d}.mp3" data-start="{s["start"]:.3f}" data-duration="{s["end"] - s["start"]:.3f}" data-volume="0.22" data-track-index="4"></audio>' for s in segs]
Path("edit/index.html").write_text(f"""<!doctype html>
<html lang="en" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #000; }}
      #root {{ position: relative; width: 100%; height: 100%; }}
      video {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: contain; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL:.4f}" data-width="1080" data-height="1920">
{chr(10).join(vids)}
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-track-kind="captions"
        data-start="0" data-duration="{TOTAL:.4f}" data-track-index="2" data-width="1080" data-height="1920" style="z-index:20"></div>
      <audio id="vo" class="clip" src="assets/vo.mp3" data-start="0" data-duration="{TOTAL:.4f}" data-volume="1" data-track-index="3"></audio>
{chr(10).join(bgm)}
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
""")
print(len(caps), "captions,", f"{TOTAL:.2f}s"); print("\n".join(c.split("<span>")[1].split("<")[0] for c in caps[:8]))
