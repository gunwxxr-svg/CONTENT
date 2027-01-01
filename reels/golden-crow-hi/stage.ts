import {TOTAL, shotAt} from '../../engine/core/clock';
import {autoGaze} from '../../engine/core/staging';
import {PersonP, seq} from '../../engine/chars/rig';
import type {CarP, MeterP, Things} from '../../engine/kits/downtown/street';
import type {CartP} from '../../engine/kits/grocery/store';
import type {SkyMode} from '../../engine/kits/biomes/biomes';
export {TOTAL, shotAt};
export type Stage = {
  people: PersonP[]; carts: CartP[]; extra: string[]; cars: CarP[]; meters: MeterP[]; things: Things; clock: number; nStoryCars: number;
  skyMode: SkyMode; lockBroken: boolean; raidFrame: number; doorGlow: boolean;
};
export function stage(f: number): Stage {
  const s = shotAt(f), lf = s.lf, P: PersonP[] = [];
  const sunarStyle = {outfit: 'robe' as const, main: '#065f46', second: '#fef3c7', accent: '#fbbf24', hair: '#e7e5e4', mustache: true, hat: 'turban' as const, hatCol: '#f59e0b', scale: 1.0};
  const sethStyle = {outfit: 'armor' as const, main: '#991b1b', second: '#fde047', accent: '#f59e0b', hair: '#292524', hat: 'crown' as const, hatCol: '#fbbf24', scale: 1.05};
  const chelaStyle = {outfit: 'vest' as const, main: '#3730a3', second: '#e0e7ff', accent: '#38bdf8', hair: '#1c1917', hat: 'hood' as const, hatCol: '#1e1b4b', scale: 0.94};

  let skyMode: SkyMode = 'golden';
  let lockBroken = false;
  let raidFrame = f;
  let doorGlow = false;

  switch (s.name) {
    case 'hook':
      P.push({id: 'sunar', who: 'boss', p: [-0.9, 0, 0.8], style: sunarStyle, item: {kind: 'scroll'}, act: 'present', expr: 'proud', gaze: [-2.8, 1.4, -2.8]});
      P.push({id: 'chela', who: 'youngman', p: [1.0, 0, 0.8], style: chelaStyle, item: {kind: 'torch', glow: true}, act: 'think', expr: 'surprised', gaze: [-2.8, 1.4, -2.8]});
      break;
    case 'stakes':
      P.push({id: 'sunar', who: 'boss', p: [-1.1, 0, 0.8], style: sunarStyle, act: 'talk', expr: 'neutral', gaze: 'cam'});
      P.push({id: 'chela', who: 'youngman', p: [0.95, 0, 0.8], style: chelaStyle, act: 'idle', expr: 'neutral', gaze: [-1.1, 1.4, 0.8]});
      break;
    case 'boss':
      P.push({id: 'seth', who: 'boss', p: [0.95, 0, 0.8], style: sethStyle, item: {kind: 'sword'}, sweat: true, act: 'point', expr: 'rage', gaze: [-1.1, 1.4, 0.8]});
      P.push({id: 'sunar', who: 'youngman', p: [-1.1, 0, 0.8], style: sunarStyle, act: 'idle', expr: 'neutral', gaze: [0.95, 1.4, 0.8]});
      break;
    case 'refuse':
      P.push({id: 'sunar', who: 'boss', p: [-0.1, 0, 0.75], style: sunarStyle, act: 'cross', expr: 'proud', gaze: 'cam'});
      break;
    case 'rival':
      skyMode = 'sunset'; doorGlow = true;
      P.push({id: 'seth', who: 'boss', p: [1.1, 0, 0.8], style: sethStyle, act: 'present', expr: 'smug', gaze: [2.8, 1.6, -2.8]});
      P.push({id: 'chela', who: 'youngman', p: [-0.9, 0, 0.8], style: chelaStyle, act: 'holdChest', expr: 'surprised', gaze: [2.8, 1.6, -2.8]});
      break;
    case 'raid':
      skyMode = 'night'; doorGlow = true;
      P.push({id: 'seth', who: 'boss', p: [1.0, 0, 0.8], style: sethStyle, act: 'holdChest', expr: 'shock', gaze: [2.8, 1.6, -2.8]});
      P.push({id: 'chela', who: 'youngman', p: [-0.95, 0, 0.8], style: chelaStyle, act: 'idle', expr: 'neutral', gaze: [2.8, 1.6, -2.8]});
      break;
    case 'loot':
      skyMode = 'night'; lockBroken = true; raidFrame = Math.max(0, lf - 4);
      P.push({id: 'seth', who: 'boss', p: [0.95, 0, 0.8], style: sethStyle, item: {kind: 'sword'}, sweat: true, act: 'slump', expr: 'shock', gaze: [2.8, 1.5, -2.8]});
      P.push({id: 'sunar', who: 'youngman', p: [-1.0, 0, 0.8], style: sunarStyle, act: 'idle', expr: 'grin', gaze: 'cam'});
      break;
    case 'loop':
      skyMode = 'day';
      P.push({id: 'sunar', who: 'boss', p: [-0.9, 0, 0.8], style: sunarStyle, item: {kind: 'scroll'}, act: 'present', expr: 'grin', gaze: 'cam'});
      P.push({id: 'chela', who: 'youngman', p: [1.0, 0, 0.8], style: chelaStyle, act: 'cheer', expr: 'happy', gaze: 'cam'});
      break;
  }
  autoGaze(P, []);
  return {people: P, carts: [], extra: [], cars: [], meters: [], things: {}, clock: skyMode === 'night' ? 23.0 : skyMode === 'sunset' ? 18.0 : 10.0, nStoryCars: 0, skyMode, lockBroken, raidFrame, doorGlow};
}
