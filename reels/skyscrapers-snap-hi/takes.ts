// Dynamic cinema camera choreography for "Why Perfect Skyscrapers Snap" (Hindi v2 — nonstop motion!)
import {K, type Take, type Kick, type Whip, type Flash, type Props} from '../../engine/camera/takes_api';
import {T} from '../../engine/core/clock';
import {SHOT_REAL as R} from './timeline';

export const PROPS: Props = {
  ball: [[0, 3.8, -4.6], 2.5],
  rivalTower: [[8.6, 1.5, -20.5], [3.4, 7.5, 3.4]],
  chandelier: [[0.0, 3.2, -1.2], [1.6, 1.8, 1.4]],
};

export const TAKES: Take[] = [
  {
    name: 'hook',
    why: 'sweeping crane dive from the giant 600T pendulum down into an orbiting hero shot on the architect',
    keys: [
      K(R.hook, 'prop:ball', 'MS', -34, 14, 54, {arc: 40, crane: -1.1, push: 1.16}),
      K(T('hook', 'स्टील'), 'architect', 'MS', 20, -2, 44, {move: 'arc', lead: 0.2, dur: 0.6, arc: -28, crane: 0.6, push: 1.15}),
    ],
  },
  {
    name: 'race',
    why: 'orbiting wide around rival billionaires then clean cut right to look up at the rival glass tower',
    keys: [
      K(R.race, ['boss', 'rival_dev'], 'FS', -18, 12, 64, {dissolve: 6, dissolveCol: '#0f1622', arc: 20, crane: -0.8, push: 1.04, smooth: 0}),
      K(T('race', 'ग्राहक'), 'prop:rivalTower', 'FS', 24, 8, 52, {dissolve: 6, dissolveCol: '#0f1622', arc: -18, crane: 0.8, push: 1.15, smooth: 0}),
    ],
  },
  {
    name: 'boss',
    why: 'sweeping floor orbit into tight low dolly on shocked boss then pan across rent stack and 600T ball',
    keys: [
      K(R.boss, ['architect', 'boss'], 'FS', -26, 9, 52, {dissolve: 8, dissolveCol: '#0f1622', arc: 36, crane: -0.5, push: 1.12}),
      K(T('boss', 'चेहरा'), 'boss', 'MCU', 24, -1, 40, {move: 'dolly', lead: 0.2, dur: 0.5, arc: -26, push: 1.18}),
      K(T('boss', 'किराया'), ['architect', 'boss'], 'MS', -20, 11, 46, {move: 'arc', lead: 0.2, dur: 0.55, arc: 28, crane: 0.7, push: 1.14}),
    ],
  },
  {
    name: 'refuse',
    why: 'low-angle hero orbit push on determined young architect',
    keys: [
      K(R.refuse, 'architect', 'MCU', -24, -2, 44, {arc: 36, crane: 0.45, push: 1.18}),
    ],
  },
  {
    name: 'rival',
    why: 'dynamic daylight crane orbit tracking rival developer and rushing clients',
    keys: [
      K(R.rival, ['client1', 'rival_dev'], 'FS', 28, 15, 54, {wipe: 'left', dissolve: 8, arc: -42, crane: -1.0, push: 1.12}),
      K(T('rival', 'मजाक'), 'rival_dev', 'MS', -24, 2, 46, {move: 'arc', lead: 0.2, dur: 0.6, arc: 34, push: 1.15}),
      K(T('rival', 'अमीर'), ['client2', 'client1', 'rival_dev'], 'FS', 18, 12, 54, {move: 'dolly', lead: 0.2, dur: 0.65, arc: -30, crane: 0.85, push: 1.12}),
    ],
  },
  {
    name: 'typhoon',
    why: 'dramatic storm whip-orbit on swinging 600T pendulum then low tracking arc past architect & wind arrows',
    keys: [
      K(R.typhoon, 'prop:ball', 'MS', -34, 10, 56, {dissolve: 10, dissolveCol: '#131d2d', arc: 50, crane: 0.7, roll: -2.0, roll1: 2.0, push: 1.14}),
      K(T('typhoon', 'बाईं'), 'architect', 'MS', 26, -1, 48, {move: 'arc', lead: 0.2, dur: 0.6, arc: -38, push: 1.15}),
    ],
  },
  {
    name: 'dizzy',
    why: 'circling arc around laughing boss then tight tilted dolly-in',
    keys: [
      K(R.dizzy, ['boss', 'architect'], 'MS', -24, 8, 48, {arc: 40, push: 1.12}),
      K(T('dizzy', 'चक्कर'), 'boss', 'MCU', 22, -1, 40, {move: 'dolly', lead: 0.15, dur: 0.45, arc: -24, roll: 2.2, roll1: -2.2, push: 1.16}),
    ],
  },
  {
    name: 'sway',
    why: 'chaotic rolling storm sweep inside rigid skyscraper with chandelier whipping overhead',
    keys: [
      K(R.sway, ['rival_dev', 'client1'], 'FS', -26, 11, 54, {wipe: 'right', dissolve: 8, arc: 42, crane: -0.6, roll: -4.2, roll1: 4.2, push: 1.14}),
      K(T('sway', 'छत'), ['rival_dev', 'client1'], 'MS', 28, -2, 48, {move: 'arc', lead: 0.2, dur: 0.5, arc: -36, crane: 1.1, roll: 4.5, roll1: -3.8, push: 1.16}),
    ],
  },
  {
    name: 'gust',
    why: 'low sweeping orbit past wind arrows into steady hero architect',
    keys: [
      K(R.gust, ['architect', 'boss'], 'FS', -28, 4, 50, {dissolve: 6, dissolveCol: '#152030', arc: 42, crane: 0.7, push: 1.15}),
      K(T('gust', 'इंच'), 'architect', 'MCU', 22, -2, 42, {move: 'dolly', lead: 0.2, dur: 0.5, arc: -26, push: 1.18}),
    ],
  },
  {
    name: 'snap',
    why: 'sweeping crane watch -> unobstructed rival tower bend & snap -> golden iris loop back onto 600T ball',
    keys: [
      K(R.snap, ['architect', 'boss'], 'FS', -18, 12, 64, {arc: 20, crane: 0.8, push: 1.04, smooth: 0}),
      K(T('snap', 'टूट'), 'prop:rivalTower', 'FS', 24, 8, 52, {dissolve: 6, dissolveCol: '#131d2d', arc: -16, roll: -3.2, roll1: 2.2, push: 1.2, smooth: 0}),
      K(T('snap', 'यही'), 'prop:ball', 'MS', -34, 14, 54, {wipe: 'iris', dissolve: 10, dissolveCol: '#f6d288', arc: 36, crane: -1.0, push: 1.15, smooth: 0}),
    ],
  },
];

export const KICKS: Kick[] = [
  {t: T('hook', 'गेंद'), a: 1.1, z: 0.03},
  {t: T('boss', 'चेहरा'), a: 1.3, z: 0.035},
  {t: T('typhoon', 'टकराती'), a: 1.5, z: 0.04},
  {t: T('sway', 'शीशे'), a: 1.6, z: 0.045},
  {t: T('sway', 'छत'), a: 1.8, z: 0.05},
  {t: T('snap', 'टूट'), a: 2.4, z: 0.065},
];

export const WHIPS: Whip[] = [
  {t: T('rival', 'बाजू'), s: 1},
  {t: T('sway', 'झूमर'), s: -1},
  {t: T('snap', 'टूट'), s: 1},
];

export const FLASHES: Flash[] = [
  {t: T('typhoon', 'तूफान'), a: 0.65},
  {t: T('sway', 'शीशे'), a: 0.55},
  {t: T('gust', 'सबसे'), a: 0.65},
  {t: T('snap', 'टूट'), a: 0.95},
];
