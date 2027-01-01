type Box = [number, number, number, number, number, number, string];
export const SOLIDS: Box[] = [
  [-30, 30, -0.4, 0.0, -30, 30, 'ground deck'],
  [-3.8, -1.6, 0.0, 2.5, -3.4, -1.8, 'iron safe'],
  [1.6, 4.0, 0.0, 4.2, -4.4, -2.4, 'chrome bank'],
];
export const LOGIC_SOLIDS: Box[] = SOLIDS.slice(1);
export const GATE_WAIVERS: {key: string; kind: string; why: string}[] = [];
