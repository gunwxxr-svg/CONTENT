import {K, type Take, type Kick, type Whip, type Flash, type Props} from '../../engine/camera/takes_api';
import {T} from '../../engine/core/clock';
import {SHOT_REAL as R} from './timeline';

export const PROPS: Props = {
  tireWall: [[-2.6, 1.0, -2.6], 1.3],
  glassWall: [[2.6, 1.3, -2.8], 1.5],
};

export const TAKES: Take[] = [
  {name: 'hook', why: 'engineer reveals rubber tire barrier', keys: [
    K(R.hook, 'eng', 'FS', -15, 6, 48, {smooth: 0, push: 1.07}),
    K(T('hook', 'टायर'), 'cit', 'MS', 14, 5, 44, {move: 'arc', lead: 0.2, dur: 0.6, push: 1.06}),
  ]},
  {name: 'stakes', why: 'street stakes in golden sunset', keys: [
    K(R.stakes, ['eng', 'cit'], 'FS', 8, 7, 48, {smooth: 0, dissolve: 6, push: 1.05}),
  ]},
  {name: 'boss', why: 'commissioner bursts in anger', keys: [
    K(R.boss, ['eng', 'comm'], 'MS', -12, 6, 46, {smooth: 0, dissolve: 6, push: 1.06}),
    K(T('boss', 'पारा'), 'comm', 'MCU', 18, 4, 42, {move: 'dolly', lead: 0.15, dur: 0.45, push: 1.08}),
  ]},
  {name: 'refuse', why: 'engineer stands firm', keys: [
    K(R.refuse, 'eng', 'MCU', -8, 4, 42, {smooth: 0, push: 1.09}),
  ]},
  {name: 'rival', why: 'wipe to tall glass barrier', keys: [
    K(R.rival, ['cit', 'comm'], 'FS', 14, 7, 50, {smooth: 0, wipe: 'left', dissolve: 8, push: 1.05}),
    K(T('rival', 'कांच'), 'prop:glassWall', 'MS', -10, 6, 46, {smooth: 0, move: 'pullpush', lead: 0.2, dur: 0.6, push: 1.06}),
  ]},
  {name: 'storm', why: 'flood water surges during storm', keys: [
    K(R.storm, ['eng', 'comm'], 'FS', -14, 8, 50, {smooth: 0, dissolve: 8, dissolveCol: '#09090b', push: 1.06}),
  ]},
  {name: 'shatter', why: 'glass wall explodes under water', keys: [
    K(R.shatter, ['cit', 'comm'], 'MS', 16, 6, 46, {smooth: 0, push: 1.08}),
  ]},
  {name: 'loop', why: 'tire wall saves block cleanly', keys: [
    K(R.loop, ['eng', 'cit'], 'FS', -14, 6, 48, {smooth: 0, wipe: 'iris', dissolve: 6, push: 1.06}),
  ]},
];
export const KICKS: Kick[] = [];
export const WHIPS: Whip[] = [];
export const FLASHES: Flash[] = [];
