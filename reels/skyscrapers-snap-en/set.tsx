// Custom 3D world: 90th-floor Skyscraper Atrium + 600-ton Tuned Mass Damper + Bending/Snapping Rival Tower
import React, {useMemo} from 'react';
import * as THREE from 'three';
import type {Tod} from '../../engine/look/look';
import {NOINK} from '../../engine/look/ink';
import {SkyDome, CitySkyline, CrateStack} from '../../engine/kits/biomes/biomes';
import {
  Particles, ShockRing, ImpactBurst, CannonSmoke, FlipCounter, DiegeticLabel,
} from '../../engine/fx/vfx';
import type {Stage} from './stage';

export const AUDIO: {voice: string | null; bed: string | null} = {voice: null, bed: null};
export const useSetData = () => null;

type P = {d: null; f: number; st: Stage; cam: THREE.Vector3; vel: (THREE.Vector3 | null)[]; tod: Tod};

function makeFloorTex(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 512;
  const g = c.getContext('2d')!;
  g.fillStyle = '#334155';
  g.fillRect(0, 0, 512, 512);
  g.strokeStyle = '#475569';
  g.lineWidth = 4;
  for (let i = 0; i <= 512; i += 64) {
    g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 512); g.stroke();
    g.beginPath(); g.moveTo(0, i); g.lineTo(512, i); g.stroke();
  }
  g.fillStyle = 'rgba(255,255,255,0.03)';
  for (let y = 0; y < 512; y += 64) {
    for (let x = 0; x < 512; x += 64) {
      if ((x + y) % 128 === 0) g.fillRect(x + 2, y + 2, 60, 60);
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(6, 6);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function makeDamperBallTex(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 256;
  const g = c.getContext('2d')!;
  const grad = g.createLinearGradient(0, 0, 0, 256);
  grad.addColorStop(0.0, '#f6c85f');
  grad.addColorStop(0.45, '#d6a23e');
  grad.addColorStop(0.55, '#9d6b1c');
  grad.addColorStop(1.0, '#c8922f');
  g.fillStyle = grad;
  g.fillRect(0, 0, 512, 256);
  // steel equatorial seams & rivets
  g.fillStyle = '#2b3440';
  g.fillRect(0, 118, 512, 20);
  g.fillRect(0, 54, 512, 8);
  g.fillRect(0, 194, 512, 8);
  g.fillStyle = '#e2e8f0';
  for (let x = 16; x < 512; x += 32) {
    g.beginPath(); g.arc(x, 128, 4.2, 0, Math.PI * 2); g.fill();
  }
  g.fillStyle = '#1e293b';
  g.font = 'bold 34px "Archivo Black", sans-serif';
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText('600 TONS', 128, 92);
  g.fillText('600 TONS', 384, 92);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function makeGlassTowerTex(cracked = false): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 512;
  const g = c.getContext('2d')!;
  const grad = g.createLinearGradient(0, 0, 256, 512);
  grad.addColorStop(0, cracked ? '#486581' : '#7dd3fc');
  grad.addColorStop(0.5, cracked ? '#334e68' : '#38bdf8');
  grad.addColorStop(1, cracked ? '#1e293b' : '#0284c7');
  g.fillStyle = grad;
  g.fillRect(0, 0, 256, 512);
  // curtain wall mullions
  g.strokeStyle = '#0f172a';
  g.lineWidth = 5;
  for (let x = 0; x <= 256; x += 32) {
    g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 512); g.stroke();
  }
  for (let y = 0; y <= 512; y += 28) {
    g.beginPath(); g.moveTo(0, y); g.lineTo(256, y); g.stroke();
    // occasional warm lit office band
    if ((y / 28) % 3 === 0) {
      g.fillStyle = cracked ? 'rgba(255,95,70,0.35)' : 'rgba(255,244,194,0.45)';
      g.fillRect(8, y + 5, 240, 18);
    }
  }
  if (cracked) {
    g.strokeStyle = '#f8fafc';
    g.lineWidth = 3;
    g.beginPath();
    g.moveTo(20, 180); g.lineTo(95, 235); g.lineTo(155, 210); g.lineTo(230, 275);
    g.moveTo(95, 235); g.lineTo(120, 310); g.lineTo(75, 360);
    g.stroke();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

const DamperAssembly: React.FC<{angle: number}> = ({angle}) => {
  const ballTex = useMemo(() => makeDamperBallTex(), []);
  const pivotY = 8.4;
  const cableLen = 5.1;
  return (
    <group position={[0, 0, -4.6]}>
      {/* Circular recessed hydraulic damping pit */}
      <mesh position={[0, 0.08, 0]} receiveShadow>
        <cylinderGeometry args={[2.55, 2.75, 0.16, 28]} />
        <meshToonMaterial color="#1f2937" />
      </mesh>
      <mesh position={[0, 0.17, 0]}>
        <torusGeometry args={[2.42, 0.11, 10, 28]} />
        <meshToonMaterial color="#f59e0b" />
      </mesh>
      {/* Heavy overhead steel gantry frame */}
      {[-5.0, 5.0].map((gx, i) => (
        <group key={i} position={[gx, 0, 0]}>
          <mesh position={[0, 4.4, 0]} castShadow receiveShadow>
            <boxGeometry args={[0.95, 8.8, 0.95]} />
            <meshToonMaterial color="#2c3e50" />
          </mesh>
          <mesh position={[0, 0.45, 0]}>
            <boxGeometry args={[1.35, 0.9, 1.35]} />
            <meshToonMaterial color="#1e293b" />
          </mesh>
          {/* Yellow/black safety collar */}
          <mesh position={[0, 1.25, 0]}>
            <boxGeometry args={[1.02, 0.25, 1.02]} />
            <meshToonMaterial color="#f59e0b" />
          </mesh>
        </group>
      ))}
      <mesh position={[0, 8.65, 0]} castShadow receiveShadow>
        <boxGeometry args={[11.2, 0.95, 1.15]} />
        <meshToonMaterial color="#243447" />
      </mesh>
      {/* Diagonal steel truss braces */}
      {[-3.4, 3.4].map((bx, i) => (
        <mesh key={i} position={[bx, 7.3, 0]} rotation={[0, 0, i === 0 ? -0.78 : 0.78]}>
          <boxGeometry args={[0.32, 3.2, 0.32]} />
          <meshToonMaterial color="#3b4c5e" />
        </mesh>
      ))}

      {/* Swinging pendulum pivot at overhead steel beam */}
      <group position={[0, pivotY, 0]} rotation={[0, 0, angle]}>
        {/* 4 thick braided steel cables */}
        {[[-0.65, -0.35], [0.65, -0.35], [-0.65, 0.35], [0.65, 0.35]].map(([cx, cz], i) => (
          <mesh key={i} position={[cx * 0.65, -cableLen / 2, cz]}>
            <cylinderGeometry args={[0.075, 0.075, cableLen, 8]} />
            <meshToonMaterial color="#cbd5e1" />
          </mesh>
        ))}
        {/* Giant 600-ton gold & steel tuned mass damper sphere */}
        <mesh position={[0, -cableLen, 0]} castShadow receiveShadow>
          <sphereGeometry args={[2.02, 28, 22]} />
          <meshToonMaterial map={ballTex} />
        </mesh>
        {/* Equator clamp ring */}
        <mesh position={[0, -cableLen, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[2.05, 0.14, 10, 28]} />
          <meshToonMaterial color="#1f2937" />
        </mesh>
        {/* Bottom bumper pin connecting toward hydraulics */}
        <mesh position={[0, -cableLen - 2.1, 0]}>
          <cylinderGeometry args={[0.26, 0.18, 0.9, 10]} />
          <meshToonMaterial color="#64748b" />
        </mesh>
      </group>

      {/* Side hydraulic shock pistons */}
      {[-1, 1].map((side) => (
        <mesh key={side} position={[side * 2.15, 0.95, 0]} rotation={[0, 0, side * 0.42]}>
          <cylinderGeometry args={[0.16, 0.22, 2.5, 10]} />
          <meshToonMaterial color="#ef4444" />
        </mesh>
      ))}
    </group>
  );
};

const RivalSkyscraper: React.FC<{bend: number; snap: number; f: number; snapFrame: number; cam: THREE.Vector3}> = ({
  bend, snap, f, snapFrame, cam,
}) => {
  const glassTex = useMemo(() => makeGlassTowerTex(false), []);
  const crackTex = useMemo(() => makeGlassTowerTex(true), []);
  const snapped = snap > 0.01;
  return (
    <group position={[8.6, -15, -20.5]}>
      {/* Lower rigid base tower */}
      <mesh position={[0, 7.5, 0]} castShadow receiveShadow>
        <boxGeometry args={[5.4, 15.0, 5.4]} />
        <meshToonMaterial map={snapped ? crackTex : glassTex} />
      </mesh>
      {/* Glowing orange steel core exposed during snap */}
      {snapped && (
        <group position={[0, 15.0, 0]}>
          <mesh position={[0, 0.2, 0]}>
            <cylinderGeometry args={[0.75, 0.95, 2.8, 10]} />
            <meshBasicMaterial color="#ff7a24" />
          </mesh>
          <ShockRing f={f} t0={snapFrame} p={[0, 0.5, 2.8]} rMax={6.5} col="#ffcb57" vertical />
          <Particles mode="sparks" f={f} t0={snapFrame} p={[0, 0.6, 2.5]} count={36} spread={2.6} speed={6.0} size={0.18} dur={55} />
          <Particles mode="debris" f={f} t0={snapFrame} p={[0, 0.4, 2.5]} count={26} spread={3.2} speed={5.2} size={0.28} dur={70} />
          <CannonSmoke f={f} t0={snapFrame} p={[0, 0.6, 2.0]} dir={[-1, 0.4, 0.4]} scale={2.4} dur={65} />
          <ImpactBurst f={f} t0={snapFrame} p={[0, 2.2, 3.6]} cam={cam} text="SNAP!" scale={3.6} col="#ffd238" textCol="#18121c" dur={32} />
        </group>
      )}
      {/* Upper tower section that bends and snaps sideways! */}
      <group position={[0, 15.0, 0]} rotation={[0, 0, -(bend + snap * 0.72)]}>
        <mesh position={[snap * 1.4, 6.2 - snap * 2.2, 0]} castShadow receiveShadow>
          <boxGeometry args={[5.2, 12.4, 5.2]} />
          <meshToonMaterial map={snapped ? crackTex : glassTex} />
        </mesh>
        {/* Sleek spire crown */}
        <mesh position={[snap * 1.4, 13.8 - snap * 2.2, 0]}>
          <coneGeometry args={[2.1, 3.4, 4]} />
          <meshToonMaterial color="#cbd5e1" />
        </mesh>
        <mesh position={[snap * 1.4, 16.5 - snap * 2.2, 0]}>
          <cylinderGeometry args={[0.1, 0.14, 3.0, 8]} />
          <meshToonMaterial color="#ef4444" />
        </mesh>
        {/* Gold crown emblem */}
        <DiegeticLabel p={[snap * 1.4, 11.4 - snap * 2.2, 2.75]} text="#1 TOWER" col="#ffe066" scale={1.15} />
      </group>
    </group>
  );
};

const WindArrows: React.FC<{f: number; active: boolean}> = ({f, active}) => {
  if (!active) return null;
  return (
    <group layers={NOINK}>
      {[0, 1, 2, 3, 4].map((i) => {
        const speed = 0.24 + (i % 3) * 0.06;
        const x = 9.0 - ((f * speed + i * 3.8) % 18.0);
        const y = 2.0 + (i % 4) * 1.4;
        const z = -2.2 + (i % 2) * 1.1;
        return (
          <group key={i} position={[x, y, z]}>
            <mesh rotation={[0, 0, Math.PI / 2]}>
              <cylinderGeometry args={[0.09, 0.09, 2.2, 6]} />
              <meshBasicMaterial color="#bae6fd" transparent opacity={0.78} />
            </mesh>
            <mesh position={[-1.25, 0, 0]} rotation={[0, 0, Math.PI / 2]}>
              <coneGeometry args={[0.24, 0.58, 6]} />
              <meshBasicMaterial color="#7dd3fc" transparent opacity={0.9} />
            </mesh>
          </group>
        );
      })}
      <DiegeticLabel p={[-3.8, 5.2, -2.5]} text="WIND <-" col="#7dd3fc" scale={0.78} />
      <DiegeticLabel p={[3.8, 5.2, -2.5]} text="BALL ->" col="#ffd166" scale={0.78} />
    </group>
  );
};

const ChandelierRoomProps: React.FC<{f: number; angle: number; active: boolean; fault: boolean; glassBreakF: number}> = ({
  f, angle, active, fault, glassBreakF,
}) => {
  if (!active) return null;
  return (
    <group>
      {/* Swinging crystal chandelier hanging right above the panicked rival */}
      <group position={[0.0, 5.2, -1.2]} rotation={[0, 0, angle]}>
        <mesh position={[0, -0.95, 0]}>
          <cylinderGeometry args={[0.04, 0.04, 1.9, 6]} />
          <meshToonMaterial color="#d4af37" />
        </mesh>
        <mesh position={[0, -1.9, 0]}>
          <torusGeometry args={[0.78, 0.08, 8, 18]} />
          <meshToonMaterial color="#f6c85f" />
        </mesh>
        {[0, 1, 2, 3, 4, 5].map((i) => {
          const a = (i / 6) * Math.PI * 2;
          return (
            <mesh key={i} position={[Math.cos(a) * 0.78, -1.78, Math.sin(a) * 0.78]} layers={NOINK}>
              <sphereGeometry args={[0.13, 8, 6]} />
              <meshBasicMaterial color="#fff8c4" />
            </mesh>
          );
        })}
      </group>
      {/* Elevator fault indicator board */}
      <FlipCounter
        p={[-2.9, 2.7, -1.8]}
        ry={0.25}
        label={fault ? 'ELEVATORS' : 'FLOOR 90'}
        value={fault ? 'FAULT!' : 'SWAY!'}
        bg="#1e1b24"
        cardCol={fault ? '#ef4444' : '#f59e0b'}
        textCol="#ffffff"
        scale={0.78}
      />
      <Particles mode="debris" f={f} t0={glassBreakF} p={[0.5, 2.6, -1.5]} count={26} col="#bae6fd" spread={2.4} speed={3.8} size={0.16} dur={55} />
      <Particles mode="sparks" f={f} t0={glassBreakF + 18} p={[-2.6, 2.5, -1.7]} count={18} spread={1.2} speed={2.8} size={0.1} dur={35} />
    </group>
  );
};

export const SetBefore: React.FC<P> = ({f, st, cam}) => {
  const floorTex = useMemo(() => makeFloorTex(), []);
  return (
    <group position={[st.towerVibX, 0, 0]}>
      {/* Full 360-degree SkyDome — ZERO white voids from any camera angle */}
      <SkyDome mode={st.skyMode} radius={155} clouds />

      {/* Distant surrounding city skyline far below (90th floor altitude!) */}
      <group position={[0, -20, 0]}>
        <CitySkyline
          z={-48}
          count={16}
          seed={14}
          wallCol={st.skyMode === 'storm' ? '#2c3e50' : '#4a6b8a'}
          litCol={st.skyMode === 'storm' ? '#fbbf24' : '#fef3c7'}
        />
      </group>

      {/* Main 90th-floor concrete/steel observation deck */}
      <mesh position={[0, -0.2, 2.0]} receiveShadow>
        <boxGeometry args={[36, 0.4, 32]} />
        <meshToonMaterial map={floorTex} />
      </mesh>
      {/* Sleek golden edge trim along deck border */}
      <mesh position={[0, 0.02, -8.5]}>
        <boxGeometry args={[28, 0.06, 0.35]} />
        <meshToonMaterial color="#d6a23e" />
      </mesh>
      {/* Panoramic thin steel/glass safety railings on back & side edges */}
      <mesh position={[0, 1.05, -8.6]}>
        <boxGeometry args={[24, 0.1, 0.12]} />
        <meshToonMaterial color="#94a3b8" />
      </mesh>
      {[-9, -6, -3, 0, 3, 6, 9].map((rx, i) => (
        <mesh key={i} position={[rx, 0.55, -8.6]}>
          <boxGeometry args={[0.1, 1.1, 0.1]} />
          <meshToonMaterial color="#64748b" />
        </mesh>
      ))}
      <mesh position={[0, 0.55, -8.62]} layers={NOINK}>
        <boxGeometry args={[24, 0.95, 0.03]} />
        <meshBasicMaterial color="#93c5fd" transparent opacity={0.18} depthWrite={false} />
      </mesh>

      {/* Giant 600-ton tuned mass damper steel ball pendulum */}
      <DamperAssembly angle={st.pendulumAngle} />

      {/* Rival skyscraper across the street (bends and snaps in the climax!) */}
      <RivalSkyscraper
        bend={st.rivalBend}
        snap={st.rivalSnap}
        f={f}
        snapFrame={st.snapFrame}
        cam={cam}
      />

      {/* Diegetic 3D storytelling counters & props (no flat boring wall cards!) */}
      {st.show600Badge && (
        <FlipCounter
          p={[-3.3, 2.55, -2.9]}
          ry={0.28}
          label="DAMPER MASS"
          value="600T"
          bg="#1e293b"
          cardCol="#f6c85f"
          textCol="#0f172a"
          scale={0.78}
        />
      )}
      {st.showFloorBadge && (
        <DiegeticLabel p={[3.3, 3.0, -3.1]} ry={-0.25} text="90TH FL" col="#fde68a" scale={0.68} />
      )}
      {st.showRentStack && (
        <group>
          <CrateStack p={[3.1, 0, -1.4]} count={3} col="#d6a23e" scale={0.85} />
          <DiegeticLabel p={[3.1, 2.0, -1.4]} ry={-0.2} text="$$$ LOST" col="#fca5a5" scale={0.62} />
        </group>
      )}
      {st.showMockBadge && (
        <FlipCounter
          p={[-2.9, 2.8, -2.1]}
          ry={0.22}
          label="NEWS HEADLINE"
          value="MOCKED"
          bg="#1f1724"
          cardCol="#ef4444"
          textCol="#ffffff"
          scale={0.8}
        />
      )}

      {/* Animated wind direction indicators */}
      <WindArrows f={f} active={st.showWindArrows} />

      {/* Interior rival penthouse chaos props (sway shot) */}
      <ChandelierRoomProps
        f={f}
        angle={st.chandelierAngle}
        active={st.showChandelierRoom}
        fault={st.elevatorFault}
        glassBreakF={st.glassBreakFrame}
      />

      {/* Typhoon storm rain */}
      {st.stormRain && (
        <Particles mode="rain" f={f} p={[0, 4.5, -1.0]} count={95} spread={6.5} size={0.14} dur={24} col="#bae6fd" />
      )}
    </group>
  );
};

export const SetAfter: React.FC<P> = () => null;
