"""Build RelateFiles CASE 03 (The Man Who Sold The Eiffel Tower Twice) audio, forced alignment & animated Studio storyboard."""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
import numpy as np

FISH_TTS_URL = "https://api.fish.audio/v1/tts"
ALLOWED_FREE_MODELS = ("s3-pro-free", "s2.1-pro-free")
JOSHILA_VOICE_ID = "57d3b77e5746448db5ef44e0b3dc22df"


def synth_fish(text: str, out_mp3: str, api_key: str, model: str, voice_id: str) -> None:
    if model not in ALLOWED_FREE_MODELS:
        raise ValueError(f"Disallowed model: {model}")
    payload = {"text": text, "format": "mp3"}
    if voice_id:
        payload["reference_id"] = voice_id
    req = urllib.request.Request(
        FISH_TTS_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "model": model,
            "User-Agent": "relatefiles-ep03/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=220) as r:
        data = r.read()
    if len(data) < 8192:
        raise RuntimeError(f"Tiny audio {len(data)}B")
    with open(out_mp3, "wb") as f:
        f.write(data)
    print(f"[VO EP03 OK] model={model} voice={voice_id} bytes={len(data):,}", flush=True)


def decode_16k_f32(path: str) -> np.ndarray:
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"])
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def ffprobe_dur(path: str) -> float:
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
        text=True,
    ).strip())


def align_sentences(vo_mp3: str, sents: list[str], total_dur: float) -> list[tuple[float, float]]:
    try:
        import stable_whisper
        audio_np = decode_16k_f32(vo_mp3)
        model = stable_whisper.load_model("small", device="cpu")
        full_text = " ".join(sents)
        res = model.align(audio_np, full_text, language="hi", regroup=False, verbose=False)
        all_words = [(float(w.start), float(w.end)) for seg in res.segments for w in (seg.words or [])]
        spans = []
        cursor = 0
        total_al = max(1, len(all_words))
        total_sc = max(1, len(full_text.split()))
        for s in sents:
            wc = len(s.split())
            i0 = min(total_al - 1, int(round(cursor * total_al / total_sc)))
            i1 = min(total_al - 1, max(i0, int(round((cursor + wc) * total_al / total_sc)) - 1))
            t0 = all_words[i0][0] if all_words else (cursor / total_sc) * total_dur
            t1 = all_words[i1][1] if all_words else ((cursor + wc) / total_sc) * total_dur
            spans.append((t0, t1))
            cursor += wc
        out = []
        for idx, (a, b) in enumerate(spans):
            st = 0.0 if idx == 0 else out[-1][1]
            en = total_dur if idx == len(spans) - 1 else max(st + 0.45, b)
            out.append((round(st, 3), round(min(total_dur, en), 3)))
        print(f"[STABLE-TS OK] Aligned {len(sents)} Hindi sentences over {total_dur:.2f}s", flush=True)
        return out
    except Exception as e:
        print(f"[STABLE-TS FALLBACK] {e}", flush=True)
        lens = [max(1, len(s)) for s in sents]
        tot = sum(lens)
        out, cur = [], 0.0
        for idx, ln in enumerate(lens):
            d = (ln / tot) * total_dur
            en = total_dur if idx == len(sents) - 1 else round(cur + d, 3)
            out.append((round(cur, 3), en))
            cur = en
        return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--text-file", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--voice-id", default=JOSHILA_VOICE_ID)
    p.add_argument("--audio-file", default="audio/vo_mix_ep03.m4a")
    p.add_argument("--fps", type=int, default=24)
    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    raw = open(args.text_file, "r", encoding="utf-8").read().strip()
    sents = [s.strip() for s in re.split(r"(?<=[।?!])\s+", raw) if s.strip()]
    n = len(sents)
    assert n >= 34, f"Expected >=34 sentences, got {n}"

    vo_mp3 = os.path.join(args.out_dir, "vo_ep03_single.mp3")
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    vid = args.voice_id.strip() or JOSHILA_VOICE_ID
    used = None
    if api_key:
        for model in ALLOWED_FREE_MODELS:
            try:
                synth_fish(" ".join(sents), vo_mp3, api_key, model, vid)
                used = f"fish:{model}"
                break
            except Exception as e:
                print(f"[VO WARN] {model}: {e}", flush=True)
    if not used:
        subprocess.check_call([
            sys.executable, "-m", "edge_tts",
            "--voice", "hi-IN-MadhurNeural", "--rate=+6%",
            "--text", " ".join(sents), "--write-media", vo_mp3,
        ])
        used = "edge-tts:hi-IN-MadhurNeural"

    dur = ffprobe_dur(vo_mp3)
    spans = align_sentences(vo_mp3, sents, dur)

    def span(a, b):
        return spans[a - 1][0], spans[min(b, n) - 1][1]

    # 15 richly paced documentary beats with 5 REAL live animated + Rhubarb lip-synced Studio v6 Host shots!
    beat_defs = [
        (*span(1, 1),   "title",     "CASE 03 · 1925",        {"kicker": "RELATEFILES · CASE 03", "title": "THE MAN WHO SOLD THE EIFFEL TOWER", "subtitle": "Sold Twice In Broad Daylight — Victor Lustig", "bgFile": "bgs/bg_deep_wood.jpg"}, "bass_boom.wav"),
        (*span(2, 4),   "studio",    "SOLD IT TWICE!",        {"cam": "Cam_A_Desk_Front",  "videoFile": "studio/host_shot_00.mp4", "gestures": ["RF_Gesture_ExplainOpen", "RF_Gesture_LeanIn", "RF_Gesture_Count2", "RF_Gesture_EmphasisChop"]}, "whoosh.wav"),
        (*span(5, 6),   "vox",       "THE MASTERMIND",        {"photoA": "photos/victor_lustig.jpg", "photoB": "photos/us_dollar.jpg", "headline": "5 Languages & The Fake Money Box", "highlight": "Fake Money Box", "kicker": "BEFORE PARIS · CON ARTIST", "sub": "He sold boxes that 'printed' $100 bills", "bgFile": "bgs/bg_newsprint.jpg"}, "shutter.wav"),
        (*span(7, 9),   "dossier",   "ONE NEWSPAPER CLUE",    {"kicker": "MAY 1925 · PARIS", "headline": "Maintenance Nearly Broke Paris", "body": "One tiny newspaper article warned that painting and repairing the iron tower was draining city funds—sparking history's boldest scam.", "highlight": "history's boldest scam", "stamp": "OPPORTUNITY", "photo": "photos/vintage_newspaper.jpg", "exhibit": "PARIS PRESS · 1925"}, "paper_tear.wav"),
        (*span(10, 12), "triple",    "THE ROYAL SETUP",       {"items": [{"photo": "photos/telegram_letter.jpg", "label": "FORGED MINISTRY SEAL"}, {"photo": "photos/hotel_crillon.jpg", "label": "HOTEL DE CRILLON"}, {"photo": "photos/scrap_steel.jpg", "label": "6 SCRAP TYCOONS"}]}, "whoosh.wav"),
        (*span(13, 15), "counter",   "7,000 TONS OF STEEL",   {"title": "SECRET SCRAP DEAL", "leftTitle": "EIFFEL IRON WEIGHT", "leftNum": 7000, "leftSuffix": " TONS", "leftPhoto": "photos/eiffel_tower.jpg", "rightTitle": "OFFICIAL PERMITS", "rightText": "ZERO", "rightPhoto": "photos/paris_street.jpg"}, "stamp_thud.wav"),
        (*span(16, 19), "studio",    "THE BRIBE MASTERSTROKE",{"cam": "Cam_C_Couch_Front", "videoFile": "studio/host_shot_01.mp4", "gestures": ["RF_Gesture_ThinkChin", "RF_Gesture_LeanIn", "RF_Gesture_EmphasisChop", "RF_Gesture_ExplainOpen"]}, "whoosh.wav"),
        (*span(20, 21), "vox",       "CORRUPTION MADE IT REAL",{"photoA": "photos/french_franc.jpg", "photoB": "photos/eiffel_tower.jpg", "headline": "Asking For A Bribe Sealed The Deal", "highlight": "Asking For A Bribe", "kicker": "PSYCHOLOGY TRAP", "sub": "Why honesty would have ruined his lie", "bgFile": "bgs/bg_newsprint.jpg"}, "bass_boom.wav"),
        (*span(22, 24), "map",       "ESCAPE TO VIENNA",      {"title": "PARIS TO VIENNA ESCAPE", "fromLabel": "PARIS · 1925", "toLabel": "VIENNA", "detail": "OVERNIGHT CASH ESCAPE", "photo": "photos/vienna_train.jpg"}, "whoosh.wav"),
        (*span(25, 27), "studio",    "SILENCE = ROUND TWO",   {"cam": "Cam_B_Desk_Side34", "videoFile": "studio/host_shot_02.mp4", "gestures": ["RF_Gesture_Shrug", "RF_Gesture_Count1", "RF_Gesture_Count2", "RF_Gesture_PointRight"]}, "shutter.wav"),
        (*span(28, 30), "broll",     "SOLD IT A SECOND TIME", {"videoFile": "broll/broll_newyork_vintage.mp4"}, "paper_tear.wav"),
        (*span(31, 34), "corkboard", "FOOLED AL CAPONE TOO",  {"title": "CHICAGO TO ALCATRAZ", "stamp": "BUSTED", "cards": [{"photo": "photos/eiffel_tower.jpg", "label": "PARIS SALE #2"}, {"photo": "photos/al_capone.jpg", "label": "AL CAPONE · $50K"}, {"photo": "photos/us_dollar.jpg", "label": "RETURNED ALL $50K"}, {"photo": "photos/secret_service.jpg", "label": "EARNED $5K REWARD"}]}, "stamp_thud.wav"),
        (*span(35, min(36, n - 1)), "timeline", "THE LUSTIG FILES", {"title": "RISE & FALL TIMELINE", "events": [{"year": "1925 #1", "label": "Sold Eiffel Tower"}, {"year": "1925 #2", "label": "Sold It Again"}, {"year": "1930", "label": "Conned Al Capone"}, {"year": "1935", "label": "Alcatraz Prison"}], "bgPhoto": "photos/alcatraz.jpg"}, "shutter.wav"),
        (*span(min(37, n), n), "studio", "THE REAL TRUTH",     {"cam": "Cam_D_Couch_Side34", "videoFile": "studio/host_shot_03.mp4", "gestures": ["RF_Gesture_LeanIn", "RF_Gesture_EmphasisChop", "RF_Gesture_ExplainOpen", "RF_Gesture_PointRight"]}, "whoosh.wav"),
    ]

    beats, sfx_plan = [], []
    for s, e, kind, brand, props, sfx in beat_defs:
        beats.append({"kind": kind, "brandLabel": brand, "startSec": round(s, 3), "endSec": round(e, 3), "props": props})
        sfx_plan.append({"t": round(s, 3), "sfx": sfx, "vol": 0.34 if sfx != "stamp_thud.wav" else 0.44})

    props_doc = {
        "storyboard": {
            "fps": args.fps,
            "totalSec": round(dur, 3),
            "kicker": "RELATEFILES · CASE 03",
            "audioFile": args.audio_file,
            "beats": beats,
        }
    }
    json.dump(props_doc, open(os.path.join(args.out_dir, "props_ep03.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    json.dump(sfx_plan, open(os.path.join(args.out_dir, "sfx_plan_ep03.json"), "w", encoding="utf-8"), indent=2)
    json.dump({"duration": dur, "used_tts": used, "voice_id": vid, "sentences": n}, open(os.path.join(args.out_dir, "meta.json"), "w"), indent=2)
    print(f"[STORYBOARD EP03 READY] dur={dur:.2f}s sents={n} tts={used} studio_shots={sum(1 for b in beats if b['kind']=='studio')}", flush=True)


if __name__ == "__main__":
    main()
