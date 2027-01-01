import {K, type Take, type Kick, type Whip, type Flash, type Props} from '../../engine/camera/takes_api';
import {SHOT_REAL as R} from './timeline';
export const PROPS: Props = {
  clayDoor: [[-2.8, 1.2, -1.8], 1.2],
  goldHaveli: [[2.8, 1.4, -1.8], 1.2],
};
export const TAKES: Take[] = [
  {name: 'hook', why: 'sunar shows clay-covered safe door', keys: [
    K(R.hook, ['sunar', 'chela'], 'FS', -16, 6, 48, {smooth: 0, push: 1.07}),
  ]},
  {name: 'stakes', why: 'night market tension', keys: [
    K(R.stakes, ['sunar', 'chela'], 'FS', 10, 7, 48, {smooth: 0, dissolve: 6, push: 1.05}),
  ]},
  {name: 'boss', why: 'zamindar mocks mud-coated door', keys: [
    K(R.boss, ['sunar', 'seth'], 'MS', -12, 6, 46, {smooth: 0, dissolve: 6, push: 1.07}),
  ]},
  {name: 'refuse', why: 'sunar adds more mud silently', keys: [
    K(R.refuse, 'sunar', 'MCU', -8, 4, 42, {smooth: 0, push: 1.08}),
  ]},
  {name: 'rival', why: 'wipe to flashy illuminated gold gate', keys: [
    K(R.rival, 'prop:goldHaveli', 'FS', 14, 7, 50, {smooth: 0, wipe: 'left', push: 1.05}),
  ]},
  {name: 'raid', why: 'midnight lanterns attract robbers', keys: [
    K(R.raid, ['seth', 'chela'], 'FS', -14, 8, 50, {smooth: 0, dissolve: 8, push: 1.06}),
  ]},
  {name: 'loot', why: 'flashy haveli looted while clay hut untouched', keys: [
    K(R.loot, ['sunar', 'seth'], 'MS', 14, 6, 46, {smooth: 0, push: 1.08}),
  ]},
  {name: 'loop', why: 'humble doorway stands peaceful at dawn', keys: [
    K(R.loop, ['sunar', 'chela'], 'FS', -14, 6, 48, {smooth: 0, wipe: 'iris', push: 1.06}),
  ]},
];
export const KICKS: Kick[] = [];
export const WHIPS: Whip[] = [];
export const FLASHES: Flash[] = [];
