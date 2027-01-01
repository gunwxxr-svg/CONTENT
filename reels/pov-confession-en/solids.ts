type Box = [number, number, number, number, number, number, string];
export const SOLIDS: Box[] = [
  [-28, 28, -0.4, 0.0, -28, 28, 'rooftop tiles'],
  [-1.6, 1.6, 0.0, 1.0, -0.8, 0.8, 'center cafe table'],
  [-4.2, 4.2, 0.0, 3.6, -4.6, -3.2, 'espresso counter'],
];
export const LOGIC_SOLIDS: Box[] = SOLIDS.slice(1);
export const GATE_WAIVERS: {key: string; kind: string; why: string}[] = [];
