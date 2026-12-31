// ENGINE v2 VFX library: deterministic, frame-driven, SwiftShader-safe Three.js & Canvas2D effects.
// Rules: NO Math.random() (pure seeded hash of frame + index), NOINK layer (3) on particles/sprites/auras so they are never outlined black.
import React, {useMemo} from 'react';
import * as THREE from 'three';
import {NOINK} from '../look/ink';
import type {V3} from '../core/clock';

const hash = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
  return x - Math.floor(x);
};
const cl = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));

const _unitPlane = new THREE.PlaneGeometry(1, 1);
const _unitBox = new THREE.BoxGeometry(1, 1, 1);
const _unitSph = new THREE.SphereGeometry(0.5, 10, 8);
const _unitCyl = new THREE.CylinderGeometry(0.5, 0.5, 1, 10);
const _dummy = new THREE.Object3D();

const _texCache = new Map<string, THREE.CanvasTexture>();
function softDotTex(key: string, inner: string, mid: string): THREE.CanvasTexture {
  const hit = _texCache.get(key);
  if (hit) return hit;
  if (typeof document === 'undefined') return null as any;
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d')!;
  const r = g.createRadialGradient(64, 64, 2, 64, 64, 62);
  r.addColorStop(0, inner);
  r.addColorStop(0.45, mid);
  r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r;
  g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  _texCache.set(key, t);
  return t;
}

export type ParticleMode =
  | 'sparks' | 'smoke' | 'embers' | 'splinters' | 'dust'
  | 'rain' | 'snow' | 'bubbles' | 'confetti' | 'debris' | 'gold';

/** Deterministic particle emitter using InstancedMesh (lightweight on SwiftShader). */
export const Particles: React.FC<{
  mode: ParticleMode;
  f: number;
  p: V3;
  t0?: number;
  count?: number;
  col?: string;
  spread?: number;
  speed?: number;
  size?: number;
  gravity?: number;
  seed?: number;
  loop?: boolean;
  dur?: number;
}> = ({
  mode, f, p, t0 = 0, count = 28, col, spread = 1.6, speed = 2.6,
  size = 0.08, gravity, seed = 1, loop = false, dur = 45,
}) => {
  const dt = (f - t0) / 30;
  const isAmbient = mode === 'rain' || mode === 'snow' || mode === 'embers' || mode === 'bubbles' || mode === 'smoke';
  const looping = loop || isAmbient;
  if (!looping && (dt < 0 || dt > dur / 30)) return null;

  const defaultCol = mode === 'sparks' || mode === 'gold' ? '#ffd24c'
    : mode === 'embers' ? '#ff7c2c'
    : mode === 'smoke' ? '#b8bcc4'
    : mode === 'dust' ? '#d4be96'
    : mode === 'splinters' ? '#9c6838'
    : mode === 'rain' ? '#b8daf5'
    : mode === 'snow' ? '#f4f8ff'
    : mode === 'bubbles' ? '#c8f0ff'
    : mode === 'debris' ? '#6a6668'
    : '#ff64a8';
  const color = col ?? defaultCol;

  const grav = gravity ?? (
    mode === 'smoke' || mode === 'embers' || mode === 'bubbles' ? -0.9
    : mode === 'rain' ? 0
    : mode === 'snow' ? 0
    : mode === 'sparks' || mode === 'splinters' || mode === 'debris' || mode === 'gold' ? 9.2
    : mode === 'confetti' ? 2.4 : 1.5
  );

  const geo = useMemo(() => (
    mode === 'splinters' || mode === 'rain' || mode === 'confetti' ? _unitBox : _unitSph
  ), [mode]);

  const mat = useMemo(() => new THREE.MeshBasicMaterial({
    color,
    transparent: mode === 'smoke' || mode === 'dust' || mode === 'rain' || mode === 'bubbles',
    opacity: mode === 'smoke' ? 0.52 : mode === 'dust' ? 0.45 : mode === 'rain' ? 0.55 : mode === 'bubbles' ? 0.5 : 1,
    depthWrite: !(mode === 'smoke' || mode === 'dust' || mode === 'rain' || mode === 'bubbles'),
  }), [color, mode]);

  const ref = React.useRef<THREE.InstancedMesh>(null);
  React.useLayoutEffect(() => {
    const im = ref.current;
    if (!im) return;
    const cycle = Math.max(0.4, dur / 30);
    for (let i = 0; i < count; i++) {
      const h1 = hash(seed * 31 + i * 7.1);
      const h2 = hash(seed * 31 + i * 13.7 + 3);
      const h3 = hash(seed * 31 + i * 21.3 + 9);
      const h4 = hash(seed * 31 + i * 41.9 + 5);
      const age = looping ? ((Math.max(0, dt) + h1 * cycle) % cycle) : Math.max(0, dt);
      const u = cl(age / cycle);

      let lx = 0, ly = 0, lz = 0, sx = size, sy = size, sz = size;
      if (mode === 'rain') {
        lx = (h2 - 0.5) * spread * 4;
        lz = (h3 - 0.5) * spread * 4;
        ly = spread * 2.8 - u * spread * 5.2;
        sx = size * 0.16; sy = size * 2.6; sz = size * 0.16;
      } else if (mode === 'snow') {
        lx = (h2 - 0.5) * spread * 4 + Math.sin(age * 1.8 + h4 * 6.28) * 0.35;
        lz = (h3 - 0.5) * spread * 4 + Math.cos(age * 1.4 + h1 * 6.28) * 0.25;
        ly = spread * 2.4 - u * spread * 4.4;
        const sc = size * (0.55 + h4 * 0.7);
        sx = sy = sz = sc;
      } else if (mode === 'smoke' || mode === 'embers' || mode === 'bubbles') {
        const swirl = age * 1.1 + h4 * 6.28;
        lx = (h2 - 0.5) * spread * 0.6 + Math.sin(swirl) * (0.12 + u * 0.35);
        lz = (h3 - 0.5) * spread * 0.6 + Math.cos(swirl) * (0.12 + u * 0.35);
        ly = u * speed * 1.35;
        const sc = mode === 'smoke' ? size * (0.8 + u * 2.6) : size * (1 - u * 0.65);
        sx = sy = sz = Math.max(0.001, sc);
      } else {
        const ang = h2 * Math.PI * 2;
        const spd = speed * (0.4 + h3 * 0.9);
        const vy = speed * (mode === 'dust' ? 0.28 + h4 * 0.32 : 0.65 + h4 * 0.9);
        lx = Math.cos(ang) * spd * age * (mode === 'dust' ? 0.75 : 0.55) * spread * 0.5;
        lz = Math.sin(ang) * spd * age * (mode === 'dust' ? 0.75 : 0.55) * spread * 0.5;
        ly = Math.max(-p[1] + 0.02, vy * age - 0.5 * grav * age * age);
        const fade = mode === 'dust' ? Math.sin(u * Math.PI) : 1 - u * 0.75;
        if (mode === 'splinters') {
          sx = size * 0.35; sy = size * 2.4 * fade; sz = size * 0.28;
        } else if (mode === 'confetti') {
          sx = size * 1.2; sy = size * 0.7; sz = size * 0.14;
        } else {
          sx = sy = sz = Math.max(0.001, size * (0.65 + h1 * 0.7) * fade);
        }
      }

      _dummy.position.set(p[0] + lx, p[1] + ly, p[2] + lz);
      _dummy.rotation.set(age * (h1 * 6 - 3), age * (h2 * 6 - 3), age * (h3 * 6 - 3));
      _dummy.scale.set(sx, sy, sz);
      _dummy.updateMatrix();
      im.setMatrixAt(i, _dummy.matrix);
    }
    im.instanceMatrix.needsUpdate = true;
  }, [count, dt, dur, grav, looping, mode, p, seed, size, spread, speed]);

  return <instancedMesh ref={ref} args={[geo, mat, count]} layers={NOINK} frustumCulled={false} />;
};

/** Expanding shockwave ring on impacts / punches / cannon blasts. */
export const ShockRing: React.FC<{
  f: number; t0: number; p: V3; dur?: number; rMax?: number; col?: string; vertical?: boolean;
}> = ({f, t0, p, dur = 16, rMax = 2.6, col = '#fff2c2', vertical = false}) => {
  const u = (f - t0) / dur;
  if (u < 0 || u > 1) return null;
  const r = 0.2 + rMax * (1 - Math.pow(1 - u, 2));
  const op = (1 - u) * 0.85;
  return (
    <mesh position={p} rotation={vertical ? [0, 0, 0] : [-Math.PI / 2, 0, 0]} scale={[r, r, 1]} layers={NOINK}>
      <ringGeometry args={[0.78, 1.0, 28]} />
      <meshBasicMaterial color={col} transparent opacity={op} side={THREE.DoubleSide} depthWrite={false} />
    </mesh>
  );
};

/** Comic spiky impact burst billboard with optional Devanagari / English callout text. */
export const ImpactBurst: React.FC<{
  f: number; t0: number; p: V3; cam: THREE.Vector3;
  text?: string; dur?: number; scale?: number; col?: string; textCol?: string;
}> = ({f, t0, p, cam, text = 'BOOM!', dur = 14, scale = 1.15, col = '#ffd238', textCol = '#1b141a'}) => {
  const u = (f - t0) / dur;
  if (u < 0 || u > 1) return null;
  const pop = u < 0.25 ? 0.5 + (u / 0.25) * 0.72 : 1.22 - (u - 0.25) * 0.3;
  const tex = useMemo(() => {
    const key = `burst:${text}:${col}:${textCol}`;
    const hit = _texCache.get(key);
    if (hit) return hit;
    const c = document.createElement('canvas');
    c.width = c.height = 384;
    const g = c.getContext('2d')!;
    g.translate(192, 192);
    g.beginPath();
    const spikes = 14;
    for (let i = 0; i < spikes * 2; i++) {
      const a = (i * Math.PI) / spikes;
      const r = i % 2 === 0 ? 174 : 108;
      if (i === 0) g.moveTo(Math.cos(a) * r, Math.sin(a) * r);
      else g.lineTo(Math.cos(a) * r, Math.sin(a) * r);
    }
    g.closePath();
    g.fillStyle = col; g.fill();
    g.lineWidth = 10; g.strokeStyle = '#1b141a'; g.stroke();
    if (text) {
      g.fillStyle = textCol;
      g.font = 'bold 56px "Archivo Black", "Noto Sans Devanagari", sans-serif';
      g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillText(text, 0, 4);
    }
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    _texCache.set(key, t);
    return t;
  }, [col, text, textCol]);
  const ry = Math.atan2(cam.x - p[0], cam.z - p[2]);
  return (
    <mesh position={p} rotation={[0, ry, 0]} scale={[scale * pop, scale * pop, 1]} layers={NOINK}>
      <planeGeometry args={[1, 1]} />
      <meshBasicMaterial map={tex} transparent opacity={u > 0.7 ? (1 - u) / 0.3 : 1} depthWrite={false} side={THREE.DoubleSide} />
    </mesh>
  );
};

/** Flickering stylized forge/campfire/torch glow + animated layered flames. */
export const FireGlow: React.FC<{
  f: number; p: V3; scale?: number; light?: boolean; intensity?: number; seed?: number;
}> = ({f, p, scale = 1, light = true, intensity = 16, seed = 1}) => {
  const fl = 0.88 + 0.12 * Math.sin(f * 0.48 + seed) + 0.08 * Math.sin(f * 0.93 + seed * 2);
  const s1 = scale * fl;
  const glow = useMemo(() => softDotTex('fireglow', 'rgba(255,244,180,0.95)', 'rgba(255,120,30,0.48)'), []);
  return (
    <group position={p}>
      <mesh position={[0, 0.32 * s1, 0]} scale={[0.42 * s1, 0.72 * s1, 0.42 * s1]} layers={NOINK}>
        <coneGeometry args={[0.6, 1, 7]} />
        <meshBasicMaterial color="#ff6a18" />
      </mesh>
      <mesh position={[0, 0.24 * s1, 0.04]} scale={[0.25 * s1, 0.46 * s1, 0.25 * s1]} layers={NOINK}>
        <coneGeometry args={[0.6, 1, 6]} />
        <meshBasicMaterial color="#ffe458" />
      </mesh>
      <mesh position={[0, 0.35 * s1, 0]} scale={[1.8 * s1, 1.8 * s1, 1]} layers={NOINK}>
        <planeGeometry args={[1, 1]} />
        <meshBasicMaterial map={glow} transparent depthWrite={false} blending={THREE.AdditiveBlending} side={THREE.DoubleSide} />
      </mesh>
      {light && <pointLight position={[0, 0.45 * scale, 0.1]} color="#ffa24c" intensity={intensity * fl} distance={10 * scale} decay={1.6} />}
    </group>
  );
};

/** Multi-puff expanding cannon / explosion smoke cloud. */
export const CannonSmoke: React.FC<{f: number; t0: number; p: V3; dir?: V3; scale?: number; dur?: number}> = ({
  f, t0, p, dir = [1, 0.2, 0], scale = 1, dur = 50,
}) => {
  const u = (f - t0) / dur;
  if (u < 0 || u > 1) return null;
  const op = (1 - u) * 0.78;
  return (
    <group position={p}>
      {[0, 1, 2, 3, 4, 5].map((i) => {
        const k = i / 5;
        const d = (0.4 + k * 2.2) * u * scale;
        const r = (0.35 + k * 0.45 + u * 0.9) * scale;
        return (
          <mesh key={i} position={[dir[0] * d + Math.sin(i * 2.3) * 0.35 * u, dir[1] * d + k * u * 0.9, dir[2] * d + Math.cos(i * 1.9) * 0.35 * u]} scale={r} layers={NOINK}>
            <sphereGeometry args={[0.5, 9, 7]} />
            <meshBasicMaterial color={i < 2 ? '#e2e4ea' : '#9aa0ac'} transparent opacity={op} depthWrite={false} />
          </mesh>
        );
      })}
    </group>
  );
};

/** Animated vertical stylized water surface (ocean, river, pond). */
export const WaterSurface: React.FC<{
  f: number; p?: V3; size?: [number, number]; col?: string; foamCol?: string; wave?: number;
}> = ({f, p = [0, 0, 0], size = [80, 80], col = '#2a7ab0', foamCol = '#d8f0ff', wave = 0.08}) => {
  const tex = useMemo(() => {
    const key = `water:${col}:${foamCol}`;
    const hit = _texCache.get(key);
    if (hit) return hit;
    const c = document.createElement('canvas');
    c.width = c.height = 256;
    const g = c.getContext('2d')!;
    g.fillStyle = col; g.fillRect(0, 0, 256, 256);
    g.strokeStyle = foamCol; g.globalAlpha = 0.38; g.lineWidth = 4;
    for (let y = 16; y < 256; y += 32) {
      g.beginPath();
      for (let x = 0; x <= 256; x += 16) {
        const wy = y + Math.sin((x / 256) * Math.PI * 2 + y * 0.2) * 8;
        if (x === 0) g.moveTo(x, wy); else g.lineTo(x, wy);
      }
      g.stroke();
    }
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(Math.max(1, size[0] / 8), Math.max(1, size[1] / 8));
    t.colorSpace = THREE.SRGBColorSpace;
    _texCache.set(key, t);
    return t;
  }, [col, foamCol, size[0], size[1]]);

  tex.offset.x = (f * 0.0025) % 1;
  tex.offset.y = (Math.sin(f * 0.03) * 0.02);
  return (
    <mesh position={[p[0], p[1] + Math.sin(f * 0.08) * wave, p[2]]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
      <planeGeometry args={size} />
      <meshToonMaterial map={tex} />
    </mesh>
  );
};

/** Stylized glossy water puddle with crisp silhouette rim (great for dramatic close-ups / western streets). */
export const PuddleMirror: React.FC<{p: V3; rx?: number; rz?: number; col?: string; skyCol?: string}> = ({
  p, rx = 1.6, rz = 1.0, col = '#3d6e9c', skyCol = '#d8ecff',
}) => (
  <group position={[p[0], p[1] + 0.012, p[2]]} rotation={[-Math.PI / 2, 0, 0]}>
    <mesh scale={[rx, rz, 1]}>
      <circleGeometry args={[1, 24]} />
      <meshBasicMaterial color={col} transparent opacity={0.86} />
    </mesh>
    <mesh position={[0.12 * rx, 0.1 * rz, 0.002]} scale={[rx * 0.62, rz * 0.45, 1]}>
      <circleGeometry args={[1, 18]} />
      <meshBasicMaterial color={skyCol} transparent opacity={0.42} />
    </mesh>
  </group>
);

export type CrowdFormation = 'grid' | 'vform' | 'line' | 'ring' | 'scatter';
/** Massive scale instanced crowd (armies, villagers, spears, crates, coins, pillars) — SwiftShader friendly! */
export const InstancedCrowd: React.FC<{
  count: number;
  origin: V3;
  formation?: CrowdFormation;
  spacing?: number;
  bodyCol?: string;
  accentCol?: string;
  headCol?: string;
  withSpears?: boolean;
  withShields?: boolean;
  f?: number;
  seed?: number;
}> = ({
  count, origin, formation = 'grid', spacing = 1.05,
  bodyCol = '#445a80', accentCol = '#c83e36', headCol = '#f8f4ee',
  withSpears = false, withShields = false, f = 0, seed = 7,
}) => {
  const bodiesRef = React.useRef<THREE.InstancedMesh>(null);
  const headsRef = React.useRef<THREE.InstancedMesh>(null);
  const spearsRef = React.useRef<THREE.InstancedMesh>(null);
  const shieldsRef = React.useRef<THREE.InstancedMesh>(null);

  const positions = useMemo(() => {
    const arr: [number, number][] = [];
    if (formation === 'vform') {
      arr.push([0, 0]);
      let row = 1;
      while (arr.length < count) {
        arr.push([-row * spacing * 0.85, -row * spacing * 0.9]);
        if (arr.length < count) arr.push([row * spacing * 0.85, -row * spacing * 0.9]);
        row++;
      }
    } else if (formation === 'line') {
      for (let i = 0; i < count; i++) arr.push([(i - (count - 1) / 2) * spacing, 0]);
    } else if (formation === 'ring') {
      const rad = Math.max(1.8, (count * spacing) / (Math.PI * 2));
      for (let i = 0; i < count; i++) {
        const a = (i / count) * Math.PI * 2;
        arr.push([Math.cos(a) * rad, Math.sin(a) * rad]);
      }
    } else if (formation === 'scatter') {
      const w = Math.sqrt(count) * spacing * 1.4;
      for (let i = 0; i < count; i++) {
        arr.push([(hash(seed * 13 + i * 3.1) - 0.5) * w, (hash(seed * 13 + i * 7.7) - 0.5) * w]);
      }
    } else {
      const cols = Math.ceil(Math.sqrt(count));
      for (let i = 0; i < count; i++) {
        const r = Math.floor(i / cols), c = i % cols;
        arr.push([(c - (cols - 1) / 2) * spacing, -r * spacing]);
      }
    }
    return arr;
  }, [count, formation, seed, spacing]);

  React.useLayoutEffect(() => {
    positions.forEach(([x, z], i) => {
      const bob = Math.sin(f * 0.1 + i * 0.7) * 0.025;
      _dummy.position.set(origin[0] + x, origin[1] + 0.52 + bob, origin[2] + z);
      _dummy.rotation.set(0, 0, 0);
      _dummy.scale.set(0.42, 0.78, 0.34);
      _dummy.updateMatrix();
      bodiesRef.current?.setMatrixAt(i, _dummy.matrix);

      _dummy.position.set(origin[0] + x, origin[1] + 1.16 + bob, origin[2] + z);
      _dummy.scale.set(0.44, 0.44, 0.44);
      _dummy.updateMatrix();
      headsRef.current?.setMatrixAt(i, _dummy.matrix);

      if (withSpears && spearsRef.current) {
        _dummy.position.set(origin[0] + x + 0.25, origin[1] + 1.15 + bob, origin[2] + z + 0.12);
        _dummy.rotation.set(0.08, 0, -0.05);
        _dummy.scale.set(0.04, 2.25, 0.04);
        _dummy.updateMatrix();
        spearsRef.current.setMatrixAt(i, _dummy.matrix);
      }
      if (withShields && shieldsRef.current) {
        _dummy.position.set(origin[0] + x - 0.18, origin[1] + 0.62 + bob, origin[2] + z + 0.24);
        _dummy.rotation.set(0, 0, 0);
        _dummy.scale.set(0.46, 0.62, 0.07);
        _dummy.updateMatrix();
        shieldsRef.current.setMatrixAt(i, _dummy.matrix);
      }
    });
    if (bodiesRef.current) bodiesRef.current.instanceMatrix.needsUpdate = true;
    if (headsRef.current) headsRef.current.instanceMatrix.needsUpdate = true;
    if (spearsRef.current) spearsRef.current.instanceMatrix.needsUpdate = true;
    if (shieldsRef.current) shieldsRef.current.instanceMatrix.needsUpdate = true;
  }, [f, origin, positions, withShields, withSpears]);

  return (
    <group>
      <instancedMesh ref={bodiesRef} args={[_unitBox, undefined, count]} castShadow receiveShadow>
        <meshToonMaterial color={bodyCol} />
      </instancedMesh>
      <instancedMesh ref={headsRef} args={[_unitSph, undefined, count]} castShadow>
        <meshToonMaterial color={headCol} />
      </instancedMesh>
      {withSpears && (
        <instancedMesh ref={spearsRef} args={[_unitCyl, undefined, count]}>
          <meshToonMaterial color="#8f6840" />
        </instancedMesh>
      )}
      {withShields && (
        <instancedMesh ref={shieldsRef} args={[_unitBox, undefined, count]}>
          <meshToonMaterial color={accentCol} />
        </instancedMesh>
      )}
    </group>
  );
};

/** 3D diegetic mechanical flip counter board (e.g. "YEARS AT WAR [100]"). */
export const FlipCounter: React.FC<{
  p: V3; ry?: number; label: string; value: string | number; bg?: string; cardCol?: string; textCol?: string; scale?: number;
}> = ({p, ry = 0, label, value, bg = '#28242c', cardCol = '#f8f2e4', textCol = '#18141c', scale = 1}) => {
  const tex = useMemo(() => {
    const key = `flip:${label}:${value}:${bg}:${cardCol}:${textCol}`;
    const hit = _texCache.get(key);
    if (hit) return hit;
    const c = document.createElement('canvas');
    c.width = 512; c.height = 256;
    const g = c.getContext('2d')!;
    g.fillStyle = bg; g.fillRect(0, 0, 512, 256);
    g.strokeStyle = '#d4b464'; g.lineWidth = 10; g.strokeRect(8, 8, 496, 240);
    g.fillStyle = '#f8eee0';
    g.font = 'bold 34px "Archivo Black", "Noto Sans Devanagari", sans-serif';
    g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(String(label).slice(0, 22), 256, 56);
    g.fillStyle = cardCol; g.fillRect(76, 98, 360, 128);
    g.strokeStyle = '#141218'; g.lineWidth = 5; g.strokeRect(76, 98, 360, 128);
    g.beginPath(); g.moveTo(76, 162); g.lineTo(436, 162); g.lineWidth = 4; g.strokeStyle = 'rgba(0,0,0,0.45)'; g.stroke();
    g.fillStyle = textCol;
    g.font = 'bold 88px "Archivo Black", "Noto Sans Devanagari", sans-serif';
    g.fillText(String(value), 256, 168);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    _texCache.set(key, t);
    return t;
  }, [bg, cardCol, label, textCol, value]);

  return (
    <group position={p} rotation={[0, ry, 0]} scale={scale}>
      <mesh castShadow receiveShadow>
        <boxGeometry args={[2.6, 1.3, 0.16]} />
        <meshToonMaterial color={bg} />
      </mesh>
      <mesh position={[0, 0, 0.086]}>
        <planeGeometry args={[2.56, 1.26]} />
        <meshBasicMaterial map={tex} />
      </mesh>
    </group>
  );
};

/** Floating 3D-styled bold number / sign label (Devanagari + English safe). */
export const DiegeticLabel: React.FC<{
  p: V3; ry?: number; text: string; col?: string; stroke?: string; bg?: string; scale?: number;
}> = ({p, ry = 0, text, col = '#ffffff', stroke = '#18141c', bg, scale = 1}) => {
  const tex = useMemo(() => {
    const key = `dlabel:${text}:${col}:${stroke}:${bg ?? 'none'}`;
    const hit = _texCache.get(key);
    if (hit) return hit;
    const c = document.createElement('canvas');
    c.width = 768; c.height = 220;
    const g = c.getContext('2d')!;
    if (bg) { g.fillStyle = bg; g.roundRect(12, 12, 744, 196, 26); g.fill(); g.lineWidth = 10; g.strokeStyle = stroke; g.stroke(); }
    g.font = 'bold 92px "Archivo Black", "Noto Sans Devanagari", sans-serif';
    g.textAlign = 'center'; g.textBaseline = 'middle';
    g.lineJoin = 'round'; g.lineWidth = 18; g.strokeStyle = stroke;
    g.strokeText(text, 384, 114, 700);
    g.fillStyle = col; g.fillText(text, 384, 114, 700);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    _texCache.set(key, t);
    return t;
  }, [bg, col, stroke, text]);
  return (
    <mesh position={p} rotation={[0, ry, 0]} scale={[3.4 * scale, 0.98 * scale, 1]} layers={NOINK}>
      <planeGeometry args={[1, 1]} />
      <meshBasicMaterial map={tex} transparent depthWrite={false} side={THREE.DoubleSide} />
    </mesh>
  );
};
