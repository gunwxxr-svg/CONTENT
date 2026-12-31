import fs from 'fs';
import path from 'path';
import {TAKES, KICKS, FLASHES, WHIPS, SHOT_REAL, END_REAL} from '../src/engine/camera/camera';

const outFile = process.argv[2];
if (!outFile) {
  console.error('usage: dump_keys.ts <out.json>');
  process.exit(1);
}
fs.mkdirSync(path.dirname(outFile), {recursive: true});
fs.writeFileSync(
  outFile,
  JSON.stringify(
    {
      endReal: END_REAL,
      shots: SHOT_REAL,
      kicks: KICKS,
      flashes: FLASHES,
      whips: WHIPS,
      keys: TAKES.map((t) => ({
        name: t.name,
        keys: t.keys.map((k) => ({
          t: k.at,
          sub: k.sub,
          size: k.size,
          move: k.move ?? null,
          dur: k.dur ?? null,
        })),
      })),
    },
    null,
    2,
  ),
  'utf-8',
);
console.log(`Wrote camera keys -> ${outFile} (${TAKES.length} takes)`);
