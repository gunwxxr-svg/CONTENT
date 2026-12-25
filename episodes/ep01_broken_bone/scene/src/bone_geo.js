import * as THREE from 'three';

// Deterministic PRNG (pure function of time/index — rule #1!)
export function hash(n) {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
  return x - Math.floor(x);
}

// Canvas texture: organic cortical bone grain + subtle pores
export function makeBoneTexture() {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 512;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#ebe1cc';
  ctx.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 420; i++) {
    const x = hash(i * 3.1) * 512;
    const y = hash(i * 7.3) * 512;
    const h = 18 + hash(i * 2.7) * 80;
    ctx.strokeStyle = i % 2 === 0 ? 'rgba(182,162,130,0.16)' : 'rgba(255,250,238,0.22)';
    ctx.lineWidth = 1 + hash(i * 5.9) * 2.5;
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + (hash(i) - 0.5) * 6, y + h); ctx.stroke();
  }
  for (let i = 0; i < 160; i++) {
    const x = hash(i * 11.1) * 512;
    const y = hash(i * 13.7) * 512;
    ctx.fillStyle = 'rgba(160,138,108,0.14)';
    ctx.beginPath(); ctx.arc(x, y, 0.8 + hash(i * 4.1) * 2.1, 0, Math.PI * 2); ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Canvas texture: bumpy white fiberglass/plaster medical cast weave
export function makeCastTexture() {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 512;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#eef2f5';
  ctx.fillRect(0, 0, 512, 512);
  for (let y = 0; y < 512; y += 8) {
    ctx.fillStyle = y % 16 === 0 ? 'rgba(210,218,226,0.45)' : 'rgba(255,255,255,0.4)';
    ctx.fillRect(0, y, 512, 4);
  }
  for (let x = 0; x < 512; x += 8) {
    ctx.fillStyle = 'rgba(195,205,216,0.22)';
    ctx.fillRect(x, 0, 3, 512);
  }
  for (let i = 0; i < 600; i++) {
    const x = hash(i * 1.9) * 512, y = hash(i * 4.7) * 512;
    ctx.fillStyle = 'rgba(170,182,195,0.14)';
    ctx.fillRect(x, y, 3, 3);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 3);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Inverted-hull neon outline helper (signature Zack D WA0009 callout!)
export function addOutlineShell(mesh, color = 0x38f2ff, scale = 1.24) {
  const mat = new THREE.MeshBasicMaterial({
    color, side: THREE.BackSide, transparent: true, opacity: 0.85, depthWrite: false,
  });
  const shell = new THREE.Mesh(mesh.geometry, mat);
  shell.scale.setScalar(scale);
  mesh.add(shell);
  return shell;
}

// Sculpted cortical bone half (oriented along X axis; fracture face at x = 0)
export function makeBoneHalf(side /* -1 left, +1 right */, boneMat, marrowMat) {
  const g = new THREE.Group();
  const len = 2.65;
  const pts = [];
  const segs = 28;
  for (let i = 0; i <= segs; i++) {
    const u = i / segs; // 0 = fracture face, 1 = outer flared joint knob
    const y = u * len;
    // Narrow mid-shaft tapering gently toward flared joint epiphysis
    let r = 0.255;
    if (u < 0.25) r = 0.255 + 0.015 * Math.sin(u * Math.PI * 2);
    else if (u < 0.72) r = 0.255 + 0.04 * ((u - 0.25) / 0.47);
    else {
      const k = (u - 0.72) / 0.28;
      r = 0.295 + 0.165 * Math.sin(k * Math.PI * 0.82);
    }
    pts.push(new THREE.Vector2(Math.max(0.02, r), y));
  }
  const geo = new THREE.LatheGeometry(pts, 32);
  // Subtle organic bump + jagged fracture edge at y≈0
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const angle = Math.atan2(z, x);
    if (y < 0.08) {
      // Interlocking diagonal jagged crack matching the opposite half
      const tooth = Math.sin(angle * 3.0) * 0.065 + Math.cos(angle * 5.0 + 0.5) * 0.032;
      y += tooth;
    } else if (y > len * 0.75) {
      // Double condyle bump on joint end
      const bump = 1.0 + 0.14 * Math.abs(Math.cos(angle));
      x *= bump; z *= 0.86;
    } else {
      const n = 1.0 + 0.028 * Math.sin(y * 5.0 + angle * 2.0);
      x *= n; z *= n;
    }
    pos.setXYZ(i, x, y, z);
  }
  geo.computeVertexNormals();
  // Rotate so length goes along +X (right) or -X (left)
  geo.rotateZ(side > 0 ? -Math.PI / 2 : Math.PI / 2);

  const bone = new THREE.Mesh(geo, boneMat);
  bone.castShadow = true; bone.receiveShadow = true;
  g.add(bone);

  // Exposed spongy red marrow cap inside fracture break
  const marrowGeo = new THREE.CylinderGeometry(0.185, 0.175, 0.09, 24);
  marrowGeo.rotateZ(Math.PI / 2);
  const marrow = new THREE.Mesh(marrowGeo, marrowMat);
  marrow.position.x = side * 0.045;
  g.add(marrow);

  // Glowing cortical fracture rim (subtle bright red/orange stress line during snap)
  const rimGeo = new THREE.TorusGeometry(0.245, 0.022, 12, 32);
  rimGeo.rotateY(Math.PI / 2);
  const rimMat = new THREE.MeshBasicMaterial({
    color: 0xff3b3b, transparent: true, opacity: 0.0,
  });
  const rim = new THREE.Mesh(rimGeo, rimMat);
  rim.position.x = side * 0.012;
  g.add(rim);

  g.userData = { bone, marrow, rim, rimMat };
  return g;
}

// Secondary forearm bone (ulna) behind/below for anatomical credibility
export function makeUlna(boneMat) {
  const geo = new THREE.CylinderGeometry(0.115, 0.145, 5.1, 20);
  geo.rotateZ(Math.PI / 2);
  const mat = boneMat.clone();
  mat.transparent = true;
  mat.opacity = 0.55;
  const ulna = new THREE.Mesh(geo, mat);
  ulna.position.set(0, -0.44, -0.18);
  ulna.rotation.z = 0.03;
  return ulna;
}

// Translucent Fresnel X-ray skin sleeve (Zack D WA0006 style medical cutaway!)
export function makeXrayArmSleeve() {
  const pts = [];
  for (let i = 0; i <= 30; i++) {
    const u = i / 30;
    const y = (u - 0.5) * 5.8;
    const r = 0.72 + 0.18 * (1 - u) + 0.06 * Math.sin(u * Math.PI * 1.4);
    pts.push(new THREE.Vector2(r, y));
  }
  const geo = new THREE.LatheGeometry(pts, 40);
  geo.rotateZ(-Math.PI / 2);
  geo.scale(1.0, 0.94, 0.88);

  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.FrontSide,
    uniforms: {
      uColor: { value: new THREE.Color(0x7fd8ff) },
      uSkin: { value: new THREE.Color(0xf0bfa0) },
      uXray: { value: 0.75 },     // 0 = healthy skin, 1 = glowing cyan X-ray
      uOpacity: { value: 0.42 },
      uWindowOpen: { value: 0.0 }, // opens glowing cutaway window centered around x=0
    },
    vertexShader: `
      varying vec3 vNorm; varying vec3 vView; varying vec3 vLocal;
      void main() {
        vLocal = position;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vNorm = normalize(normalMatrix * normal);
        vView = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `
      uniform vec3 uColor, uSkin;
      uniform float uXray, uOpacity, uWindowOpen;
      varying vec3 vNorm; varying vec3 vView; varying vec3 vLocal;
      void main() {
        float fres = pow(1.0 - max(dot(vNorm, vView), 0.0), 2.1);
        vec3 col = mix(uSkin, uColor * (0.65 + 1.35 * fres), uXray);
        float alpha = mix(uOpacity, uOpacity * (0.32 + 1.45 * fres), uXray);
        // Smooth cutaway viewing window right over the fracture gap
        if (uWindowOpen > 0.01) {
          float dist = length(vec2(vLocal.x * 0.82, vLocal.y * 1.1));
          float cutR = 0.05 + uWindowOpen * 1.18;
          if (vLocal.z > -0.1) {
            float edge = smoothstep(cutR - 0.14, cutR + 0.08, dist);
            float rimGlow = exp(-pow((dist - cutR) * 9.0, 2.0)) * uWindowOpen;
            col += vec3(0.28, 0.92, 1.0) * rimGlow * 1.4;
            alpha = mix(alpha * edge + rimGlow * 0.65, alpha, step(vLocal.z, -0.1));
          }
        }
        gl_FragColor = vec4(col, clamp(alpha, 0.0, 0.92));
      }`,
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.renderOrder = 5;
  return mesh;
}

// Plaster medical cast: spiral wrap bands + split upper/lower shells for clean removal
export function makePlasterCast(castTex) {
  const g = new THREE.Group();
  const baseMatProps = {
    map: castTex, color: 0xf4f7fa, roughness: 0.90, metalness: 0.0,
    bumpMap: castTex, bumpScale: 0.032,
    transparent: true, opacity: 1.0,
  };

  // Two split halves (upper = +Y, lower = -Y) for clean Week 6 saw-cut & lift-off!
  const mkHalf = (isUpper) => {
    const thetaStart = isUpper ? Math.PI / 2 : -Math.PI / 2;
    const hg = new THREE.Group();
    const outerMat = new THREE.MeshStandardMaterial({ ...baseMatProps, side: THREE.DoubleSide });
    const outer = new THREE.Mesh(
      new THREE.CylinderGeometry(0.96, 0.90, 3.6, 36, 1, true, thetaStart, Math.PI)
        .rotateZ(-Math.PI / 2),
      outerMat
    );
    outer.castShadow = true; outer.receiveShadow = true;
    hg.add(outer);

    // Subtle wrapped ridge rings matching each half-shell
    for (let i = -3; i <= 3; i++) {
      const ringGeo = new THREE.TorusGeometry(0.935 - i * 0.008, 0.036, 8, 28, Math.PI);
      if (!isUpper) ringGeo.rotateZ(Math.PI);
      ringGeo.rotateY(Math.PI / 2);
      const ring = new THREE.Mesh(ringGeo, new THREE.MeshStandardMaterial({ ...baseMatProps }));
      ring.position.x = i * 0.48;
      hg.add(ring);
    }
    return hg;
  };

  const upper = mkHalf(true);
  const lower = mkHalf(false);
  g.add(upper, lower);

  // Spiral wrap ribbons used during initial cast wrap animation
  const bands = [];
  for (let i = 0; i < 12; i++) {
    const x = -1.65 + (i / 11) * 3.3;
    const r = 0.93 - (i / 11) * 0.05;
    const b = new THREE.Mesh(
      new THREE.TorusGeometry(r, 0.125, 10, 32).rotateY(Math.PI / 2),
      new THREE.MeshStandardMaterial({ ...baseMatProps })
    );
    b.position.x = x;
    b.scale.set(1, 0.95, 0.9);
    b.visible = false;
    g.add(b);
    bands.push(b);
  }

  g.userData = { upper, lower, bands };
  return g;
}

// Smooth rounded blue surgical-gloved doctor hands that align the fracture
export function makeGlovedHand(side /* -1 left, +1 right */) {
  const g = new THREE.Group();
  const gloveMat = new THREE.MeshStandardMaterial({
    color: 0x2692df, roughness: 0.34, metalness: 0.04,
  });
  // Smooth rounded palm (no boxy corners!)
  const palm = new THREE.Mesh(new THREE.SphereGeometry(0.32, 18, 14), gloveMat);
  palm.scale.set(1.0, 1.05, 0.55);
  palm.position.set(0, 0.08, 0.88);
  const cuff = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 0.35, 8, 14), gloveMat);
  cuff.position.set(0, -0.35, 0.88);
  g.add(palm, cuff);

  for (let i = 0; i < 4; i++) {
    const finger = new THREE.Mesh(new THREE.CapsuleGeometry(0.068, 0.36, 6, 10), gloveMat);
    finger.rotation.x = Math.PI / 2 + 0.35;
    finger.position.set(-0.18 + i * 0.12, 0.36, 0.66);
    g.add(finger);
  }
  const thumb = new THREE.Mesh(new THREE.CapsuleGeometry(0.072, 0.28, 6, 10), gloveMat);
  thumb.rotation.set(0.42, 0, side * -0.75);
  thumb.position.set(side * -0.31, -0.02, 0.72);
  g.add(thumb);
  return g;
}

// Build complete collagen fibrous mesh + cartilage callus collar
export function makeCallusAndCollagen() {
  const g = new THREE.Group();

  // Fibrous golden collagen strands bridging x = -0.38 to +0.38
  const collagenGroup = new THREE.Group();
  const colMat = new THREE.MeshStandardMaterial({
    color: 0xffd078, emissive: 0x8f5510, emissiveIntensity: 0.35,
    roughness: 0.45, transparent: true, opacity: 0.9,
  });
  for (let i = 0; i < 26; i++) {
    const a1 = (i / 26) * Math.PI * 2;
    const a2 = a1 + (hash(i * 5.1) - 0.5) * 0.65;
    const r = 0.22 + hash(i * 2.3) * 0.095;
    const midR = r + 0.05 + hash(i * 7.7) * 0.06;
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-0.36, Math.cos(a1) * r, Math.sin(a1) * r),
      new THREE.Vector3(-0.08, Math.cos((a1 + a2) * 0.5) * midR, Math.sin((a1 + a2) * 0.5) * midR),
      new THREE.Vector3(0.36, Math.cos(a2) * r, Math.sin(a2) * r),
    ]);
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 14, 0.014, 6, false), colMat.clone());
    collagenGroup.add(tube);
  }
  g.add(collagenGroup);

  // Translucent cartilage soft callus -> sweeps into solid ivory bone via shader!
  const callusGeo = new THREE.SphereGeometry(0.42, 36, 24);
  callusGeo.scale(1.55, 0.88, 0.88);
  const callusMat = new THREE.ShaderMaterial({
    transparent: true,
    uniforms: {
      uCartilage: { value: new THREE.Color(0x88dcff) },
      uSolidBone: { value: new THREE.Color(0xefe4ce) },
      uMineralize: { value: 0.0 }, // 0 = soft blue cartilage, 1 = solid cortical bone
      uAlpha: { value: 0.0 },
    },
    vertexShader: `
      varying vec3 vLocal; varying vec3 vNorm; varying vec3 vView;
      void main() {
        vLocal = position;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vNorm = normalize(normalMatrix * normal);
        vView = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: `
      uniform vec3 uCartilage, uSolidBone;
      uniform float uMineralize, uAlpha;
      varying vec3 vLocal; varying vec3 vNorm; varying vec3 vView;
      void main() {
        float fres = pow(1.0 - max(dot(vNorm, vView), 0.0), 1.8);
        float ndl = max(dot(vNorm, normalize(vec3(-0.5, 0.8, 0.6))), 0.0);
        // Sweep mineralization cleanly left-to-right across the callus bridge!
        float sweepEdge = mix(-0.85, 0.90, uMineralize);
        float isSolid = smoothstep(sweepEdge + 0.14, sweepEdge - 0.10, vLocal.x);
        float bandGlow = exp(-pow((vLocal.x - sweepEdge) * 9.0, 2.0)) * step(0.02, uMineralize) * step(uMineralize, 0.98);
        vec3 softCol = uCartilage * (0.55 + 0.55 * ndl + 0.75 * fres);
        vec3 hardCol = uSolidBone * (0.48 + 0.62 * ndl) + vec3(0.08, 0.06, 0.03) * fres;
        vec3 col = mix(softCol, hardCol, isSolid) + vec3(1.0, 0.84, 0.35) * bandGlow * 1.4;
        float a = mix(uAlpha * (0.58 + 0.38 * fres), min(1.0, uAlpha * 1.35), isSolid);
        gl_FragColor = vec4(col, clamp(a, 0.0, 1.0));
      }`,
  });
  const callus = new THREE.Mesh(callusGeo, callusMat);
  g.add(callus);

  return { group: g, collagenGroup, callus, callusMat };
}
