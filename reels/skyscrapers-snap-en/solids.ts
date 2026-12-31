// Solids for framing/logic checkers on the 90th-floor open steel atrium
// Format: [x0, x1, y0, y1, z0, z1, label]
type Box = [number, number, number, number, number, number, string];

export const SOLIDS: Box[] = [
  [-18, 18, -0.4, 0.0, -14, 18, 'deck floor'],
  [-5.6, -4.4, 0.0, 9.2, -5.2, -4.0, 'gantry col L'],
  [4.4, 5.6, 0.0, 9.2, -5.2, -4.0, 'gantry col R'],
  [-5.8, 5.8, 8.2, 9.4, -5.3, -3.9, 'gantry beam top'],
];

export const LOGIC_SOLIDS: Box[] = [
  [-5.6, -4.4, 0.0, 9.2, -5.2, -4.0, 'gantry col L'],
  [4.4, 5.6, 0.0, 9.2, -5.2, -4.0, 'gantry col R'],
  [-2.6, 2.6, 0.0, 0.5, -6.9, -2.5, 'damper pit curb'],
];

export const GATE_WAIVERS: {key: string; kind: string; why: string}[] = [];
