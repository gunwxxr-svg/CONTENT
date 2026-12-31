# Story formula for 45–65 s animated story shorts
(From measuring several top story-short channels: 16–35 M views per short. Rules, not copies.)

## Topic: a hidden mechanism, never "a fact"
(From the reference channel's 10 most-viewed shorts.) The subject is an ACTION that looks stupid, cruel or impossible from outside, with a real mechanism behind it. The fact is the PAYOFF at the end, not the topic.
- Good: gaps sawn into new rails (heat expansion), oil poured into a storm (oil stops wind gripping waves), a bronze jar that "warns" of danger (pendulum seismoscope), a pink jail cell (calms for 15 min only), a lone tree cars keep hitting (target fixation), gambling halls where gambling is illegal (separate token shop), being paid to do nothing (Japan's banishment room).
- Bad: "the first X was invented in 1890", a biography, a list of trivia, anything whose payoff is a date or a name.
- Kinds that work: physics that looks wrong, psychology that backfires, a legal loophole, a system that quietly punishes, a plan with a human betrayal on top.
- Test every idea before scripting. All four must be yes:
  1. Does the first line make people ask "why would anyone do that?"
  2. Can the mechanism be explained in 2 sentences with an everyday analogy (blowing on soup; a car taking a hairpin at 60)?
  3. Is there a big, visible payoff to show (palace in rubble, rail kicks sideways, cart floats over the loop)?
  4. Can someone sensible mock it, and look right for most of the video?
- It is a TALE built on a real mechanism: unnamed people ("he", "the emperor", "a scientist"), invented rivals, scenes and dialogue. Real names only lightly ("rumored"). Never caption invented scenes as fact.

## Hook (first 1.7-5 s)
- ONE sentence, no intro, no year, no "once upon a time". States the strange act flat, with no reason given.
- Built on a contradiction. Three types:
  - Strange action by "He/They": *"He sawed gaps into a railroad every 39 feet."* / *"They buried a man alive with a bell tied to his finger."*
  - Paradox: *"Gambling is illegal in Japan, yet there's a gambling hall on almost every street."*
  - Conditional claim: *"If you plant a tree beside an empty road, cars will steer right into it."*
- Strange-action + underdog hooks performed best.

## Story arc (the beats, in order)
1. **Hook**: the strange act.
2. **"You see,"**: one line that sets the world and the stakes (two companies racing; the winner gets the whole country's business).
3. **Friction**: a sensible rival, boss, captain or crowd does the OBVIOUS thing and mocks him with a short, funny, modern quoted line ("Barbie's going to love it in here!", "We're about to get boarded and you're making soup."). The viewer should quietly side with them.
4. **Evidence against the hero**: the obvious choice wins first, or his thing "fails" (the rival finishes first; a ball drops and nothing happens). He looks wrong, often twice. Never skip this beat.
5. **Escalation in threes** with a strange sign growing ("In May you can fit a coin in them; by July, barely a sheet of paper." / "One ball. Then another. Then all eight."). The mockers gloat again.
6. **A voiced viewer question** mid-way: "Wait, what?", "Wait, practiced?", "Does he know what he's doing? Not really.", "So how does this keep happening?"
7. **The turn**: the payoff happens on screen, then a second **"You see,"** explains it: one everyday analogy, then short chained "so..." sentences a kid could follow.
8. **End on impact or a sting line** that restates the rule with irony ("...and on paper, nobody gambled." / "...even when it's just a stump." / "...but it only works for 15 minutes."). Leaving the disaster half-shown (train rolls onto the buckling rail, cut) makes people rewatch.
- **Twist on the twist** (the strongest ones): after the first reveal, flip again. The buried man faked his death, then his wife lets him die; the tree is chopped down, then the sheriff hits the stump; the pink cell works, then fails at minute 20.
- **Karma**: the people who laughed pay for it, or are left speechless.
- **Second-person version** for loopholes and systems with no hero: put the viewer in the room ("So you win a bucket yourself...", "You follow him around the corner...") and let "You see," reveal the trick.

## Voice of the script
- Hook in past tense, everything after in present tense. Short clauses.
- Every beat opens with a time marker: "Weeks later", "Then one night", "The next morning", "One Monday", "On the hottest day anyone can remember".
- Small exact numbers, not statistics: "every 39 feet", "one pint of red into a gallon of white", "exactly 15 minutes", "300 pounds", "three short, one long".
- Dialogue sounds like real people now, not period speech.
- Show the result FIRST, then the reason, in 1-3 sentences with the everyday analogy.

## Ending
- Last line = twist, sting or callback to the hook. End 0.1-0.5 s after the last word. No goodbye, no "subscribe", no closing question, no "pick a side".

## Pace & length
- About 165 words for a ~45 s short (Kokoro at speed 1.3); the reference runs 145–250 words at 3.3–3.8 words/s, very few pauses (longest ≈ 0.4 s).
- 3rd person for hero/rival tales; 2nd person ("Imagine you…") for loopholes and systems.

## Captions
- 1–3 words at a time, word-synced, bold white with dark outline, centred at ~70 % of frame height, ~3 % of frame height.
- Extra text lives INSIDE the world: newspaper headline, a sign on a door, a label on a jar.

## Picture
- 3D toon world + flat 2D characters; simple characters, detailed hero object.
- Something moves in ~90 % of frames; scene change every 1–3.5 s (cuts or travelling camera).

## Sound
- −14 LUFS master. One narrator. A music/ambience bed that never stops, 10–15 dB under the voice; SFX tucked under the voice.
- Every short gets a soft, mood-matched music bed (the reference channel always has one). Make it in code with `code/tools/music.py`: never drops out, stops dead on the twist, brighter key for the ending, ducked −7 dB under the voice, about 15 LU below it. Details: `09_AFTER_V6.md` step 6.
