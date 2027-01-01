import {TOTAL, shotAt, W} from '../../engine/core/clock';
import {autoGaze} from '../../engine/core/staging';
import {PersonP, seq} from '../../engine/chars/rig';
import type {CarP, MeterP, Things} from '../../engine/kits/downtown/street';
import type {CartP} from '../../engine/kits/grocery/store';
import type {SkyMode} from '../../engine/kits/biomes/biomes';
export {TOTAL, shotAt};
export type Stage = {
  people: PersonP[]; carts: CartP[]; extra: string[]; cars: CarP[]; meters: MeterP[]; things: Things; clock: number; nStoryCars: number;
  skyMode: SkyMode; shutterClosed: boolean; rivalBurn: boolean; burnFrame: number; beamActive: boolean;
};
export function stage(f: number): Stage {
  const s = shotAt(f), lf = s.lf, P: PersonP[] = [];
  const keeperStyle = {outfit: 'coat' as const, main: '#115e59', second: '#fef3c7', accent: '#f59e0b', hair: '#d6d3d1', mustache: true, hat: 'beret' as const, hatCol: '#0f172a', item: 'lantern' as const, scale: 1.0};
  const inspStyle = {outfit: 'tunic' as const, main: '#581c87', second: '#faf5ff', accent: '#fde047', hair: '#1e293b', glasses: true, hat: 'tophat' as const, hatCol: '#1e1b4b', item: 'cane' as const, scale: 1.04};
  const crewStyle = {outfit: 'robe' as const, main: '#0c4a6e', second: '#e0f2fe', accent: '#38bdf8', hair: '#292524', hat: 'cap' as const, hatCol: '#0369a1', item: 'scroll' as const, scale: 0.96};

  let skyMode: SkyMode = 'day';
  let shutterClosed = true;
  let rivalBurn = false;
  let burnFrame = f;
  let beamActive = false;

  switch (s.name) {
    case 'hook':
      P.push({id: 'keeper', who: 'boss', p: [-0.9, 0, 0.8], style: keeperStyle, ...seq(lf, [[0, 'idle', 'proud'], [14, 'point', 'grin']]), gaze: [-2.8, 3.8, -3.0]});
      P.push({id: 'crew', who: 'youngman', p: [1.0, 0, 0.8], style: crewStyle, act: 'think', expr: 'surprised', gaze: [-2.8, 3.8, -3.0]});
      break;
    case 'stakes':
      beamActive = true;
      P.push({id: 'keeper', who: 'boss', p: [-1.1, 0, 0.8], style: keeperStyle, act: 'talk', expr: 'neutral', gaze: 'cam'});
      P.push({id: 'crew', who: 'youngman', p: [1.0, 0, 0.8], style: crewStyle, act: 'idle', expr: 'happy', gaze: [-1.1, 1.4, 0.8]});
      break;
    case 'boss':
      skyMode = 'golden';
      P.push({id: 'insp', who: 'boss', p: [0.95, 0, 0.8], style: inspStyle, sweat: true, act: 'point', expr: 'rage', gaze: [-1.1, 1.4, 0.8]});
      P.push({id: 'keeper', who: 'youngman', p: [-1.1, 0, 0.8], style: keeperStyle, act: 'idle', expr: 'neutral', gaze: [0.95, 1.4, 0.8]});
      break;
    case 'refuse':
      skyMode = 'golden';
      P.push({id: 'keeper', who: 'boss', p: [-0.1, 0, 0.75], style: keeperStyle, act: 'cross', expr: 'proud', gaze: 'cam'});
      break;
    case 'rival':
      P.push({id: 'insp', who: 'boss', p: [1.2, 0, 0.8], style: inspStyle, act: 'present', expr: 'smug', gaze: [3.0, 4.2, -3.2]});
      P.push({id: 'crew', who: 'youngman', p: [-0.9, 0, 0.85], style: crewStyle, act: 'cheer', expr: 'happy', gaze: [3.0, 4.2, -3.2]});
      break;
    case 'flare':
      skyMode = 'sunset'; beamActive = true;
      P.push({id: 'insp', who: 'boss', p: [1.0, 0, 0.8], style: inspStyle, act: 'shock', expr: 'shock', gaze: [3.0, 4.8, -3.2]});
      P.push({id: 'crew', who: 'youngman', p: [-1.0, 0, 0.8], style: crewStyle, act: 'holdChest', expr: 'surprised', gaze: [3.0, 4.8, -3.2]});
      break;
    case 'fire':
      skyMode = 'sunset'; rivalBurn = true; burnFrame = Math.max(0, lf - 6);
      P.push({id: 'insp', who: 'boss', p: [0.95, 0, 0.8], style: inspStyle, sweat: true, act: 'slump', expr: 'shock', gaze: [3.0, 4.5, -3.2]});
      P.push({id: 'crew', who: 'youngman', p: [-1.0, 0, 0.8], style: crewStyle, act: 'shrug', expr: 'sad', gaze: 'cam'});
      break;
    case 'loop':
      skyMode = 'day';
      P.push({id: 'keeper', who: 'boss', p: [-0.9, 0, 0.8], style: keeperStyle, act: 'present', expr: 'grin', gaze: 'cam'});
      P.push({id: 'crew', who: 'youngman', p: [1.0, 0, 0.8], style: crewStyle, act: 'cheer', expr: 'happy', gaze: 'cam'});
      break;
  }
  autoGaze(P, []);
  return {people: P, carts: [], extra: [], cars: [], meters: [], things: {}, clock: skyMode === 'sunset' ? 18.0 : skyMode === 'golden' ? 7.0 : 9.0, nStoryCars: 0, skyMode, shutterClosed, rivalBurn, burnFrame, beamActive};
}
