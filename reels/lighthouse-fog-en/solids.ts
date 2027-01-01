type Box = [number, number, number, number, number, number, string];
export const SOLIDS: Box[] = [
  [-30, 30, -0.5, 0.0, -30, 30, 'granite pier'],
  [-4.2, -1.6, 0.0, 5.2, -4.4, -1.8, 'shuttered tower'],
  [1.8, 4.4, 0.0, 5.2, -4.8, -2.2, 'open tower'],
];
export const LOGIC_SOLIDS: Box[] = SOLIDS.slice(1);
export const GATE_WAIVERS: {key: string; kind: string; why: string}[] = [];
