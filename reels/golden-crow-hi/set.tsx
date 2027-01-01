import React, {useMemo} from 'react';
import * as THREE from 'three';
import type {Tod} from '../../engine/look/look';
import {SkyDome, CrateStack} from '../../engine/kits/biomes/biomes';
import {Particles, ShockRing, DiegeticLabel, FlipCounter} from '../../engine/fx/vfx';
import type {Stage} from './stage';

export const AUDIO: {voice: string | null; bed: string | null} = {voice: null, bed: null};
export const useSetData = () => null;
type P = {d: null; f: number; st: Stage; cam: THREE.Vector3; vel: (THREE.Vector3 | null)[]; tod: Tod};

function makeSandstoneTex(): THREE.CanvasTexture {
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const g = c.getContext('2d')!; g.fillStyle = '#d97706'; g.fillRect(0, 0, 512, 512);
  g.strokeStyle = '#78350f'; g.lineWidth = 5;
  for (let y = 0; y < 512; y += 48) {
    g.beginPath(); g.moveTo(0, y); g.lineTo(512, y); g.stroke();
    const off = (y / 48) % 2 === 0 ? 0 : 48;
    for (let x = off; x < 512; x += 96) { g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + 48); g.stroke(); }
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function makeCobbleTex(): THREE.CanvasTexture {
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const g = c.getContext('2d')!; g.fillStyle = '#44403c'; g.fillRect(0, 0, 512, 512);
  for (let y = 0; y < 512; y += 40) for (let x = 0; x < 512; x += 64) {
    g.fillStyle = ((x + y) % 3 === 0) ? '#57534e' : '#3f3b37';
    g.fillRect(x + 3, y + 3, 58, 34);
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(6, 6); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export const SetBefore: React.FC<P> = ({f, st}) => {
  const sandTex = useMemo(() => makeSandstoneTex(), []);
  const cobbleTex = useMemo(() => makeCobbleTex(), []);

  return (
    <group>
      <SkyDome mode={st.skyMode} radius={155} clouds />
      <mesh position={[0, -0.1, 0]} receiveShadow>
        <boxGeometry args={[52, 0.2, 52]} />
        <meshToonMaterial map={cobbleTex} />
      </mesh>
      {/* Distant Heritage Haveli Skyline */}
      {[-9, -3, 3, 9].map((hx, i) => (
        <mesh key={i} position={[hx, 3.0 + (i%2)*1.5, -18]}>
          <boxGeometry args={[4.5, 6 + (i%2)*3, 4]} />
          <meshToonMaterial color={st.skyMode === 'night' ? '#1c1917' : '#9a3412'} />
        </mesh>
      ))}
      <CrateStack p={[-4.8, 0, 0.6]} count={2} col="#065f46" scale={0.76} />

      {/* MUD-COATED HUMBLE SUNAR SHOP (Left at [-2.8, 0, -2.9]) */}
      <group position={[-2.8, 0, -2.9]}>
        <mesh position={[0, 1.8, 0]} castShadow receiveShadow><boxGeometry args={[2.5, 3.6, 2.0]} /><meshToonMaterial color="#78350f" /></mesh>
        {/* Clay plastered silver door with subtle sheen */}
        <mesh position={[0, 1.15, 1.03]}><boxGeometry args={[1.25, 2.2, 0.1]} /><meshToonMaterial color="#57534e" /></mesh>
        <mesh position={[0, 3.85, 0]}><coneGeometry args={[1.9, 1.1, 4]} /><meshToonMaterial color="#92400e" /></mesh>
        <DiegeticLabel p={[0, 3.2, 1.1]} text="SAFE" col="#34d399" scale={0.75} />
      </group>

      {/* FLASHY GOLD-LOCK HAVELI (Right at [2.8, 0, -3.0]) */}
      <group position={[2.8, 0, -3.0]}>
        <mesh position={[0, 2.1, 0]} castShadow receiveShadow><boxGeometry args={[2.7, 4.2, 2.1]} /><meshToonMaterial map={sandTex} /></mesh>
        {/* Ornate velvet market awning + lantern brackets */}
        <mesh position={[0, 3.1, 1.35]} rotation={[0.35, 0, 0]}><boxGeometry args={[2.8, 0.14, 0.9]} /><meshToonMaterial color="#991b1b" /></mesh>
        <mesh position={[0, 1.25, 1.08]}>
          <boxGeometry args={[1.3, 2.35, 0.12]} />
          <meshStandardMaterial color={st.lockBroken ? '#1c1917' : '#fbbf24'} emissive={st.doorGlow ? '#f59e0b' : '#000000'} emissiveIntensity={0.65} />
        </mesh>
        {/* Hanging Glowing Bazaar Lanterns */}
        {[-1.1, 1.1].map((lx, i) => (
          <mesh key={i} position={[lx, 2.7, 1.55]}>
            <sphereGeometry args={[0.18, 10, 8]} />
            <meshBasicMaterial color={st.lockBroken ? '#44403c' : '#fde047'} />
          </mesh>
        ))}
        <FlipCounter p={[0, 4.6, 0]} label="GOLD LOCK" value={st.lockBroken ? 'LOOTED!' : 'SHOWOFF'} bg="#1c1917" cardCol={st.lockBroken ? '#ef4444' : '#f59e0b'} textCol="#ffffff" scale={0.76} />
        {st.lockBroken && (
          <group>
            <ShockRing f={f} t0={st.raidFrame} p={[0, 1.4, 1.1]} col="#ef4444" rMax={3.0} dur={18} />
            <Particles mode="splinters" f={f} t0={st.raidFrame} p={[0, 1.4, 1.1]} count={30} spread={1.8} size={0.14} dur={26} />
          </group>
        )}
      </group>
    </group>
  );
};
export const SetAfter: React.FC<P> = () => null;
