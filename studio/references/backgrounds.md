# Backgrounds (`scripts/bg.py`): read before making any scene

## Art recipe (every new background must have all of these)
1. Flat fill + one hard-edged darker side; thin dark outline (2-4 px, thinner than characters).
2. One big light shape: diagonal spotlight, window beam, fire or lamp glow.
3. Hand-made marks: slanted tick strokes (`ticks`), brick hints, soft stains, speckle. Keep stains faint.
4. Slightly crooked perspective; floor lines go to a centre point.
5. Props that tell where we are (at least 3), plus contact shadows.
6. Depth in layers: far shapes in low contrast, middle set, dark foreground framing (`front`).
7. Paper grain over everything (`compose`).

## Mood to palette
| Story mood | Light | Scenes |
|---|---|---|
| Narration | warm yellow beam on olive wall | narrator |
| Horror | purple/green dark, one small warm light, cobwebs, vignette | haunted_room, toilet, forest_eyes |
| Night outdoors | teal or navy, lit window or fire | village_night, forest_camp, school_night |
| Daily life / school | cream, sage, wood | classroom, corridor, living_room, kitchen, study_room |
| Bright day | pale cyan sky, pink/ochre buildings | street, city_curve, farm |
| Fantasy | pastel clouds and gold / crimson with lava | heaven, hell |
| Office comedy | dusty pink | office |
| Reaction / gag | radial lines, flat colour, black card | speedburst, flat, title_card |
Also: tv_room, bedroom.

## From a script line to a scene
Read the line and note place, time, mood and the prop the joke needs. Pick the nearest scene; change `opts` (sign, words, news, wall, light, truck, cow, eyes, color).
No scene fits (hospital, market, train, temple...): write a new function in `bg.py` from the props and `interior()`/`sky()`, following the recipe, add it to `SCENES`, render `bg.py one out.png name` and look at it before using it.
