// Procedural 3D Weapons & Viral Story Props Library (16 Modular Models, Equip-Ready + Standalone GLB Compatible)
import * as THREE from 'three';
import { MATERIALS } from './materials.js';

function box(w, h, d, mat, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
}

export const WEAPONS_AND_PROPS = {
  /** 1. Glowing Spirit Sword (The Spirit Weapon World / Aura Power) */
  spiritSword(glowColor = '#00E5FF') {
    const g = new THREE.Group(); g.name = 'Weapon_SpiritSword';
    const steel = MATERIALS.metal('#DCE4EE', 0.2, 0.9);
    const glow = MATERIALS.neon(glowColor, 2.6);
    const grip = MATERIALS.smoothPlastic('#1E293B', 0.7);
    const gold = MATERIALS.metal('#FACC15', 0.22, 0.9);
    g.add(box(0.06, 0.28, 0.06, grip, 0, -0.06, 0));
    g.add(box(0.32, 0.06, 0.10, gold, 0, 0.10, 0));
    g.add(box(0.11, 0.92, 0.035, steel, 0, 0.58, 0));
    g.add(box(0.045, 0.86, 0.045, glow, 0, 0.58, 0));
    const tip = new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.22, 4), glow);
    tip.rotation.y = Math.PI / 4; tip.position.y = 1.15; g.add(tip);
    return g;
  },

  /** 2. Katana / Breathing Style Blade */
  katana(bladeTint = '#E2E8F0', wrapColor = '#DC2626') {
    const g = new THREE.Group(); g.name = 'Weapon_Katana';
    g.add(box(0.045, 0.30, 0.055, MATERIALS.smoothPlastic(wrapColor, 0.7), 0, -0.05, 0));
    const tsuba = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.025, 12), MATERIALS.metal('#FACC15', 0.25, 0.9));
    tsuba.position.y = 0.11; g.add(tsuba);
    g.add(box(0.025, 1.05, 0.06, MATERIALS.metal(bladeTint, 0.15, 0.95), 0, 0.65, 0));
    return g;
  },

  /** 3. Lightning Storm Spear (The Dragons World) */
  lightningSpear(glowColor = '#38BDF8') {
    const g = new THREE.Group(); g.name = 'Weapon_LightningSpear';
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.04, 1.75, 10), MATERIALS.woodPlank('#4A2E1B'));
    shaft.position.y = 0.5; g.add(shaft);
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.055, 0.14, 8), MATERIALS.metal('#FACC15', 0.2, 0.9));
    collar.position.y = 1.38; g.add(collar);
    const head = new THREE.Mesh(new THREE.ConeGeometry(0.11, 0.48, 4), MATERIALS.neon(glowColor, 3.0));
    head.position.y = 1.68; g.add(head);
    return g;
  },

  /** 4. Heavy War Hammer */
  warHammer() {
    const g = new THREE.Group(); g.name = 'Weapon_WarHammer';
    const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.25, 10), MATERIALS.woodPlank('#5C3A21'));
    handle.position.y = 0.45; g.add(handle);
    g.add(box(0.56, 0.32, 0.30, MATERIALS.metal('#64748B', 0.35, 0.85), 0, 1.05, 0));
    g.add(box(0.60, 0.24, 0.24, MATERIALS.metal('#FACC15', 0.25, 0.9), 0, 1.05, 0));
    return g;
  },

  /** 5. Knight Shield */
  knightShield(accent = '#2563EB') {
    const g = new THREE.Group(); g.name = 'Weapon_KnightShield';
    g.add(box(0.56, 0.72, 0.08, MATERIALS.metal('#94A3B8', 0.28, 0.85), 0, 0, 0));
    g.add(box(0.44, 0.60, 0.095, MATERIALS.smoothPlastic(accent, 0.4), 0, 0, 0.01));
    g.add(box(0.10, 0.46, 0.11, MATERIALS.metal('#FACC15', 0.2, 0.9), 0, 0, 0.02));
    g.add(box(0.34, 0.10, 0.11, MATERIALS.metal('#FACC15', 0.2, 0.9), 0, 0.06, 0.02));
    return g;
  },

  /** 6. Arcane Magic Staff */
  magicStaff(orbColor = '#A855F7') {
    const g = new THREE.Group(); g.name = 'Weapon_MagicStaff';
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.045, 1.7, 10), MATERIALS.woodPlank('#5B3A29'));
    pole.position.y = 0.65; g.add(pole);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.16, 0.03, 8, 16), MATERIALS.metal('#FACC15', 0.2, 0.9));
    ring.position.y = 1.62; g.add(ring);
    const orb = new THREE.Mesh(new THREE.OctahedronGeometry(0.11, 1), MATERIALS.neon(orbColor, 2.8));
    orb.position.y = 1.62; g.add(orb);
    return g;
  },

  /** 7. Sci-Fi Laser Blaster (The Mars Project / Game Over) */
  laserRifle(glowColor = '#22D3EE') {
    const g = new THREE.Group(); g.name = 'Weapon_LaserRifle';
    const body = MATERIALS.smoothPlastic('#334155', 0.35, 0.4);
    const trim = MATERIALS.metal('#CBD5E1', 0.25, 0.8);
    g.add(box(0.12, 0.18, 0.72, body, 0, 0.06, 0.28));
    g.add(box(0.08, 0.08, 0.42, trim, 0, 0.10, 0.68));
    g.add(box(0.14, 0.045, 0.45, MATERIALS.neon(glowColor, 2.4), 0, 0.10, 0.36));
    g.add(box(0.09, 0.22, 0.10, body, 0, -0.08, 0.04));
    return g;
  },

  /** 8. Giant Stone City Guardian Statue (Statues Protect Every City) */
  stoneGuardianStatue(scale = 1.0, glowColor = '#38BDF8') {
    const g = new THREE.Group(); g.name = 'Prop_StoneGuardianStatue';
    const st = MATERIALS.stone('#8C949E', [2, 2]);
    const darkSt = MATERIALS.stone('#5C646E', [2, 1]);
    const rune = MATERIALS.neon(glowColor, 2.2);
    // Pedestal
    g.add(box(3.4, 0.8, 3.4, darkSt, 0, 0.4, 0));
    g.add(box(2.7, 0.6, 2.7, st, 0, 1.1, 0));
    // Monumental blocky guardian torso & legs
    g.add(box(0.72, 1.9, 0.72, st, -0.45, 2.35, 0));
    g.add(box(0.72, 1.9, 0.72, st, 0.45, 2.35, 0));
    g.add(box(1.85, 2.1, 1.05, st, 0, 4.3, 0));
    // Glowing chest core rune
    g.add(box(0.42, 0.42, 0.14, rune, 0, 4.45, 0.54));
    // Pauldrons + Arms + Giant Greatsword planted in front
    g.add(box(0.75, 2.0, 0.75, st, -1.32, 4.1, 0.12));
    g.add(box(0.75, 2.0, 0.75, st, 1.32, 4.1, 0.12));
    // Helmeted Head + glowing eyes
    g.add(box(1.1, 1.15, 1.1, st, 0, 5.9, 0));
    g.add(box(0.24, 0.12, 0.1, rune, -0.22, 5.98, 0.56));
    g.add(box(0.24, 0.12, 0.1, rune, 0.22, 5.98, 0.56));
    // Stone greatsword
    g.add(box(0.32, 3.4, 0.16, darkSt, 0, 3.0, 0.85));
    g.add(box(1.1, 0.24, 0.28, darkSt, 0, 4.5, 0.85));
    g.scale.setScalar(scale);
    return g;
  },

  /** 9. Sheriff Star Badge (The Sheriffs Star) */
  sheriffStar() {
    const g = new THREE.Group(); g.name = 'Prop_SheriffStar';
    const gold = MATERIALS.metal('#FACC15', 0.18, 0.94);
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      const cone = new THREE.Mesh(new THREE.ConeGeometry(0.11, 0.34, 4), gold);
      cone.position.set(Math.sin(a) * 0.20, Math.cos(a) * 0.20, 0);
      cone.rotation.z = -a;
      g.add(cone);
    }
    const core = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.08, 12), gold);
    core.rotation.x = Math.PI / 2;
    g.add(core);
    return g;
  },

  /** 10. Courtroom Gavel (The Lawyer) */
  gavel() {
    const g = new THREE.Group(); g.name = 'Prop_CourtGavel';
    const wood = MATERIALS.woodPlank('#6B3A1E');
    const brass = MATERIALS.metal('#FACC15', 0.22, 0.9);
    const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.03, 0.42, 10), wood);
    handle.position.y = 0.18; g.add(handle);
    const head = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.26, 12), wood);
    head.rotation.z = Math.PI / 2; head.position.y = 0.40; g.add(head);
    const band = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.06, 12), brass);
    band.rotation.z = Math.PI / 2; band.position.y = 0.40; g.add(band);
    return g;
  },

  /** 11. Giant Heads-or-Tails Fate Coin (Heads Or Tails) */
  fateCoin(radius = 0.32) {
    const g = new THREE.Group(); g.name = 'Prop_FateCoin';
    const gold = MATERIALS.metal('#F59E0B', 0.18, 0.92);
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, 0.06, 24), gold);
    disc.rotation.x = Math.PI / 2;
    const rim = new THREE.Mesh(new THREE.TorusGeometry(radius * 0.92, 0.028, 8, 24), MATERIALS.metal('#FDE047', 0.15, 0.95));
    g.add(disc, rim);
    return g;
  },

  /** 12. Medication Pill Bottle (The Medication) */
  pillBottle() {
    const g = new THREE.Group(); g.name = 'Prop_PillBottle';
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 0.34, 14), MATERIALS.smoothPlastic('#EA580C', 0.25));
    body.position.y = 0.17;
    const label = new THREE.Mesh(new THREE.CylinderGeometry(0.144, 0.144, 0.18, 14), MATERIALS.smoothPlastic('#FFFFFF', 0.6));
    label.position.y = 0.17;
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.155, 0.155, 0.08, 14), MATERIALS.smoothPlastic('#F8FAFC', 0.4));
    cap.position.y = 0.38;
    g.add(body, label, cap);
    return g;
  },

  /** 13. Hero Potato Prop (Potato Man) */
  potatoProp() {
    const g = new THREE.Group(); g.name = 'Prop_HeroPotato';
    const pot = new THREE.Mesh(new THREE.DodecahedronGeometry(0.24, 1), MATERIALS.smoothPlastic('#C2935B', 0.78));
    pot.scale.set(1.25, 0.9, 0.85);
    g.add(pot);
    return g;
  },

  /** 14. Giant Chess King Piece (Human Chess) */
  chessKing(color = '#F8FAFC') {
    const g = new THREE.Group(); g.name = 'Prop_ChessKing';
    const m = MATERIALS.marble(color);
    const base = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.55, 0.28, 16), m); base.position.y = 0.14;
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.40, 1.15, 16), m); shaft.position.y = 0.85;
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.32, 0.16, 16), m); collar.position.y = 1.48;
    const crown = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.24, 0.42, 12), m); crown.position.y = 1.77;
    g.add(base, shaft, collar, crown);
    g.add(box(0.09, 0.34, 0.09, m, 0, 2.12, 0));
    g.add(box(0.26, 0.09, 0.09, m, 0, 2.16, 0));
    return g;
  },

  /** 15. Stylized Blocky F1 Mini-Car (F1 Little Helper) */
  f1Car(color = '#EF4444') {
    const g = new THREE.Group(); g.name = 'Prop_F1Car';
    const paint = MATERIALS.smoothPlastic(color, 0.22, 0.3);
    const carbon = MATERIALS.smoothPlastic('#18181B', 0.45, 0.2);
    const tireM = MATERIALS.smoothPlastic('#111827', 0.85);
    g.add(box(1.1, 0.32, 3.0, paint, 0, 0.38, 0));
    g.add(box(0.75, 0.26, 1.3, paint, 0, 0.62, -0.25));
    g.add(box(1.6, 0.08, 0.42, paint, 0, 0.24, 1.52)); // front wing
    g.add(box(1.5, 0.12, 0.36, paint, 0, 0.86, -1.42)); // rear wing
    g.add(box(0.08, 0.45, 0.28, carbon, -0.58, 0.62, -1.42));
    g.add(box(0.08, 0.45, 0.28, carbon, 0.58, 0.62, -1.42));
    for (const [wx, wz] of [[-0.72, 1.05], [0.72, 1.05], [-0.76, -1.0], [0.76, -1.0]]) {
      const w = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.34, 14), tireM);
      w.rotation.z = Math.PI / 2; w.position.set(wx, 0.32, wz); g.add(w);
    }
    return g;
  },

  /** 16. Floating Power Aura Crystal */
  auraCrystal(color = '#A855F7') {
    const g = new THREE.Group(); g.name = 'Prop_AuraCrystal';
    const c = new THREE.Mesh(new THREE.OctahedronGeometry(0.35, 0), MATERIALS.neon(color, 2.8));
    c.scale.set(0.75, 1.55, 0.75);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.03, 8, 24), MATERIALS.neon(color, 2.0));
    ring.rotation.x = Math.PI / 2;
    g.add(c, ring);
    return g;
  },
};
