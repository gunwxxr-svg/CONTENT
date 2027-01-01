import React from 'react';
import * as THREE from 'three';
import type {Tod} from '../../engine/look/look';
import {SkyDome, CitySkyline, CrateStack} from '../../engine/kits/biomes/biomes';
import {Particles, ShockRing, FlipCounter, DiegeticLabel} from '../../engine/fx/vfx';
import type {Stage} from './stage';

export const AUDIO: {voice: string | null; bed: string | null} = {voice: null, bed: null};
export const useSetData = () => null;
type P = {d: null; f: number; st: Stage; cam: THREE.Vector3; vel: (THREE.Vector3 | null)[]; tod: Tod};

export const SetBefore: React.FC<P> = ({f, st}) => (
  <group>
    <SkyDome mode={st.skyMode} />
    <CitySkyline z={-24} count={20} seed={5} />
    <mesh position={[0, -0.05, 0]} receiveShadow>
      <boxGeometry args={[60, 0.1, 60]} />
      <meshStandardMaterial color={st.skyMode === 'night' ? '#1e293b' : '#475569'} roughness={0.9} />
    </mesh>

    {/* 2-Ton Rusted Mechanical Iron Vault (Left at [-2.6, 0, -2.5]) */}
    <group position={[-2.6, 0, -2.5]}>
      <mesh position={[0, 1.2, 0]} castShadow receiveShadow>
        <boxGeometry args={[1.9, 2.4, 1.5]} />
        <meshStandardMaterial color="#78350f" metalness={0.65} roughness={0.55} />
      </mesh>
      <mesh position={[0, 1.2, 0.78]} rotation={[0, st.doorOpen * 0.85, 0]}>
        <boxGeometry args={[1.45, 2.0, 0.12]} />
        <meshStandardMaterial color="#451a03" metalness={0.75} roughness={0.4} />
      </mesh>
      <mesh position={[0.45, 1.2, 0.87]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.24, 0.24, 0.1, 16]} />
        <meshStandardMaterial color="#fbbf24" metalness={0.85} roughness={0.25} />
      </mesh>
      <CrateStack p={[-1.4, 0, 0.4]} count={2} col="#f59e0b" scale={0.75} />
    </group>

    {/* Sleek Electronic Chrome Vault Tower (Right at [2.8, 0, -3.4]) */}
    <group position={[2.8, 0, -3.4]}>
      <mesh position={[0, 2.1, 0]} castShadow receiveShadow>
        <boxGeometry args={[2.2, 4.2, 1.8]} />
        <meshStandardMaterial color={st.chromeLocked ? '#1e293b' : '#cbd5e1'} metalness={0.8} roughness={0.2} />
      </mesh>
      <mesh position={[0, 1.4, 0.92]}>
        <boxGeometry args={[1.6, 2.4, 0.08]} />
        <meshStandardMaterial
          color={st.chromeLocked ? '#7f1d1d' : '#0ea5e9'}
          emissive={st.chromeLocked ? '#ef4444' : '#38bdf8'}
          emissiveIntensity={st.chromeLocked ? 0.6 : 0.9}
        />
      </mesh>
    </group>

    {st.show2tBadge && (
      <FlipCounter p={[-2.6, 2.95, -2.1]} label="IRON SAFE" value="2 TONS" bg="#1e293b" cardCol="#f59e0b" textCol="#111827" scale={0.76} />
    )}
    {st.showZeroPower && (
      <DiegeticLabel p={[2.8, 4.5, -2.9]} text="00 POWER" col="#f87171" scale={0.75} />
    )}
    {st.showLineup && (
      <DiegeticLabel p={[-2.6, 2.95, -2.1]} text="OPENED!" col="#34d399" scale={0.78} />
    )}
    {st.blackoutSparks && (
      <group>
        <Particles mode="sparks" f={f} t0={st.sparksFrame} p={[2.8, 3.2, -2.5]} count={36} spread={1.8} size={0.12} dur={24} />
        <ShockRing f={f} t0={st.sparksFrame} p={[2.8, 2.8, -2.4]} col="#f59e0b" rMax={2.8} dur={16} />
      </group>
    )}
  </group>
);
export const SetAfter: React.FC<P> = () => null;
