#!/usr/bin/env node
/**
 * Export 20 standalone, reusable binary .glb 3D models from our procedural 3D library!
 * These .glb files open directly in Blender, Roblox Studio, Three.js, Unity, Unreal, and macOS/Windows viewers.
 */
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';

// Point Node resolution at our local three install while loading ES modules from 02_asset_library/3d/
const THREE_ROOT = '/home/antigravity/work_cache/node_tools/node_modules/three';
const THREE = await import(`${THREE_ROOT}/build/three.module.js`);
const { GLTFExporter } = await import(`${THREE_ROOT}/examples/jsm/exporters/GLTFExporter.js`);

// Minimal browser polyfills required by GLTFExporter in headless Node
if (typeof globalThis.FileReader === 'undefined') {
  globalThis.FileReader = class FileReader {
    readAsArrayBuffer(blob) {
      blob.arrayBuffer().then((buf) => {
        this.result = buf;
        if (this.onloadend) this.onloadend({ target: this });
        if (this.onload) this.onload({ target: this });
      });
    }
    readAsDataURL(blob) {
      blob.arrayBuffer().then((buf) => {
        this.result = 'data:application/octet-stream;base64,' + Buffer.from(buf).toString('base64');
        if (this.onloadend) this.onloadend({ target: this });
        if (this.onload) this.onload({ target: this });
      });
    }
  };
}

// Import local procedural builders by rewriting bare 'three' via temp symlink or NODE_PATH
const { BlockCharacter } = await import('./characters.js');
const {
  buildHouse, buildClockTower, buildStreetSegment, buildTree,
  buildGroundAndMountains, buildClassicTown, buildChessArena, buildStoneWell,
} = await import('./environments.js');
const { WEAPONS_AND_PROPS } = await import('./weapons_and_props.js');

const OUT_DIR = '/home/antigravity/roblox-story-animation-kit/02_asset_library/glb_models';
fs.mkdirSync(OUT_DIR, { recursive: true });

const exporter = new GLTFExporter();

function exportGLB(obj, filename) {
  return new Promise((resolve, reject) => {
    const scene = new THREE.Scene();
    scene.add(obj);
    exporter.parse(
      scene,
      (result) => {
        const outPath = path.join(OUT_DIR, filename);
        const buf = Buffer.from(result);
        fs.writeFileSync(outPath, buf);
        console.log(`  [GLB] ${filename.padEnd(32)} ${(buf.length / 1024).toFixed(1).padStart(7)} KB`);
        resolve(outPath);
      },
      (err) => reject(err),
      { binary: true }
    );
  });
}

const MODELS = [
  // Characters
  ['char_hero.glb', () => new BlockCharacter('hero').group],
  ['char_civilian.glb', () => new BlockCharacter('civilian').group],
  ['char_villain_boss.glb', () => new BlockCharacter('villainBoss').group],
  ['char_sheriff.glb', () => new BlockCharacter('sheriff').group],
  ['char_knight.glb', () => new BlockCharacter('knight').group],
  ['char_dragon_kin.glb', () => new BlockCharacter('dragonKin').group],
  ['char_insect_mantis.glb', () => new BlockCharacter('insectMantis').group],
  ['char_giant_titan.glb', () => new BlockCharacter('giantTitan').group],
  // Architecture & World
  ['house_suburban.glb', () => buildHouse({ style: 'suburban', floors: 2, litWindows: true })],
  ['house_medieval.glb', () => buildHouse({ style: 'medieval', floors: 2, litWindows: true })],
  ['clock_tower.glb', () => buildClockTower({ glowFace: true })],
  ['street_segment.glb', () => buildStreetSegment({ lampsOn: false })],
  ['trees_pack.glb', () => {
    const g = new THREE.Group();
    ['oak', 'pine', 'autumn', 'cherry'].forEach((t, i) => {
      const tr = buildTree(t); tr.position.x = (i - 1.5) * 3.5; g.add(tr);
    });
    return g;
  }],
  ['ground_and_mountains.glb', () => buildGroundAndMountains({ groundType: 'grass', snowCaps: true })],
  ['classic_town_full.glb', () => buildClassicTown({ litWindows: true })],
  ['chess_arena.glb', () => buildChessArena()],
  ['stone_well.glb', () => buildStoneWell()],
  // Weapons & Story Props
  ['weapons_pack.glb', () => {
    const g = new THREE.Group();
    const list = [
      WEAPONS_AND_PROPS.spiritSword('#00E5FF'),
      WEAPONS_AND_PROPS.katana(),
      WEAPONS_AND_PROPS.lightningSpear('#38BDF8'),
      WEAPONS_AND_PROPS.warHammer(),
      WEAPONS_AND_PROPS.knightShield('#2563EB'),
      WEAPONS_AND_PROPS.magicStaff('#A855F7'),
      WEAPONS_AND_PROPS.laserRifle('#22D3EE'),
    ];
    list.forEach((w, i) => { w.position.x = (i - 3) * 1.1; g.add(w); });
    return g;
  }],
  ['stone_guardian_statue.glb', () => WEAPONS_AND_PROPS.stoneGuardianStatue(1.0, '#38BDF8')],
  ['story_props_pack.glb', () => {
    const g = new THREE.Group();
    const list = [
      WEAPONS_AND_PROPS.sheriffStar(),
      WEAPONS_AND_PROPS.gavel(),
      WEAPONS_AND_PROPS.fateCoin(),
      WEAPONS_AND_PROPS.pillBottle(),
      WEAPONS_AND_PROPS.potatoProp(),
      WEAPONS_AND_PROPS.chessKing(),
      WEAPONS_AND_PROPS.auraCrystal('#A855F7'),
      WEAPONS_AND_PROPS.f1Car('#EF4444'),
    ];
    list.forEach((p, i) => { p.position.x = (i - 3.5) * 1.6; g.add(p); });
    return g;
  }],
];

console.log(`Exporting ${MODELS.length} standalone .glb 3D models to ${OUT_DIR}...`);
for (const [fname, builder] of MODELS) {
  await exportGLB(builder(), fname);
}
console.log('All GLB models exported successfully!');
