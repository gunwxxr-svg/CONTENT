# Desi Toon animation list: 164 animations
Every animation works on every character.

## Use
- Code: `figure(who,x,y,scale,**play("wave",t))`
- Shot list: `{"who":"papa","x":640,"y":660,"scale":0.55,"anim":"wave"}`
- Preview: `python anims.py preview out.mp4 [who] [category]`
- New animation: one line in `LIB` (`scripts/anims.py`). New prop: one entry in `scripts/props.py`.

**who:** red, gyani, papa, mummy, chotu, nun, teacher, angel, uncle, capboy, toad, ghost, blob

**props:** phone, cup, book, mic, broom, bag, food, pen, stick, flag, umbrella, balloon, ball, flower, gift

Time is in seconds. loop = repeats; once = plays once and holds the last pose.

## idle (12)

| name | sec | type |
|---|---|---|
| breathe | 2.4 | loop |
| idle_look | 3.2 | loop |
| idle_shift | 2.8 | loop |
| idle_bored | 3 | loop |
| idle_hips | 2.6 | loop |
| idle_hands_back | 2.8 | loop |
| idle_foot_tap | 1 | loop |
| idle_scratch_head | 0.9 | loop |
| idle_yawn | 3 | once |
| idle_stretch | 2.8 | once |
| idle_sleepy | 3 | loop |
| idle_dust | 1.2 | loop |

## greet (14)

| name | sec | type |
|---|---|---|
| wave | 0.8 | loop |
| wave_both | 0.8 | loop |
| wave_small | 0.6 | loop |
| hello | 2.2 | once |
| namaste | 2.4 | once |
| salute | 1.8 | once |
| bow_greet | 2 | once |
| nod_hi | 1.1 | once |
| handshake | 0.7 | loop |
| highfive | 1.6 | once |
| flying_kiss | 2.2 | once |
| bye | 0.9 | loop |
| come_here | 0.7 | loop |
| thumbs_up | 1.8 | once |

## talk (22)

| name | sec | type |
|---|---|---|
| talk | 1.6 | loop |
| talk_both | 1.4 | loop |
| talk_happy | 1.2 | loop |
| talk_angry | 0.8 | loop |
| talk_sad | 2.4 | loop |
| explain | 2 | loop |
| explain_count | 3 | once |
| lecture | 1.2 | loop |
| point_left | 1.4 | once |
| point_right | 1.4 | once |
| point_up | 1.6 | once |
| point_down | 1.6 | once |
| point_me | 1.6 | once |
| whisper | 1.4 | loop |
| shout | 0.5 | loop |
| ask | 0.9 | once |
| shrug | 1.6 | once |
| yes_nod | 0.8 | loop |
| no_shake | 0.9 | loop |
| stop_hand | 1.6 | once |
| shush | 1.8 | once |
| secret | 2 | loop |

## emotion (31)

| name | sec | type |
|---|---|---|
| happy | 1.2 | loop |
| excited | 0.5 | loop |
| laugh | 0.4 | loop |
| laugh_hard | 0.5 | loop |
| laugh_point | 0.5 | loop |
| giggle | 0.3 | loop |
| cry | 0.6 | loop |
| sob | 1.2 | loop |
| sad | 3 | loop |
| angry | 1 | loop |
| rage | 0.16 | loop |
| stomp | 0.6 | loop |
| huff | 1.6 | loop |
| scared | 0.18 | loop |
| terrified | 0.2 | loop |
| shock | 1.4 | once |
| surprise | 1.2 | once |
| confused | 2.2 | loop |
| thinking | 3 | loop |
| idea | 2 | once |
| shy | 2 | loop |
| proud | 2.4 | loop |
| evil_plot | 0.9 | loop |
| disgust | 1.8 | once |
| relief | 2.4 | once |
| facepalm | 2.4 | once |
| love | 1.6 | loop |
| nervous | 0.9 | loop |
| victory | 1 | loop |
| defeat | 2 | once |
| jealous | 2.4 | loop |

## move (18)

| name | sec | type |
|---|---|---|
| walk | 0.8 | loop |
| walk_happy | 0.7 | loop |
| walk_sad | 1.4 | loop |
| walk_angry | 0.6 | loop |
| sneak | 1.2 | loop |
| march | 0.9 | loop |
| run | 0.42 | loop |
| run_scared | 0.36 | loop |
| tiptoe | 0.9 | loop |
| jump | 1.2 | once |
| hop | 0.5 | loop |
| skip | 0.7 | loop |
| limp | 1.3 | loop |
| crawl | 1.4 | loop |
| spin | 1 | loop |
| slide_in | 0.8 | once |
| exit_run | 1.2 | once |
| enter_walk | 2 | once |

## sit (11)

| name | sec | type |
|---|---|---|
| sit | 2.6 | loop |
| sit_talk | 1.6 | loop |
| sit_sad | 3 | loop |
| sit_think | 3 | loop |
| sit_down | 1.2 | once |
| stand_up | 1.2 | once |
| sit_cheer | 0.7 | loop |
| kneel_beg | 0.5 | loop |
| squat | 1.4 | loop |
| sleep_stand | 3 | loop |
| lie_sleep | 3 | loop |

## do (37)

| name | sec | type |
|---|---|---|
| phone_call | 1.6 | loop |
| phone_scroll | 1.2 | loop |
| selfie | 2.4 | once |
| drink | 2.6 | once |
| eat | 0.7 | loop |
| read | 3 | loop |
| write | 0.4 | loop |
| typing | 0.3 | loop |
| cook | 0.8 | loop |
| sweep | 0.9 | loop |
| wash_face | 0.5 | loop |
| brush_teeth | 0.22 | loop |
| comb | 0.8 | loop |
| exercise | 0.8 | loop |
| jumping_jack | 0.7 | loop |
| toe_touch | 1.6 | loop |
| carry | 1 | loop |
| push | 0.8 | loop |
| pull | 0.9 | loop |
| pick_up | 2 | once |
| give | 2 | once |
| show_item | 2 | once |
| throw | 1.4 | once |
| catch | 1.4 | once |
| sing | 1 | loop |
| knock | 0.35 | loop |
| search | 2.4 | loop |
| peek | 2 | once |
| swim | 0.9 | loop |
| drive | 0.9 | loop |
| bag_walk | 0.9 | loop |
| umbrella_hold | 2.4 | loop |
| balloon_hold | 2.4 | loop |
| flag_wave | 0.9 | loop |
| clap | 0.34 | loop |
| pray | 3 | loop |
| vote_hand | 1.6 | once |

## comedy (11)

| name | sec | type |
|---|---|---|
| punch | 0.9 | once |
| fight_ready | 0.6 | loop |
| slap_self | 1.4 | once |
| hit_reaction | 1.2 | once |
| fall | 1.4 | once |
| get_up | 1.6 | once |
| trip | 1.2 | once |
| dizzy | 1.6 | loop |
| faint | 2 | once |
| hide_face | 2 | loop |
| victory_dance | 0.7 | loop |

## dance (8)

| name | sec | type |
|---|---|---|
| dance_bhangra | 0.6 | loop |
| dance_disco | 1 | loop |
| dance_wave | 0.9 | loop |
| dance_twist | 0.7 | loop |
| dance_hands_up | 0.55 | loop |
| dance_robot | 1.2 | loop |
| dance_shoulder | 0.45 | loop |
| dance_jump | 0.6 | loop |
