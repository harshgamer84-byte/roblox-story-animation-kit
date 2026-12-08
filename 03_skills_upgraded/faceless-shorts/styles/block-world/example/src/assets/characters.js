// Riggable Blocky R6/R15 Roblox-Inspired 3D Character System
// 16 Procedural Facial Expressions + 10 Ready-Made Archetypes + 14 Procedural Animations + Attachment Anchors
import * as THREE from 'three';
import { MATERIALS } from './materials.js';

const HAS_DOM = typeof document !== 'undefined' && typeof document.createElement === 'function';
const D = THREE.MathUtils.degToRad;

/** Generate expressive 2D Canvas face decal texture (16 emotions + blink + talking mouth) */
export function makeFaceTexture(emotion = 'neutral', opts = {}) {
  if (!HAS_DOM) return null;
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 256;
  const g = c.getContext('2d');
  const skin = opts.skin || '#F2C97D';
  const eyeCol = opts.eyeColor || '#151820';
  const blink = opts.blink || 0;
  const mouthOpen = opts.mouthOpen || 0;

  g.fillStyle = skin;
  g.fillRect(0, 0, 256, 256);

  // Subtle cheek blush for friendly/scared/crying
  if (['happy', 'smile', 'crying', 'wink'].includes(emotion)) {
    g.fillStyle = 'rgba(255,110,120,0.22)';
    g.beginPath(); g.ellipse(58, 152, 22, 12, 0, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.ellipse(198, 152, 22, 12, 0, 0, Math.PI * 2); g.fill();
  }

  // Eyes
  const drawEye = (x, y, side) => {
    if (blink > 0.75 || (emotion === 'wink' && side > 0)) {
      g.strokeStyle = eyeCol; g.lineWidth = 10; g.lineCap = 'round';
      g.beginPath(); g.moveTo(x - 20, y); g.quadraticCurveTo(x, y + 10, x + 20, y); g.stroke();
      return;
    }
    if (emotion === 'glowingEyes') {
      const gc = opts.glowColor || '#00F5FF';
      g.fillStyle = gc; g.shadowColor = gc; g.shadowBlur = 24;
      g.beginPath(); g.ellipse(x, y, 22, 15, 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#FFFFFF';
      g.beginPath(); g.ellipse(x, y, 10, 7, 0, 0, Math.PI * 2); g.fill();
      g.shadowBlur = 0;
      return;
    }
    if (emotion === 'dizzy') {
      g.strokeStyle = eyeCol; g.lineWidth = 8; g.lineCap = 'round';
      g.beginPath();
      g.moveTo(x - 16, y - 16); g.lineTo(x + 16, y + 16);
      g.moveTo(x + 16, y - 16); g.lineTo(x - 16, y + 16);
      g.stroke();
      return;
    }
    const rY = ['shocked', 'scared'].includes(emotion) ? 24 : 18 * (1 - blink * 0.7);
    const rX = ['shocked', 'scared'].includes(emotion) ? 18 : 13;
    if (['shocked', 'scared', 'angry', 'furious'].includes(emotion)) {
      g.fillStyle = '#FFFFFF';
      g.beginPath(); g.ellipse(x, y, rX + 4, rY + 3, 0, 0, Math.PI * 2); g.fill();
      g.strokeStyle = eyeCol; g.lineWidth = 4; g.stroke();
      g.fillStyle = eyeCol;
      g.beginPath(); g.arc(x, y, ['shocked', 'scared'].includes(emotion) ? 6 : 9, 0, Math.PI * 2); g.fill();
    } else {
      g.fillStyle = eyeCol;
      g.beginPath(); g.ellipse(x, y, rX, rY, 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#FFFFFF';
      g.beginPath(); g.arc(x - 4, y - 5, 4.5, 0, Math.PI * 2); g.fill();
    }
    if (emotion === 'crying') {
      g.fillStyle = '#60C5FF';
      g.fillRect(x - 8, y + 18, 16, 44);
    }
  };

  drawEye(84, 108, -1);
  drawEye(172, 108, 1);

  // Eyebrows
  g.strokeStyle = opts.browColor || '#1F1B18';
  g.lineWidth = 10;
  g.lineCap = 'round';
  const brow = (x0, y0, x1, y1) => { g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); };
  if (['angry', 'furious'].includes(emotion)) {
    brow(56, 68, 108, 86); brow(200, 68, 148, 86);
  } else if (emotion === 'determined') {
    brow(58, 76, 106, 84); brow(198, 76, 150, 84);
  } else if (['sad', 'crying', 'scared'].includes(emotion)) {
    brow(58, 86, 106, 70); brow(198, 86, 150, 70);
  } else if (emotion === 'shocked') {
    brow(58, 62, 106, 56); brow(198, 62, 150, 56);
  } else if (emotion === 'suspicious') {
    brow(58, 84, 106, 84); brow(198, 68, 150, 78);
  } else if (emotion === 'smug') {
    brow(58, 80, 106, 74); brow(198, 72, 150, 82);
  } else if (emotion !== 'glowingEyes') {
    brow(62, 74, 104, 74); brow(152, 74, 194, 74);
  }

  // Mouth
  g.strokeStyle = '#181414';
  g.fillStyle = '#2B1115';
  g.lineWidth = 9;
  g.lineCap = 'round';
  if (mouthOpen > 0.15) {
    g.beginPath(); g.ellipse(128, 178, 22 + mouthOpen * 12, 10 + mouthOpen * 18, 0, 0, Math.PI * 2); g.fill();
    g.stroke();
  } else if (emotion === 'happy') {
    g.beginPath(); g.arc(128, 162, 34, 0.12 * Math.PI, 0.88 * Math.PI); g.fill(); g.stroke();
    g.fillStyle = '#FFFFFF'; g.fillRect(102, 164, 52, 10);
  } else if (['smile', 'wink'].includes(emotion)) {
    g.beginPath(); g.arc(128, 158, 30, 0.18 * Math.PI, 0.82 * Math.PI); g.stroke();
  } else if (emotion === 'smug') {
    g.beginPath(); g.moveTo(96, 176); g.quadraticCurveTo(138, 184, 168, 160); g.stroke();
  } else if (['shocked', 'scared'].includes(emotion)) {
    g.beginPath(); g.ellipse(128, 182, 22, 26, 0, 0, Math.PI * 2); g.fill(); g.stroke();
  } else if (emotion === 'furious') {
    g.beginPath(); g.roundRect(92, 164, 72, 32, 10); g.fill(); g.stroke();
    g.fillStyle = '#FFFFFF'; g.fillRect(98, 168, 60, 10);
  } else if (['angry', 'determined'].includes(emotion)) {
    g.beginPath(); g.moveTo(96, 180); g.quadraticCurveTo(128, 168, 160, 180); g.stroke();
  } else if (['sad', 'crying'].includes(emotion)) {
    g.beginPath(); g.arc(128, 200, 26, 1.18 * Math.PI, 1.82 * Math.PI); g.stroke();
  } else if (emotion === 'deadpan' || emotion === 'suspicious') {
    g.beginPath(); g.moveTo(96, 178); g.lineTo(160, 178); g.stroke();
  } else {
    g.beginPath(); g.moveTo(104, 176); g.quadraticCurveTo(128, 184, 152, 176); g.stroke();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export const CHARACTER_PRESETS = {
  hero: { skin: '#F5CD89', shirt: '#2563EB', pants: '#1E293B', shoes: '#F8FAFC', hair: '#3B2314', hairStyle: 'spiky', emotion: 'determined' },
  civilian: { skin: '#F2C97D', shirt: '#10B981', pants: '#334155', shoes: '#E2E8F0', hair: '#5C3A21', hairStyle: 'bob', emotion: 'smile' },
  rival: { skin: '#FAD6B8', shirt: '#DC2626', pants: '#111827', shoes: '#1F2937', hair: '#111827', hairStyle: 'swept', emotion: 'smug', cape: '#991B1B' },
  villainBoss: { skin: '#CBD5E1', shirt: '#18181B', pants: '#09090B', shoes: '#3F3F46', hair: '#4C1D95', hairStyle: 'crown', emotion: 'glowingEyes', glowColor: '#FF2A42', cape: '#4C1D95', armor: '#3B0764', scale: 1.25 },
  sheriff: { skin: '#F5CD89', shirt: '#B45309', pants: '#1E3A5F', shoes: '#451A03', hair: '#451A03', hat: 'cowboy', badge: true, emotion: 'determined' },
  lawyer: { skin: '#EAB68B', shirt: '#111827', pants: '#111827', shoes: '#09090B', hair: '#27272A', hairStyle: 'swept', tie: '#DC2626', emotion: 'smug' },
  knight: { skin: '#F5CD89', shirt: '#64748B', pants: '#334155', shoes: '#475569', armor: '#94A3B8', cape: '#1D4ED8', hat: 'helmet', emotion: 'determined' },
  dragonKin: { skin: '#E2A878', shirt: '#991B1B', pants: '#1C1917', shoes: '#292524', hair: '#7F1D1D', horns: true, wings: '#B91C1C', emotion: 'glowingEyes', glowColor: '#FF9100' },
  giantTitan: { skin: '#7C8591', shirt: '#525963', pants: '#3B414A', shoes: '#2A2F36', armor: '#64748B', emotion: 'glowingEyes', glowColor: '#38BDF8', scale: 4.2 },
  insectMantis: { skin: '#65A30D', shirt: '#365314', pants: '#1A2E05', shoes: '#1A2E05', antennae: true, wings: '#A3E635', emotion: 'glowingEyes', glowColor: '#BEF264', scale: 1.15 },
};

function makeBox(w, h, d, mat, name = '') {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.castShadow = true;
  m.receiveShadow = true;
  if (name) m.name = name;
  return m;
}

/**
 * Articulated Roblox-proportioned R15/R6 hybrid BlockCharacter.
 * Total standard height ≈ 1.54m (feet at y = 0, facing +Z).
 */
export class BlockCharacter {
  constructor(presetOrOpts = 'hero') {
    const base = typeof presetOrOpts === 'string'
      ? (CHARACTER_PRESETS[presetOrOpts] || CHARACTER_PRESETS.hero)
      : { ...CHARACTER_PRESETS.hero, ...presetOrOpts };
    this.opts = base;
    this.group = new THREE.Group();
    this.group.name = `BlockCharacter_${typeof presetOrOpts === 'string' ? presetOrOpts : 'custom'}`;
    this.group.scale.setScalar(base.scale || 1.0);

    const skinM = MATERIALS.smoothPlastic(base.skin, 0.42);
    const shirtM = MATERIALS.smoothPlastic(base.shirt, 0.45);
    const pantsM = MATERIALS.smoothPlastic(base.pants, 0.55);
    const shoeM = MATERIALS.smoothPlastic(base.shoes || '#1E293B', 0.5);
    const armorM = base.armor ? MATERIALS.metal(base.armor, 0.32, 0.72) : null;

    const G = (parent, x, y, z, name) => {
      const g = new THREE.Group();
      g.position.set(x, y, z);
      g.name = name;
      parent.add(g);
      return g;
    };

    // Root pelvis at y = 0.60 (leg total length = 0.60m -> feet rest cleanly at y = 0)
    this.hips = G(this.group, 0, 0.60, 0, 'Hips');
    this.torso = G(this.hips, 0, 0.02, 0, 'Torso');

    // Torso block (0.58 wide x 0.58 tall x 0.30 deep)
    const torsoMesh = makeBox(0.58, 0.58, 0.30, armorM || shirtM, 'TorsoMesh');
    torsoMesh.position.y = 0.29;
    this.torso.add(torsoMesh);

    // Optional Tie / Sheriff Badge / Cape / Wings
    if (base.tie) {
      const tie = makeBox(0.08, 0.34, 0.03, MATERIALS.smoothPlastic(base.tie, 0.4), 'Tie');
      tie.position.set(0, 0.32, 0.16);
      this.torso.add(tie);
    }
    if (base.badge) {
      const star = new THREE.Mesh(new THREE.OctahedronGeometry(0.055, 0), MATERIALS.metal('#FACC15', 0.2, 0.9));
      star.scale.set(1, 1, 0.35);
      star.position.set(0.15, 0.42, 0.165);
      this.torso.add(star);
    }
    if (base.cape) {
      this.cape = G(this.torso, 0, 0.54, -0.16, 'CapePivot');
      const cm = makeBox(0.56, 0.78, 0.035, MATERIALS.smoothPlastic(base.cape, 0.7), 'CapeMesh');
      cm.position.set(0, -0.39, -0.02);
      this.cape.add(cm);
    }
    if (base.wings) {
      this.wings = [];
      const wm = MATERIALS.smoothPlastic(base.wings, 0.45);
      for (const s of [-1, 1]) {
        const wp = G(this.torso, s * 0.18, 0.44, -0.17, `Wing_${s < 0 ? 'L' : 'R'}`);
        const w1 = makeBox(0.62, 0.28, 0.04, wm);
        w1.position.set(s * 0.32, 0.08, -0.04);
        w1.rotation.z = s * 0.22;
        const w2 = makeBox(0.45, 0.20, 0.035, wm);
        w2.position.set(s * 0.68, 0.18, -0.06);
        w2.rotation.z = s * -0.18;
        wp.add(w1, w2);
        this.wings.push(wp);
      }
    }

    this.backAnchor = G(this.torso, 0, 0.35, -0.18, 'BackAnchor');

    // Dedicated Neck Cylinder (zero-clip clearance when head pitches/turns)
    const neckMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.095, 0.10, 12), skinM);
    neckMesh.position.y = 0.61;
    neckMesh.castShadow = true;
    neckMesh.name = 'NeckCylinder';
    this.torso.add(neckMesh);

    // Head (classic blocky bevel cylinder-box hybrid: 0.36 x 0.34 x 0.36, sits cleanly atop neck at y = 0.64)
    this.head = G(this.torso, 0, 0.64, 0, 'Head');
    const faceTex = makeFaceTexture(base.emotion || 'neutral', base);
    this.faceMat = new THREE.MeshStandardMaterial({
      color: faceTex ? '#ffffff' : base.skin,
      map: faceTex,
      roughness: 0.42,
      polygonOffset: true,
      polygonOffsetFactor: -1,
      polygonOffsetUnits: -1,
    });
    const headMats = [skinM, skinM, skinM, skinM, this.faceMat, skinM]; // +Z is index 4
    const headMesh = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.34, 0.36), headMats);
    headMesh.position.y = 0.17;
    headMesh.castShadow = true;
    headMesh.receiveShadow = true;
    headMesh.name = 'HeadMesh';
    this.head.add(headMesh);
    this.headAnchor = G(this.head, 0, 0.35, 0, 'HeadAnchor');

    // Hair / Hat / Horns / Antennae (external open-front shell r > head so zero forehead z-fighting)
    const hairM = MATERIALS.smoothPlastic(base.hair || '#2D1B10', 0.6);
    if (base.hairStyle === 'spiky') {
      const cap = makeBox(0.41, 0.10, 0.40, hairM); cap.position.set(0, 0.345, -0.01); this.head.add(cap);
      for (let i = -1; i <= 1; i++) {
        const sp = new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.18, 4), hairM);
        sp.position.set(i * 0.1, 0.435, 0.04); sp.rotation.x = 0.25; this.head.add(sp);
      }
      const backH = makeBox(0.40, 0.25, 0.09, hairM); backH.position.set(0, 0.21, -0.195); this.head.add(backH);
    } else if (base.hairStyle === 'bob') {
      const cap = makeBox(0.42, 0.12, 0.41, hairM); cap.position.set(0, 0.335, -0.01); this.head.add(cap);
      const backH = makeBox(0.42, 0.33, 0.12, hairM); backH.position.set(0, 0.175, -0.19); this.head.add(backH);
      for (const s of [-1, 1]) {
        const side = makeBox(0.07, 0.26, 0.25, hairM); side.position.set(s * 0.205, 0.18, -0.04); this.head.add(side);
      }
    } else if (base.hairStyle === 'swept') {
      const cap = makeBox(0.41, 0.10, 0.40, hairM); cap.position.set(0, 0.345, -0.01); this.head.add(cap);
      const swoop = makeBox(0.35, 0.09, 0.18, hairM); swoop.position.set(0.05, 0.375, 0.125); swoop.rotation.z = -0.18; this.head.add(swoop);
    } else if (base.hairStyle === 'crown') {
      const goldM = MATERIALS.metal('#FACC15', 0.2, 0.9);
      const band = new THREE.Mesh(new THREE.CylinderGeometry(0.21, 0.20, 0.08, 6), goldM);
      band.position.y = 0.36; this.head.add(band);
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * Math.PI * 2;
        const tip = new THREE.Mesh(new THREE.ConeGeometry(0.04, 0.12, 4), goldM);
        tip.position.set(Math.cos(a) * 0.18, 0.45, Math.sin(a) * 0.18);
        this.head.add(tip);
      }
    }
    if (base.hat === 'cowboy') {
      const hatM = MATERIALS.smoothPlastic('#78350F', 0.65);
      const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.38, 0.04, 12), hatM); brim.position.y = 0.34;
      const top = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.21, 0.18, 10), hatM); top.position.y = 0.44;
      this.head.add(brim, top);
    } else if (base.hat === 'helmet') {
      const hm = MATERIALS.metal('#94A3B8', 0.25, 0.85);
      const dome = makeBox(0.42, 0.22, 0.42, hm); dome.position.y = 0.30;
      const visor = makeBox(0.43, 0.08, 0.14, MATERIALS.metal('#334155', 0.2, 0.9)); visor.position.set(0, 0.22, 0.17);
      const plume = makeBox(0.06, 0.18, 0.36, MATERIALS.smoothPlastic('#DC2626', 0.6)); plume.position.set(0, 0.46, -0.02);
      this.head.add(dome, visor, plume);
    }
    if (base.horns) {
      const hm = MATERIALS.smoothPlastic('#1C1917', 0.3);
      for (const s of [-1, 1]) {
        const horn = new THREE.Mesh(new THREE.ConeGeometry(0.055, 0.28, 6), hm);
        horn.position.set(s * 0.16, 0.40, 0.02); horn.rotation.z = -s * 0.45; horn.rotation.x = -0.25;
        this.head.add(horn);
      }
    }
    if (base.antennae) {
      const am = MATERIALS.smoothPlastic('#4D7C0F', 0.4);
      for (const s of [-1, 1]) {
        const ant = makeBox(0.03, 0.32, 0.03, am);
        ant.position.set(s * 0.11, 0.46, 0.08); ant.rotation.z = -s * 0.35; ant.rotation.x = 0.3;
        this.head.add(ant);
      }
    }

    // Articulated Arms (Upper + Lower/Elbow -> crisp R15 bends while keeping blocky R6 silhouette)
    this.arms = {};
    for (const s of [-1, 1]) {
      const k = s < 0 ? 'L' : 'R';
      const sh = G(this.torso, s * 0.42, 0.50, 0, `Shoulder_${k}`);
      const upper = makeBox(0.24, 0.30, 0.24, armorM || shirtM, `UpperArm_${k}`);
      upper.position.y = -0.11;
      sh.add(upper);
      const el = G(sh, 0, -0.26, 0, `Elbow_${k}`);
      const lower = makeBox(0.22, 0.29, 0.22, skinM, `LowerArm_${k}`);
      lower.position.y = -0.145;
      el.add(lower);
      const handAnchor = G(el, 0, -0.28, 0.08, `HandAnchor_${k}`);
      this.arms[k] = { sh, el, handAnchor };
    }
    this.rightHandAnchor = this.arms.R.handAnchor;
    this.leftHandAnchor = this.arms.L.handAnchor;

    // Articulated Legs (Hip + Knee + Shoe)
    this.legs = {};
    for (const s of [-1, 1]) {
      const k = s < 0 ? 'L' : 'R';
      const hip = G(this.hips, s * 0.15, 0, 0, `Hip_${k}`);
      const thigh = makeBox(0.26, 0.32, 0.26, pantsM, `Thigh_${k}`);
      thigh.position.y = -0.16;
      hip.add(thigh);
      const kn = G(hip, 0, -0.32, 0, `Knee_${k}`);
      const shin = makeBox(0.25, 0.20, 0.25, pantsM, `Shin_${k}`);
      shin.position.y = -0.10;
      const shoe = makeBox(0.26, 0.09, 0.30, shoeM, `Shoe_${k}`);
      shoe.position.set(0, -0.235, 0.02);
      kn.add(shin, shoe);
      this.legs[k] = { hip, kn };
    }

    this.pose({});
  }

  setEmotion(emotion, opts = {}) {
    if (!HAS_DOM) return;
    const tex = makeFaceTexture(emotion, { ...this.opts, ...opts });
    if (tex) {
      if (this.faceMat.map) this.faceMat.map.dispose();
      this.faceMat.map = tex;
      this.faceMat.needsUpdate = true;
    }
  }

  equipRight(obj) { this.rightHandAnchor.add(obj); return obj; }
  equipLeft(obj) { this.leftHandAnchor.add(obj); return obj; }

  pose(q = {}) {
    const r3 = (g, a = [0, 0, 0]) => g.rotation.set(D(a[0] || 0), D(a[1] || 0), D(a[2] || 0));
    r3(this.torso, q.torso);
    r3(this.head, q.head);
    r3(this.arms.L.sh, [-(q.shL?.[0] ?? 0), q.shL?.[1] ?? 0, -(q.shL?.[2] ?? 4)]);
    this.arms.L.el.rotation.set(-D(q.elL ?? 6), 0, 0);
    r3(this.arms.R.sh, [-(q.shR?.[0] ?? 0), q.shR?.[1] ?? 0, q.shR?.[2] ?? 4]);
    this.arms.R.el.rotation.set(-D(q.elR ?? 6), 0, 0);
    r3(this.legs.L.hip, [-(q.hipL?.[0] ?? 0), q.hipL?.[1] ?? 0, -(q.hipL?.[2] ?? 0)]);
    this.legs.L.kn.rotation.set(D(q.knL ?? 0), 0, 0);
    r3(this.legs.R.hip, [-(q.hipR?.[0] ?? 0), q.hipR?.[1] ?? 0, q.hipR?.[2] ?? 0]);
    this.legs.R.kn.rotation.set(D(q.knR ?? 0), 0, 0);
    this.hips.position.y = q.hipY ?? 0.60;
    if (this.cape) this.cape.rotation.x = D(q.cape ?? 8);
    if (this.wings) {
      const fl = D(q.wingFlap ?? 0);
      this.wings[0].rotation.y = fl;
      this.wings[1].rotation.y = -fl;
    }
  }

  /** Play any of 14 procedural animations deterministically as a pure function of time t */
  animate(name, t = 0) {
    const s = Math.sin(t * 5.0);
    const fast = Math.sin(t * 11.0);
    switch (name) {
      case 'idle':
        this.pose({
          torso: [Math.sin(t * 2.2) * 1.5, 0, 0],
          head: [Math.sin(t * 1.6) * 2, Math.sin(t * 0.9) * 4, 0],
          shL: [Math.sin(t * 2.2) * 3, 0, 5], shR: [-Math.sin(t * 2.2) * 3, 0, 5],
          elL: 8, elR: 8, cape: 6 + Math.sin(t * 2.5) * 4, wingFlap: Math.sin(t * 2.5) * 12,
        });
        break;
      case 'walk':
        this.pose({
          hipL: [s * 34, 0, 0], hipR: [-s * 34, 0, 0],
          knL: Math.max(0, -Math.cos(t * 5.0)) * 38, knR: Math.max(0, Math.cos(t * 5.0)) * 38,
          shL: [-s * 28, 0, 5], shR: [s * 28, 0, 5], elL: 16, elR: 16,
          torso: [4, s * 5, 0], hipY: 0.60 - Math.abs(Math.cos(t * 5.0)) * 0.03,
          cape: 16 + Math.abs(s) * 10,
        });
        break;
      case 'run':
      case 'sprint': {
        const amp = name === 'sprint' ? 58 : 48;
        this.pose({
          hipL: [fast * amp, 0, 0], hipR: [-fast * amp, 0, 0],
          knL: Math.max(0, -Math.cos(t * 11.0)) * 68, knR: Math.max(0, Math.cos(t * 11.0)) * 68,
          shL: [-fast * amp, 0, 8], shR: [fast * amp, 0, 8], elL: 55, elR: 55,
          torso: [14, fast * 8, 0], head: [-10, 0, 0],
          hipY: 0.58 - Math.abs(Math.cos(t * 11.0)) * 0.05, cape: 36 + fast * 8,
        });
        break;
      }
      case 'talk':
        this.pose({
          head: [Math.sin(t * 8) * 5, Math.sin(t * 3.5) * 8, Math.sin(t * 5) * 3],
          shR: [35 + Math.sin(t * 7) * 18, 0, 14], elR: 55 + Math.sin(t * 9) * 18,
          shL: [15 + Math.cos(t * 6) * 10, 0, 10], elL: 35,
          torso: [2, Math.sin(t * 3) * 4, 0],
        });
        break;
      case 'point':
        this.pose({
          shR: [88, 0, 6], elR: 4, shL: [-12, 0, 8], elL: 20,
          torso: [4, -14, 0], head: [0, 14, 0],
        });
        break;
      case 'shock':
        this.pose({
          torso: [-16, 0, 0], head: [-10, Math.sin(t * 28) * 4, 0],
          shL: [72, 0, 38], elL: 58, shR: [72, 0, 38], elR: 58,
          hipL: [14, 0, 6], hipR: [-10, 0, 6], knL: 16, knR: 16, hipY: 0.56,
        });
        break;
      case 'punch': {
        const p = Math.min(1, (t * 2.6) % 1);
        const ext = Math.sin(p * Math.PI);
        this.pose({
          torso: [12 * ext, -35 * ext + 15, 0], head: [0, 22 * ext, 0],
          shR: [95 * ext - 10, 0, 10], elR: (1 - ext) * 80,
          shL: [-20 * ext + 25, 0, 14], elL: 65,
          hipL: [26, 0, 4], hipR: [-22, 0, 4], knL: 24, knR: 18, hipY: 0.54,
        });
        break;
      }
      case 'slash': {
        const p = (t * 2.2) % 1;
        const sw = Math.cos(p * Math.PI * 2);
        this.pose({
          torso: [14, -sw * 38, 0], head: [-5, sw * 20, 0],
          shR: [65 + sw * 65, sw * 25, 22], elR: 20 + (1 - Math.abs(sw)) * 25,
          shL: [25, 0, 20], elL: 45,
          hipL: [28, 0, 6], hipR: [-24, 0, 6], knL: 28, knR: 22, hipY: 0.52,
          cape: 38,
        });
        break;
      }
      case 'dualSlash': {
        const sw = Math.sin(t * 10);
        this.pose({
          torso: [18, sw * 35, 0],
          shR: [75 + sw * 55, 20, 28], elR: 18,
          shL: [75 - sw * 55, -20, 28], elL: 18,
          hipL: [30, 0, 8], hipR: [-24, 0, 8], knL: 32, knR: 20, hipY: 0.50,
          cape: 44,
        });
        break;
      }
      case 'jump':
        this.pose({
          torso: [10, 0, 0], shL: [110, 0, 22], shR: [110, 0, 22], elL: 20, elR: 20,
          hipL: [45, 0, 4], hipR: [-20, 0, 4], knL: 65, knR: 35,
          hipY: 0.60 + Math.abs(Math.sin(t * 4)) * 0.55, wingFlap: Math.sin(t * 12) * 35,
        });
        break;
      case 'climb': {
        const c = Math.sin(t * 6);
        this.pose({
          torso: [8, c * 8, 0],
          shL: [120 + c * 35, 0, 14], elL: 40 - c * 25,
          shR: [120 - c * 35, 0, 14], elR: 40 + c * 25,
          hipL: [45 - c * 30, 0, 4], knL: 60 - c * 25,
          hipR: [45 + c * 30, 0, 4], knR: 60 + c * 25,
        });
        break;
      }
      case 'sit':
        this.pose({
          torso: [-4, 0, 0], hipL: [86, 0, 4], hipR: [86, 0, 4], knL: 86, knR: 86,
          shL: [18, 0, 8], shR: [18, 0, 8], elL: 45, elR: 45, hipY: 0.38,
        });
        break;
      case 'tpose':
        this.pose({
          torso: [0, 0, 0], head: [0, 0, 0],
          shL: [0, 0, 88], elL: 0, shR: [0, 0, 88], elR: 0,
          hipL: [0, 0, 0], hipR: [0, 0, 0], knL: 0, knR: 0, hipY: 0.60,
        });
        break;
      case 'victory':
        this.pose({
          torso: [-6, Math.sin(t * 4) * 6, 0], head: [-10, 0, 0],
          shL: [152, 0, 18], shR: [152, 0, 18], elL: 10, elR: 10,
          hipY: 0.60 + Math.abs(Math.sin(t * 7)) * 0.14,
        });
        break;
      default:
        this.pose({});
    }
  }
}
