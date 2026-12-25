import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import {
  hash, makeBoneTexture, makeCastTexture, addOutlineShell,
  makeBoneHalf, makeUlna, makeXrayArmSleeve, makePlasterCast,
  makeGlovedHand, makeCallusAndCollagen,
} from './bone_geo.js';

const W = 720, H = 1280;
const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.getElementById('stage').prepend(renderer.domElement);

// Studio medical backdrop (clean dark-blue to bright-steel Zack D clinical look)
const scene = new THREE.Scene();
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, toneMapped: false,
  uniforms: {
    top: { value: new THREE.Color(0x0b1f36) },
    mid: { value: new THREE.Color(0x16395c) },
    bot: { value: new THREE.Color(0x091626) },
  },
  vertexShader: `varying vec3 vDir; void main(){ vDir = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
  fragmentShader: `uniform vec3 top,mid,bot; varying vec3 vDir;
    void main(){
      float y = vDir.y * 0.5 + 0.5;
      vec3 c = y > 0.5 ? mix(mid, top, (y-0.5)*2.0) : mix(bot, mid, y*2.0);
      gl_FragColor = vec4(c, 1.0);
    }`,
});
scene.add(new THREE.Mesh(new THREE.SphereGeometry(40, 32, 20), skyMat));

// Soft studio environment map for realistic glossy blood, cast, and bone highlights
const pmrem = new THREE.PMREMGenerator(renderer);
const envScene = new THREE.Scene();
envScene.add(new THREE.Mesh(new THREE.SphereGeometry(12, 16, 12), new THREE.MeshBasicMaterial({ color: 0x3b5875, side: THREE.BackSide })));
const softbox = (w, h, pos, c) => {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide }));
  m.position.set(...pos); m.lookAt(0, 0, 0); envScene.add(m);
};
softbox(7, 4, [-4, 6, 5], new THREE.Color(2.4, 2.35, 2.2));
softbox(4, 6, [6, 2, -3], new THREE.Color(1.0, 1.55, 2.2));
softbox(6, 2, [0, -5, 2], new THREE.Color(0.5, 0.7, 0.9));
scene.environment = pmrem.fromScene(envScene, 0.04).texture;

// 3-point Zack D medical lighting
scene.add(new THREE.HemisphereLight(0xd9eeff, 0x1c2f44, 0.85));
const keyLight = new THREE.DirectionalLight(0xfff4e5, 2.5);
keyLight.position.set(-4.5, 6.5, 5.5);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
keyLight.shadow.camera.left = keyLight.shadow.camera.bottom = -4.5;
keyLight.shadow.camera.right = keyLight.shadow.camera.top = 4.5;
scene.add(keyLight);
const rimLight = new THREE.DirectionalLight(0x6fd0ff, 1.7);
rimLight.position.set(5.0, 3.0, -4.5);
scene.add(rimLight);
const fillLight = new THREE.PointLight(0xffb5a0, 0.8, 12);
fillLight.position.set(0, -2.5, 4.0);
scene.add(fillLight);

// Camera
const camera = new THREE.PerspectiveCamera(34, W / H, 0.08, 100);

// Postprocessing (fast on CPU SwiftShader: no heavy Bokeh/MSAA stalls, crisp bloom + vignette + grain)
const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.34, 0.45, 0.78);
composer.addPass(bloom);
composer.addPass(new OutputPass());
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uRedFlash: { value: 0 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`,
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float uTime, uRedFlash; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + uTime*7.13) * 43758.5453); }
    void main() {
      vec4 c = texture2D(tDiffuse, vUv);
      vec2 q = vUv - 0.5; q.x *= 0.5625;
      float vig = 1.0 - 0.34 * smoothstep(0.20, 0.68, length(q));
      c.rgb *= vig;
      c.rgb = mix(c.rgb, vec3(0.95, 0.14, 0.14), uRedFlash * smoothstep(0.18, 0.72, length(q)));
      c.rgb += (h(vUv * 1280.0) - 0.5) * 0.015;
      gl_FragColor = c;
    }`,
});
composer.addPass(grade);

// ---------- Build Hero Arm / Fracture Assembly ----------
const boneTex = makeBoneTexture();
const castTex = makeCastTexture();

const boneMat = new THREE.MeshStandardMaterial({
  map: boneTex, color: 0xf4ead5, roughness: 0.48, metalness: 0.02,
  bumpMap: boneTex, bumpScale: 0.018,
});
const marrowMat = new THREE.MeshStandardMaterial({
  color: 0x8e1922, roughness: 0.55, emissive: 0x3b0509, emissiveIntensity: 0.4,
});

const armRig = new THREE.Group();
scene.add(armRig);

const leftBone = makeBoneHalf(-1, boneMat, marrowMat);
const rightBone = makeBoneHalf(1, boneMat, marrowMat);
const ulna = makeUlna(boneMat);
const xraySleeve = makeXrayArmSleeve();
const plasterCast = makePlasterCast(castTex);
const handL = makeGlovedHand(-1);
const handR = makeGlovedHand(1);
const callusObj = makeCallusAndCollagen();

armRig.add(leftBone, rightBone, ulna, xraySleeve, plasterCast, handL, handR, callusObj.group);

// Soft glowing healed aura cuff (Week 6 payoff — reads cleanly from any camera angle!)
const healedRingMat = new THREE.MeshBasicMaterial({
  color: 0x4dff9b, transparent: true, opacity: 0.0, depthWrite: false, side: THREE.DoubleSide,
});
const healedRing = new THREE.Mesh(
  new THREE.CylinderGeometry(0.42, 0.42, 1.35, 36, 1, true).rotateZ(-Math.PI / 2),
  healedRingMat
);
armRig.add(healedRing);

// Red blood pooling & clotting droplets inside fracture gap
const bloodGroup = new THREE.Group();
const bloodMat = new THREE.MeshPhysicalMaterial({
  color: 0x990810, roughness: 0.14, metalness: 0.05, clearcoat: 0.9, clearcoatRoughness: 0.08,
  emissive: 0x3a0004, emissiveIntensity: 0.35,
});
const bloodDrops = [];
for (let i = 0; i < 36; i++) {
  const r = 0.045 + hash(i * 3.7) * 0.095;
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 14, 12), bloodMat.clone());
  const ang = (i / 36) * Math.PI * 2 + hash(i * 2.1);
  const rad = 0.05 + hash(i * 5.3) * 0.25;
  const tx = (hash(i * 9.1) - 0.5) * 0.28;
  m.userData = { ang, rad, tx, ty: Math.cos(ang) * rad, tz: Math.sin(ang) * rad, baseR: r, seed: i };
  bloodGroup.add(m);
  bloodDrops.push(m);
}
armRig.add(bloodGroup);

// Damaged necrotic dark bone fragments cleared out by immune cells
const debrisGroup = new THREE.Group();
const debrisMat = new THREE.MeshStandardMaterial({ color: 0x4e3530, roughness: 0.85, metalness: 0.05 });
const debris = [];
for (let i = 0; i < 16; i++) {
  const s = 0.035 + hash(i * 4.9) * 0.05;
  const m = new THREE.Mesh(new THREE.DodecahedronGeometry(s, 0), debrisMat);
  const ang = hash(i * 8.3) * Math.PI * 2;
  const rad = 0.14 + hash(i * 6.1) * 0.18;
  m.userData = { x: (hash(i * 2.9) - 0.5) * 0.26, y: Math.cos(ang) * rad, z: Math.sin(ang) * rad, rot: hash(i) * 6 };
  m.position.set(m.userData.x, m.userData.y, m.userData.z);
  debrisGroup.add(m);
  debris.push(m);
}
armRig.add(debrisGroup);

// Immune cells (macrophages) with Zack D neon cyan inverted-hull outline!
const immuneGroup = new THREE.Group();
const immMat = new THREE.MeshStandardMaterial({
  color: 0xbff8ff, emissive: 0x16b8ff, emissiveIntensity: 0.95, roughness: 0.25,
});
const immuneCells = [];
for (let i = 0; i < 14; i++) {
  const m = new THREE.Mesh(new THREE.IcosahedronGeometry(0.052 + hash(i * 3.1) * 0.025, 1), immMat);
  addOutlineShell(m, 0x38f2ff, 1.32);
  const ang = (i / 14) * Math.PI * 2;
  m.userData = {
    ang,
    dist: 0.85 + hash(i * 5.7) * 0.45,
    xOff: (hash(i * 7.1) - 0.5) * 0.65,
    speed: 0.8 + hash(i * 2.3) * 0.9,
  };
  immuneGroup.add(m);
  immuneCells.push(m);
}
armRig.add(immuneGroup);

// New bone osteoblast cells + golden mineral calcium crystals
const mineralGroup = new THREE.Group();
const minMat = new THREE.MeshStandardMaterial({
  color: 0xffe07d, emissive: 0xc97b0a, emissiveIntensity: 0.55, roughness: 0.25, metalness: 0.35,
});
const minerals = [];
for (let i = 0; i < 42; i++) {
  const m = new THREE.Mesh(new THREE.OctahedronGeometry(0.032 + hash(i * 2.7) * 0.024, 0), minMat);
  const ang = hash(i * 6.3) * Math.PI * 2;
  const r = 0.26 + hash(i * 4.5) * 0.24;
  m.userData = { ang, r, xTarget: (hash(i * 11.3) - 0.5) * 0.85, speed: 0.5 + hash(i * 3.9) * 0.8, delay: hash(i * 1.7) * 0.45 };
  mineralGroup.add(m);
  minerals.push(m);
}
armRig.add(mineralGroup);

// Subtle dust motes floating in studio space
const dustGeo = new THREE.BufferGeometry();
const dustPos = new Float32Array(120 * 3);
for (let i = 0; i < 120; i++) {
  dustPos[i * 3] = (hash(i * 3.1) - 0.5) * 10;
  dustPos[i * 3 + 1] = (hash(i * 7.1) - 0.5) * 8;
  dustPos[i * 3 + 2] = (hash(i * 5.1) - 0.5) * 8 - 1;
}
dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
const dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({ color: 0x8ad8ff, size: 0.035, transparent: true, opacity: 0.35 }));
scene.add(dust);

// Helpers
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const invLerp = (a, b, v) => clamp((v - a) / Math.max(b - a, 1e-4));
const smooth = x => x * x * (3 - 2 * x);
const easeOut = x => 1 - Math.pow(1 - x, 3);
const lerp = (a, b, t) => a + (b - a) * t;

const capEl = document.getElementById('cap');
const badgeEl = document.getElementById('stageBadge');
const barWrap = document.getElementById('weekBarWrap');
const barFill = document.getElementById('weekBar');

let TIMING = {
  duration: 31.0,
  segments: [
    { start: 0, end: 5 }, { start: 5, end: 10 }, { start: 10, end: 15 },
    { start: 15, end: 21 }, { start: 21, end: 26 }, { start: 26, end: 30.3 },
  ],
  captions: [],
};

function segU(idx, t) {
  const s = TIMING.segments[idx];
  return invLerp(s.start, s.end, t);
}

// ---------- Main Pure Render Function (Rule #1: pure function of t) ----------
window.initEpisode = (timing) => {
  TIMING = timing;
  window.DURATION = timing.duration;
  window.renderAt(0);
};

window.renderAt = (t) => {
  const u0 = segU(0, t); // break + doctor align + cast wrap start
  const u1 = segU(1, t); // cast still + X-ray window opens + whip zoom in
  const u2 = segU(2, t); // blood pools + clots + immune cells clear damaged tissue
  const u3 = segU(3, t); // collagen + cartilage bridge the gap
  const u4 = segU(4, t); // new bone cells + minerals turn soft bridge into solid bone
  const u5 = segU(5, t); // fused together + cast removed + payoff hold

  // 1. Bone fracture snap -> alignment -> solid fusion
  const snapP = easeOut(invLerp(0.05, 0.22, u0));
  const alignP = smooth(invLerp(0.32, 0.62, u0));
  const gapOffset = snapP * 0.26 * (1 - alignP) + (1 - alignP) * 0.0 + (u2 < 1 ? 0.055 * (1 - smooth(u3)) : 0);
  const tilt = snapP * 0.19 * (1 - alignP);

  leftBone.position.set(-gapOffset, -tilt * 0.42, 0);
  leftBone.rotation.set(0, 0, tilt);
  rightBone.position.set(gapOffset, tilt * 0.42, 0);
  rightBone.rotation.set(0, 0, -tilt);

  // Red fracture stress glow on snap
  const flash = Math.sin(clamp(invLerp(0.04, 0.34, u0)) * Math.PI) * (1 - alignP);
  leftBone.userData.rimMat.opacity = flash * 0.95;
  rightBone.userData.rimMat.opacity = flash * 0.95;
  grade.uniforms.uRedFlash.value = flash * 0.42;

  // 2. Doctor gloved hands slide in to align the broken bone
  const handIn = smooth(invLerp(0.24, 0.44, u0));
  const handOut = smooth(invLerp(0.60, 0.78, u0));
  const handVis = handIn > 0.01 && handOut < 0.99;
  handL.visible = handR.visible = handVis;
  if (handVis) {
    const pushY = (1 - handIn + handOut) * 1.65;
    handL.position.set(-0.95 + alignP * 0.12, pushY, 0.05);
    handR.position.set(0.95 - alignP * 0.12, -pushY * 0.85, 0.05);
    handR.rotation.z = Math.PI;
  }

  // 3. Plaster cast wrap (u0 0.65..1 -> u1 0..0.32), cleanly vanish for macro, split lift-off (u5)
  const wrapP = invLerp(0.66, 1.0, u0) * 0.65 + invLerp(0.0, 0.32, u1) * 0.35;
  const castRemoveP = smooth(invLerp(0.20, 0.72, u5));
  const castFadeOut = smooth(invLerp(0.32, 0.62, u1)) * (1 - smooth(invLerp(0.0, 0.22, u5)));
  const castOpacity = clamp((1 - castFadeOut) * (1 - invLerp(0.55, 0.98, castRemoveP)));

  plasterCast.userData.bands.forEach((b, i) => {
    const threshold = i / plasterCast.userData.bands.length;
    b.visible = wrapP > threshold && wrapP < 0.98 && castFadeOut < 0.05 && castRemoveP < 0.05;
  });
  const solidCastOn = (wrapP >= 0.95 || u1 > 0.25) && castOpacity > 0.02;
  plasterCast.userData.upper.visible = solidCastOn;
  plasterCast.userData.lower.visible = solidCastOn;
  if (solidCastOn) {
    plasterCast.userData.upper.traverse(o => {
      if (o.isMesh) o.material.opacity = castOpacity;
    });
    plasterCast.userData.lower.traverse(o => {
      if (o.isMesh) o.material.opacity = castOpacity;
    });
  }
  plasterCast.userData.upper.position.set(0, castRemoveP * 2.8, castRemoveP * 0.45);
  plasterCast.userData.upper.rotation.x = castRemoveP * 0.32;
  plasterCast.userData.lower.position.set(0, -castRemoveP * 2.8, -castRemoveP * 0.35);
  plasterCast.userData.lower.rotation.x = -castRemoveP * 0.32;

  // 4. Translucent X-ray arm sleeve + glowing cutaway window
  const windowOpen = smooth(invLerp(0.32, 0.85, u1)) * (1 - smooth(invLerp(0.35, 0.85, u5)));
  const xrayAmt = lerp(0.88, 0.32, smooth(invLerp(0.50, 0.95, u5)));
  xraySleeve.material.uniforms.uXray.value = xrayAmt;
  xraySleeve.material.uniforms.uWindowOpen.value = windowOpen;
  xraySleeve.material.uniforms.uOpacity.value = lerp(0.45, 0.56, smooth(invLerp(0.50, 0.95, u5)));

  // 5. Blood pooling & clotting inside fracture gap (Beat 2)
  const bloodIn = smooth(invLerp(0.0, 0.35, u2));
  const bloodOut = smooth(invLerp(0.25, 0.95, u3));
  const bloodAmt = bloodIn * (1 - bloodOut * 0.85);
  bloodGroup.visible = bloodAmt > 0.01;
  if (bloodGroup.visible) {
    const clotDark = smooth(invLerp(0.25, 0.65, u2));
    bloodDrops.forEach((d, i) => {
      const p = d.userData;
      const spread = bloodIn * (1 - 0.15 * Math.sin(t * 3.0 + p.seed));
      d.position.set(p.tx * spread, p.ty * spread, p.tz * spread);
      d.scale.setScalar(bloodAmt * (0.85 + 0.18 * Math.sin(t * 4.2 + p.seed)));
      d.material.color.setHex(0x990810).lerp(new THREE.Color(0x4b050b), clotDark);
    });
  }

  // 6. Damaged bone fragments cleared out by glowing cyan immune cells
  const clearP = smooth(invLerp(0.45, 0.98, u2));
  const debrisVis = u2 > 0.05 && clearP < 0.99;
  debrisGroup.visible = debrisVis;
  if (debrisVis) {
    debris.forEach((d, i) => {
      const p = d.userData;
      const k = clamp(1 - clearP * (1.1 + hash(i) * 0.3));
      d.scale.setScalar(k);
      d.position.set(p.x, p.y + (1 - k) * 0.25, p.z);
      d.rotation.set(t * 0.8 + p.rot, t * 1.1, 0);
    });
  }

  const immIn = smooth(invLerp(0.30, 0.58, u2));
  const immOut = smooth(invLerp(0.05, 0.45, u3));
  const immAmt = immIn * (1 - immOut);
  immuneGroup.visible = immAmt > 0.01;
  if (immuneGroup.visible) {
    immuneCells.forEach((c) => {
      const p = c.userData;
      const ang = p.ang + t * p.speed;
      const rad = lerp(p.dist, 0.26, immIn) + 0.05 * Math.sin(t * 3.5 + p.ang);
      c.position.set(p.xOff * (1 - 0.55 * immIn), Math.cos(ang) * rad, Math.sin(ang) * rad);
      c.scale.setScalar(immAmt * (0.9 + 0.18 * Math.sin(t * 5.0 + p.ang)));
    });
  }

  // 7. Collagen strands & soft blue cartilage bridge -> solid bone sweep (Beats 3 & 4)
  const colIn = smooth(invLerp(0.05, 0.55, u3));
  const colOut = smooth(invLerp(0.35, 0.95, u4));
  callusObj.collagenGroup.visible = colIn > 0.01 && colOut < 0.99;
  if (callusObj.collagenGroup.visible) {
    const s = lerp(0.1, 1.0, colIn);
    callusObj.collagenGroup.scale.set(s, 1, 1);
    callusObj.collagenGroup.children.forEach(m => {
      m.material.opacity = (1 - colOut) * colIn * 0.92;
    });
  }

  const cartIn = smooth(invLerp(0.30, 0.92, u3));
  const minSweep = smooth(invLerp(0.08, 0.92, u4));
  const settle = smooth(invLerp(0.10, 0.65, u5));
  callusObj.callus.visible = cartIn > 0.01;
  if (callusObj.callus.visible) {
    callusObj.callusMat.uniforms.uAlpha.value = cartIn * (1 - settle * 0.58);
    callusObj.callusMat.uniforms.uMineralize.value = minSweep;
    const swell = lerp(0.88, 1.02, cartIn) * lerp(1.0, 0.72, settle);
    callusObj.callus.scale.set(lerp(0.85, 1.08, cartIn), swell, swell);
  }

  // 8. Golden osteoblast mineral crystals rushing in (Beat 4)
  const minIn = smooth(invLerp(0.02, 0.30, u4));
  const minOut = smooth(invLerp(0.75, 1.0, u4));
  const minAmt = minIn * (1 - minOut);
  mineralGroup.visible = minAmt > 0.01;
  if (mineralGroup.visible) {
    minerals.forEach((m) => {
      const p = m.userData;
      const lp = clamp(invLerp(p.delay, 1.0, u4));
      const ang = p.ang + t * p.speed * 1.4;
      const rad = lerp(p.r + 0.55, 0.28, smooth(lp));
      m.position.set(p.xTarget, Math.cos(ang) * rad, Math.sin(ang) * rad);
      m.rotation.set(t * 2.5, t * 1.8, 0);
      m.scale.setScalar(minAmt * (0.7 + 0.5 * Math.sin(lp * Math.PI)));
    });
  }

  // 9. Week 6 healed payoff aura glow
  const healGlow = Math.sin(smooth(invLerp(0.45, 0.92, u5)) * Math.PI * 0.9);
  healedRingMat.opacity = healGlow * 0.32;
  healedRing.scale.set(lerp(0.6, 1.15, invLerp(0.45, 0.92, u5)), lerp(0.92, 1.18, invLerp(0.45, 0.92, u5)), lerp(0.92, 1.18, invLerp(0.45, 0.92, u5)));

  // Gentle ambient rotation & dust drift
  armRig.rotation.y = Math.sin(t * 0.28) * 0.06;
  dust.rotation.y = t * 0.03;

  // ---------- Continuous ZERO-Hard-Cut Zack D Camera Choreography ----------
  // Impact shake on initial fracture snap
  const shakeEnv = Math.exp(-Math.max(0, t - TIMING.segments[0].start - 0.30) * 8.5) * (t > 0.28 ? 1 : 0);
  const shakeX = Math.sin(t * 74.0) * 0.08 * shakeEnv;
  const shakeY = Math.cos(t * 63.0) * 0.06 * shakeEnv;

  let camPos, lookAt, fov = 34;
  if (t < TIMING.segments[1].start) {
    // Beat 0: Wide forearm 3/4 -> punch-in impact -> smooth align drift
    camPos = new THREE.Vector3(lerp(-1.2, -0.35, smooth(u0)), lerp(0.55, 0.85, smooth(u0)), lerp(6.8, 5.4, smooth(u0)));
    lookAt = new THREE.Vector3(0, 0, 0);
  } else if (t < TIMING.segments[2].start) {
    // Beat 1: Whip-zoom smoothly through X-ray cutaway window straight into fracture gap!
    const k = smooth(u1);
    camPos = new THREE.Vector3(lerp(-0.35, 0.25, k), lerp(0.85, 0.32, k), lerp(5.4, 2.35, k));
    lookAt = new THREE.Vector3(0, lerp(0, 0.02, k), 0);
    fov = lerp(34, 38, k);
  } else if (t < TIMING.segments[3].start) {
    // Beat 2: Macro orbit right across glowing blood clot & cyan immune cells
    const ang = lerp(0.18, -0.58, smooth(u2));
    const dist = lerp(2.35, 2.05, smooth(u2));
    camPos = new THREE.Vector3(Math.sin(ang) * dist, 0.28 + 0.14 * Math.sin(u2 * Math.PI), Math.cos(ang) * dist);
    lookAt = new THREE.Vector3(0, 0.02, 0);
    fov = 38;
  } else if (t < TIMING.segments[4].start) {
    // Beat 3: Smooth horizontal tracking glide along collagen/cartilage bridge
    camPos = new THREE.Vector3(lerp(-1.15, 0.85, smooth(u3)), lerp(0.35, 0.55, smooth(u3)), lerp(2.15, 2.45, smooth(u3)));
    lookAt = new THREE.Vector3(lerp(-0.15, 0.12, smooth(u3)), 0, 0);
    fov = 36;
  } else if (t < TIMING.segments[5].start) {
    // Beat 4: Rising helical sweep watching soft bridge turn solid left-to-right
    const ang = lerp(0.55, -0.42, smooth(u4));
    const dist = lerp(2.45, 2.95, smooth(u4));
    camPos = new THREE.Vector3(Math.sin(ang) * dist, lerp(0.45, 1.05, smooth(u4)), Math.cos(ang) * dist);
    lookAt = new THREE.Vector3(0, 0.0, 0);
    fov = 35;
  } else {
    // Beat 5: Heroic pull-back as cast splits & lifts off -> steady locked finale
    const k = smooth(invLerp(0.0, 0.72, u5));
    camPos = new THREE.Vector3(lerp(-1.2, 0.15, k), lerp(1.05, 0.65, k), lerp(2.95, 6.4, k));
    lookAt = new THREE.Vector3(0, 0, 0);
    fov = lerp(35, 34, k);
  }

  camera.fov = fov;
  camera.position.set(camPos.x + shakeX, camPos.y + shakeY, camPos.z);
  camera.lookAt(lookAt);
  camera.updateProjectionMatrix();

  // Dynamic bloom intensity (crisp, never washes out ivory bone)
  bloom.strength = 0.20 + immAmt * 0.14 + minAmt * 0.10 + healGlow * 0.12;
  grade.uniforms.uTime.value = t;

  // Stage badge & progress bar (upper third, non-intrusive)
  const showBadge = t >= TIMING.segments[1].start && t < TIMING.duration - 0.5;
  badgeEl.style.opacity = showBadge ? '1' : '0';
  barWrap.style.opacity = showBadge ? '1' : '0';
  const progressPct = clamp(invLerp(TIMING.segments[1].start, TIMING.segments[5].end - 0.4, t)) * 100;
  barFill.style.width = `${progressPct.toFixed(1)}%`;
  if (t < TIMING.segments[2].start) badgeEl.textContent = 'DAY 1  ·  STABILIZED';
  else if (t < TIMING.segments[3].start) badgeEl.textContent = 'WEEK 1  ·  BLOOD CLOT';
  else if (t < TIMING.segments[4].start) badgeEl.textContent = 'WEEK 2–3  ·  CARTILAGE';
  else if (t < TIMING.segments[5].start) badgeEl.textContent = 'WEEK 4–5  ·  MINERALIZING';
  else badgeEl.textContent = 'WEEK 6+  ·  HEALED';

  // Exact lower-third Zack D captions (last 0.5s kept caption-free)
  if (t >= TIMING.segments[5].end - 0.05) {
    capEl.textContent = '';
  } else {
    const active = TIMING.captions.find(c => t >= c[0] && t < c[2]);
    capEl.textContent = active ? active[1] : '';
  }

  composer.render();
};

// Render initial frame immediately when loaded
window.renderAt(0);
