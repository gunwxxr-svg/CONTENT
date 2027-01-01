import {TOTAL, shotAt, W} from '../../engine/core/clock';
import {autoGaze} from '../../engine/core/staging';
import {PersonP, seq} from '../../engine/chars/rig';
import type {CarP, MeterP, Things} from '../../engine/kits/downtown/street';
import type {CartP} from '../../engine/kits/grocery/store';
import type {SkyMode} from '../../engine/kits/biomes/biomes';

export {TOTAL, shotAt};
export type Stage = {
  people: PersonP[]; carts: CartP[]; extra: string[]; cars: CarP[]; meters: MeterP[]; things: Things; clock: number; nStoryCars: number;
  skyMode: SkyMode; waterY: number; glassBroken: boolean; shatterFrame: number; stormRain: boolean;
  showTrialBadge: boolean; showSafeBadge: boolean;
};
const safeW = (shot: string, word: string, fb: number) => { try { return W(shot, word); } catch { return fb; } };

export function stage(f: number): Stage {
  const s = shotAt(f), lf = s.lf, P: PersonP[] = [];
  const engStyle = {outfit: 'vest' as const, main: '#0284c7', second: '#f8fafc', accent: '#facc15', hair: '#0f172a', hairStyle: 'messy' as const, pants: '#1e293b', hat: null, scale: 1.0};
  const commStyle = {outfit: 'suit' as const, main: '#334155', second: '#f1f5f9', accent: '#dc2626', hair: '#475569', pants: '#0f172a', scale: 1.05};
  const citStyle = {outfit: 'plaid' as const, main: '#16a34a', second: '#fef9c3', accent: '#f59e0b', hair: '#1c1917', pants: '#1f2937', scale: 0.98};

  let skyMode: SkyMode = 'golden';
  let waterY = -0.35;
  let glassBroken = false;
  let shatterFrame = f;
  let stormRain = false;
  let showTrialBadge = false;
  let showSafeBadge = false;

  switch (s.name) {
    case 'hook':
      showTrialBadge = true;
      P.push({id: 'eng', who: 'teen', p: [-0.9, 0, 0.8], style: engStyle, ...seq(lf, [[0, 'idle', 'proud'], [14, 'point', 'grin']]), gaze: [-2.6, 1.0, -2.5]});
      P.push({id: 'cit', who: 'shopper', p: [0.95, 0, 0.85], style: citStyle, act: 'think', expr: 'surprised', gaze: [-2.6, 1.0, -2.5]});
      break;
    case 'stakes':
      P.push({id: 'eng', who: 'teen', p: [-1.0, 0, 0.8], style: engStyle, act: 'talk', expr: 'neutral', gaze: 'cam'});
      P.push({id: 'cit', who: 'shopper', p: [1.0, 0, 0.8], style: citStyle, act: 'lookSide', expr: 'sad', gaze: 'cam'});
      break;
    case 'boss':
      P.push({id: 'eng', who: 'teen', p: [-1.0, 0, 0.8], style: engStyle, act: 'idle', expr: 'neutral', gaze: [1.0, 1.4, 0.8]});
      P.push({id: 'comm', who: 'judge', p: [0.95, 0, 0.8], style: commStyle, sweat: true, ...seq(lf, [[0, 'point', 'angry'], [safeW('boss', 'पारा', 18), 'push', 'rage']]), gaze: [-1.0, 1.4, 0.8]});
      break;
    case 'refuse':
      P.push({id: 'eng', who: 'teen', p: [-0.1, 0, 0.75], style: engStyle, act: 'cross', expr: 'proud', gaze: 'cam'});
      break;
    case 'rival':
      P.push({id: 'comm', who: 'judge', p: [1.1, 0, 0.8], style: commStyle, act: 'present', expr: 'smug', gaze: 'cam'});
      P.push({id: 'cit', who: 'shopper', p: [-0.9, 0, 0.85], style: citStyle, act: 'cheer', expr: 'happy', gaze: [2.6, 1.4, -2.8]});
      break;
    case 'storm':
      skyMode = 'storm'; stormRain = true; waterY = -0.05 + Math.min(0.45, lf * 0.012);
      P.push({id: 'eng', who: 'teen', p: [-0.95, 0, 0.85], style: engStyle, act: 'idle', expr: 'surprised', gaze: [2.6, 1.2, -2.8]});
      P.push({id: 'comm', who: 'judge', p: [0.95, 0, 0.85], style: commStyle, sweat: true, act: 'holdChest', expr: 'shock', gaze: [2.6, 1.2, -2.8]});
      break;
    case 'shatter':
      skyMode = 'night'; stormRain = true; waterY = 0.35; glassBroken = true; shatterFrame = Math.max(0, lf - 8);
      P.push({id: 'comm', who: 'judge', p: [0.95, 0, 0.8], style: commStyle, sweat: true, act: 'slump', expr: 'shock', gaze: [2.6, 1.2, -2.8]});
      P.push({id: 'cit', who: 'shopper', p: [-0.95, 0, 0.85], style: citStyle, act: 'shrug', expr: 'sad', gaze: 'cam'});
      break;
    case 'loop':
      skyMode = 'night'; waterY = 0.12; showSafeBadge = true;
      P.push({id: 'eng', who: 'teen', p: [-0.9, 0, 0.8], style: engStyle, act: 'present', expr: 'grin', gaze: 'cam'});
      P.push({id: 'cit', who: 'shopper', p: [0.95, 0, 0.85], style: citStyle, act: 'cheer', expr: 'happy', gaze: [-2.6, 1.0, -2.5]});
      break;
  }
  autoGaze(P, []);
  return {people: P, carts: [], extra: [], cars: [], meters: [], things: {}, clock: skyMode === 'night' ? 23.0 : 17.0, nStoryCars: 0,
    skyMode, waterY, glassBroken, shatterFrame, stormRain, showTrialBadge, showSafeBadge};
}
