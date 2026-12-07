// Example Block World 3D Story: "The Clock Tower Rule"
// Demonstrates modular Classic Town, Working Clock Tower, Hero/Villain/Sheriff rigs, Spirit Sword, VFX & Sky Transitions.
import * as THREE from 'three';
import { makeEngine, camera, W, H } from './core/engine.js';
import { cut } from './core/timing.js';
import { buildSkyAndLighting } from './assets/skies_and_lighting.js';
import { BlockCharacter } from './assets/characters.js';
import { buildClassicTown } from './assets/environments.js';
import { WEAPONS_AND_PROPS } from './assets/weapons_and_props.js';
import { VFX, CAMERA_RIGS } from './assets/vfx_and_camera.js';

export function buildShots(glCanvas, ctx) {
  const E = makeEngine(glCanvas);
  const scene = new THREE.Scene();
  scene.environment = E.envMap;
  scene.environmentIntensity = 0.35;

  const skyRig = buildSkyAndLighting(scene, 'sunnyTown', 28, 1024);
  const town = buildClassicTown({ lampsOn: false, litWindows: true, groundType: 'grass' });
  scene.add(town);

  // Cast: Hero, Sheriff, Villain Boss
  const hero = new BlockCharacter('hero');
  hero.group.position.set(-0.9, 0.14, 3.2);
  scene.add(hero.group);
  const sword = WEAPONS_AND_PROPS.spiritSword('#00E5FF');
  sword.position.set(0, -0.05, 0.08);
  sword.rotation.x = Math.PI / 2;
  hero.equipRight(sword);

  const sheriff = new BlockCharacter('sheriff');
  sheriff.group.position.set(1.6, 0.14, 1.5);
  sheriff.group.rotation.y = -0.5;
  scene.add(sheriff.group);

  const boss = new BlockCharacter('villainBoss');
  boss.group.position.set(0, 0.14, -7.5);
  scene.add(boss.group);
  const spear = WEAPONS_AND_PROPS.lightningSpear('#FF2A42');
  spear.rotation.x = Math.PI / 2;
  boss.equipRight(spear);

  // VFX
  const aura = VFX.auraRings('#00E5FF', 4);
  aura.group.position.copy(hero.group.position);
  scene.add(aura.group);

  const rain = VFX.rainStorm(200, 26, 16);
  rain.group.visible = false;
  scene.add(rain.group);

  const bolt = VFX.lightningBolt([0, 14, -24], [0, 2.2, -7.5], '#7DD3FC');
  bolt.group.visible = false;
  scene.add(bolt.group);

  const cam = camera();
  const shots = [];
  const cues = [
    { t: 0.1, type: 'whoosh', gain: 0.9 },
    { t: cut(1), type: 'clock_chime', gain: 1.0 },
    { t: cut(2), type: 'lightning_crack', gain: 1.0 },
    { t: cut(3), type: 'power_up', gain: 1.0 },
    { t: cut(4), type: 'sword_slash', gain: 1.1 },
    { t: cut(4) + 0.55, type: 'vine_boom', gain: 1.15 },
    { t: cut(5), type: 'level_up', gain: 0.95 },
  ];

  const add = (s) => shots.push(s);

  add({
    id: 'S01', at: cut(0), note: 'Aerial town & clock tower world-rule hook',
    draw(lt, d, t, blit) {
      skyRig.setMood('sunnyTown'); rain.group.visible = false; bolt.group.visible = false;
      aura.group.visible = false; sword.visible = false; boss.group.visible = false;
      town.userData.clockTower.userData.setTime(11, 58 + lt * 0.4);
      hero.animate('walk', t); sheriff.animate('idle', t);
      CAMERA_RIGS.townFlyover(cam, lt / d);
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.22 }); blit();
    },
  });

  add({
    id: 'S02', at: cut(1), note: 'Clock tower freezes at midnight — storm rolls in',
    draw(lt, d, t, blit) {
      skyRig.setMood('stormRain'); rain.group.visible = true; rain.update(t);
      bolt.group.visible = false; boss.group.visible = false;
      town.userData.clockTower.userData.setTime(12, 0);
      hero.setEmotion('shocked'); hero.animate('shock', t);
      sheriff.animate('point', t);
      CAMERA_RIGS.dollyIn(cam, [1.5, 4.2, -13.5], [0.4, 8.8, -19.5], [0, 10.5, -26], lt / d);
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.38 }); blit();
    },
  });

  add({
    id: 'S03', at: cut(2), note: 'Villain Boss descends with lightning strike',
    draw(lt, d, t, blit) {
      skyRig.setMood('bloodMoon'); rain.group.visible = true; rain.update(t);
      bolt.group.visible = lt < 0.7; bolt.update(t);
      boss.group.visible = true; boss.animate('talk', t);
      CAMERA_RIGS.giantReveal(cam, [0, 0.2, -7.5], lt / d);
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.55 }); blit();
    },
  });

  add({
    id: 'S04', at: cut(3), note: 'Hero awakens Spirit Sword & glowing cyan aura',
    draw(lt, d, t, blit) {
      skyRig.setMood('nightNeon'); rain.group.visible = false; bolt.group.visible = false;
      sword.visible = true; aura.group.visible = true; aura.update(t);
      hero.setEmotion('glowingEyes', { glowColor: '#00E5FF' });
      hero.animate('victory', t * 0.7);
      CAMERA_RIGS.orbitHero(cam, [-0.9, 1.0, 3.2], 2.9, 0.85, -0.4, 0.9, lt / d);
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.65 }); blit();
    },
  });

  add({
    id: 'S05', at: cut(4), note: 'High-energy anime combat slash with Dutch tilt & camera shake',
    draw(lt, d, t, blit) {
      skyRig.setMood('worldOnFire'); aura.group.visible = true; aura.update(t);
      hero.group.position.set(0, 0.14, -4.5 + (1 - lt / d) * 1.5);
      aura.group.position.copy(hero.group.position);
      hero.animate('slash', t); boss.animate('shock', t);
      CAMERA_RIGS.combatShake(cam, [2.4, 1.4, -3.2], [0, 1.1, -6.2], t, 0.09, 8);
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.62 }); blit();
      if (lt > 0.45 && lt < 0.60) {
        ctx.fillStyle = 'rgba(255,255,255,0.32)';
        ctx.fillRect(0, 0, W, H);
      }
    },
  });

  add({
    id: 'S06', at: cut(5), note: 'Golden sunset triumph & twist loop ending',
    draw(lt, d, t, blit) {
      skyRig.setMood('goldenSunset'); aura.group.visible = false; boss.group.visible = false;
      hero.group.position.set(0, 0.14, 1.0);
      hero.setEmotion('smug'); hero.animate('idle', t);
      town.userData.clockTower.userData.setTime(12, 1);
      CAMERA_RIGS.dollyIn(cam, [0, 1.4, 4.4], [0, 1.8, 6.6], [0, 1.5, -6], lt / d);
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.30 }); blit();
    },
  });

  return { shots, cues };
}
