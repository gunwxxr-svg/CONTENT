# 13 · A human-sounding voice from Kokoro (video 5, The Desert Freezer)

Kokoro (`tools/voice.py`) is free and local, but read flat it sounds like a robot. Here is what made it sound performed on video 5.
The user approved this after A/B listening. Full example: `tools/voice_example_script.json`.

## Why it sounds robotic
- **One flat pace for the whole script.** Speed 1.3 everywhere squeezes out every pause.
- **The narrator does every voice,** including the characters' quoted lines.
- **No beats before the punchlines, no breaths, and a bone-dry sound with no room.**

## The delivery controls (per line in script.json, all optional)
| field | use |
|---|---|
| `speed` | Pace of the line. Build-up and montage around 1.3–1.4. Reveals 0.8–1.0 ("Ice." 0.82, "Summer hits." 0.98). |
| `parts` | Read the line as phrases, each with its own `speed`, `gain` and `pause` after it. This is the strongest lever: stress the key words ("In the desert… / *Out of mud.*"). **Never give parts of one sentence different `pitch` or `energy`**: each part is synthesised separately, so the voice audibly changes mid-sentence (user caught it on video 6). Put pitch/energy on the line, not the part. |
| `pitch` | Semitones. Up for surprise or excitement ("what?" +2.5), down for weight ("Ice." −1.5). Keep within ±2.5, or it sounds like a chipmunk. |
| `energy` | 0–1 blend toward `am_puck`: a livelier, more animated read on excited lines. |
| `voice` | A character's own voice for their quoted line (the neighbour used `am_puck`). |
| `say` | Spoken text when it should differ from the caption. Ellipses add a held beat ("Nice… oven."). |
| `pre` / `gap` | Silence before or after a line. Put 0.3–0.5 s before a reveal. |
| `gain` | Reveals ×1.1–1.18, asides ×0.92–0.97. |
| `breath` | A soft synthetic in-breath laid into the pause before the line. |
| `clause` | The comma pause (default 0.1). Use 0.2 for reflective lines and 0.08 for the montage. |

Top-level settings: `"room": 0.1` adds a small-room reflection, and `"vary": 0.02` adds ±2% pace drift per sentence.

## Workflow
1. Write the script, then the delivery for each line. Mark the hook, the twist, the reaction and the payoff for the biggest swings.
2. Run `voice.py`, then build an A/B mp3 (old take, 1 s of silence, new take) and **let the user listen**. You can't hear it yourself.
3. Watch the length. More expression adds about 4 s. To get back to about 45 s, quicken only the non-reveal lines (about ×1.065) and cut the small pauses by 30%. Keep the big beats. **Never push any part above ~1.28**: at 1.4–1.5 the user hears it as rushed (video 6, first line). If it's still long, cut words, not pace: ~170 words ≈ 48 s at this pace.
4. Then run `words.py`, `timeline.py`, the music bed and the SFX, then the gates. Expect a CROP failure or two where characters walk in on the new timing; loosen those shots from CU to MCU.

Check yourself with numbers, not your ear. Per-line words/s and median pitch, old vs new: the pace spread went 0.6 → 0.9.
The pitch spread hardly moved, because Kokoro's own intonation cancels small shifts. That's the ceiling here.
Beyond it, a model that performs emotion is needed (Chatterbox, local, MIT, about 3 GB; or ElevenLabs v3 with audio tags), and only with the user's OK.
