type Box = [number, number, number, number, number, number, string];
export const SOLIDS: Box[] = [
  [-30, 30, -0.4, 0.0, -30, 30, 'ground deck'],
  [-3.8, -1.4, 0.0, 2.2, -3.3, -1.9, 'tire wall'],
  [1.4, 3.8, 0.0, 3.0, -3.5, -2.1, 'glass wall'],
];
export const LOGIC_SOLIDS: Box[] = SOLIDS.slice(1);
export const GATE_WAIVERS: {key: string; kind: string; why: string}[] = [];
