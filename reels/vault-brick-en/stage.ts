import {TOTAL, shotAt, W} from '../../engine/core/clock';
import {autoGaze} from '../../engine/core/staging';
import {PersonP, seq} from '../../engine/chars/rig';
import type {CarP, MeterP, Things} from '../../engine/kits/downtown/street';
import type {CartP} from '../../engine/kits/grocery/store';
import type {SkyMode} from '../../engine/kits/biomes/biomes';

export {TOTAL, shotAt};

export type Stage = {
  people: PersonP[]; carts: CartP[]; extra: string[]; cars: CarP[]; meters: MeterP[]; things: Things; clock: number; nStoryCars: number;
  skyMode: SkyMode; doorOpen: number; chromeLocked: boolean; blackoutSparks: boolean; sparksFrame: number;
  show2tBadge: boolean; showZeroPower: boolean; showLineup: boolean;
};

const safeW = (shot: string, word: string, fb: number) => { try { return W(shot, word); } catch { return fb; } };

export function stage(f: number): Stage {
  const s = shotAt(f), lf = s.lf, P: PersonP[] = [];
  const grocerStyle = {outfit: 'vest' as const, main: '#9a3412', second: '#fef3c7', accent: '#f59e0b', hair: '#1c1917', hairStyle: 'short' as const, pants: '#1f2937', hat: null, scale: 1.0};
  const invStyle = {outfit: 'suit' as const, main: '#1e293b', second: '#e2e8f0', accent: '#dc2626', hair: '#475569', pants: '#0f172a', scale: 1.05};
  const clientStyle = {outfit: 'dress' as const, main: '#0f766e', second: '#f0fdfa', accent: '#fbbf24', hair: '#292524', pants: '#134e4a', scale: 0.98};

  let skyMode: SkyMode = 'day';
  let doorOpen = 0.0;
  let chromeLocked = false;
  let blackoutSparks = false;
  let sparksFrame = f;
  let show2tBadge = false;
  let showZeroPower = false;
  let showLineup = false;

  switch (s.name) {
    case 'hook': {
      show2tBadge = true;
      P.push({id: 'grocer', who: 'youngman', p: [-0.85, 0, 0.8], style: grocerStyle, ...seq(lf, [[0, 'idle', 'proud'], [14, 'point', 'grin']]), gaze: [-2.6, 1.2, -2.5]});
      P.push({id: 'client1', who: 'woman', p: [0.95, 0, 0.85], style: clientStyle, act: 'think', expr: 'curious', gaze: [-2.6, 1.2, -2.5]});
      break;
    }
    case 'stakes': {
      P.push({id: 'grocer', who: 'youngman', p: [-1.1, 0, 0.8], style: grocerStyle, act: 'talk', expr: 'normal', gaze: 'cam'});
      P.push({id: 'investor', who: 'boss', p: [1.0, 0, 0.8], style: invStyle, act: 'walk', expr: 'smug', gaze: 'cam'});
      break;
    }
    case 'boss': {
      show2tBadge = true;
      P.push({id: 'grocer', who: 'youngman', p: [-1.1, 0, 0.8], style: grocerStyle, act: 'idle', expr: 'normal', gaze: [1.0, 1.4, 0.8]});
      P.push({id: 'investor', who: 'boss', p: [0.95, 0, 0.8], style: invStyle, sweat: true, ...seq(lf, [[0, 'point', 'angry'], [15, 'shout' as any, 'furious']]), gaze: [-1.1, 1.4, 0.8]});
      // Notice: keep act strictly in ActName! Swap 'shout' cleanly below via valid ActName 'shake'/'push'/'point'
      P[1] = {id: 'investor', who: 'boss', p: [0.95, 0, 0.8], style: invStyle, sweat: true, ...seq(lf, [[0, 'point', 'angry'], [safeW('boss', 'mind', 20), 'push', 'shock']]), gaze: [-1.1, 1.4, 0.8]};
      break;
    }
    case 'refuse': {
      P.push({id: 'grocer', who: 'youngman', p: [-0.2, 0, 0.75], style: grocerStyle, act: 'cross', expr: 'proud', gaze: 'cam'});
      break;
    }
    case 'rival': {
      skyMode = 'golden';
      P.push({id: 'investor', who: 'boss', p: [1.2, 0, 0.8], style: invStyle, act: 'present', expr: 'smug', gaze: 'cam'});
      P.push({id: 'client1', who: 'woman', p: [-0.8, 0, 0.85], style: clientStyle, act: 'cheer', expr: 'happy', gaze: [2.8, 1.6, -3.4]});
      break;
    }
    case 'blackout': {
      skyMode = 'sunset';
      blackoutSparks = true;
      chromeLocked = true;
      sparksFrame = Math.max(0, lf - 12);
      P.push({id: 'client1', who: 'woman', p: [-0.9, 0, 0.85], style: clientStyle, act: 'idle', expr: 'surprised', gaze: [2.8, 1.6, -3.4]});
      P.push({id: 'investor', who: 'boss', p: [1.1, 0, 0.8], style: invStyle, sweat: true, act: 'holdChest', expr: 'shock', gaze: [2.8, 1.6, -3.4]});
      break;
    }
    case 'fail': {
      skyMode = 'night';
      chromeLocked = true;
      showZeroPower = true;
      P.push({id: 'investor', who: 'boss', p: [0.95, 0, 0.8], style: invStyle, sweat: true, ...seq(lf, [[0, 'push', 'angry'], [18, 'slump', 'shock']]), gaze: [2.8, 1.5, -3.4]});
      P.push({id: 'client1', who: 'woman', p: [-0.95, 0, 0.85], style: clientStyle, act: 'shrug', expr: 'sad', gaze: 'cam'});
      break;
    }
    case 'loop': {
      skyMode = 'night';
      doorOpen = Math.min(1.0, lf / 22);
      showLineup = true;
      P.push({id: 'grocer', who: 'youngman', p: [-0.9, 0, 0.8], style: grocerStyle, act: 'present', expr: 'grin', gaze: 'cam'});
      P.push({id: 'client1', who: 'woman', p: [1.0, 0, 0.85], style: clientStyle, act: 'clap', expr: 'happy', gaze: [-2.6, 1.2, -2.5]});
      break;
    }
  }
  autoGaze(P, []);
  return {
    people: P, carts: [], extra: [], cars: [], meters: [], things: {}, clock: skyMode === 'night' ? 23.0 : skyMode === 'sunset' ? 18.2 : 13.0, nStoryCars: 0,
    skyMode, doorOpen, chromeLocked, blackoutSparks, sparksFrame, show2tBadge, showZeroPower, showLineup,
  };
}
