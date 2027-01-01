type Box = [number, number, number, number, number, number, string];
export const SOLIDS: Box[] = [
  [-30, 30, -0.5, 0.0, -30, 30, 'sandstone bazaar'],
  [-4.2, -1.6, 0.0, 3.6, -4.4, -2.1, 'clay workshop'],
  [1.8, 4.4, 0.0, 4.2, -4.4, -2.1, 'gold haveli'],
];
export const LOGIC_SOLIDS: Box[] = SOLIDS.slice(1);
export const GATE_WAIVERS: {key: string; kind: string; why: string}[] = [];
