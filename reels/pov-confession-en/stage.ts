import {TOTAL, shotAt, W} from '../../engine/core/clock';
import {autoGaze} from '../../engine/core/staging';
import {PersonP, seq} from '../../engine/chars/rig';
import type {CarP, MeterP, Things} from '../../engine/kits/downtown/street';
import type {CartP} from '../../engine/kits/grocery/store';
import type {SkyMode} from '../../engine/kits/biomes/biomes';
export {TOTAL, shotAt};
export type Stage = {
  people: PersonP[]; carts: CartP[]; extra: string[]; cars: CarP[]; meters: MeterP[]; things: Things; clock: number; nStoryCars: number;
  skyMode: SkyMode; cardPop: boolean; screenReveal: boolean; ringFrame: number; cardMsg: string;
};
const safeW = (shot: string, word: string, fb: number) => { try { return W(shot, word); } catch { return fb; } };
export function stage(f: number): Stage {
  const s = shotAt(f), lf = s.lf, P: PersonP[] = [];
  const mayaStyle = {outfit: 'dress' as const, main: '#9333ea', second: '#fdf4ff', accent: '#f472b6', hair: '#1c1917', hairStyle: 'bob' as const, item: 'phone' as const, scale: 0.96};
  const rohanStyle = {outfit: 'vest' as const, main: '#0284c7', second: '#f0f9ff', accent: '#fbbf24', hair: '#18181b', hairStyle: 'messy' as const, hat: 'cap' as const, hatCol: '#1e293b', item: 'phone' as const, scale: 1.0};
  const devStyle = {outfit: 'tunic' as const, main: '#db2777', second: '#fff1f2', accent: '#fde047', hair: '#27272a', glasses: true, item: 'mug' as const, scale: 1.03};
  const taraStyle = {outfit: 'coat' as const, main: '#0d9488', second: '#f0fdfa', accent: '#fbbf24', hair: '#451a03', item: 'phone' as const, scale: 0.97};

  let skyMode: SkyMode = 'golden';
  let cardPop = false;
  let screenReveal = false;
  let ringFrame = f;
  let cardMsg = 'DROP YOUR POV';

  switch (s.name) {
    case 'hook':
      cardPop = true; screenReveal = true;
      P.push({id: 'maya', who: 'woman', p: [-0.95, 0, 0.4], style: mayaStyle, ...seq(lf, [[0, 'present', 'grin'], [18, 'point', 'surprised']]), gaze: [0, 1.35, -0.2]});
      P.push({id: 'rohan', who: 'youngman', p: [1.05, 0, 0.45], style: rohanStyle, act: 'shock', expr: 'shock', gaze: [0, 1.35, -0.2]});
      P.push({id: 'dev', who: 'boss', p: [2.25, 0, -0.6], style: devStyle, act: 'holdChest', expr: 'surprised', gaze: [-0.95, 1.35, 0.4]});
      break;
    case 'setup':
      cardPop = true;
      P.push({id: 'maya', who: 'woman', p: [-0.9, 0, 0.45], style: mayaStyle, act: 'talk', expr: 'smug', gaze: 'cam'});
      P.push({id: 'tara', who: 'woman', p: [-2.1, 0, -0.4], style: taraStyle, act: 'cheer', expr: 'happy', gaze: [-0.9, 1.3, 0.45]});
      P.push({id: 'dev', who: 'boss', p: [1.8, 0, 0.1], style: devStyle, act: 'think', expr: 'smug', gaze: [-0.9, 1.3, 0.45]});
      break;
    case 'send':
      cardPop = true;
      P.push({id: 'rohan', who: 'youngman', p: [1.1, 0, 0.5], style: rohanStyle, ...seq(lf, [[0, 'think', 'smug'], [14, 'talk', 'grin']]), gaze: [1.1, 1.1, 0.8]});
      P.push({id: 'maya', who: 'woman', p: [-1.1, 0, -0.2], style: mayaStyle, act: 'idle', expr: 'happy', gaze: [-2.1, 1.3, -0.4]});
      break;
    case 'drop':
      skyMode = 'sunset'; cardPop = true; screenReveal = true; ringFrame = Math.max(0, lf - 4);
      cardMsg = 'SOMEONE LIKES U';
      P.push({id: 'maya', who: 'woman', p: [-0.85, 0, 0.4], style: mayaStyle, ...seq(lf, [[0, 'present', 'surprised'], [safeW('drop', 'mirror', 16), 'cheer', 'grin']]), gaze: 'cam'});
      P.push({id: 'tara', who: 'woman', p: [-2.15, 0, -0.35], style: taraStyle, act: 'shock', expr: 'surprised', gaze: [0, 1.5, -0.2]});
      P.push({id: 'rohan', who: 'youngman', p: [1.15, 0, 0.4], style: rohanStyle, act: 'idle', expr: 'neutral', gaze: [-0.85, 1.35, 0.4]});
      break;
    case 'panic':
      skyMode = 'night'; cardPop = true; screenReveal = true;
      cardMsg = 'NO NAMES. REAL VIBES.';
      P.push({id: 'rohan', who: 'youngman', p: [1.0, 0, 0.4], style: rohanStyle, sweat: true, act: 'holdChest', expr: 'shock', gaze: [-0.9, 1.3, 0.4]});
      P.push({id: 'dev', who: 'boss', p: [2.25, 0, -0.35], style: devStyle, sweat: true, act: 'shrug', expr: 'angry', gaze: [1.0, 1.3, 0.4]});
      P.push({id: 'maya', who: 'woman', p: [-0.95, 0, 0.4], style: mayaStyle, act: 'point', expr: 'smug', gaze: [1.0, 1.3, 0.4]});
      break;
    case 'loop':
      skyMode = 'night'; cardPop = true; screenReveal = true;
      cardMsg = 'GET POV APP';
      P.push({id: 'maya', who: 'woman', p: [-0.9, 0, 0.4], style: mayaStyle, act: 'present', expr: 'grin', gaze: 'cam'});
      P.push({id: 'rohan', who: 'youngman', p: [1.05, 0, 0.4], style: rohanStyle, act: 'cheer', expr: 'happy', gaze: 'cam'});
      P.push({id: 'tara', who: 'woman', p: [-2.1, 0, -0.35], style: taraStyle, act: 'cheer', expr: 'happy', gaze: 'cam'});
      break;
  }
  autoGaze(P, []);
  return {people: P, carts: [], extra: [], cars: [], meters: [], things: {}, clock: skyMode === 'night' ? 22.5 : skyMode === 'sunset' ? 18.4 : 17.2, nStoryCars: 0, skyMode, cardPop, screenReveal, ringFrame, cardMsg};
}
