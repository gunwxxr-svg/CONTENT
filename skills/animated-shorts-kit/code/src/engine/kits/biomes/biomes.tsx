// ENGINE v2 modular biome kits: reusable, customizable 3D world-building blocks (NOT rigid room templates!).
// Mix & match any biome blocks with your own custom meshes so every video looks completely unique.
import React, {useMemo} from 'react';
import * as THREE from 'three';
import {NOINK} from '../../look/ink';
import {WaterSurface, FireGlow} from '../../fx/vfx';
import type {V3} from '../../core/clock';

const hash = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
  return x - Math.floor(x);
};

export type SkyMode = 'day' | 'sunset' | 'golden' | 'night' | 'storm' | 'desert' | 'dawn' | 'cave' | 'arctic';

const SKY_PALETTE: Record<SkyMode, [string, string, string, string]> = {
  day:    ['#2a6ed0', '#69a6eb', '#dcecf8', '#f5f0e2'],
  sunset: ['#272064', '#9e3f78', '#f5785c', '#ffd07a'],
  golden: ['#3e58b8', '#987ec2', '#f2a470', '#ffd898'],
  night:  ['#070b1a', '#131d3d', '#24355f', '#2e406d'],
  storm:  ['#1c232d', '#3e4d5e', '#6c7c8c', '#82909c'],
  desert: ['#1868c0', '#62ace8', '#dce8f0', '#f4dec0'],
  dawn:   ['#2d3e80', '#9670a8', '#f0a696', '#ffe4b4'],
  cave:   ['#0d0a10', '#1d161e', '#2e2224', '#3d2c28'],
  arctic: ['#2868a8', '#7fbce8', '#e4f2fc', '#ffffff'],
};

/** Procedural sky dome with gradient, clouds, sun/moon disc & night stars (NOINK layer 3 -> zero white voids!). */
export const SkyDome: React.FC<{mode?: SkyMode; radius?: number; sunDir?: V3; clouds?: boolean}> = ({
  mode = 'day', radius = 140, sunDir, clouds = true,
}) => {
  const tex = useMemo(() => {
    const c = document.createElement('canvas');
    c.width = 1024; c.height = 512;
    const g = c.getContext('2d')!;
    const [z, m, h, b] = SKY_PALETTE[mode];
    const grad = g.createLinearGradient(0, 0, 0, 512);
    grad.addColorStop(0.0, z);
    grad.addColorStop(0.38, m);
    grad.addColorStop(0.62, h);
    grad.addColorStop(0.85, b);
    grad.addColorStop(1.0, b);
    g.fillStyle = grad;
    g.fillRect(0, 0, 1024, 512);

    if (mode === 'night') {
      g.fillStyle = '#fff9df';
      for (let i = 0; i < 160; i++) {
        const sx = hash(i * 3.7) * 1024, sy = hash(i * 9.3) * 260, r = 0.8 + hash(i * 5.1) * 1.8;
        g.globalAlpha = 0.4 + hash(i * 2.3) * 0.6;
        g.beginPath(); g.arc(sx, sy, r, 0, Math.PI * 2); g.fill();
      }
      g.globalAlpha = 1;
    } else if (clouds && mode !== 'cave') {
      g.fillStyle = mode === 'storm' ? 'rgba(65,78,94,0.65)' : mode === 'sunset' ? 'rgba(255,204,160,0.68)' : 'rgba(255,255,255,0.72)';
      for (let i = 0; i < 18; i++) {
        const cx = hash(i * 17.3) * 1024;
        const cy = 90 + hash(i * 11.7) * 150;
        const rw = 48 + hash(i * 7.1) * 84;
        const rh = 16 + hash(i * 13.3) * 20;
        g.beginPath(); g.ellipse(cx, cy, rw, rh, 0, 0, Math.PI * 2); g.fill();
        g.beginPath(); g.ellipse(cx - rw * 0.35, cy + 6, rw * 0.55, rh * 0.85, 0, 0, Math.PI * 2); g.fill();
        g.beginPath(); g.ellipse(cx + rw * 0.35, cy + 5, rw * 0.6, rh * 0.8, 0, 0, Math.PI * 2); g.fill();
      }
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }, [clouds, mode]);

  const sp = sunDir ?? (mode === 'sunset' || mode === 'golden' ? [65, 22, -75] : [45, 58, -75]);
  const showOrb = mode !== 'cave' && mode !== 'storm';
  return (
    <group layers={NOINK}>
      <mesh layers={NOINK}>
        <sphereGeometry args={[radius, 28, 18]} />
        <meshBasicMaterial map={tex} side={THREE.BackSide} fog={false} depthWrite={false} />
      </mesh>
      {showOrb && (
        <mesh position={sp} layers={NOINK}>
          <sphereGeometry args={[mode === 'night' ? 5.5 : 7.5, 16, 12]} />
          <meshBasicMaterial color={mode === 'night' ? '#eef4ff' : mode === 'sunset' ? '#ffcf70' : '#fff7c8'} fog={false} />
        </mesh>
      )}
    </group>
  );
};

export type TerrainPreset = 'desert' | 'grass' | 'rock' | 'snow' | 'mud' | 'stone' | 'sand';
const TERRAIN_COLS: Record<TerrainPreset, [string, string]> = {
  desert: ['#d8a96e', '#b88248'],
  grass:  ['#6b9e4c', '#4b7a38'],
  rock:   ['#6a6668', '#484448'],
  snow:   ['#edf4fc', '#c8d8ec'],
  mud:    ['#7a5a42', '#563c2a'],
  stone:  ['#9a968e', '#76726a'],
  sand:   ['#e6c992', '#c8a86a'],
};

/** Large undulating outdoor terrain plane with deterministic hills far from the flat hero stage. */
export const TerrainPlane: React.FC<{
  preset?: TerrainPreset; size?: number; flatRadius?: number; hillHeight?: number; y?: number; seed?: number;
}> = ({preset = 'grass', size = 180, flatRadius = 10, hillHeight = 5.5, y = 0, seed = 3}) => {
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(size, size, 48, 48);
    g.rotateX(-Math.PI / 2);
    const pos = g.attributes.position as THREE.BufferAttribute;
    const cols = new Float32Array(pos.count * 3);
    const cA = new THREE.Color(TERRAIN_COLS[preset][0]);
    const cB = new THREE.Color(TERRAIN_COLS[preset][1]);
    const tmp = new THREE.Color();
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i);
      const r = Math.hypot(x, z);
      const ramp = Math.min(1, Math.max(0, (r - flatRadius) / 22));
      const h = ramp * ramp * hillHeight * (0.45 + 0.55 * (Math.sin(x * 0.08 + seed) * Math.cos(z * 0.07 - seed) * 0.5 + 0.5));
      pos.setY(i, y + h);
      const mix = Math.min(1, Math.max(0, 0.2 + 0.8 * (Math.sin(x * 0.14 + z * 0.11 + seed) * 0.5 + 0.5)));
      tmp.copy(cA).lerp(cB, mix);
      cols[i * 3] = tmp.r; cols[i * 3 + 1] = tmp.g; cols[i * 3 + 2] = tmp.b;
    }
    g.setAttribute('color', new THREE.BufferAttribute(cols, 3));
    g.computeVertexNormals();
    return g;
  }, [flatRadius, hillHeight, preset, seed, size, y]);

  return (
    <mesh geometry={geo} receiveShadow>
      <meshToonMaterial vertexColors />
    </mesh>
  );
};

/** Distant silhouette ridge / mesas / mountains / cliffs for instant atmospheric depth. */
export const HorizonMesas: React.FC<{
  kind?: 'mesa' | 'mountain' | 'cliff' | 'forest'; radius?: number; count?: number; col?: string; height?: number; seed?: number;
}> = ({kind = 'mesa', radius = 62, count = 18, col, height = 16, seed = 5}) => {
  const fill = col ?? (kind === 'mesa' ? '#b87654' : kind === 'mountain' ? '#6c7c98' : kind === 'forest' ? '#3a6242' : '#787068');
  return (
    <group>
      {Array.from({length: count}).map((_, i) => {
        const a = (i / count) * Math.PI * 2 + hash(seed + i) * 0.18;
        const dist = radius + (hash(seed * 7 + i) - 0.5) * 16;
        const h = height * (0.6 + hash(seed * 3 + i * 2) * 0.9);
        const w = 10 + hash(seed * 11 + i) * 14;
        const x = Math.cos(a) * dist, z = Math.sin(a) * dist;
        if (kind === 'mesa') {
          return (
            <mesh key={i} position={[x, h / 2 - 0.5, z]} rotation={[0, -a, 0]}>
              <cylinderGeometry args={[w * 0.36, w * 0.62, h, 7]} />
              <meshToonMaterial color={fill} />
            </mesh>
          );
        }
        return (
          <mesh key={i} position={[x, h / 2 - 0.5, z]} rotation={[0, -a, 0]}>
            <coneGeometry args={[w * 0.58, h, kind === 'forest' ? 6 : 5]} />
            <meshToonMaterial color={fill} />
          </mesh>
        );
      })}
    </group>
  );
};

/** Open sea + horizon + optional tropical rocky sea arch. */
export const OceanHorizon: React.FC<{f: number; arch?: boolean; y?: number; col?: string}> = ({
  f, arch = true, y = 0, col = '#2072a8',
}) => (
  <group>
    <WaterSurface f={f} p={[0, y, 0]} size={[220, 220]} col={col} wave={0.07} />
    {arch && (
      <group position={[-22, y, -38]} rotation={[0, 0.35, 0]}>
        <mesh position={[-5, 5, 0]} castShadow><boxGeometry args={[5.5, 11, 6]} /><meshToonMaterial color="#7a746a" /></mesh>
        <mesh position={[5, 4.5, 0]} castShadow><boxGeometry args={[5.2, 10, 6]} /><meshToonMaterial color="#7a746a" /></mesh>
        <mesh position={[0, 10, 0]} castShadow><boxGeometry args={[16, 4.2, 6.2]} /><meshToonMaterial color="#706a62" /></mesh>
        <mesh position={[0, 12.2, 0]}><boxGeometry args={[15.5, 1.1, 6]} /><meshToonMaterial color="#588e44" /></mesh>
      </group>
    )}
  </group>
);

/** Underground mine tunnel timber ribs, rail tracks, rock enclosure & glowing gold vein. */
export const MineTunnel: React.FC<{length?: number; width?: number; height?: number; f?: number; goldVein?: boolean}> = ({
  length = 28, width = 7.4, height = 5.4, f = 0, goldVein = true,
}) => {
  const frames = Math.max(4, Math.floor(length / 4.2));
  return (
    <group>
      {/* dark earth floor + walls + arched rock ceiling */}
      <mesh position={[0, -0.05, 0]} receiveShadow><boxGeometry args={[width + 4, 0.1, length + 8]} /><meshToonMaterial color="#4e3d30" /></mesh>
      <mesh position={[-width / 2 - 0.6, height / 2, 0]} receiveShadow><boxGeometry args={[1.2, height + 1, length + 8]} /><meshToonMaterial color="#3c3234" /></mesh>
      <mesh position={[width / 2 + 0.6, height / 2, 0]} receiveShadow><boxGeometry args={[1.2, height + 1, length + 8]} /><meshToonMaterial color="#3c3234" /></mesh>
      <mesh position={[0, height + 0.5, 0]}><boxGeometry args={[width + 3, 1.2, length + 8]} /><meshToonMaterial color="#2f262a" /></mesh>
      <mesh position={[0, height / 2, -length / 2 - 0.4]}><boxGeometry args={[width + 3, height + 1.5, 1]} /><meshToonMaterial color="#2a2226" /></mesh>
      {/* timber support arches */}
      {Array.from({length: frames}).map((_, i) => {
        const z = -length / 2 + 2 + i * 4.2;
        return (
          <group key={i} position={[0, 0, z]}>
            <mesh position={[-width / 2 + 0.2, height / 2, 0]} castShadow><boxGeometry args={[0.38, height, 0.38]} /><meshToonMaterial color="#6e4b2e" /></mesh>
            <mesh position={[width / 2 - 0.2, height / 2, 0]} castShadow><boxGeometry args={[0.38, height, 0.38]} /><meshToonMaterial color="#6e4b2e" /></mesh>
            <mesh position={[0, height - 0.2, 0]} castShadow><boxGeometry args={[width, 0.42, 0.42]} /><meshToonMaterial color="#7a5434" /></mesh>
            {i % 2 === 0 && <FireGlow f={f} p={[-width / 2 + 0.55, 2.3, 0.2]} scale={0.42} intensity={8} seed={i + 1} />}
          </group>
        );
      })}
      {/* steel mine rail tracks */}
      {[-0.58, 0.58].map((rx, i) => (
        <mesh key={i} position={[rx, 0.06, 0]}><boxGeometry args={[0.09, 0.1, length]} /><meshToonMaterial color="#808892" /></mesh>
      ))}
      {Array.from({length: Math.floor(length / 1.1)}).map((_, i) => (
        <mesh key={i} position={[0, 0.02, -length / 2 + i * 1.1]}><boxGeometry args={[1.6, 0.05, 0.18]} /><meshToonMaterial color="#583c26" /></mesh>
      ))}
      {/* sparkling gold vein on back rock face */}
      {goldVein && (
        <group position={[0.4, 2.1, -length / 2 + 0.2]}>
          {[[-0.6, 0.3], [0, 0], [0.55, -0.25], [0.2, 0.5], [-0.35, -0.45]].map(([gx, gy], i) => (
            <mesh key={i} position={[gx, gy, 0]}><dodecahedronGeometry args={[0.24, 0]} /><meshBasicMaterial color="#ffd43c" /></mesh>
          ))}
        </group>
      )}
    </group>
  );
};

/** Dusty Old West street boardwalk facades + hitching posts + barrels. */
export const WesternStreet: React.FC<{length?: number; roadWidth?: number}> = ({length = 40, roadWidth = 9.5}) => {
  const buildings = [
    {z: -12, col: '#b87648', h: 6.2},
    {z: -4,  col: '#965c40', h: 7.4},
    {z: 4,   col: '#c48f56', h: 5.8},
    {z: 12,  col: '#886048', h: 6.6},
  ];
  return (
    <group>
      {/* dusty road strip */}
      <mesh position={[0, 0.01, 0]} receiveShadow><boxGeometry args={[roadWidth, 0.02, length + 20]} /><meshToonMaterial color="#cfa068" /></mesh>
      {[-1, 1].map((side) => (
        <group key={side}>
          {/* wooden boardwalk */}
          <mesh position={[side * (roadWidth / 2 + 1.4), 0.12, 0]} receiveShadow><boxGeometry args={[2.8, 0.24, length + 10]} /><meshToonMaterial color="#8c623a" /></mesh>
          {buildings.map((b, i) => (
            <group key={i} position={[side * (roadWidth / 2 + 5.6), 0, b.z + (side > 0 ? 1 : -1)]}>
              <mesh position={[0, b.h / 2, 0]} castShadow receiveShadow><boxGeometry args={[5.8, b.h, 6.8]} /><meshToonMaterial color={b.col} /></mesh>
              {/* saloon false-front cornice */}
              <mesh position={[-side * 2.75, b.h + 0.55, 0]}><boxGeometry args={[0.45, 1.3, 6.9]} /><meshToonMaterial color="#6e442c" /></mesh>
              {/* porch awning */}
              <mesh position={[-side * 4.2, 3.1, 0]} rotation={[0, 0, side * 0.14]} castShadow><boxGeometry args={[2.9, 0.18, 6.6]} /><meshToonMaterial color="#5e3e28" /></mesh>
              {/* dark doorway */}
              <mesh position={[-side * 2.94, 1.3, 0]}><boxGeometry args={[0.08, 2.4, 1.3]} /><meshBasicMaterial color="#1d181a" /></mesh>
              {/* lit warm windows */}
              {[-1.9, 1.9].map((wz, wi) => (
                <mesh key={wi} position={[-side * 2.94, 1.7, wz]}><boxGeometry args={[0.08, 1.2, 1.1]} /><meshBasicMaterial color="#f6d288" /></mesh>
              ))}
            </group>
          ))}
        </group>
      ))}
    </group>
  );
};

/** Medieval castle rampart wall with merlons, gatehouse arch & waving flags. */
export const CastleRampart: React.FC<{z?: number; width?: number; height?: number; f?: number; flagCol?: string}> = ({
  z = -12, width = 32, height = 8.5, f = 0, flagCol = '#c83834',
}) => {
  const merlons = Math.max(4, Math.floor(width / 2.2));
  return (
    <group position={[0, 0, z]}>
      <mesh position={[0, height / 2, 0]} castShadow receiveShadow><boxGeometry args={[width, height, 2.4]} /><meshToonMaterial color="#8c8882" /></mesh>
      {/* gate arch cutout illusion */}
      <mesh position={[0, 2.4, 1.24]}><boxGeometry args={[4.4, 4.8, 0.12]} /><meshBasicMaterial color="#1a1820" /></mesh>
      <mesh position={[0, 4.8, 1.24]} rotation={[Math.PI / 2, 0, 0]}><cylinderGeometry args={[2.2, 2.2, 0.12, 16]} /><meshBasicMaterial color="#1a1820" /></mesh>
      {/* crenellations */}
      {Array.from({length: merlons}).map((_, i) => (
        <mesh key={i} position={[-width / 2 + 1.1 + i * 2.2, height + 0.75, 0.4]} castShadow>
          <boxGeometry args={[1.2, 1.5, 1.6]} /><meshToonMaterial color="#9c9892" />
        </mesh>
      ))}
      {/* flanking towers + banners */}
      {[-width / 2, width / 2].map((tx, i) => (
        <group key={i} position={[tx, 0, 0]}>
          <mesh position={[0, (height + 3) / 2, 0]} castShadow receiveShadow><cylinderGeometry args={[2.4, 2.6, height + 3, 12]} /><meshToonMaterial color="#807c76" /></mesh>
          <mesh position={[0, height + 5.0, 0]} castShadow><coneGeometry args={[2.9, 4.2, 12]} /><meshToonMaterial color="#425884" /></mesh>
          <mesh position={[0, height + 7.6, 0]}><cylinderGeometry args={[0.06, 0.06, 2.8, 6]} /><meshToonMaterial color="#4a3828" /></mesh>
          <mesh position={[0.9, height + 8.3, 0]} rotation={[0, Math.sin(f * 0.18 + i) * 0.25, 0]}>
            <boxGeometry args={[1.8, 0.9, 0.06]} /><meshBasicMaterial color={flagCol} />
          </mesh>
        </group>
      ))}
    </group>
  );
};

/** Varied modern city skyline silhouettes with illuminated window bands. */
export const CitySkyline: React.FC<{z?: number; count?: number; seed?: number; litCol?: string; wallCol?: string}> = ({
  z = -34, count = 14, seed = 9, litCol = '#ffe8a8', wallCol = '#4c6282',
}) => (
  <group position={[0, 0, z]}>
    {Array.from({length: count}).map((_, i) => {
      const x = (i - (count - 1) / 2) * 6.8 + (hash(seed + i) - 0.5) * 1.4;
      const w = 4.4 + hash(seed * 3 + i) * 2.8;
      const h = 10 + hash(seed * 5 + i) * 20;
      const d = 4.5 + hash(seed * 7 + i) * 3;
      const bz = (hash(seed * 11 + i) - 0.5) * 12;
      return (
        <group key={i} position={[x, 0, bz]}>
          <mesh position={[0, h / 2, 0]} castShadow receiveShadow><boxGeometry args={[w, h, d]} /><meshToonMaterial color={wallCol} /></mesh>
          {Array.from({length: Math.max(2, Math.floor(h / 2.8))}).map((__, wi) => (
            <mesh key={wi} position={[0, 2.2 + wi * 2.6, d / 2 + 0.04]}>
              <planeGeometry args={[w * 0.72, 0.55]} /><meshBasicMaterial color={wi % 3 === 0 ? '#78a0cc' : litCol} />
            </mesh>
          ))}
        </group>
      );
    })}
  </group>
);

/** Blacksmith forge hearth with brick chimney, flickering fire, and anvil on timber stump. */
export const ForgeHearth: React.FC<{p?: V3; f?: number; ry?: number}> = ({p = [0, 0, -2.5], f = 0, ry = 0}) => (
  <group position={p} rotation={[0, ry, 0]}>
    <mesh position={[0, 0.9, 0]} castShadow receiveShadow><boxGeometry args={[2.8, 1.8, 1.8]} /><meshToonMaterial color="#7a4e40" /></mesh>
    <mesh position={[0, 3.6, -0.25]} castShadow><boxGeometry args={[1.6, 3.8, 1.3]} /><meshToonMaterial color="#684438" /></mesh>
    <mesh position={[0, 1.15, 0.76]}><boxGeometry args={[1.4, 0.75, 0.45]} /><meshBasicMaterial color="#1a1210" /></mesh>
    <FireGlow f={f} p={[0, 0.95, 0.65]} scale={0.78} intensity={20} seed={4} />
    {/* anvil on stump */}
    <group position={[2.2, 0, 1.1]}>
      <mesh position={[0, 0.36, 0]} castShadow><cylinderGeometry args={[0.38, 0.42, 0.72, 10]} /><meshToonMaterial color="#6b4428" /></mesh>
      <mesh position={[0, 0.85, 0]} castShadow><boxGeometry args={[0.92, 0.28, 0.36]} /><meshToonMaterial color="#424852" /></mesh>
      <mesh position={[-0.55, 0.88, 0]} rotation={[0, 0, Math.PI / 2]}><coneGeometry args={[0.14, 0.42, 8]} /><meshToonMaterial color="#424852" /></mesh>
    </group>
  </group>
);

/** Iron jail cell bar wall. */
export const JailBars: React.FC<{p?: V3; width?: number; height?: number; ry?: number}> = ({
  p = [0, 0, -2], width = 4.2, height = 3.4, ry = 0,
}) => {
  const n = Math.max(4, Math.floor(width / 0.32));
  return (
    <group position={p} rotation={[0, ry, 0]}>
      <mesh position={[0, height, 0]}><boxGeometry args={[width + 0.3, 0.16, 0.16]} /><meshToonMaterial color="#343840" /></mesh>
      <mesh position={[0, height * 0.48, 0]}><boxGeometry args={[width + 0.3, 0.12, 0.12]} /><meshToonMaterial color="#343840" /></mesh>
      <mesh position={[0, 0.08, 0]}><boxGeometry args={[width + 0.3, 0.16, 0.16]} /><meshToonMaterial color="#343840" /></mesh>
      {Array.from({length: n}).map((_, i) => (
        <mesh key={i} position={[-width / 2 + (i * width) / (n - 1), height / 2, 0]} castShadow>
          <cylinderGeometry args={[0.042, 0.042, height, 8]} /><meshToonMaterial color="#2c3038" />
        </mesh>
      ))}
    </group>
  );
};

/** 3D animated bar-chart skyline for data/psychology/finance explainers! */
export const BarChart3D: React.FC<{
  p?: V3; values: number[]; colors?: string[]; f?: number; t0?: number; width?: number; maxHeight?: number;
}> = ({p = [0, 0, -4], values, colors, f = 999, t0 = 0, width = 8, maxHeight = 5}) => {
  const u = Math.min(1, Math.max(0, (f - t0) / 24));
  const ease = 1 - Math.pow(1 - u, 3);
  const mx = Math.max(1e-4, ...values);
  const bw = (width / values.length) * 0.72;
  const pal = colors ?? ['#3b82f6', '#f59e0b', '#ef4444', '#10b981', '#8b5cf6', '#ec4899'];
  return (
    <group position={p}>
      <mesh position={[0, 0.06, 0]} receiveShadow><boxGeometry args={[width + 1, 0.12, 1.8]} /><meshToonMaterial color="#303440" /></mesh>
      {values.map((v, i) => {
        const h = Math.max(0.08, (v / mx) * maxHeight * ease);
        const x = -width / 2 + ((i + 0.5) * width) / values.length;
        return (
          <mesh key={i} position={[x, h / 2 + 0.12, 0]} castShadow receiveShadow>
            <boxGeometry args={[bw, h, bw]} />
            <meshToonMaterial color={pal[i % pal.length]} />
          </mesh>
        );
      })}
    </group>
  );
};

/** Quick cluster of wooden crates for docks, mines, stores, pirate ships. */
export const CrateStack: React.FC<{p: V3; count?: number; col?: string; scale?: number}> = ({
  p, count = 3, col = '#a87644', scale = 1,
}) => (
  <group position={p} scale={scale}>
    <mesh position={[0, 0.42, 0]} castShadow receiveShadow><boxGeometry args={[0.84, 0.84, 0.84]} /><meshToonMaterial color={col} /></mesh>
    {count >= 2 && <mesh position={[0.92, 0.36, 0.08]} rotation={[0, 0.18, 0]} castShadow receiveShadow><boxGeometry args={[0.72, 0.72, 0.72]} /><meshToonMaterial color={col} /></mesh>}
    {count >= 3 && <mesh position={[0.38, 1.15, -0.05]} rotation={[0, -0.22, 0]} castShadow receiveShadow><boxGeometry args={[0.64, 0.64, 0.64]} /><meshToonMaterial color={col} /></mesh>}
  </group>
);
