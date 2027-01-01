import React, {useMemo} from 'react';
import * as THREE from 'three';
import type {Tod} from '../../engine/look/look';
import {NOINK} from '../../engine/look/ink';
import {SkyDome, CrateStack} from '../../engine/kits/biomes/biomes';
import {Particles, ShockRing, CannonSmoke, DiegeticLabel, FlipCounter} from '../../engine/fx/vfx';
import type {Stage} from './stage';

export const AUDIO: {voice: string | null; bed: string | null} = {voice: null, bed: null};
export const useSetData = () => null;
type P = {d: null; f: number; st: Stage; cam: THREE.Vector3; vel: (THREE.Vector3 | null)[]; tod: Tod};

function makeStoneTex(): THREE.CanvasTexture {
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const g = c.getContext('2d')!; g.fillStyle = '#e2e8f0'; g.fillRect(0, 0, 512, 512);
  g.fillStyle = '#b91c1c'; g.fillRect(0, 140, 512, 110); g.fillRect(0, 360, 512, 110);
  g.strokeStyle = '#475569'; g.lineWidth = 4;
  for (let y = 0; y < 512; y += 42) { g.beginPath(); g.moveTo(0, y); g.lineTo(512, y); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function makeDeckPlankTex(): THREE.CanvasTexture {
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const g = c.getContext('2d')!; g.fillStyle = '#5c4033'; g.fillRect(0, 0, 512, 512);
  g.strokeStyle = '#2d1c14'; g.lineWidth = 5;
  for (let y = 0; y < 512; y += 48) { g.beginPath(); g.moveTo(0, y); g.lineTo(512, y); g.stroke(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(6, 6); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export const SetBefore: React.FC<P> = ({f, st}) => {
  const stoneTex = useMemo(() => makeStoneTex(), []);
  const deckTex = useMemo(() => makeDeckPlankTex(), []);
  const prismRot = f * 0.06;

  return (
    <group>
      <SkyDome mode={st.skyMode} radius={155} clouds />
      {/* Rolling dark Atlantic ocean */}
      <mesh position={[0, -0.45, -16]} rotation={[-Math.PI/2, 0, 0]}>
        <planeGeometry args={[140, 80]} />
        <meshToonMaterial color={st.skyMode === 'sunset' ? '#1e3a5f' : '#0369a1'} />
      </mesh>
      {/* Timber & Granite Pier Deck */}
      <mesh position={[0, -0.1, 1.5]} receiveShadow>
        <boxGeometry args={[28, 0.25, 16]} />
        <meshToonMaterial map={deckTex} />
      </mesh>
      {/* Pier wooden bollards + crates */}
      <CrateStack p={[-4.8, 0, 0.5]} count={2} col="#b45309" scale={0.78} />
      <CrateStack p={[4.8, 0, 0.8]} count={2} col="#78350f" scale={0.75} />

      {/* SHUTTERED PROTECTED LIGHTHOUSE (Left at [-2.8, 0, -3.1]) */}
      <group position={[-2.8, 0, -3.1]}>
        <mesh position={[0, 2.8, 0]} castShadow receiveShadow><cylinderGeometry args={[0.92, 1.28, 5.6, 20]} /><meshToonMaterial map={stoneTex} /></mesh>
        <mesh position={[0, 5.75, 0]}><cylinderGeometry args={[1.25, 1.15, 0.3, 20]} /><meshToonMaterial color="#334155" /></mesh>
        {/* Heavy iron shutters locked over the lantern chamber */}
        <mesh position={[0, 6.4, 0]} castShadow><cylinderGeometry args={[0.98, 0.98, 1.05, 12]} /><meshToonMaterial color="#1f2937" /></mesh>
        <mesh position={[0, 7.25, 0]}><coneGeometry args={[1.25, 0.95, 16]} /><meshToonMaterial color="#b91c1c" /></mesh>
        <FlipCounter p={[0, 8.3, 0]} label="MIRRORS" value="IRON LOCKED" bg="#0f172a" cardCol="#10b981" textCol="#ffffff" scale={0.76} />
      </group>

      {/* RIVAL UNSHUTTERED LIGHTHOUSE (Right at [3.0, 0, -3.4]) */}
      <group position={[3.0, 0, -3.4]}>
        <mesh position={[0, 2.8, 0]} castShadow receiveShadow><cylinderGeometry args={[0.92, 1.28, 5.6, 20]} /><meshToonMaterial map={stoneTex} /></mesh>
        <mesh position={[0, 5.75, 0]}><cylinderGeometry args={[1.25, 1.15, 0.3, 20]} /><meshToonMaterial color="#334155" /></mesh>
        {/* Exposed polished Brass Fresnel prism inside clear glass */}
        <mesh position={[0, 6.4, 0]} rotation={[0, prismRot, 0]}>
          <cylinderGeometry args={[0.68, 0.68, 1.05, 8]} />
          <meshStandardMaterial color={st.rivalBurn ? '#451a03' : '#f59e0b'} emissive={st.rivalBurn ? '#ef4444' : '#fbbf24'} emissiveIntensity={st.rivalBurn ? 0.9 : 0.7} />
        </mesh>
        <mesh position={[0, 7.25, 0]}><coneGeometry args={[1.25, 0.95, 16]} /><meshToonMaterial color={st.rivalBurn ? '#1f2937' : '#0284c7'} /></mesh>
        {st.beamActive && !st.rivalBurn && (
          <mesh position={[-2.4, 6.4, 0]} rotation={[0, 0, Math.PI/2]} layers={NOINK}>
            <coneGeometry args={[0.95, 5.2, 16, 1, true]} />
            <meshBasicMaterial color="#fef08a" transparent opacity={0.34} side={THREE.DoubleSide} />
          </mesh>
        )}
        {st.rivalBurn && (
          <group>
            <CannonSmoke f={f} t0={st.burnFrame} p={[0, 6.6, 0]} dir={[0, 1, 0]} col="#1f2937" count={24} spread={1.4} dur={45} />
            <Particles mode="sparks" f={f} t0={st.burnFrame} p={[0, 6.4, 0]} count={32} spread={1.6} size={0.14} dur={30} />
            <ShockRing f={f} t0={st.burnFrame} p={[0, 6.4, 0]} col="#ef4444" rMax={2.8} dur={18} />
            <DiegeticLabel p={[0, 8.2, 0]} text="LENS FIRE!" col="#f87171" scale={0.85} />
          </group>
        )}
      </group>
    </group>
  );
};
export const SetAfter: React.FC<P> = () => null;
