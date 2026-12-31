// ENGINE v2 shared character extension module (single source of truth for both Lite `chars/` and Full `chars_full/`).
// Keeps remotion.config.ts NormalModuleReplacementPlugin on chars/(rig|charparts|faceLight) 100% clean.
// Adds: runtime look overrides, 12 new hats, 10 new outfits, 5 new hairstyles, beard/patch/scarf/cape/badge/strap,
// 24 handheld Canvas2D props (`item`), power/speed aura texture, and shared HAT_META for camera.ts + faceLight.ts.

export type ViewV2 = 'front' | 'side' | 'back';
export type HairStyle =
  | 'part' | 'bob' | 'bun' | 'slick' | 'kid' | 'wave'
  | 'curly' | 'bald' | 'messy' | 'braid' | 'spiky';

export type HatKind =
  | 'fedora' | 'cloche' | 'cap' | 'boater'
  | 'crown' | 'tophat' | 'cowboy' | 'miner' | 'bandana' | 'beanie'
  | 'hood' | 'visor' | 'tricorne' | 'helmet' | 'turban' | 'chef';

export type Outfit =
  | 'suit' | 'vest' | 'overalls' | 'dress' | 'kid'
  | 'armor' | 'plaid' | 'stripes' | 'hoodie' | 'apron'
  | 'robe' | 'tunic' | 'prison' | 'pirate' | 'coat';

export type ItemKind =
  | 'shotgun' | 'revolver' | 'spear' | 'shield' | 'sword' | 'hammer'
  | 'pickaxe' | 'torch' | 'candle' | 'magnifier' | 'cash' | 'paper'
  | 'phone' | 'dynamite' | 'mug' | 'wrench' | 'flag' | 'net'
  | 'spoon' | 'gold' | 'key' | 'scroll' | 'flask' | 'lantern';

export type ItemSpec = {
  kind: ItemKind;
  side?: 'L' | 'R';
  scale?: number;
  rot?: number;
  col?: string;
  glow?: boolean;
};

export type Look = {
  skin: string; hair: string; hairStyle: HairStyle;
  hat?: HatKind | null; hatCol?: string; hatBand?: string;
  outfit: Outfit; main: string; second: string; accent: string;
  pants?: string; apron?: boolean; dots?: string; lace?: boolean;
  glasses?: boolean; mustache?: boolean; bigArms?: boolean;
  scale?: number; headK?: number; wide?: number; shoe?: string;
  // ---- v2 customization fields (all optional) ----
  beard?: boolean | 'full' | 'goatee' | 'stubble';
  patch?: boolean;          // pirate eyepatch
  scarf?: string;           // neck scarf / bandana color
  capeCol?: string;         // cape color behind torso
  belt?: string;            // custom belt / sash color
  badge?: string;           // chest star / emblem / pin color
  strap?: boolean;          // cross-body leather strap / dynamite belt
  tilt?: number;            // override hat tilt (rad)
  hatRose?: string;         // decorative flower/feather/gem accent on hat
  noHairUnderHat?: boolean; // hide bangs for helmets/hoods/turbans
  headlamp?: boolean;       // force glowing lamp on miner/helmet
};

export type Shape = {
  w: number; h: number; jaw: number; sq: number; sk: number; lean: number; tilt: number;
};

export const HAT_META: Record<string, {top: number; w: number; brim?: {y: number; R: number}}> = {
  fedora:   {top: 0.34, w: 1.40, brim: {y: 0.58, R: 1.42}},
  boater:   {top: 0.30, w: 1.32, brim: {y: 0.58, R: 1.34}},
  cloche:   {top: 0.33, w: 1.20, brim: {y: 0.32, R: 1.15}},
  cap:      {top: 0.29, w: 1.15, brim: {y: 0.36, R: 1.28}},
  crown:    {top: 0.38, w: 1.18},
  tophat:   {top: 0.50, w: 1.44, brim: {y: 0.58, R: 1.40}},
  cowboy:   {top: 0.40, w: 1.62, brim: {y: 0.56, R: 1.56}},
  miner:    {top: 0.35, w: 1.22, brim: {y: 0.40, R: 1.24}},
  bandana:  {top: 0.27, w: 1.12},
  beanie:   {top: 0.36, w: 1.12},
  hood:     {top: 0.34, w: 1.24, brim: {y: 0.28, R: 1.18}},
  visor:    {top: 0.27, w: 1.26, brim: {y: 0.32, R: 1.32}},
  tricorne: {top: 0.38, w: 1.52, brim: {y: 0.54, R: 1.44}},
  helmet:   {top: 0.38, w: 1.22, brim: {y: 0.38, R: 1.18}},
  turban:   {top: 0.42, w: 1.26},
  chef:     {top: 0.48, w: 1.22},
};

export function hashOverride(ov?: Partial<Look>): string {
  if (!ov) return '';
  const keys = Object.keys(ov).sort();
  if (!keys.length) return '';
  const s = JSON.stringify(ov, keys);
  let h = 2166136261 >>> 0;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return 'v' + h.toString(36);
}

const REG_CACHE = new Map<string, {look: Look; shape: Shape}>();

export function resolveLookAndShape(
  baseLook: Look,
  baseShape: Shape,
  override?: Partial<Look>,
  cacheKey?: string,
): {look: Look; shape: Shape; keySuffix: string} {
  if (!override || !Object.keys(override).length) {
    return {look: baseLook, shape: baseShape, keySuffix: ''};
  }
  const h = hashOverride(override);
  const look: Look = {
    ...baseLook,
    ...override,
    hat: override.hat === null ? undefined : (override.hat ?? baseLook.hat),
  };
  const shape: Shape = override.tilt !== undefined ? {...baseShape, tilt: override.tilt} : baseShape;
  const fullKey = cacheKey ? `${cacheKey}:${h}` : h;
  REG_CACHE.set(fullKey, {look, shape});
  REG_CACHE.set(h, {look, shape});
  return {look, shape, keySuffix: `:${h}`};
}

export function getRegisteredLook(keyOrHash: string): {look: Look; shape: Shape} | undefined {
  return REG_CACHE.get(keyOrHash);
}

export type G2D = CanvasRenderingContext2D;
export type DrawHelpers = {
  INK: string;
  OUT: number;
  ell: (g: G2D, x: number, y: number, rx: number, ry: number, r?: number) => void;
  inkS: (g: G2D, w?: number, col?: string) => void;
  fillInk: (g: G2D, col: string, w?: number) => void;
  inkUnder: (g: G2D, path: () => void, k?: number) => void;
  dynBand: (g: G2D, path: () => void, dx: number, dy: number, col?: string) => void;
  brush: (g: G2D, p0: [number, number], c: [number, number], p1: [number, number], w0: number, wm: number, w1: number, col?: string) => void;
};

const lineP = (g: G2D, pts: [number, number][], w: number, col: string) => {
  g.beginPath();
  g.moveTo(...pts[0]);
  for (const p of pts.slice(1)) g.lineTo(...p);
  g.lineWidth = w;
  g.strokeStyle = col;
  g.stroke();
};

export function extraSackParams(outfit: Outfit, wt: number, wb: number, ln: number, side: boolean, fr: number, bk: number) {
  switch (outfit) {
    case 'armor':   return {t: wt / 2 * 1.12, m: wb / 2 * 1.0,  my: 0.48, b: wb / 2 * 0.94, us: 0.14, ub: 0.08, hem: 0.008, lean: ln, fr, bk};
    case 'coat':    return {t: wt / 2 * 1.02, m: wb / 2 * 1.06, my: 0.72, b: wb / 2 * 1.12, us: 0.2,  ub: 0.05, hem: 0.012, lean: ln, fr, bk};
    case 'robe':    return {t: wt / 2 * 0.94, m: wb / 2 * 1.04, my: 0.92, b: wb / 2 * 1.14, us: 0.24, ub: 0.04, hem: 0.014, lean: ln, fr: side ? 0.07 : 0, bk: side ? 0.06 : 0};
    case 'tunic':   return {t: wt / 2 * 1.0,  m: wb / 2 * 1.04, my: 0.76, b: wb / 2 * 1.05, us: 0.22, ub: 0.08, hem: 0.01,  lean: ln, fr, bk};
    case 'hoodie':  return {t: wt / 2 * 1.06, m: wb / 2 * 1.1,  my: 0.56, b: wb / 2 * 0.96, us: 0.22, ub: 0.16, hem: 0.006, lean: ln, fr: side ? 0.13 : 0, bk};
    case 'pirate':  return {t: wt / 2 * 1.02, m: wb / 2 * 1.02, my: 0.56, b: wb / 2 * 0.96, us: 0.2,  ub: 0.09, hem: 0.006, lean: ln, fr, bk};
    case 'apron':   return {t: wt / 2 * 1.0,  m: wb / 2 * 1.05, my: 0.62, b: wb / 2 * 0.98, us: 0.2,  ub: 0.1,  hem: 0.005, lean: ln, fr, bk};
    case 'plaid':
    case 'stripes':
    case 'prison':  return {t: wt / 2 * 1.0,  m: wb / 2 * 1.04, my: 0.54, b: wb / 2 * 0.94, us: 0.2,  ub: 0.11, hem: 0.005, lean: ln, fr, bk};
    default: return null;
  }
}

export function drawExtraOutfit(g: G2D, L: Look, view: ViewV2, top: number, bot: number, H: DrawHelpers): boolean {
  const side = view === 'side', back = view === 'back', thin = 0.0075;
  const cx = side ? 0.08 : 0;
  const band = (y0: number, y1: number, col: string) => {
    g.fillStyle = col;
    g.fillRect(-0.5, y0, 1, y1 - y0);
    lineP(g, [[-0.5, y0], [0.5, y0]], thin, H.INK);
  };
  switch (L.outfit) {
    case 'armor': {
      // chest cuirass highlight, pauldrons, rivets, belt, skirt plates
      g.fillStyle = L.main;
      g.fillRect(-0.5, top - 0.1, 1, 0.8);
      // metallic sheen band
      g.fillStyle = 'rgba(255,255,255,0.22)';
      g.beginPath(); g.moveTo(-0.28, top + 0.03); g.lineTo(-0.08, top + 0.03); g.lineTo(-0.18, -0.06); g.lineTo(-0.34, -0.06); g.closePath(); g.fill();
      if (!back) {
        lineP(g, [[cx, top + 0.02], [cx, -0.11]], 0.008, H.INK);
        lineP(g, [[-0.22, top + 0.17], [cx, top + 0.23], [0.22, top + 0.17]], 0.007, H.INK);
        if (L.badge) {
          g.beginPath(); g.arc(cx, top + 0.14, 0.03, 0, Math.PI * 2); H.fillInk(g, L.badge, 0.006);
        }
      }
      // plate skirt slats
      band(-0.12, bot + 0.1, L.second);
      for (const x of [-0.12, -0.04, 0.04, 0.12]) lineP(g, [[x, -0.12], [x * 1.12, bot + 0.02]], 0.005, H.INK);
      // heavy belt
      g.fillStyle = L.belt ?? '#4c3222';
      g.fillRect(-0.5, -0.145, 1, 0.04);
      lineP(g, [[-0.5, -0.145], [0.5, -0.145]], 0.006, H.INK);
      lineP(g, [[-0.5, -0.105], [0.5, -0.105]], 0.006, H.INK);
      if (!back) { g.beginPath(); g.rect(cx - 0.026, -0.15, 0.052, 0.05); H.fillInk(g, L.accent, 0.005); }
      // rivets
      for (const y of [top + 0.07, top + 0.28]) for (const x of [-0.14, 0.14]) {
        g.beginPath(); g.arc(x, y, 0.008, 0, 7); H.fillInk(g, '#e4e8ef', 0.004);
      }
      break;
    }
    case 'plaid': {
      // lumberjack / miner flannel check shirt + jeans + belt
      g.fillStyle = L.main; g.fillRect(-0.5, top - 0.1, 1, 0.8);
      for (let x = -0.36; x <= 0.36; x += 0.068) {
        g.fillStyle = L.accent; g.globalAlpha = 0.55; g.fillRect(x - 0.012, top - 0.05, 0.024, 0.55);
      }
      for (let y = top; y <= -0.05; y += 0.068) {
        g.fillStyle = L.accent; g.globalAlpha = 0.55; g.fillRect(-0.4, y - 0.012, 0.8, 0.024);
      }
      g.globalAlpha = 1;
      for (let x = -0.36; x <= 0.36; x += 0.068) lineP(g, [[x, top - 0.05], [x, -0.05]], 0.003, 'rgba(20,16,24,0.35)');
      for (let y = top; y <= -0.05; y += 0.068) lineP(g, [[-0.4, y], [0.4, y]], 0.003, 'rgba(20,16,24,0.35)');
      band(-0.085, bot + 0.1, L.pants ?? '#355070');
      g.fillStyle = L.belt ?? '#4e3322'; g.fillRect(-0.5, -0.105, 1, 0.032);
      if (!back) {
        g.beginPath(); g.moveTo(cx - 0.075, top + 0.01); g.lineTo(cx, top + 0.09); g.lineTo(cx + 0.075, top + 0.01); g.closePath(); H.fillInk(g, L.second, 0.006);
        lineP(g, [[cx, top + 0.09], [cx, -0.105]], 0.005, H.INK);
        for (const y of [top + 0.15, top + 0.24, top + 0.33]) { g.beginPath(); g.arc(cx, y, 0.009, 0, 7); H.fillInk(g, '#f4ead6', 0.004); }
        if (!side) { g.beginPath(); g.rect(-0.125, top + 0.14, 0.075, 0.075); H.fillInk(g, L.main, 0.005); }
      }
      break;
    }
    case 'stripes':
    case 'prison': {
      const alt = L.outfit === 'prison' ? '#f2f0eb' : L.second;
      const baseC = L.outfit === 'prison' ? '#24252d' : L.main;
      g.fillStyle = alt; g.fillRect(-0.5, top - 0.1, 1, 0.8);
      for (let y = top; y < bot + 0.08; y += 0.072) {
        g.fillStyle = baseC; g.fillRect(-0.5, y, 1, 0.036);
        lineP(g, [[-0.5, y], [0.5, y]], 0.003, 'rgba(36,23,38,0.28)');
      }
      if (L.outfit === 'stripes') band(-0.09, bot + 0.1, L.pants ?? '#2e3852');
      if (!back && L.outfit === 'prison') {
        g.beginPath(); g.rect(cx - 0.09, top + 0.13, 0.18, 0.08); H.fillInk(g, '#f4eee0', 0.006);
        g.save(); g.translate(cx, top + 0.172); g.scale(0.0024, 0.0024);
        g.fillStyle = '#181820'; g.font = 'bold 22px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillText('7409', 0, 0); g.restore();
      }
      break;
    }
    case 'hoodie': {
      g.fillStyle = L.main; g.fillRect(-0.5, top - 0.1, 1, 0.8);
      band(-0.085, bot + 0.1, L.pants ?? '#2a3242');
      g.fillStyle = L.second; g.fillRect(-0.5, -0.105, 1, 0.03); // ribbed hem
      if (!back) {
        // kangaroo pocket
        g.beginPath();
        g.moveTo(cx - 0.115, -0.22); g.lineTo(cx + 0.115, -0.22);
        g.lineTo(cx + 0.14, -0.12); g.lineTo(cx - 0.14, -0.12); g.closePath();
        g.fillStyle = 'rgba(0,0,0,0.09)'; g.fill(); H.inkS(g, 0.005);
        // drawstrings
        for (const s of [-1, 1]) {
          lineP(g, [[cx + s * 0.036, top + 0.03], [cx + s * 0.042, top + 0.16]], 0.009, L.accent);
          g.beginPath(); g.arc(cx + s * 0.042, top + 0.165, 0.008, 0, 7); g.fillStyle = L.accent; g.fill();
        }
        // collar hood fold
        g.beginPath(); g.ellipse(cx, top + 0.02, 0.11, 0.045, 0, 0, Math.PI); H.fillInk(g, L.second, 0.006);
      }
      break;
    }
    case 'apron': {
      // blacksmith / chef / workshop heavy apron over shirt
      g.fillStyle = L.second; g.fillRect(-0.5, top - 0.1, 1, 0.8);
      band(-0.085, bot + 0.1, L.pants ?? '#3a3430');
      const ac = L.main;
      if (back) {
        lineP(g, [[-0.12, top + 0.02], [0.1, -0.14]], 0.024, ac);
        lineP(g, [[0.12, top + 0.02], [-0.1, -0.14]], 0.024, ac);
        lineP(g, [[-0.35, -0.14], [0.35, -0.14]], 0.022, ac);
      } else {
        g.beginPath();
        g.moveTo(cx - 0.12, top + 0.12); g.lineTo(cx + 0.12, top + 0.12);
        g.lineTo(cx + 0.17, bot + 0.02); g.lineTo(cx - 0.17, bot + 0.02); g.closePath();
        H.fillInk(g, ac, 0.007);
        lineP(g, [[cx - 0.1, top + 0.12], [cx - 0.1, top]], 0.018, ac);
        lineP(g, [[cx + 0.1, top + 0.12], [cx + 0.1, top]], 0.018, ac);
        g.beginPath(); g.rect(cx - 0.075, -0.22, 0.15, 0.085); g.lineWidth = 0.005; g.strokeStyle = H.INK; g.stroke();
        lineP(g, [[cx - 0.075, -0.195], [cx + 0.075, -0.195]], 0.005, L.accent);
      }
      break;
    }
    case 'robe':
    case 'tunic': {
      g.fillStyle = L.main; g.fillRect(-0.5, top - 0.1, 1, 0.85);
      // center sash / trim stripe
      g.fillStyle = L.second;
      g.fillRect(cx - 0.036, top, 0.072, bot - top + 0.08);
      lineP(g, [[cx - 0.036, top], [cx - 0.036, bot + 0.08]], 0.005, H.INK);
      lineP(g, [[cx + 0.036, top], [cx + 0.036, bot + 0.08]], 0.005, H.INK);
      // waist sash
      const wy = L.outfit === 'robe' ? -0.18 : -0.13;
      g.fillStyle = L.belt ?? L.accent; g.fillRect(-0.5, wy, 1, 0.045);
      lineP(g, [[-0.5, wy], [0.5, wy]], 0.006, H.INK);
      lineP(g, [[-0.5, wy + 0.045], [0.5, wy + 0.045]], 0.006, H.INK);
      // bottom gold border
      g.fillStyle = L.accent; g.fillRect(-0.5, bot - 0.055, 1, 0.032);
      break;
    }
    case 'pirate': {
      // open coat with ruffled shirt, red waist sash, brass buckle
      g.fillStyle = L.main; g.fillRect(-0.5, top - 0.1, 1, 0.8);
      band(-0.085, bot + 0.1, L.pants ?? '#2a2228');
      if (!back) {
        g.beginPath(); g.moveTo(cx - 0.085, top + 0.01); g.lineTo(cx, top + 0.34); g.lineTo(cx + 0.085, top + 0.01); g.closePath();
        H.fillInk(g, L.second, 0.006);
        for (const s of [-1, 1]) {
          lineP(g, [[cx + s * 0.1, top + 0.06], [cx + s * 0.14, top + 0.06]], 0.008, '#e8be4a');
          lineP(g, [[cx + s * 0.1, top + 0.14], [cx + s * 0.13, top + 0.14]], 0.008, '#e8be4a');
          lineP(g, [[cx + s * 0.1, top + 0.22], [cx + s * 0.12, top + 0.22]], 0.008, '#e8be4a');
        }
      }
      // bright waist sash
      g.fillStyle = L.belt ?? L.accent; g.fillRect(-0.5, -0.145, 1, 0.065);
      lineP(g, [[-0.5, -0.145], [0.5, -0.145]], 0.006, H.INK);
      lineP(g, [[-0.5, -0.08], [0.5, -0.08]], 0.006, H.INK);
      if (!back) { g.beginPath(); g.rect(cx - 0.03, -0.138, 0.06, 0.052); H.fillInk(g, '#e8be4a', 0.005); }
      break;
    }
    case 'coat': {
      // long trench / cowboy duster / Victorian overcoat
      g.fillStyle = L.main; g.fillRect(-0.5, top - 0.1, 1, 0.85);
      if (!back) {
        g.beginPath(); g.moveTo(cx - 0.08, top + 0.01); g.lineTo(cx, top + 0.22); g.lineTo(cx + 0.08, top + 0.01); g.closePath();
        H.fillInk(g, L.second, 0.006);
        lineP(g, [[cx - 0.08, top + 0.01], [cx - 0.12, top + 0.18], [cx - 0.02, top + 0.22]], 0.007, H.INK);
        if (!side) lineP(g, [[cx + 0.08, top + 0.01], [cx + 0.12, top + 0.18], [cx + 0.02, top + 0.22]], 0.007, H.INK);
        lineP(g, [[cx, top + 0.22], [cx, bot + 0.08]], 0.006, H.INK);
        for (const y of [top + 0.27, top + 0.36, top + 0.45]) {
          g.beginPath(); g.arc(cx - 0.025, y, 0.01, 0, 7); H.fillInk(g, L.accent, 0.004);
          if (!side) { g.beginPath(); g.arc(cx + 0.025, y, 0.01, 0, 7); H.fillInk(g, L.accent, 0.004); }
        }
      } else {
        lineP(g, [[0, top + 0.1], [0, bot + 0.08]], 0.006, 'rgba(36,23,38,0.45)');
      }
      g.fillStyle = L.belt ?? L.accent; g.fillRect(-0.5, -0.155, 1, 0.036);
      lineP(g, [[-0.5, -0.155], [0.5, -0.155]], 0.005, H.INK);
      lineP(g, [[-0.5, -0.119], [0.5, -0.119]], 0.005, H.INK);
      break;
    }
    default:
      break;
  }

  // Optional universal v2 body overlays (work on ANY outfit!)
  if (L.strap) {
    // cross-body leather belt / dynamite harness
    g.save();
    const x0 = back ? 0.15 : -0.15, x1 = back ? -0.15 : 0.15;
    lineP(g, [[x0, top + 0.01], [x1, -0.11]], 0.044, H.INK);
    lineP(g, [[x0, top + 0.01], [x1, -0.11]], 0.03, '#6d442a');
    for (let i = 1; i <= 3; i++) {
      const t = i / 4, px = x0 + (x1 - x0) * t, py = top + 0.01 + (-0.11 - top - 0.01) * t;
      g.beginPath(); g.arc(px, py, 0.01, 0, 7); H.fillInk(g, '#e6c25b', 0.004);
    }
    g.restore();
  }
  if (L.badge && !back && L.outfit !== 'armor') {
    const bx = side ? 0.11 : -0.075, by = top + 0.16;
    g.beginPath();
    for (let i = 0; i < 10; i++) {
      const a = -Math.PI / 2 + (i * Math.PI) / 5;
      const r = i % 2 === 0 ? 0.026 : 0.011;
      const px = bx + Math.cos(a) * r, py = by + Math.sin(a) * r;
      if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
    }
    g.closePath();
    H.fillInk(g, L.badge, 0.005);
  }
  if (L.scarf && !back) {
    g.beginPath();
    g.moveTo(cx - 0.13, top + 0.01); g.quadraticCurveTo(cx, top + 0.13, cx + 0.13, top + 0.01);
    g.lineTo(cx + 0.09, top - 0.01); g.lineTo(cx - 0.09, top - 0.01); g.closePath();
    H.fillInk(g, L.scarf, 0.007);
    g.beginPath();
    g.moveTo(cx + 0.02, top + 0.07); g.lineTo(cx + 0.06, top + 0.18); g.lineTo(cx + 0.01, top + 0.15); g.closePath();
    H.fillInk(g, L.scarf, 0.005);
  } else if (L.scarf && back) {
    g.fillStyle = L.scarf; g.fillRect(-0.18, top - 0.01, 0.36, 0.06);
  }
  return true;
}

export function drawExtraHairFront(g: G2D, L: Look, rx: number, ry: number, H: DrawHelpers): boolean {
  const st = L.hairStyle, col = L.hair;
  if (L.noHairUnderHat && L.hat) return true;
  if (st === 'bald') {
    // tiny side tufts only
    for (const s of [-1, 1]) {
      g.beginPath(); H.ell(g, s * rx * 0.96, ry * 0.02, rx * 0.1, ry * 0.16, s * 0.25); H.fillInk(g, col, 0.008);
    }
    return true;
  }
  if (st === 'curly') {
    const P = () => {
      for (const [cx, cy, r] of [
        [-0.78, -0.45, 0.26], [-0.45, -0.78, 0.28], [0, -0.92, 0.3],
        [0.45, -0.78, 0.28], [0.78, -0.45, 0.26], [-0.95, -0.1, 0.22], [0.95, -0.1, 0.22],
      ]) { g.moveTo(rx * (cx + r), ry * cy); g.arc(rx * cx, ry * cy, rx * r, 0, Math.PI * 2); }
    };
    g.beginPath(); P(); g.fillStyle = col; g.fill(); H.inkS(g, 0.011);
    return true;
  }
  if (st === 'messy') {
    const P = () => {
      g.moveTo(-rx * 1.04, ry * 0.02);
      g.lineTo(-rx * 1.18, -ry * 0.38); g.lineTo(-rx * 0.88, -ry * 0.48);
      g.lineTo(-rx * 0.92, -ry * 0.88); g.lineTo(-rx * 0.46, -ry * 0.82);
      g.lineTo(-rx * 0.26, -ry * 1.14); g.lineTo(rx * 0.12, -ry * 0.92);
      g.lineTo(rx * 0.48, -ry * 1.12); g.lineTo(rx * 0.65, -ry * 0.78);
      g.lineTo(rx * 1.1, -ry * 0.72); g.lineTo(rx * 0.95, -ry * 0.32);
      g.lineTo(rx * 1.12, ry * 0.02);
      g.quadraticCurveTo(rx * 0.76, -ry * 0.38, rx * 0.3, -ry * 0.34);
      g.lineTo(0, -ry * 0.56); g.lineTo(-rx * 0.28, -ry * 0.32);
      g.quadraticCurveTo(-rx * 0.72, -ry * 0.42, -rx * 1.04, ry * 0.02);
      g.closePath();
    };
    g.beginPath(); P(); g.fillStyle = col; g.fill(); H.dynBand(g, P, 0.03, 0.02, '#c9bccc'); g.beginPath(); P(); H.inkS(g);
    return true;
  }
  if (st === 'spiky') {
    const P = () => {
      g.moveTo(-rx * 1.0, -ry * 0.06);
      const pts: [number, number][] = [
        [-1.12, -0.45], [-0.82, -0.58], [-0.88, -1.04], [-0.46, -0.8], [-0.3, -1.24],
        [0.02, -0.86], [0.28, -1.26], [0.46, -0.82], [0.88, -1.02], [0.8, -0.56], [1.14, -0.38], [1.0, -0.06],
      ];
      for (const [x, y] of pts) g.lineTo(rx * x, ry * y);
      g.quadraticCurveTo(rx * 0.45, -ry * 0.5, 0, -ry * 0.38);
      g.quadraticCurveTo(-rx * 0.45, -ry * 0.5, -rx * 1.0, -ry * 0.06);
      g.closePath();
    };
    g.beginPath(); P(); g.fillStyle = col; g.fill(); H.dynBand(g, P, 0.03, 0.02, '#c9bccc'); g.beginPath(); P(); H.inkS(g);
    return true;
  }
  if (st === 'braid') {
    const P = () => {
      g.moveTo(-rx * 1.05, ry * 0.25); g.ellipse(0, -ry * 0.08, rx * 1.06, ry * 1.02, 0, Math.PI * 1.0, Math.PI * 2.0);
      g.lineTo(rx * 1.05, ry * 0.25); g.quadraticCurveTo(rx * 0.55, -ry * 0.45, 0, -ry * 0.6);
      g.quadraticCurveTo(-rx * 0.55, -ry * 0.45, -rx * 1.05, ry * 0.25); g.closePath();
    };
    g.beginPath(); P(); g.fillStyle = col; g.fill(); H.dynBand(g, P, 0.03, 0.02, '#c9bccc'); g.beginPath(); P(); H.inkS(g);
    // hanging braid beads on right side
    for (let i = 0; i < 4; i++) {
      g.beginPath(); H.ell(g, rx * 0.96, ry * (0.28 + i * 0.16), rx * 0.12, ry * 0.1); H.fillInk(g, col, 0.008);
    }
    g.beginPath(); H.ell(g, rx * 0.96, ry * 0.85, rx * 0.09, ry * 0.05); H.fillInk(g, L.accent, 0.005);
    return true;
  }
  return false;
}

export function drawExtraHairSideBack(g: G2D, L: Look, rx: number, ry: number, view: ViewV2, H: DrawHelpers): boolean {
  const st = L.hairStyle, col = L.hair;
  if (L.noHairUnderHat && L.hat) return true;
  if (st === 'bald') {
    if (view === 'back') {
      g.beginPath(); H.ell(g, 0, ry * 0.24, rx * 0.92, ry * 0.22); H.fillInk(g, col, 0.009);
    } else {
      g.beginPath(); H.ell(g, -rx * 0.62, ry * 0.14, rx * 0.34, ry * 0.24); H.fillInk(g, col, 0.009);
    }
    return true;
  }
  if (st === 'curly' || st === 'messy' || st === 'spiky' || st === 'braid') {
    const P = () => {
      if (view === 'back') {
        g.moveTo(-rx * 1.04, ry * 0.38); g.ellipse(0, -ry * 0.05, rx * 1.08, ry * 1.05, 0, Math.PI * 0.96, Math.PI * 2.04);
        g.lineTo(rx * 1.04, ry * 0.38); g.quadraticCurveTo(0, ry * 0.62, -rx * 1.04, ry * 0.38); g.closePath();
      } else {
        g.moveTo(rx * 0.48, -ry * 0.85);
        g.quadraticCurveTo(-rx * 0.12, -ry * 0.28, -rx * 0.42, ry * 0.56);
        g.lineTo(-rx * 1.02, ry * 0.48);
        g.ellipse(0, -ry * 0.05, rx * 1.08, ry * 1.04, 0, Math.PI, Math.PI * 1.72);
        g.closePath();
      }
    };
    g.beginPath(); P(); g.fillStyle = col; g.fill(); H.dynBand(g, P, 0.03, 0.02, '#c9bccc'); g.beginPath(); P(); H.inkS(g);
    if (st === 'braid') {
      const bx = view === 'back' ? 0 : -rx * 0.95;
      for (let i = 0; i < 4; i++) {
        g.beginPath(); H.ell(g, bx, ry * (0.42 + i * 0.15), rx * 0.13, ry * 0.1); H.fillInk(g, col, 0.008);
      }
    }
    return true;
  }
  return false;
}

export function drawExtraHat(g: G2D, L: Look, rx: number, ry: number, by0: number, view: ViewV2, H: DrawHelpers): boolean {
  const hat = L.hat;
  if (!hat) return false;
  const col = L.hatCol ?? '#5a4a3a', band = L.hatBand ?? H.INK, accent = L.hatRose ?? L.accent, sd = view === 'side' ? 1 : 0;
  const by = by0;

  if (hat === 'crown') {
    const P = () => {
      g.moveTo(-rx * 0.88, by + 0.02);
      g.lineTo(-rx * 0.96, by - 0.24); g.lineTo(-rx * 0.52, by - 0.09);
      g.lineTo(-rx * 0.44, by - 0.3);  g.lineTo(-rx * 0.14, by - 0.1);
      g.lineTo(0, by - 0.34);
      g.lineTo(rx * 0.14, by - 0.1);   g.lineTo(rx * 0.44, by - 0.3);
      g.lineTo(rx * 0.52, by - 0.09);  g.lineTo(rx * 0.96, by - 0.24);
      g.lineTo(rx * 0.88, by + 0.02); g.closePath();
    };
    H.inkUnder(g, P, 0.6); g.beginPath(); P(); g.fillStyle = col; g.fill(); H.dynBand(g, P, 0.03, 0.0, '#d8c27a'); g.beginPath(); P(); H.inkS(g);
    g.fillStyle = band; g.fillRect(-rx * 0.84, by - 0.055, rx * 1.68, 0.04);
    for (const [gx, gc] of [[-0.45, '#e04242'], [0, '#38bdf8'], [0.45, '#e04242']] as [number, string][]) {
      g.beginPath(); H.ell(g, rx * gx, by - 0.035, 0.022, 0.022); H.fillInk(g, gc, 0.005);
    }
    return true;
  }
  if (hat === 'tophat') {
    // wide brim + tall silk cylinder + band + optional rose/feather
    g.beginPath(); H.ell(g, sd * 0.02, by, rx * 1.38, 0.046); H.fillInk(g, col);
    const P = () => {
      g.moveTo(-rx * 0.72, by); g.lineTo(-rx * 0.8, by - 0.38);
      g.quadraticCurveTo(0, by - 0.43, rx * 0.8, by - 0.38); g.lineTo(rx * 0.72, by); g.closePath();
    };
    H.inkUnder(g, P, 0.6); g.beginPath(); P(); g.fillStyle = col; g.fill(); H.dynBand(g, P, 0.04, 0.0, '#888098');
    g.save(); g.beginPath(); P(); g.clip(); g.fillStyle = band; g.fillRect(-rx, by - 0.085, rx * 2, 0.068); g.restore();
    g.beginPath(); P(); H.inkS(g);
    if (L.hatRose) {
      g.beginPath(); g.arc(rx * 0.52, by - 0.065, 0.034, 0, 7); H.fillInk(g, accent, 0.006);
      g.beginPath(); g.arc(rx * 0.52, by - 0.065, 0.012, 0, 7); H.fillInk(g, '#ffe078', 0.004);
    }
    return true;
  }
  if (hat === 'cowboy') {
    // upturned wide brim + tall creased crown
    const B = () => {
      g.moveTo(-rx * 1.56, by - 0.08);
      g.quadraticCurveTo(-rx * 0.8, by + 0.06, 0, by + 0.055);
      g.quadraticCurveTo(rx * 0.8, by + 0.06, rx * 1.56, by - 0.08);
      g.quadraticCurveTo(rx * 0.9, by - 0.03, 0, by - 0.02);
      g.quadraticCurveTo(-rx * 0.9, by - 0.03, -rx * 1.56, by - 0.08);
      g.closePath();
    };
    const C = () => {
      g.moveTo(-rx * 0.78, by); g.lineTo(-rx * 0.68, by - 0.22);
      g.quadraticCurveTo(-rx * 0.36, by - 0.32, 0, by - 0.21);
      g.quadraticCurveTo(rx * 0.36, by - 0.32, rx * 0.68, by - 0.22);
      g.lineTo(rx * 0.78, by); g.closePath();
    };
    H.inkUnder(g, C, 0.6); g.beginPath(); C(); g.fillStyle = col; g.fill(); H.dynBand(g, C, 0.04, 0.0, '#c8bccf');
    g.save(); g.beginPath(); C(); g.clip(); g.fillStyle = band; g.fillRect(-rx, by - 0.06, rx * 2, 0.048); g.restore();
    g.beginPath(); C(); H.inkS(g);
    g.beginPath(); B(); H.fillInk(g, col);
    return true;
  }
  if (hat === 'miner' || hat === 'helmet') {
    const isMiner = hat === 'miner' || L.headlamp;
    const C = () => {
      g.moveTo(-rx * 1.08, by + 0.03);
      g.bezierCurveTo(-rx * 1.15, by - 0.34, rx * 1.15, by - 0.34, rx * 1.08, by + 0.03);
      g.quadraticCurveTo(0, by + 0.06, -rx * 1.08, by + 0.03); g.closePath();
    };
    H.inkUnder(g, C, 0.6); g.beginPath(); C(); g.fillStyle = col; g.fill(); H.dynBand(g, C, 0.04, 0.02, '#b8b2c4'); g.beginPath(); C(); H.inkS(g);
    // brim lip
    g.beginPath(); H.ell(g, sd * 0.08, by + 0.03, rx * (isMiner ? 1.2 : 1.14), 0.032); H.fillInk(g, col);
    if (isMiner) {
      // center ridge + glowing headlamp!
      lineP(g, [[0, by - 0.25], [0, by - 0.08]], 0.024, H.INK);
      const lx = sd ? rx * 0.85 : 0;
      g.beginPath(); H.ell(g, lx, by - 0.11, 0.052, 0.052); H.fillInk(g, '#4a4e58', 0.008);
      g.beginPath(); H.ell(g, lx, by - 0.11, 0.032, 0.032); H.fillInk(g, '#fff6a8', 0.004);
      g.save();
      const grad = g.createRadialGradient(lx, by - 0.11, 0.01, lx, by - 0.11, 0.11);
      grad.addColorStop(0, 'rgba(255,248,180,0.65)'); grad.addColorStop(1, 'rgba(255,230,120,0)');
      g.fillStyle = grad; g.beginPath(); g.arc(lx, by - 0.11, 0.11, 0, 7); g.fill();
      g.restore();
    } else if (view !== 'back') {
      // steel knight visor band / noseguard
      lineP(g, [[-rx * 0.96, by - 0.03], [rx * 0.96, by - 0.03]], 0.02, band);
      if (!sd) lineP(g, [[0, by - 0.22], [0, by + 0.06]], 0.018, band);
      if (L.hatRose) { // feathered plume
        g.beginPath(); g.moveTo(0, by - 0.26); g.quadraticCurveTo(-rx * 0.35, by - 0.42, -rx * 0.5, by - 0.2); H.fillInk(g, accent, 0.008);
      }
    }
    return true;
  }
  if (hat === 'bandana') {
    const P = () => {
      g.moveTo(-rx * 1.06, by + 0.08);
      g.ellipse(0, by + 0.02, rx * 1.06, ry * 0.62, 0, Math.PI, Math.PI * 2);
      g.lineTo(rx * 1.06, by + 0.08);
      g.quadraticCurveTo(0, by + 0.12, -rx * 1.06, by + 0.08); g.closePath();
    };
    H.inkUnder(g, P, 0.5); g.beginPath(); P(); g.fillStyle = col; g.fill();
    g.save(); g.beginPath(); P(); g.clip();
    g.fillStyle = 'rgba(255,255,255,0.22)';
    for (const [dx, dy] of [[-0.4, -0.06], [0, -0.14], [0.4, -0.06], [-0.2, 0.03], [0.22, 0.03]]) {
      g.beginPath(); g.arc(rx * dx, by + dy, 0.018, 0, 7); g.fill();
    }
    g.restore();
    g.beginPath(); P(); H.inkS(g);
    // trailing knot tails on side/back
    const kx = sd ? -rx * 1.08 : rx * 1.06;
    g.beginPath(); g.moveTo(kx, by + 0.04); g.lineTo(kx + (sd ? -0.12 : 0.12), by + 0.13); g.lineTo(kx + (sd ? -0.06 : 0.06), by + 0.17); g.closePath();
    H.fillInk(g, col, 0.007);
    return true;
  }
  if (hat === 'beanie') {
    const P = () => {
      g.moveTo(-rx * 1.08, by + 0.05);
      g.bezierCurveTo(-rx * 1.15, by - 0.3, rx * 1.15, by - 0.3, rx * 1.08, by + 0.05);
      g.closePath();
    };
    H.inkUnder(g, P, 0.5); g.beginPath(); P(); g.fillStyle = col; g.fill(); H.dynBand(g, P, 0.04, 0.02, '#c8bccf'); g.beginPath(); P(); H.inkS(g);
    // cuff + ribs
    g.beginPath(); g.roundRect(-rx * 1.1, by - 0.01, rx * 2.2, 0.095, 0.03); H.fillInk(g, band === H.INK ? col : band, 0.008);
    for (let x = -rx * 0.9; x <= rx * 0.9; x += 0.05) lineP(g, [[x, by], [x, by + 0.075]], 0.004, 'rgba(36,23,38,0.35)');
    g.beginPath(); g.arc(0, by - 0.25, 0.042, 0, 7); H.fillInk(g, band === H.INK ? accent : band, 0.007);
    return true;
  }
  if (hat === 'tricorne') {
    const P = () => {
      g.moveTo(-rx * 1.46, by - 0.06);
      g.lineTo(-rx * 0.72, by - 0.25); g.lineTo(0, by - 0.33); g.lineTo(rx * 0.72, by - 0.25);
      g.lineTo(rx * 1.46, by - 0.06);
      g.quadraticCurveTo(rx * 0.78, by + 0.06, 0, by + 0.08);
      g.quadraticCurveTo(-rx * 0.78, by + 0.06, -rx * 1.46, by - 0.06);
      g.closePath();
    };
    H.inkUnder(g, P, 0.6); g.beginPath(); P(); g.fillStyle = col; g.fill();
    lineP(g, [[-rx * 1.38, by - 0.06], [-rx * 0.68, by - 0.22], [0, by - 0.29], [rx * 0.68, by - 0.22], [rx * 1.38, by - 0.06]], 0.014, band);
    g.beginPath(); P(); H.inkS(g);
    if (!sd && view !== 'back') {
      g.beginPath(); g.arc(0, by - 0.1, 0.026, 0, 7); H.fillInk(g, '#f2eee6', 0.006);
    }
    return true;
  }
  if (hat === 'hood') {
    const P = () => {
      g.moveTo(-rx * 1.18, by + 0.24);
      g.bezierCurveTo(-rx * 1.3, by - 0.36, rx * 1.3, by - 0.36, rx * 1.18, by + 0.24);
      g.lineTo(rx * 1.0, by + 0.28);
      g.quadraticCurveTo(rx * 0.88, by - 0.08, 0, by - 0.14);
      g.quadraticCurveTo(-rx * 0.88, by - 0.08, -rx * 1.0, by + 0.28);
      g.closePath();
    };
    H.inkUnder(g, P, 0.6); g.beginPath(); P(); g.fillStyle = col; g.fill(); H.dynBand(g, P, 0.04, 0.02, '#a89cb8'); g.beginPath(); P(); H.inkS(g);
    return true;
  }
  if (hat === 'visor') {
    g.beginPath(); g.moveTo(-rx * 1.02, by + 0.02); g.lineTo(rx * 1.02, by + 0.02);
    g.lineTo(rx * 0.96, by + 0.08); g.lineTo(-rx * 0.96, by + 0.08); g.closePath(); H.fillInk(g, band, 0.008);
    g.beginPath(); g.moveTo(-rx * 0.92, by + 0.06);
    g.quadraticCurveTo(0, by + 0.17, rx * (sd ? 1.35 : 0.92), by + 0.06);
    g.lineTo(rx * 0.85, by + 0.03); g.lineTo(-rx * 0.85, by + 0.03); g.closePath();
    g.fillStyle = col; g.globalAlpha = 0.82; g.fill(); g.globalAlpha = 1; H.inkS(g, 0.008);
    return true;
  }
  if (hat === 'turban') {
    const P = () => {
      g.moveTo(-rx * 1.18, by + 0.05);
      g.bezierCurveTo(-rx * 1.3, by - 0.42, rx * 1.3, by - 0.42, rx * 1.18, by + 0.05);
      g.quadraticCurveTo(0, by + 0.1, -rx * 1.18, by + 0.05); g.closePath();
    };
    H.inkUnder(g, P, 0.55); g.beginPath(); P(); g.fillStyle = col; g.fill(); H.dynBand(g, P, 0.04, 0.02, '#c8bccf');
    g.save(); g.beginPath(); P(); g.clip();
    lineP(g, [[-rx * 1.1, by - 0.06], [0, by - 0.22], [rx * 1.1, by - 0.02]], 0.014, 'rgba(36,23,38,0.28)');
    lineP(g, [[-rx * 1.0, by - 0.18], [0, by - 0.04], [rx * 1.0, by - 0.18]], 0.014, 'rgba(36,23,38,0.28)');
    g.restore();
    g.beginPath(); P(); H.inkS(g);
    if (!sd && view !== 'back') {
      g.beginPath(); H.ell(g, 0, by - 0.09, 0.036, 0.045); H.fillInk(g, accent, 0.006);
      g.beginPath(); H.ell(g, -0.008, by - 0.1, 0.01, 0.015); g.fillStyle = 'rgba(255,255,255,0.65)'; g.fill();
    }
    return true;
  }
  if (hat === 'chef') {
    const P = () => {
      g.moveTo(-rx * 0.84, by + 0.04); g.lineTo(-rx * 0.88, by - 0.16);
      g.bezierCurveTo(-rx * 1.25, by - 0.36, -rx * 0.72, by - 0.52, -rx * 0.32, by - 0.42);
      g.bezierCurveTo(-rx * 0.24, by - 0.58, rx * 0.24, by - 0.58, rx * 0.32, by - 0.42);
      g.bezierCurveTo(rx * 0.72, by - 0.52, rx * 1.25, by - 0.36, rx * 0.88, by - 0.16);
      g.lineTo(rx * 0.84, by + 0.04); g.closePath();
    };
    H.inkUnder(g, P, 0.5); g.beginPath(); P(); g.fillStyle = col; g.fill(); H.dynBand(g, P, 0.04, 0.02, '#dfd9e4'); g.beginPath(); P(); H.inkS(g);
    lineP(g, [[-rx * 0.84, by - 0.07], [rx * 0.84, by - 0.07]], 0.008, H.INK);
    return true;
  }
  return false;
}

export function drawExtraAcc(g: G2D, L: Look, H: DrawHelpers) {
  if (L.beard) {
    const col = L.hair === '#dedbe4' ? '#bfbac6' : L.hair;
    if (L.beard === 'stubble') {
      g.fillStyle = 'rgba(40,32,36,0.22)';
      g.beginPath(); H.ell(g, 0, 0.095, 0.115, 0.06); g.fill();
    } else if (L.beard === 'goatee') {
      g.beginPath(); g.moveTo(-0.048, 0.072); g.quadraticCurveTo(0, 0.18, 0.048, 0.072); g.closePath();
      H.fillInk(g, col, 0.007);
    } else {
      g.beginPath();
      g.moveTo(-0.14, 0.045);
      g.bezierCurveTo(-0.16, 0.16, -0.07, 0.21, 0, 0.215);
      g.bezierCurveTo(0.07, 0.21, 0.16, 0.16, 0.14, 0.045);
      g.quadraticCurveTo(0, 0.088, -0.14, 0.045);
      g.closePath();
      H.fillInk(g, col, 0.008);
    }
  }
  if (L.patch) {
    // pirate eyepatch strap + solid dark patch on left eye (-EX = -0.075)
    lineP(g, [[-0.2, -0.08], [0.18, 0.06]], 0.011, H.INK);
    g.beginPath(); H.ell(g, -0.075, 0.002, 0.042, 0.036, -0.08); H.fillInk(g, '#18141a', 0.008);
  }
}

export function drawCapeCanvas(g: G2D, col: string, H: DrawHelpers) {
  const P = () => {
    g.moveTo(-0.16, -0.52); g.lineTo(0.16, -0.52);
    g.quadraticCurveTo(0.32, -0.12, 0.36, 0.16);
    g.quadraticCurveTo(0, 0.22, -0.36, 0.16);
    g.quadraticCurveTo(-0.32, -0.12, -0.16, -0.52);
    g.closePath();
  };
  g.beginPath(); P(); H.fillInk(g, col, 0.012);
}

export function drawItemCanvas(g: G2D, spec: ItemSpec, H: DrawHelpers) {
  const k = spec.kind, c = spec.col;
  g.lineJoin = 'round'; g.lineCap = 'round';
  const fillS = (fn: () => void, col: string, w = 0.011) => { g.beginPath(); fn(); H.fillInk(g, col, w); };
  switch (k) {
    case 'shotgun':
      fillS(() => { g.rect(-0.18, -0.035, 0.24, 0.07); }, c ?? '#6f4828');
      fillS(() => { g.rect(0.05, -0.028, 0.38, 0.024); }, '#3c4048');
      fillS(() => { g.rect(0.05, -0.004, 0.3, 0.02); }, '#2c3038');
      break;
    case 'revolver':
      fillS(() => { g.moveTo(-0.04, 0.08); g.lineTo(-0.01, -0.02); g.lineTo(0.06, -0.02); g.lineTo(0.02, 0.09); g.closePath(); }, '#6d4428');
      fillS(() => { g.rect(-0.01, -0.045, 0.22, 0.038); }, c ?? '#9098a4');
      fillS(() => { g.rect(0.02, -0.015, 0.07, 0.035); }, '#5c626e');
      break;
    case 'spear':
      fillS(() => { g.rect(-0.018, -0.68, 0.036, 1.05); }, c ?? '#8a5a32');
      fillS(() => { g.moveTo(0, -0.88); g.lineTo(0.055, -0.65); g.lineTo(0, -0.69); g.lineTo(-0.055, -0.65); g.closePath(); }, '#c8d2dc');
      break;
    case 'shield':
      fillS(() => { g.moveTo(0, -0.26); g.lineTo(0.2, -0.2); g.lineTo(0.18, 0.06); g.quadraticCurveTo(0, 0.28, -0.18, 0.06); g.lineTo(-0.2, -0.2); g.closePath(); }, c ?? '#7a8a9e', 0.014);
      fillS(() => { g.arc(0, -0.04, 0.055, 0, 7); }, '#e8be54', 0.008);
      break;
    case 'sword':
      fillS(() => { g.rect(-0.022, -0.04, 0.044, 0.14); }, '#6b4226');
      fillS(() => { g.rect(-0.09, -0.065, 0.18, 0.03); }, '#e0b848');
      fillS(() => { g.moveTo(-0.035, -0.065); g.lineTo(-0.028, -0.52); g.lineTo(0, -0.6); g.lineTo(0.028, -0.52); g.lineTo(0.035, -0.065); g.closePath(); }, c ?? '#d0dae4');
      break;
    case 'hammer':
      fillS(() => { g.rect(-0.02, -0.28, 0.04, 0.36); }, '#8a5a32');
      fillS(() => { g.roundRect(-0.11, -0.37, 0.22, 0.11, 0.015); }, c ?? '#58606c');
      break;
    case 'pickaxe':
      fillS(() => { g.rect(-0.018, -0.32, 0.036, 0.42); }, '#8a5a32');
      fillS(() => { g.moveTo(-0.24, -0.26); g.quadraticCurveTo(0, -0.4, 0.24, -0.26); g.lineTo(0.18, -0.22); g.quadraticCurveTo(0, -0.31, -0.18, -0.22); g.closePath(); }, c ?? '#788290');
      break;
    case 'torch':
      fillS(() => { g.rect(-0.022, -0.26, 0.044, 0.34); }, '#754c28');
      fillS(() => { g.moveTo(-0.06, -0.26); g.quadraticCurveTo(0, -0.52, 0.06, -0.26); g.closePath(); }, c ?? '#ff8822', 0.008);
      fillS(() => { g.moveTo(-0.03, -0.26); g.quadraticCurveTo(0, -0.42, 0.03, -0.26); g.closePath(); }, '#fff080', 0.002);
      break;
    case 'candle':
      fillS(() => { g.rect(-0.028, -0.18, 0.056, 0.22); }, c ?? '#f7f0e0');
      fillS(() => { H.ell(g, 0, -0.23, 0.022, 0.046); }, '#ffb430', 0.004);
      break;
    case 'lantern':
      fillS(() => { g.rect(-0.075, -0.16, 0.15, 0.2); }, '#3c3a42');
      fillS(() => { g.rect(-0.052, -0.125, 0.104, 0.13); }, c ?? '#ffe478', 0.006);
      fillS(() => { g.arc(0, -0.16, 0.065, Math.PI, 0); }, '#3c3a42', 0.01);
      break;
    case 'magnifier':
      fillS(() => { g.rect(-0.018, -0.02, 0.036, 0.18); }, '#5c3c24');
      fillS(() => { g.arc(0, -0.12, 0.1, 0, 7); }, c ?? '#c8ecff', 0.014);
      break;
    case 'cash':
      fillS(() => { g.roundRect(-0.12, -0.06, 0.24, 0.12, 0.012); }, c ?? '#58a862');
      fillS(() => { g.rect(-0.032, -0.06, 0.064, 0.12); }, '#f0e2c0', 0.006);
      break;
    case 'paper':
    case 'scroll':
      fillS(() => { g.rect(-0.11, -0.15, 0.22, 0.28); }, c ?? '#f7efd8');
      for (const y of [-0.08, -0.02, 0.04]) lineP(g, [[-0.07, y], [0.07, y]], 0.008, 'rgba(40,36,48,0.45)');
      break;
    case 'phone':
      fillS(() => { g.roundRect(-0.055, -0.1, 0.11, 0.2, 0.018); }, '#1e2028');
      fillS(() => { g.rect(-0.042, -0.076, 0.084, 0.14); }, c ?? '#68c8ff', 0.004);
      break;
    case 'dynamite':
      for (const x of [-0.034, 0, 0.034]) fillS(() => { g.rect(x - 0.016, -0.13, 0.032, 0.22); }, c ?? '#d83a2c', 0.006);
      fillS(() => { g.rect(-0.056, -0.03, 0.112, 0.032); }, '#28262e', 0.004);
      lineP(g, [[0, -0.13], [0.03, -0.2], [0.08, -0.22]], 0.008, '#d4b888');
      g.beginPath(); g.arc(0.085, -0.22, 0.024, 0, 7); g.fillStyle = '#ffe866'; g.fill();
      break;
    case 'mug':
      fillS(() => { g.roundRect(-0.07, -0.1, 0.14, 0.16, 0.018); }, c ?? '#c8a472');
      g.beginPath(); g.arc(0.085, -0.02, 0.04, -Math.PI / 2, Math.PI / 2); g.lineWidth = 0.016; g.strokeStyle = H.INK; g.stroke();
      break;
    case 'wrench':
      fillS(() => { g.rect(-0.022, -0.26, 0.044, 0.34); }, c ?? '#9ea6b2');
      fillS(() => { g.arc(0, -0.28, 0.07, Math.PI * 0.18, Math.PI * 1.82); }, c ?? '#9ea6b2', 0.01);
      break;
    case 'flag':
      fillS(() => { g.rect(-0.016, -0.58, 0.032, 0.72); }, '#6e4a2c');
      fillS(() => { g.moveTo(0.016, -0.58); g.lineTo(0.32, -0.49); g.lineTo(0.24, -0.41); g.lineTo(0.32, -0.34); g.lineTo(0.016, -0.34); g.closePath(); }, c ?? '#d83838');
      break;
    case 'gold':
      fillS(() => { g.moveTo(-0.09, 0.02); g.lineTo(-0.05, -0.08); g.lineTo(0.04, -0.1); g.lineTo(0.1, -0.01); g.lineTo(0.04, 0.06); g.lineTo(-0.06, 0.06); g.closePath(); }, c ?? '#f8c830');
      break;
    case 'key':
      fillS(() => { g.arc(-0.08, -0.06, 0.055, 0, 7); }, c ?? '#ecc048');
      fillS(() => { g.rect(-0.03, -0.075, 0.2, 0.03); }, c ?? '#ecc048');
      fillS(() => { g.rect(0.11, -0.045, 0.025, 0.05); }, c ?? '#ecc048');
      break;
    case 'flask':
      fillS(() => { g.rect(-0.03, -0.18, 0.06, 0.09); }, '#dcecf5');
      fillS(() => { g.moveTo(-0.03, -0.09); g.lineTo(-0.1, 0.05); g.lineTo(0.1, 0.05); g.lineTo(0.03, -0.09); g.closePath(); }, c ?? '#3cd070');
      break;
    case 'spoon':
      fillS(() => { g.rect(-0.014, -0.12, 0.028, 0.2); }, '#b8c0ca');
      fillS(() => { H.ell(g, 0, -0.16, 0.04, 0.056); }, '#dce2ea');
      break;
    case 'net':
      fillS(() => { g.rect(-0.016, -0.32, 0.032, 0.42); }, '#7c5230');
      fillS(() => { H.ell(g, 0, -0.44, 0.14, 0.16); }, 'rgba(240,235,215,0.45)', 0.014);
      break;
  }
}

export function drawAuraCanvas(g: G2D, col: string) {
  const grad = g.createRadialGradient(0, 0.1, 0.05, 0, 0, 0.56);
  grad.addColorStop(0, col);
  grad.addColorStop(0.5, col + '88');
  grad.addColorStop(1, col + '00');
  g.fillStyle = grad;
  g.beginPath(); g.ellipse(0, 0.05, 0.48, 0.85, 0, 0, Math.PI * 2); g.fill();
  // jagged anime flame streaks
  g.fillStyle = col;
  g.globalAlpha = 0.55;
  for (let i = -3; i <= 3; i++) {
    const x = i * 0.11;
    const h = 0.55 + (3 - Math.abs(i)) * 0.12;
    g.beginPath(); g.moveTo(x - 0.06, 0.65); g.quadraticCurveTo(x + (i % 2 ? 0.06 : -0.06), 0.15, x, 0.65 - h); g.quadraticCurveTo(x + 0.06, 0.2, x + 0.06, 0.65); g.closePath(); g.fill();
  }
  g.globalAlpha = 1;
}
