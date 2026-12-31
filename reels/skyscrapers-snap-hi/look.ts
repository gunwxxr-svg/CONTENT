// Skyscraper 90th-Floor Atrium & Typhoon Storm lighting arc (Hindi)
import type {Tod} from '../../engine/look/look';
import {SHOT_REAL as R} from './timeline';

export const OUTDOOR = true;
export const GROCERY_FX = false;
export const HALO = false;
export const FOG = false;

export const TOD: [number, Tod][] = [
  [0, 'golden'],
  [R.rival ?? 24, 'day'],
  [R.typhoon ?? 37, 'storm'],
  [R.gust ?? 56, 'storm'],
  [R.snap ?? 60, 'storm'],
];

export const INTERIOR = {
  shots: [] as string[],
  centre: [0, 0] as [number, number],
  pool: [0, 0, 0] as [number, number, number],
  lamp: [0, 3.2, 0] as [number, number, number],
  lampPt: [0, 3.1, 0] as [number, number, number],
  cool: [0, 2.5, 0] as [number, number, number],
  warm: [0, 3.0, 0] as [number, number, number],
};

export const MOOD = (_f: number) => 0;
export const BLACK: [number, number, number] = [0.004, 0.006, 0.014];
