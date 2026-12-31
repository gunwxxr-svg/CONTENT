// Continuous cinema camera choreography for "Why Perfect Skyscrapers Snap" (Hindi)
import {K, type Take, type Kick, type Whip, type Flash, type Props} from '../../engine/camera/takes_api';
import {T} from '../../engine/core/clock';
import {SHOT_REAL as R} from './timeline';

export const PROPS: Props = {
  ball: [[0, 4.1, -4.6], 2.6],
  rivalTower: [[8.8, 7.0, -20.0], [3.5, 9.0, 3.5]],
  chandelier: [[0.0, 3.2, -3.2], [2.4, 2.2, 1.8]],
};

export const TAKES: Take[] = [
  {
    name: 'hook',
    why: 'hero reveal of the architect with the massive 600-ton steel pendulum behind him',
    keys: [
      K(R.hook, 'architect', 'FS', -8, 6, 48, {push: 1.07}),
      K(T('hook', 'स्टील'), 'architect', 'MS', 10, 5, 44, {move: 'arc', lead: 0.25, dur: 0.7, push: 1.06}),
    ],
  },
  {
    name: 'race',
    why: 'two billionaire developers racing for the tallest glass tower',
    keys: [
      K(R.race, ['boss', 'rival_dev'], 'FS', 0, 7, 48, {dissolve: 6, dissolveCol: '#0f1622', push: 1.06}),
      K(T('race', 'ग्राहक'), ['boss', 'rival_dev'], 'MS', 12, 6, 46, {move: 'arc', lead: 0.2, dur: 0.7, push: 1.05}),
    ],
  },
  {
    name: 'boss',
    why: 'boss walks up to 90th floor, turns pale seeing the huge pendulum',
    keys: [
      K(R.boss, ['architect', 'boss'], 'FS', -10, 7, 48, {dissolve: 8, dissolveCol: '#0f1622', push: 1.05}),
      K(T('boss', 'चेहरा'), 'boss', 'MCU', 14, 5, 42, {move: 'dolly', lead: 0.2, dur: 0.55, push: 1.08}),
      K(T('boss', 'किराया'), 'boss', 'MS', -12, 6, 44, {move: 'arc', lead: 0.2, dur: 0.5, push: 1.06}),
    ],
  },
  {
    name: 'refuse',
    why: 'firm close on young architect refusing to remove the damper',
    keys: [
      K(R.refuse, 'architect', 'MCU', -6, 4, 42, {push: 1.1}),
    ],
  },
  {
    name: 'rival',
    why: 'bright daylight cut to rival developer and clients rushing to the sleek rival tower',
    keys: [
      K(R.rival, ['client1', 'rival_dev'], 'FS', 8, 7, 50, {wipe: 'left', dissolve: 8, push: 1.05}),
      K(T('rival', 'मजाक'), 'rival_dev', 'MS', -10, 5, 46, {move: 'arc', lead: 0.2, dur: 0.65, push: 1.06}),
      K(T('rival', 'अमीर'), ['client2', 'client1', 'rival_dev'], 'FS', 4, 8, 52, {move: 'dolly', lead: 0.25, dur: 0.75, push: 1.04}),
    ],
  },
  {
    name: 'typhoon',
    why: 'storm sky hits, wind pushes left and giant steel ball swings right',
    keys: [
      K(R.typhoon, 'architect', 'FS', 0, 8, 50, {dissolve: 10, dissolveCol: '#131d2d', push: 1.06}),
      K(T('typhoon', 'बाईं'), 'architect', 'MS', -14, 6, 48, {move: 'arc', lead: 0.2, dur: 0.6, push: 1.06}),
    ],
  },
  {
    name: 'dizzy',
    why: 'boss laughing at the swinging damper behind him',
    keys: [
      K(R.dizzy, ['boss', 'architect'], 'MS', 8, 5, 46, {push: 1.06}),
      K(T('dizzy', 'चक्कर'), 'boss', 'MCU', -12, 4, 42, {move: 'dolly', lead: 0.15, dur: 0.45, push: 1.08}),
    ],
  },
  {
    name: 'sway',
    why: 'chaos inside rigid rival skyscraper — glass cracking and chandelier slamming',
    keys: [
      K(R.sway, ['rival_dev', 'client1'], 'FS', -6, 6, 50, {wipe: 'right', dissolve: 8, push: 1.05, roll: -2.2, roll1: 2.2}),
      K(T('sway', 'छत'), ['rival_dev', 'client1'], 'MS', 10, 5, 48, {move: 'arc', lead: 0.2, dur: 0.55, roll: 3.0, roll1: -2.5}),
    ],
  },
  {
    name: 'gust',
    why: 'strongest gust in history while hero tower barely budges',
    keys: [
      K(R.gust, ['architect', 'boss'], 'FS', 4, 6, 48, {dissolve: 6, dissolveCol: '#152030', push: 1.07}),
      K(T('gust', 'इंच'), 'architect', 'MCU', -8, 4, 42, {move: 'dolly', lead: 0.2, dur: 0.55, push: 1.08}),
    ],
  },
  {
    name: 'snap',
    why: 'rival tower bends and snaps, then seamless loop back to the gleaming 600-ton ball',
    keys: [
      K(R.snap, ['architect', 'boss'], 'FS', -14, 8, 52, {push: 1.06}),
      K(T('snap', 'टूट'), ['architect', 'boss'], 'FS', -20, 10, 54, {move: 'arc', lead: 0.15, dur: 0.45, roll: -2.0, roll1: 1.0}),
      K(T('snap', 'यही'), 'architect', 'FS', -8, 6, 48, {wipe: 'iris', dissolve: 10, dissolveCol: '#f6d288', push: 1.06}),
    ],
  },
];

export const KICKS: Kick[] = [
  {t: T('hook', 'गेंद'), a: 1.0, z: 0.025},
  {t: T('boss', 'चेहरा'), a: 1.2, z: 0.03},
  {t: T('typhoon', 'टकराती'), a: 1.4, z: 0.035},
  {t: T('sway', 'शीशे'), a: 1.5, z: 0.04},
  {t: T('sway', 'छत'), a: 1.6, z: 0.045},
  {t: T('snap', 'टूट'), a: 2.2, z: 0.06},
];

export const WHIPS: Whip[] = [
  {t: T('rival', 'दूसरी'), s: 1},
  {t: T('sway', 'झूमर'), s: -1},
];

export const FLASHES: Flash[] = [
  {t: T('typhoon', 'तूफान'), a: 0.65},
  {t: T('sway', 'शीशे'), a: 0.5},
  {t: T('gust', 'सबसे'), a: 0.6},
  {t: T('snap', 'टूट'), a: 0.9},
];
