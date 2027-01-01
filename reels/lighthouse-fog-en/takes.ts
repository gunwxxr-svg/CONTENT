import {K, type Take, type Kick, type Whip, type Flash, type Props} from '../../engine/camera/takes_api';
import {SHOT_REAL as R} from './timeline';
export const PROPS: Props = {
  shutteredLantern: [[-2.8, 6.4, -3.1], 1.3],
  rivalLantern: [[3.0, 6.4, -3.4], 1.3],
};
export const TAKES: Take[] = [
  {name: 'hook', why: 'keeper beneath iron-shuttered brass tower', keys: [
    K(R.hook, ['keeper', 'crew'], 'FS', -16, 8, 50, {smooth: 0, push: 1.07}),
  ]},
  {name: 'stakes', why: 'wide harbor shoals and tower', keys: [
    K(R.stakes, 'prop:shutteredLantern', 'FS', 12, 10, 52, {smooth: 0, dissolve: 6, push: 1.04}),
  ]},
  {name: 'boss', why: 'inspector furious at iron shutters', keys: [
    K(R.boss, ['keeper', 'insp'], 'MS', -12, 6, 46, {smooth: 0, dissolve: 6, push: 1.07}),
  ]},
  {name: 'refuse', why: 'keeper crosses arms', keys: [
    K(R.refuse, 'keeper', 'MCU', -8, 4, 42, {smooth: 0, push: 1.08}),
  ]},
  {name: 'rival', why: 'pan across to open gleaming tower', keys: [
    K(R.rival, 'prop:rivalLantern', 'FS', 14, 9, 50, {smooth: 0, wipe: 'left', push: 1.05}),
  ]},
  {name: 'flare', why: 'sunbeam concentrates through naked glass lens', keys: [
    K(R.flare, 'prop:rivalLantern', 'MS', -12, 7, 46, {smooth: 0, push: 1.08}),
  ]},
  {name: 'fire', why: 'rival lantern erupts in smoke and flame', keys: [
    K(R.fire, ['crew', 'insp'], 'FS', 16, 8, 48, {smooth: 0, dissolve: 6, push: 1.06}),
  ]},
  {name: 'loop', why: 'shuttered tower safe in daylight', keys: [
    K(R.loop, ['keeper', 'crew'], 'FS', -14, 7, 48, {smooth: 0, wipe: 'iris', push: 1.06}),
  ]},
];
export const KICKS: Kick[] = [];
export const WHIPS: Whip[] = [];
export const FLASHES: Flash[] = [];
