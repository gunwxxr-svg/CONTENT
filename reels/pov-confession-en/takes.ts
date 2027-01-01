import {K, type Take, type Kick, type Whip, type Flash, type Props} from '../../engine/camera/takes_api';
import {T} from '../../engine/core/clock';
import {SHOT_REAL as R} from './timeline';
export const PROPS: Props = {povTable: [[0, 1.9, -1.2], 1.2]};
export const TAKES: Take[] = [
  {name: 'hook', why: 'rooftop friends freeze over glowing POV phone', keys: [
    K(R.hook, ['maya', 'rohan'], 'FS', -14, 9, 52, {smooth: 0, push: 1.07}),
    K(T('hook', 'phone'), 'prop:povTable', 'MS', 8, 5, 44, {move: 'dolly', lead: 0.2, dur: 0.55, push: 1.06}),
  ]},
  {name: 'setup', why: 'Maya dares friends to send anonymous replies', keys: [
    K(R.setup, ['maya', 'tara'], 'MS', 14, 6, 46, {smooth: 0, dissolve: 6, push: 1.05}),
  ]},
  {name: 'send', why: 'Rohan sneaks an anonymous reply', keys: [
    K(R.send, 'rohan', 'MCU', -16, 4, 42, {smooth: 0, wipe: 'left', push: 1.08}),
  ]},
  {name: 'drop', why: 'card reveals mirror crush confession', keys: [
    K(R.drop, ['maya', 'tara'], 'FS', 10, 8, 50, {smooth: 0, dissolve: 6, push: 1.06}),
    K(T('drop', 'mirror'), 'prop:povTable', 'MS', -6, 4, 44, {move: 'arc', lead: 0.15, dur: 0.5, push: 1.08}),
  ]},
  {name: 'panic', why: 'two guys sweat under midnight lights', keys: [
    K(R.panic, ['rohan', 'dev'], 'MS', -14, 6, 46, {smooth: 0, dissolve: 6, push: 1.07}),
  ]},
  {name: 'loop', why: 'friends smiling with POV link', keys: [
    K(R.loop, ['maya', 'rohan'], 'FS', 0, 9, 52, {smooth: 0, wipe: 'iris', push: 1.06}),
  ]},
];
export const KICKS: Kick[] = [];
export const WHIPS: Whip[] = [];
export const FLASHES: Flash[] = [];
