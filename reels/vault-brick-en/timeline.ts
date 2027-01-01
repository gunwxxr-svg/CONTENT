export const FPS = 30;
export const OLD_TOTAL = 1650;
export const WORDS: [string, number, number][] = [['Why', 0.0, 0.2], ['iron.', 54.5, 55.0]];
export const CAPS: [number, number][] = [[0, 1]];
export const SHOT_START: Record<string, number> = {
  hook: 0, stakes: 165, boss: 390, refuse: 690, rival: 810, blackout: 1110, fail: 1320, loop: 1500,
};
export const SHOT_REAL: Record<string, number> = {
  hook: 0.0, stakes: 5.5, boss: 13.0, refuse: 23.0, rival: 27.0, blackout: 37.0, fail: 44.0, loop: 50.0,
};
export const WORDS_REAL: [string, number, number][] = [['Why', 0.0, 0.2], ['iron.', 54.5, 55.0]];
export const END_REAL = 55.0;
export const VOICE_END = 55.0;
export const WARP: [number, number][] = [[0, 0], [55.0, 55.0]];
export const warp = (t: number) => t;
