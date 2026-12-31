// Staging for "Why Perfect Skyscrapers Snap" (X CRAFTZ — English)
import {TOTAL, shotAt, W, SHOT_REAL, END_REAL} from '../../engine/core/clock';
import {autoGaze} from '../../engine/core/staging';
import {PersonP, seq} from '../../engine/chars/rig';
import type {CarP, MeterP, Things} from '../../engine/kits/downtown/street';
import type {CartP} from '../../engine/kits/grocery/store';
import type {SkyMode} from '../../engine/kits/biomes/biomes';

export {TOTAL, shotAt};

export type Stage = {
  people: PersonP[];
  carts: CartP[];
  extra: string[];
  cars: CarP[];
  meters: MeterP[];
  things: Things;
  clock: number;
  nStoryCars: number;
  // custom skyscraper simulation state
  shot: string;
  skyMode: SkyMode;
  pendulumAngle: number;
  windStrength: number;
  windDir: number;
  stormRain: boolean;
  rivalBend: number;
  rivalSnap: number;
  snapFrame: number;
  glassBreakFrame: number;
  showRentStack: boolean;
  showMockBadge: boolean;
  showWindArrows: boolean;
  showChandelierRoom: boolean;
  chandelierAngle: number;
  elevatorFault: boolean;
  towerVibX: number;
  show600Badge: boolean;
  showFloorBadge: boolean;
};

const safeW = (shot: string, word: string, fb: number) => {
  try { return W(shot, word); } catch { return fb; }
};

export function stage(f: number): Stage {
  const s = shotAt(f);
  const lf = s.lf;
  const t = f / 30;
  const P: PersonP[] = [];

  // Character v2 custom outfits (all valid base `who` literals)
  const archStyle = {
    outfit: 'vest' as const,
    main: '#1f4e5f',
    second: '#f4f1ea',
    accent: '#f4a261',
    hair: '#222630',
    hairStyle: 'messy' as const,
    pants: '#252c36',
    hat: null,
    scale: 1.0,
  };
  const bossStyle = {
    outfit: 'suit' as const,
    main: '#2b2d42',
    second: '#f2f4f8',
    accent: '#e63946',
    hair: '#b8beca',
    glasses: true,
    mustache: true,
    hat: null,
    scale: 1.04,
  };
  const rivalStyle = {
    outfit: 'suit' as const,
    main: '#3a3f5c',
    second: '#fff8e8',
    accent: '#ffd166',
    hair: '#1e1c24',
    hairStyle: 'slick' as const,
    badge: '#ffd166',
    hat: null,
    scale: 1.02,
  };
  const client1Style = {
    outfit: 'coat' as const,
    main: '#6d3b47',
    second: '#f8ece4',
    accent: '#e9c46a',
    hair: '#3e2723',
    hairStyle: 'bob' as const,
    hat: null,
    scale: 0.96,
  };
  const client2Style = {
    outfit: 'suit' as const,
    main: '#2d4a3e',
    second: '#f4f1ea',
    accent: '#a8dadc',
    hair: '#2b2620',
    hat: null,
    scale: 0.99,
  };

  let skyMode: SkyMode = 'golden';
  let pendulumAngle = Math.sin(t * 1.1) * 0.04;
  let windStrength = 0;
  let windDir = -1;
  let stormRain = false;
  let rivalBend = 0;
  let rivalSnap = 0;
  let showRentStack = false;
  let showMockBadge = false;
  let showWindArrows = false;
  let showChandelierRoom = false;
  let chandelierAngle = 0;
  let elevatorFault = false;
  let towerVibX = 0;
  let show600Badge = false;
  let showFloorBadge = false;

  const snapStart = Math.round(((SHOT_REAL.snap ?? (END_REAL - 5)) + 3.2) * 30);
  const glassStart = Math.round(((SHOT_REAL.sway ?? 50) + 2.4) * 30);

  switch (s.name) {
    case 'hook': {
      skyMode = 'golden';
      pendulumAngle = Math.sin(t * 1.5) * 0.14;
      show600Badge = true;
      showFloorBadge = true;
      P.push({
        id: 'architect',
        who: 'youngman',
        p: [0.0, 0, 0.7],
        style: archStyle,
        item: {kind: 'scroll', side: 'R', scale: 1.0},
        ...seq(lf, [
          [0, 'present', 'proud'],
          [safeW('hook', 'steel', 45), 'point', 'grin'],
          [safeW('hook', 'skyscraper', 90), 'proud', 'happy'],
        ]),
        gaze: 'cam',
      });
      break;
    }
    case 'race': {
      skyMode = 'golden';
      pendulumAngle = Math.sin(t * 1.0) * 0.05;
      show600Badge = true;
      P.push({
        id: 'boss',
        who: 'boss',
        p: [-1.15, 0, 0.65],
        style: bossStyle,
        item: {kind: 'cash', side: 'R', scale: 0.95},
        ...seq(lf, [
          [0, 'talk', 'smug'],
          [safeW('race', 'tallest', 60), 'flex', 'grin'],
          [safeW('race', 'tenant', 150), 'proud', 'happy'],
        ]),
        gaze: [1.15, 1.5, 0.65],
      });
      P.push({
        id: 'rival_dev',
        who: 'goldman',
        p: [1.15, 0, 0.65],
        style: rivalStyle,
        item: {kind: 'flag', side: 'R', scale: 1.0},
        ...seq(lf, [
          [0, 'cross', 'smug'],
          [safeW('race', 'first', 110), 'cheer', 'grin'],
        ]),
        gaze: [-1.15, 1.5, 0.65],
      });
      break;
    }
    case 'boss': {
      skyMode = 'golden';
      pendulumAngle = Math.sin(t * 1.2) * 0.08;
      showRentStack = true;
      show600Badge = true;
      showFloorBadge = true;
      const paleF = safeW('boss', 'pale', 155);
      const rentF = safeW('boss', 'millions', 190);
      P.push({
        id: 'architect',
        who: 'youngman',
        p: [-1.0, 0, 0.75],
        style: archStyle,
        item: {kind: 'scroll', side: 'R', scale: 1.0},
        ...seq(lf, [
          [0, 'present', 'happy'],
          [safeW('boss', 'pendulum', 110), 'point', 'proud'],
          [rentF, 'shrug', 'neutral'],
        ]),
        gaze: [1.0, 1.5, 0.75],
      });
      P.push({
        id: 'boss',
        who: 'boss',
        p: [1.0, 0, 0.75],
        style: bossStyle,
        sweat: lf >= paleF,
        ...seq(lf, [
          [0, 'walk', 'neutral'],
          [Math.max(12, safeW('boss', 'sees', 85)), 'idle', 'surprised'],
          [Math.max(24, paleF), 'holdChest', 'shock'],
          [Math.max(36, rentF), 'point', 'rage'],
        ]),
        gaze: [-1.0, 1.5, 0.75],
      });
      break;
    }
    case 'refuse': {
      skyMode = 'golden';
      pendulumAngle = Math.sin(t * 1.1) * 0.06;
      show600Badge = true;
      P.push({
        id: 'architect',
        who: 'youngman',
        p: [0.0, 0, 0.8],
        style: archStyle,
        item: {kind: 'scroll', side: 'R', scale: 1.0},
        ...seq(lf, [
          [0, 'cross', 'proud'],
          [safeW('refuse', 'out', 45), 'talk', 'smug'],
        ]),
        gaze: 'cam',
      });
      break;
    }
    case 'rival': {
      skyMode = 'day';
      pendulumAngle = Math.sin(t * 1.1) * 0.04;
      showMockBadge = lf >= safeW('rival', 'mocked', 140);
      const rushF = safeW('rival', 'clients', 235);
      const walkStep = lf >= rushF ? Math.min(0.65, (lf - rushF) * 0.015) : 0;
      P.push({
        id: 'rival_dev',
        who: 'goldman',
        p: [1.15, 0, 0.6],
        style: rivalStyle,
        item: {kind: 'cash', side: 'R', scale: 1.0},
        ...seq(lf, [
          [0, 'proud', 'smug'],
          [safeW('rival', 'solid', 100), 'flex', 'grin'],
          [safeW('rival', 'Wrecking', 195), 'cheer', 'grin'],
        ]),
        gaze: 'cam',
      });
      P.push({
        id: 'client1',
        who: 'woman',
        p: [-0.8 + walkStep, 0, 0.78],
        style: client1Style,
        item: {kind: 'paper', side: 'R', scale: 0.9},
        ...seq(lf, [
          [0, 'lookSide', 'suspicious'],
          [rushF, 'walk', 'happy'],
        ]),
        gaze: [1.15, 1.5, 0.6],
      });
      P.push({
        id: 'client2',
        who: 'man',
        p: [-1.75 + walkStep, 0, 0.85],
        style: client2Style,
        ...seq(lf, [
          [0, 'idle', 'neutral'],
          [rushF, 'walk', 'surprised'],
        ]),
        gaze: [1.15, 1.5, 0.6],
      });
      break;
    }
    case 'typhoon': {
      skyMode = 'storm';
      stormRain = true;
      windStrength = 0.85;
      windDir = -1;
      showWindArrows = lf >= safeW('typhoon', 'left', 180);
      show600Badge = true;
      // Wind pushes LEFT (-X), giant steel ball swings RIGHT (+X)!
      const swRamp = Math.min(1, lf / 90);
      pendulumAngle = 0.22 * swRamp + Math.sin(t * 2.2) * 0.34 * swRamp;
      const pushLeftF = safeW('typhoon', 'left', 180);
      const pushRightF = safeW('typhoon', 'right', 225);
      if (lf >= pushLeftF && lf < pushRightF) {
        pendulumAngle = Math.min(0.56, 0.18 + (lf - pushLeftF) * 0.012);
      } else if (lf >= pushRightF) {
        pendulumAngle = 0.52 + Math.sin((lf - pushRightF) * 0.12) * 0.08;
      }
      P.push({
        id: 'architect',
        who: 'youngman',
        p: [-0.25, 0, 0.8],
        style: archStyle,
        item: {kind: 'scroll', side: 'R', scale: 1.0},
        ...seq(lf, [
          [0, 'lookSide', 'surprised'],
          [safeW('typhoon', 'swinging', 120), 'point', 'proud'],
          [pushLeftF, 'present', 'happy'],
        ]),
        gaze: 'cam',
      });
      break;
    }
    case 'dizzy': {
      skyMode = 'storm';
      stormRain = true;
      windStrength = 0.9;
      windDir = -1;
      showWindArrows = true;
      pendulumAngle = Math.sin(t * 2.8) * 0.48;
      P.push({
        id: 'boss',
        who: 'boss',
        p: [-0.8, 0, 0.75],
        style: bossStyle,
        ...seq(lf, [
          [0, 'point', 'grin'],
          [safeW('dizzy', 'dizzy', 55), 'bounce', 'grin'],
        ]),
        gaze: [0.85, 1.5, 0.75],
      });
      P.push({
        id: 'architect',
        who: 'youngman',
        p: [0.95, 0, 0.75],
        style: archStyle,
        ...seq(lf, [
          [0, 'cross', 'neutral'],
          [safeW('dizzy', 'dizzy', 55), 'idle', 'smug'],
        ]),
        gaze: [-0.8, 1.5, 0.75],
      });
      break;
    }
    case 'sway': {
      skyMode = 'storm';
      stormRain = true;
      windStrength = 1.0;
      windDir = -1;
      showChandelierRoom = true;
      elevatorFault = lf >= safeW('sway', 'elevators', 145);
      chandelierAngle = Math.sin(t * 4.6) * 0.72;
      rivalBend = 0.08 + Math.sin(t * 4.2) * 0.06;
      towerVibX = Math.sin(t * 4.2) * 0.04;
      pendulumAngle = Math.sin(t * 2.6) * 0.45;
      P.push({
        id: 'rival_dev',
        who: 'goldman',
        p: [-0.6, 0, 0.8],
        style: rivalStyle,
        sweat: true,
        ...seq(lf, [
          [0, 'holdChest', 'shock'],
          [safeW('sway', 'Glass', 100), 'crouch', 'shock'],
          [safeW('sway', 'slam', 195), 'fall', 'shock'],
        ]),
        gaze: 'cam',
      });
      P.push({
        id: 'client1',
        who: 'woman',
        p: [0.95, 0, 0.8],
        style: client1Style,
        sweat: true,
        ...seq(lf, [
          [0, 'idle', 'shock'],
          [safeW('sway', 'violently', 75), 'crouch', 'shock'],
        ]),
        gaze: 'cam',
      });
      break;
    }
    case 'gust': {
      skyMode = 'storm';
      stormRain = true;
      windStrength = 1.35;
      windDir = -1;
      showWindArrows = true;
      show600Badge = true;
      // Giant pendulum works at max amplitude while hero tower stays almost dead still!
      pendulumAngle = 0.56 + Math.sin(t * 3.1) * 0.14;
      towerVibX = Math.sin(t * 7.5) * 0.015;
      rivalBend = 0.14 + Math.sin(t * 4.5) * 0.05;
      P.push({
        id: 'architect',
        who: 'youngman',
        p: [-0.85, 0, 0.75],
        style: archStyle,
        item: {kind: 'scroll', side: 'R', scale: 1.0},
        ...seq(lf, [
          [0, 'cross', 'proud'],
          [safeW('gust', 'barely', 65), 'present', 'grin'],
        ]),
        gaze: 'cam',
      });
      P.push({
        id: 'boss',
        who: 'boss',
        p: [0.95, 0, 0.75],
        style: bossStyle,
        sweat: true,
        ...seq(lf, [
          [0, 'idle', 'surprised'],
          [safeW('gust', 'inch', 90), 'holdChest', 'shock'],
        ]),
        gaze: [-0.85, 1.5, 0.75],
      });
      break;
    }
    case 'snap': {
      const snapCue = safeW('snap', 'snaps', 120);
      const loopCue = safeW('snap', 'which', 155);
      const isLoopTail = lf >= loopCue;
      skyMode = isLoopTail ? 'golden' : 'storm';
      stormRain = !isLoopTail;
      windStrength = isLoopTail ? 0 : 1.4;
      windDir = -1;
      show600Badge = isLoopTail;
      const bProg = Math.min(1, Math.max(0, lf / Math.max(1, snapCue)));
      rivalBend = isLoopTail ? 0 : 0.14 + bProg * 0.24;
      rivalSnap = isLoopTail ? 0 : (lf >= snapCue ? Math.min(1, (lf - snapCue) / 28) : 0);
      pendulumAngle = isLoopTail ? Math.sin(t * 1.5) * 0.14 : 0.58 * Math.cos(t * 1.8);
      if (isLoopTail) {
        P.push({
          id: 'architect',
          who: 'youngman',
          p: [0.0, 0, 0.7],
          style: archStyle,
          item: {kind: 'scroll', side: 'R', scale: 1.0},
          ...seq(lf - loopCue, [
            [0, 'present', 'proud'],
            [20, 'eureka', 'grin'],
          ]),
          gaze: 'cam',
        });
      } else {
        P.push({
          id: 'architect',
          who: 'youngman',
          p: [-0.9, 0, 0.75],
          style: archStyle,
          ...seq(lf, [
            [0, 'point', 'proud'],
            [snapCue, 'idle', 'surprised'],
          ]),
          gaze: [5, 8, -20],
        });
        P.push({
          id: 'boss',
          who: 'boss',
          p: [0.95, 0, 0.75],
          style: bossStyle,
          sweat: true,
          ...seq(lf, [
            [0, 'idle', 'shock'],
            [snapCue, 'holdChest', 'shock'],
          ]),
          gaze: [5, 8, -20],
        });
      }
      break;
    }
    default: {
      P.push({
        id: 'architect',
        who: 'youngman',
        p: [0, 0, 0.7],
        style: archStyle,
        act: 'idle',
        expr: 'happy',
        gaze: 'cam',
      });
    }
  }

  autoGaze(P, []);
  return {
    people: P,
    carts: [],
    extra: [],
    cars: [],
    meters: [],
    things: {},
    clock: skyMode === 'storm' ? 18.5 : skyMode === 'day' ? 12.0 : 16.5,
    nStoryCars: 0,
    shot: s.name,
    skyMode,
    pendulumAngle,
    windStrength,
    windDir,
    stormRain,
    rivalBend,
    rivalSnap,
    snapFrame: snapStart,
    glassBreakFrame: glassStart,
    showRentStack,
    showMockBadge,
    showWindArrows,
    showChandelierRoom,
    chandelierAngle,
    elevatorFault,
    towerVibX,
    show600Badge,
    showFloorBadge,
  };
}
