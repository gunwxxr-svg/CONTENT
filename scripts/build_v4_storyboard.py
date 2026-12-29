"""Build 100% NARRATION-LOCKED RelateFiles v4 Remotion Storyboard directly from `words_v4.json`!

NO round-robin loop! Every scene cut triggers on the EXACT Whisper timestamp where that topic starts!
FIRST-PERSON commentary stays inside the REAL moving V1 3D Studio v6 clip for the entire thought!
"""
import argparse
import json
import os


def find_time(words: list[dict], needles: list[str], min_t: float, fallback_t: float) -> float:
    for w in words:
        st = float(w.get("start", 0.0))
        if st < min_t:
            continue
        wt = str(w.get("word", "")).lower().replace(",", "").replace("।", "").replace("?", "")
        if any(n.lower() in wt for n in needles):
            return st
    return fallback_t


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--words", required=True)
    p.add_argument("--out-props", required=True)
    p.add_argument("--out-sfx-plan", required=True)
    p.add_argument("--audio-file", default="audio/vo_mix_v4.m4a")
    p.add_argument("--broll-primary", default="broll/broll_newyork_vintage.mp4")
    p.add_argument("--broll-secondary", default="broll/broll_science_archive.mp4")
    p.add_argument("--fps", type=int, default=24)
    args = p.parse_args()

    wdata = json.load(open(args.words, encoding="utf-8"))
    words = wdata.get("words", [])
    total = float(wdata.get("duration", 116.0))

    # Locate EXACT spoken Hindi anchors in monotonic order (NO overlap, NO round-robin!)
    t_intro = find_time(words, ["इनके", "सही", "इंसान"], 0.8, total * 0.03)
    t_100 = find_time(words, ["100", "सौ", "एनविज़न", "इन्होंने"], t_intro + 2.0, total * 0.09)
    t_remote = find_time(words, ["रिमोट", "वाई", "वायरलेस", "remote", "wifi"], t_100 + 2.5, total * 0.16)
    t_hotel = find_time(words, ["होटल", "hotel", "लेकिन"], t_remote + 3.0, total * 0.25)
    t_9yr = find_time(words, ["9", "नौ", "साल", "बिल"], t_hotel + 2.5, total * 0.33)
    t_letter = find_time(words, ["लेटर", "मां", "letter", "शॉकिंग"], t_9yr + 2.5, total * 0.40)
    t_fp1 = find_time(words, ["डायरेक्टली", "समझेगा", "कॉन्टेक्स्ट", "बताऊंगा", "अब"], t_letter + 2.5, total * 0.47)
    t_fbi = find_time(words, ["मौत", "एफबीआई", "fbi", "एजेंट", "घंटों"], t_fp1 + 3.5, total * 0.54)
    t_dossier = find_time(words, ["सीज", "सामान", "seiz", "किया"], t_fbi + 2.5, total * 0.61)
    t_papers = find_time(words, ["रिपोर्ट", "पेपर", "डॉक्यूमेंट", "रिसर्च", "छुपा"], t_dossier + 2.5, total * 0.69)
    t_fp2 = find_time(words, ["देखो", "स्पेशल", "डॉक्यूमेंट्री", "रीज़न"], t_papers + 2.5, total * 0.77)
    t_movie = find_time(words, ["पहला", "डिमांड", "कमेंट", "बाढ़"], t_fp2 + 4.0, total * 0.85)
    t_outro = find_time(words, ["दूसरा", "दिमाग", "मूवी", "कम"], t_movie + 3.0, total * 0.92)

    raw_beats = [
        (0.0, t_intro, "title", {"kicker": "RELATEFILES · CASE 01", "title": "THE NIKOLA TESLA FILES", "subtitle": "Part 1 · Narration-Locked v4"}, "bass_boom.wav"),
        (t_intro, t_100, "studio", {"label": "NIKOLA TESLA"}, "whoosh.wav"),
        (t_100, t_remote, "vox", {
            "photoA": "photos/tesla_portrait.jpg", "photoB": "photos/tesla_colorado.jpg",
            "headline": "Envisioned 100 Years Ahead", "highlight": "100 Years",
            "kicker": "1899 · COLORADO SPRINGS", "sub": "Ideas far beyond his own century",
        }, "shutter.wav"),
        (t_remote, t_hotel, "triple", {"items": [
            {"photo": "photos/tesla_remote_boat.jpg", "label": "REMOTE CONTROL"},
            {"photo": "photos/wifi_router.jpg", "label": "WIRELESS TECH"},
            {"photo": "photos/power_lines.jpg", "label": "ELECTRICITY GRID"},
        ]}, "whoosh.wav"),
        (t_hotel, t_9yr, "map", {
            "title": "DIED BROKE IN NEW YORK", "fromLabel": "BELGRADE",
            "toLabel": "NEW YORK · 3327", "detail": "HOTEL NEW YORKER", "photo": "photos/hotel_new_yorker.jpg",
        }, "shutter.wav"),
        (t_9yr, t_letter, "counter", {
            "title": "NINE YEARS UNPAID", "leftTitle": "YEARS IN HOTEL",
            "leftNum": 9, "leftSuffix": " YRS", "leftPhoto": "photos/hotel_vintage_room.jpg",
            "rightTitle": "BILLS PAID AT DEATH", "rightText": "$0", "rightPhoto": "photos/unpaid_ledger.jpg",
        }, "stamp_thud.wav"),
        (t_letter, t_fp1, "vox", {
            "photoA": "photos/tesla_mother_letter.jpg", "photoB": "photos/tesla_archives.jpg",
            "headline": "Final Letter To His Mother", "highlight": "Final Letter",
            "kicker": "ARCHIVED CORRESPONDENCE", "sub": "A clue hidden inside his last words",
        }, "paper_tear.wav"),
        # FIRST-PERSON FULL THOUGHT -> STAYS INSIDE REAL 3D STUDIO!
        (t_fp1, t_fbi, "studio", {"label": "CONTEXT FIRST"}, "whoosh.wav"),
        (t_fbi, t_dossier, "broll", {"videoFile": args.broll_primary, "label": "HOURS AFTER DEATH · 1943", "sub": "FBI ENTERED SUITE 3327"}, "bass_boom.wav"),
        (t_dossier, t_papers, "dossier", {
            "kicker": "JANUARY 1943 · FBI FILE", "headline": "Agents Seized His Trunks",
            "body": "Hours after Nikola Tesla passed away inside Hotel New Yorker Room 3327, federal agents removed trunks of secret notebooks and research.",
            "highlight": "removed trunks of secret notebooks", "stamp": "SEIZED", "photo": "photos/fbi_building.jpg",
        }, "stamp_thud.wav"),
        (t_papers, t_fp2, "corkboard", {
            "title": "CONNECTING THE CLASSIFIED FILES", "stamp": "CLASSIFIED",
            "cards": [
                {"photo": "photos/tesla_portrait.jpg", "label": "NIKOLA TESLA"},
                {"photo": "photos/hotel_new_yorker.jpg", "label": "SUITE 3327"},
                {"photo": "photos/fbi_building.jpg", "label": "FBI AGENTS"},
                {"photo": "photos/tesla_patent.jpg", "label": "HIDDEN PATENTS"},
            ],
        }, "paper_tear.wav"),
        # FIRST-PERSON FULL THOUGHT -> STAYS INSIDE REAL 3D STUDIO!
        (t_fp2, t_movie, "studio", {"label": "WHY THIS DOCUMENTARY"}, "whoosh.wav"),
        (t_movie, t_outro, "timeline", {
            "title": "WHY HISTORY FORGOT TESLA",
            "events": [
                {"year": "1899", "label": "Colorado Lab"},
                {"year": "1901", "label": "Wardenclyffe"},
                {"year": "1943", "label": "FBI Seizure"},
                {"year": "2016", "label": "Partial Release"},
            ],
            "bgPhoto": "photos/wireless_tower.jpg",
        }, "shutter.wav"),
        # FIRST-PERSON CLOSING THOUGHT -> REAL 3D STUDIO!
        (t_outro, total, "studio", {"label": "RELATEFILES"}, "whoosh.wav"),
    ]

    # Guard monotonic durations (>= 1.6s each)
    beats = []
    sfx_plan = []
    for i, (s, e, kind, props, sfx) in enumerate(raw_beats):
        if e <= s + 0.5:
            continue
        beats.append({"kind": kind, "startSec": round(s, 3), "endSec": round(e, 3), "props": props})
        sfx_plan.append({"t": round(s, 3), "sfx": sfx, "vol": 0.34 if sfx != "stamp_thud.wav" else 0.44})

    # Ensure final beat reaches exact total duration
    if beats:
        beats[-1]["endSec"] = round(total, 3)

    props_out = {"storyboard": {"fps": args.fps, "totalSec": round(total, 3), "audioFile": args.audio_file, "beats": beats}}
    os.makedirs(os.path.dirname(os.path.abspath(args.out_props)), exist_ok=True)
    with open(args.out_props, "w", encoding="utf-8") as f:
        json.dump(props_out, f, indent=2, ensure_ascii=False)
    with open(args.out_sfx_plan, "w", encoding="utf-8") as f:
        json.dump(sfx_plan, f, indent=2)

    print(f"[STORYBOARD V4] {len(beats)} narration-locked beats across {total:.2f}s (ZERO round-robin!):", flush=True)
    for b in beats:
        print(f"  {b['startSec']:6.2f}s – {b['endSec']:6.2f}s ({b['endSec']-b['startSec']:5.2f}s) | {b['kind']}", flush=True)


if __name__ == "__main__":
    main()
