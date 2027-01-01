import {K, type Take, type Kick, type Whip, type Flash, type Props} from '../../engine/camera/takes_api';
import {T} from '../../engine/core/clock';
import {SHOT_REAL as R} from './timeline';

export const PROPS: Props = {
  safeBox: [[-2.6, 1.2, -2.5], 1.4],
  chromeBank: [[2.8, 1.8, -3.4], 1.6],
};

// Always set smooth: 0 on distant cuts so operator smoothing never drags camera across empty street!
export const TAKES: Take[] = [
  {name: 'hook', why: 'establishing iron box vs grocer', keys: [
    K(R.hook, 'grocer', 'FS', -16, 6, 48, {smooth: 0, push: 1.07}),
    K(T('hook', 'iron'), 'client1', 'MS', 14, 5, 44, {move: 'arc', lead: 0.2, dur: 0.65, push: 1.06}),
  ]},
  {name: 'stakes', why: 'investor and grocer talking', keys: [
    K(R.stakes, ['grocer', 'investor'], 'FS', 8, 7, 48, {smooth: 0, dissolve: 6, dissolveCol: '#0b101b', push: 1.05}),
  ]},
  {name: 'boss', why: 'angry investor turns red', keys: [
    K(R.boss, ['grocer', 'investor'], 'MS', -12, 6, 46, {smooth: 0, dissolve: 6, push: 1.06}),
    K(T('boss', 'mind'), 'investor', 'MCU', 18, 4, 42, {move: 'dolly', lead: 0.15, dur: 0.45, push: 1.08}),
  ]},
  {name: 'refuse', why: 'grocer crosses arms stubbornly', keys: [
    K(R.refuse, 'grocer', 'MCU', -8, 4, 42, {smooth: 0, push: 1.09}),
  ]},
  {name: 'rival', why: 'wipe to flashy chrome bank', keys: [
    K(R.rival, ['client1', 'investor'], 'FS', 14, 7, 50, {smooth: 0, wipe: 'left', dissolve: 8, push: 1.05}),
    K(T('rival', 'line'), 'prop:chromeBank', 'MS', -10, 6, 46, {smooth: 0, move: 'pullpush', lead: 0.2, dur: 0.6, push: 1.06}),
  ]},
  {name: 'blackout', why: 'grid snaps and lights die', keys: [
    K(R.blackout, ['client1', 'investor'], 'FS', -14, 8, 50, {smooth: 0, dissolve: 8, dissolveCol: '#09090b', push: 1.06}),
  ]},
  {name: 'fail', why: 'chrome vault locked shut', keys: [
    K(R.fail, ['client1', 'investor'], 'MS', 16, 6, 46, {smooth: 0, push: 1.07}),
  ]},
  {name: 'loop', why: 'mechanical safe opens cleanly', keys: [
    K(R.loop, ['grocer', 'client1'], 'FS', -14, 6, 48, {smooth: 0, wipe: 'iris', dissolve: 6, push: 1.06}),
  ]},
];
export const KICKS: Kick[] = [];
export const WHIPS: Whip[] = [];
export const FLASHES: Flash[] = [];
