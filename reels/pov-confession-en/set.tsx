import React, {useMemo} from 'react';
import * as THREE from 'three';
import type {Tod} from '../../engine/look/look';
import {SkyDome, CitySkyline} from '../../engine/kits/biomes/biomes';
import {Particles, ShockRing, DiegeticLabel, FlipCounter} from '../../engine/fx/vfx';
import type {Stage} from './stage';

export const AUDIO: {voice: string | null; bed: string | null} = {voice: null, bed: null};
export const useSetData = () => null;
type P = {d: null; f: number; st: Stage; cam: THREE.Vector3; vel: (THREE.Vector3 | null)[]; tod: Tod};

function makeTerraceTileTex(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 512;
  const g = c.getContext('2d')!;
  g.fillStyle = '#33293a'; g.fillRect(0, 0, 512, 512);
  g.strokeStyle = '#4c3e58'; g.lineWidth = 5;
  for (let i = 0; i <= 512; i += 64) {
    g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 512); g.stroke();
    g.beginPath(); g.moveTo(0, i); g.lineTo(512, i); g.stroke();
  }
  for (let y = 0; y < 512; y += 64) {
    for (let x = 0; x < 512; x += 64) {
      g.fillStyle = ((x + y) % 128 === 0) ? 'rgba(236,72,153,0.06)' : 'rgba(147,51,234,0.05)';
      g.fillRect(x + 4, y + 4, 56, 56);
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(8, 8); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function makeBrickTex(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 256;
  const g = c.getContext('2d')!;
  g.fillStyle = '#5c2b3b'; g.fillRect(0, 0, 512, 256);
  for (let y = 0; y < 256; y += 32) {
    const off = (y / 32) % 2 === 0 ? 0 : 42;
    for (let x = -42; x < 512; x += 84) {
      g.fillStyle = ((x + y) % 5 === 0) ? '#7a3548' : '#682c3e';
      g.fillRect(x + off + 3, y + 3, 78, 26);
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(4, 2); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function makePovCardTex(msg: string): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 640;
  const g = c.getContext('2d')!;
  const gr = g.createLinearGradient(0, 0, 512, 640);
  gr.addColorStop(0, '#0f0c1d'); gr.addColorStop(0.5, '#1e1036'); gr.addColorStop(1, '#3b0764');
  g.fillStyle = gr; g.fillRect(0, 0, 512, 640);
  // Crisp POV app header pill
  const bgr = g.createLinearGradient(32, 36, 480, 146);
  bgr.addColorStop(0, '#ec4899'); bgr.addColorStop(1, '#9333ea');
  g.fillStyle = bgr;
  g.fillRect(36, 42, 440, 110);
  g.fillStyle = '#ffffff'; g.font = 'bold 54px sans-serif'; g.textAlign = 'center';
  g.fillText('POV', 256, 108);
  // Honest anonymous card body
  g.fillStyle = '#181828'; g.fillRect(42, 190, 428, 290);
  g.strokeStyle = '#ec4899'; g.lineWidth = 6; g.strokeRect(42, 190, 428, 290);
  g.fillStyle = '#fef08a'; g.font = 'bold 36px sans-serif';
  g.fillText(msg, 256, 330);
  g.fillStyle = '#cbd5e1'; g.font = '24px sans-serif';
  g.fillText('Anonymous Reply', 256, 400);
  g.fillStyle = '#ec4899'; g.fillRect(86, 520, 340, 72);
  g.fillStyle = '#ffffff'; g.font = 'bold 30px sans-serif';
  g.fillText('OPEN IN POV APP', 256, 566);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export const SetBefore: React.FC<P> = ({f, st}) => {
  const tileTex = useMemo(() => makeTerraceTileTex(), []);
  const brickTex = useMemo(() => makeBrickTex(), []);
  const povTex = useMemo(() => makePovCardTex(st.cardMsg), [st.cardMsg]);

  return (
    <group>
      <SkyDome mode={st.skyMode} radius={155} clouds />
      <group position={[0, -6, 0]}>
        <CitySkyline z={-42} count={18} seed={9} wallCol="#1e1b2e" litCol="#fbbf24" />
      </group>
      {/* Detailed stone terrace deck */}
      <mesh position={[0, -0.1, 0]} receiveShadow>
        <boxGeometry args={[48, 0.2, 48]} />
        <meshToonMaterial map={tileTex} />
      </mesh>
      {/* Brick parapet balcony & cafe espresso wall */}
      <mesh position={[0, 1.5, -4.4]} castShadow receiveShadow>
        <boxGeometry args={[10.5, 3.0, 0.65]} />
        <meshToonMaterial map={brickTex} />
      </mesh>
      {/* Glowing POV Neon Sign on cafe wall */}
      <mesh position={[0, 3.45, -4.05]}>
        <boxGeometry args={[3.4, 1.0, 0.16]} />
        <meshStandardMaterial color="#18122b" emissive="#9333ea" emissiveIntensity={0.45} />
      </mesh>
      <DiegeticLabel p={[0, 3.45, -3.85]} text="POV  APP" col="#f472b6" scale={0.95} />

      {/* Festive Overhead Warm Bistro Fairy String Lights */}
      {[-3.8, -2.3, -0.8, 0.8, 2.3, 3.8].map((lx, i) => (
        <group key={i} position={[lx, 4.2 + Math.sin(i)*0.2, -1.5]}>
          <mesh>
            <sphereGeometry args={[0.14, 10, 8]} />
            <meshBasicMaterial color={i % 2 === 0 ? '#fde047' : '#f472b6'} />
          </mesh>
        </group>
      ))}
      {/* Planter Pots Flanking Terrace */}
      {[-4.2, 4.2].map((px, idx) => (
        <group key={idx} position={[px, 0, -2.2]}>
          <mesh position={[0, 0.45, 0]} castShadow><boxGeometry args={[0.95, 0.9, 0.95]} /><meshToonMaterial color="#475569" /></mesh>
          <mesh position={[0, 1.35, 0]} castShadow><coneGeometry args={[0.72, 1.4, 7]} /><meshToonMaterial color="#15803d" /></mesh>
        </group>
      ))}

      {/* Central Round Cafe Table + Glowing POV Phone Hologram Card! */}
      <group position={[0, 0, -1.65]}>
        <mesh position={[0, 0.48, 0]} castShadow><cylinderGeometry args={[0.12, 0.16, 0.96, 12]} /><meshToonMaterial color="#1e293b" /></mesh>
        <mesh position={[0, 0.98, 0]} castShadow receiveShadow><cylinderGeometry args={[1.05, 1.05, 0.09, 24]} /><meshToonMaterial color="#78350f" /></mesh>
        <mesh position={[0, 1.05, 0]} rotation={[-Math.PI/2, 0, 0]}>
          <boxGeometry args={[0.56, 0.88, 0.05]} />
          <meshStandardMaterial color="#0f172a" emissive="#9333ea" emissiveIntensity={0.6} />
        </mesh>
        {/* Floating Large POV Card Preview hovering over table so audience reads the app UI cleanly! */}
        {st.cardPop && (
          <group position={[0, 2.15 + Math.sin(f * 0.08) * 0.07, 0]}>
            <mesh castShadow>
              <boxGeometry args={[1.65, 2.05, 0.12]} />
              <meshBasicMaterial map={povTex} />
            </mesh>
          </group>
        )}
      </group>

      {st.screenReveal && (
        <group>
          <ShockRing f={f} t0={st.ringFrame} p={[0, 2.1, -1.65]} col="#ec4899" rMax={2.8} dur={20} />
          <Particles mode="sparks" f={f} t0={st.ringFrame} p={[0, 2.1, -1.65]} count={26} spread={1.8} size={0.12} dur={28} />
        </group>
      )}
      <FlipCounter p={[-3.2, 2.4, -3.5]} label="PLAY STORE" value="POV APP" bg="#1e1036" cardCol="#ec4899" textCol="#ffffff" scale={0.76} />
    </group>
  );
};
export const SetAfter: React.FC<P> = () => null;
