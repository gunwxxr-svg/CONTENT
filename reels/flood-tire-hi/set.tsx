import React from 'react';
import * as THREE from 'three';
import type {Tod} from '../../engine/look/look';
import {SkyDome, TerrainPlane} from '../../engine/kits/biomes/biomes';
import {WaterSurface, Particles, ShockRing, DiegeticLabel} from '../../engine/fx/vfx';
import type {Stage} from './stage';

export const AUDIO: {voice: string | null; bed: string | null} = {voice: null, bed: null};
export const useSetData = () => null;
type P = {d: null; f: number; st: Stage; cam: THREE.Vector3; vel: (THREE.Vector3 | null)[]; tod: Tod};

export const SetBefore: React.FC<P> = ({f, st}) => (
  <group>
    <SkyDome mode={st.skyMode} />
    <TerrainPlane preset="stone" size={160} flatRadius={12} hillHeight={4.0} y={-0.02} />
    <WaterSurface f={f} p={[0, st.waterY, -8]} size={[50, 12]} col="#0e7490" foamCol="#e0f2fe" wave={0.14} />

    {/* Steel-Chained Stacked Tire Dampener Wall (Left at [-2.6, 0, -2.6]) */}
    <group position={[-2.6, 0, -2.6]}>
      {[0.25, 0.72, 1.19, 1.66].map((y, idx) => (
        <mesh key={idx} position={[(idx % 2) * 0.14 - 0.07, y, 0]} rotation={[Math.PI / 2, 0, 0]} castShadow>
          <torusGeometry args={[0.52, 0.22, 12, 24]} />
          <meshStandardMaterial color="#18181b" roughness={0.88} />
        </mesh>
      ))}
      <mesh position={[0, 1.0, 0]}>
        <cylinderGeometry args={[0.09, 0.09, 2.2, 10]} />
        <meshStandardMaterial color="#eab308" metalness={0.7} roughness={0.3} />
      </mesh>
    </group>

    {/* Flashy Acrylic Glass Flood Barrier (Right at [2.6, 0, -2.8]) */}
    <group position={[2.6, 0, -2.8]}>
      {!st.glassBroken ? (
        <mesh position={[0, 1.4, 0]} castShadow>
          <boxGeometry args={[2.1, 2.8, 0.18]} />
          <meshStandardMaterial color="#7dd3fc" transparent opacity={0.62} roughness={0.1} metalness={0.2} />
        </mesh>
      ) : (
        <group>
          <mesh position={[-0.7, 0.25, 0.2]} rotation={[0.4, 0.2, 0.5]}><boxGeometry args={[0.6, 0.5, 0.15]} /><meshStandardMaterial color="#bae6fd" transparent opacity={0.75} /></mesh>
          <mesh position={[0.6, 0.2, -0.1]} rotation={[-0.3, 0.1, -0.4]}><boxGeometry args={[0.7, 0.45, 0.15]} /><meshStandardMaterial color="#7dd3fc" transparent opacity={0.75} /></mesh>
        </group>
      )}
    </group>

    {st.showTrialBadge && <DiegeticLabel p={[-2.6, 2.5, -2.2]} text="RUBBER LOCK" col="#facc15" scale={0.74} />}
    {st.glassBroken && (
      <group>
        <Particles mode="splinters" f={f} t0={st.shatterFrame} p={[2.6, 1.4, -2.4]} count={36} spread={2.0} col="#bae6fd" size={0.14} dur={24} />
        <ShockRing f={f} t0={st.shatterFrame} p={[2.6, 1.2, -2.4]} col="#38bdf8" maxR={3.0} dur={16} />
        <DiegeticLabel p={[2.6, 2.6, -2.4]} text="SHATTERED!" col="#f87171" scale={0.76} />
      </group>
    )}
    {st.showSafeBadge && <DiegeticLabel p={[-2.6, 2.5, -2.2]} text="SAVED!" col="#34d399" scale={0.76} />}
    {st.stormRain && <Particles mode="rain" f={f} p={[0, 4.8, -0.5]} count={85} spread={6.5} size={0.14} dur={24} col="#bae6fd" />}
  </group>
);
export const SetAfter: React.FC<P> = () => null;
