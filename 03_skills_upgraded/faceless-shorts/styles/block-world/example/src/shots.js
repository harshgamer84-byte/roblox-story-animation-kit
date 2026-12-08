// Block World 3D v3 Example Story: "The Clock Tower Rule"
// Showcases v3 Viral Directing Grammar: Frame-0 Character Hook, Player Camera (FOV 62°, 2+ people in frame),
// Comedy Whip-Zoom + Comic Stickers, True Vertigo Dolly-Zoom, Hard 0 dB Dead-Silence T-Pose Freeze & Zero-Clip Rigs!
import * as THREE from 'three';
import { makeEngine, camera, W, H, IS_LONGFORM } from './core/engine.js';
import { cut } from './core/timing.js';
import { buildSkyAndLighting } from './assets/skies_and_lighting.js';
import { BlockCharacter } from './assets/characters.js';
import { buildClassicTown } from './assets/environments.js';
import { WEAPONS_AND_PROPS } from './assets/weapons_and_props.js';
import { VFX, CAMERA_RIGS } from './assets/vfx_and_camera.js';

function drawSticker(ctx, text, x, y, t, bg = '#FFE03D', fg = '#111827') {
  ctx.save();
  const s = (IS_LONGFORM ? 0.85 : 1.0) * (1 + 0.07 * Math.sin(t * 14));
  ctx.translate(x, y);
  ctx.rotate(Math.sin(t * 7) * 0.05 - 0.07);
  ctx.scale(s, s);
  ctx.font = '900 48px Inter, "Arial Black", system-ui, sans-serif';
  const bw = ctx.measureText(text).width + 46, bh = 74;
  ctx.fillStyle = '#07090F';
  ctx.beginPath(); ctx.roundRect(-bw / 2 + 6, -bh / 2 + 6, bw, bh, 16); ctx.fill();
  ctx.fillStyle = bg; ctx.strokeStyle = '#07090F'; ctx.lineWidth = 6;
  ctx.beginPath(); ctx.roundRect(-bw / 2, -bh / 2, bw, bh, 16); ctx.fill(); ctx.stroke();
  ctx.fillStyle = fg; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText(text, 0, 2);
  ctx.restore();
}

export function buildShots(glCanvas, ctx) {
  const E = makeEngine(glCanvas);
  const scene = new THREE.Scene();
  scene.environment = E.envMap;
  scene.environmentIntensity = 0.35;

  const skyRig = buildSkyAndLighting(scene, 'sunnyTown', 28, 1024);
  const town = buildClassicTown({ lampsOn: false, litWindows: true, groundType: 'grass' });
  scene.add(town);

  // Recurring Channel Hero + Side Cast (2+ people in lived-in town square)
  const hero = new BlockCharacter('hero');
  hero.group.position.set(-0.6, 0.14, 3.2);
  scene.add(hero.group);
  const sword = WEAPONS_AND_PROPS.spiritSword('#00E5FF');
  sword.position.set(0, -0.05, 0.08);
  sword.rotation.x = Math.PI / 2;
  hero.equipRight(sword);

  const sheriff = new BlockCharacter('sheriff');
  sheriff.group.position.set(1.5, 0.14, 1.4);
  sheriff.group.rotation.y = -0.5;
  scene.add(sheriff.group);

  const civ = new BlockCharacter('civilian');
  civ.group.position.set(-2.3, 0.14, -1.2);
  civ.group.rotation.y = 0.4;
  scene.add(civ.group);

  const boss = new BlockCharacter('villainBoss');
  boss.group.position.set(0, 0.14, -7.2);
  scene.add(boss.group);
  const spear = WEAPONS_AND_PROPS.lightningSpear('#FF2A42');
  spear.rotation.x = Math.PI / 2;
  boss.equipRight(spear);

  const aura = VFX.auraRings('#00E5FF', 4);
  aura.group.position.copy(hero.group.position);
  scene.add(aura.group);

  const rain = VFX.rainStorm(200, 26, 16);
  rain.group.visible = false;
  scene.add(rain.group);

  const bolt = VFX.lightningBolt([0, 14, -24], [0, 2.2, -7.2], '#7DD3FC');
  bolt.group.visible = false;
  scene.add(bolt.group);

  const cam = camera();
  const shots = [];
  const cues = [
    { t: 0.05, type: 'whoosh', gain: 0.85 },
    { t: cut(1), type: 'clock_chime', gain: 1.0 },
    { t: cut(2), type: 'lightning_crack', gain: 1.0 },
    { t: cut(3), type: 'tension_riser', dur: 1.9, gain: 0.9 },
    { t: cut(4), type: 'dead_silence', dur: 1.4 }, // Hard 0 dB dead silence for T-pose freeze!
    { t: cut(4) + 1.45, type: 'sword_slash', gain: 1.15 },
    { t: cut(4) + 1.65, type: 'vine_boom', gain: 1.15 },
    { t: cut(5), type: 'level_up', gain: 0.95 },
  ];

  const add = (s) => shots.push(s);

  // S01: Frame-0 Front-3/4 Hero Hook -> Pulls back to reveal Sheriff, Civilian & Clock Tower!
  add({
    id: 'S01', at: cut(0), note: 'Frame-0 Front-3/4 Hero Hook pulling back to lived-in town square',
    draw(lt, d, t, blit) {
      skyRig.setMood('sunnyTown'); rain.group.visible = false; bolt.group.visible = false;
      aura.group.visible = false; sword.visible = false; boss.group.visible = false;
      town.userData.clockTower.userData.setTime(11, 58 + lt * 0.4);
      hero.setEmotion('determined'); hero.animate('walk', t);
      sheriff.animate('idle', t); civ.animate('walk', t * 0.8);
      CAMERA_RIGS.frame0Hook(cam, [-0.6, 1.05, 3.2], lt / d);
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.22 }); blit();
    },
  });

  // S02: Player-Camera Base (FOV 62°, height 2.6m looking down) staying in same lived-in square
  add({
    id: 'S02', at: cut(1), note: 'Player-Camera glide as storm hits & clock freezes at 12:00',
    draw(lt, d, t, blit) {
      skyRig.setMood('stormRain'); rain.group.visible = true; rain.update(t);
      bolt.group.visible = false; boss.group.visible = false;
      town.userData.clockTower.userData.setTime(12, 0);
      hero.setEmotion('shocked'); hero.animate('shock', t);
      sheriff.animate('point', t); civ.animate('shock', t);
      CAMERA_RIGS.playerCamera(cam, [0.2, 0.6, 2.2], [0.0, 2.2, -8.5], lt / d, { fov: 62, dist: 5.0, height: 2.7, sideOffset: 1.6 });
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.34 }); blit();
      if (lt > 0.7) drawSticker(ctx, '12:00 FROZEN!', W * 0.72, H * 0.24, t, '#FFE03D', '#0F172A');
    },
  });

  // S03: Comedy/Drama Whip-Zoom (easeOutExpo 46° -> 27° + micro shake) on Villain Boss reveal
  add({
    id: 'S03', at: cut(2), note: 'Whip-Zoom Boss reveal with lightning strike & comic alert sticker',
    draw(lt, d, t, blit) {
      skyRig.setMood('bloodMoon'); rain.group.visible = true; rain.update(t);
      bolt.group.visible = lt < 0.7; bolt.update(t);
      boss.group.visible = true; boss.animate('talk', t);
      CAMERA_RIGS.whipPunchZoom(cam, [0.9, 1.55, -2.5], [0, 1.35, -7.2], Math.min(1, lt / 0.55), { startFov: 48, endFov: 28, shakeAmp: 0.08 });
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.50 }); blit();
      if (lt > 0.35) drawSticker(ctx, '!!!', W * 0.78, H * 0.26, t, '#EF4444', '#FFFFFF');
    },
  });

  // S04: True Focal-Distance-Compensated Vertigo Dolly-Zoom (34° -> 62°) on Hero power awakening!
  add({
    id: 'S04', at: cut(3), note: 'True Vertigo Dolly-Zoom (34°->62°) Hero awakening Spirit Blade',
    draw(lt, d, t, blit) {
      skyRig.setMood('nightNeon'); rain.group.visible = false; bolt.group.visible = false;
      sword.visible = true; aura.group.visible = true; aura.update(t);
      hero.setEmotion('glowingEyes', { glowColor: '#00E5FF' });
      hero.animate('victory', t * 0.7);
      CAMERA_RIGS.vertigoDollyZoom(cam, [-0.6, 1.05, 3.2], lt / d, { startFov: 34, endFov: 62, startDist: 4.5, heightOffset: 0.25 });
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.58 }); blit();
      drawSticker(ctx, 'AURA: 100%', W * 0.28, H * 0.22, t, '#38BDF8', '#090D16');
    },
  });

  // S05: Dead-Silence T-Pose Freeze -> Spirit Blade Slash Impact!
  add({
    id: 'S05', at: cut(4), note: 'Dead-silence T-pose freeze followed by anime combat slash',
    draw(lt, d, t, blit) {
      const frozen = lt < 1.35;
      skyRig.setMood(frozen ? 'foggyMystery' : 'worldOnFire');
      aura.group.visible = !frozen; aura.update(t);
      if (frozen) {
        sheriff.animate('tpose', t); civ.animate('tpose', t); boss.animate('tpose', t);
        hero.setEmotion('deadpan'); hero.animate('idle', t);
        CAMERA_RIGS.dollyIn(cam, [1.2, 1.5, 6.2], [0.6, 1.4, 5.2], [0, 1.0, 0.5], lt / 1.35);
      } else {
        hero.group.position.set(0, 0.14, -4.4); aura.group.position.copy(hero.group.position);
        hero.animate('slash', t); boss.animate('shock', t);
        CAMERA_RIGS.combatShake(cam, [2.4, 1.4, -3.1], [0, 1.1, -6.2], t, 0.09, 8);
      }
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: frozen ? 0.18 : 0.55 }); blit();
      if (frozen) drawSticker(ctx, '???', W * 0.74, H * 0.26, t, '#FFE03D', '#0F172A');
      else if (lt > 1.5 && lt < 1.68) { ctx.fillStyle = 'rgba(255,255,255,0.34)'; ctx.fillRect(0, 0, W, H); }
    },
  });

  // S06: Golden Sunset Triumph & Seamless Loop Hook
  add({
    id: 'S06', at: cut(5), note: 'Golden sunset front-3/4 payoff & loop question',
    draw(lt, d, t, blit) {
      skyRig.setMood('goldenSunset'); aura.group.visible = false; boss.group.visible = false;
      hero.group.position.set(-0.4, 0.14, 1.2);
      hero.setEmotion('smug'); hero.animate('idle', t);
      sheriff.animate('idle', t); civ.animate('walk', t * 0.6);
      town.userData.clockTower.userData.setTime(11, 59);
      cam.fov = 48; cam.updateProjectionMatrix();
      CAMERA_RIGS.dollyIn(cam, [0.2, 1.45, 4.4], [0.4, 1.85, 6.4], [0, 1.3, -4], lt / d);
      skyRig.update(t, cam.position);
      E.render(scene, cam, { bloom: 0.28 }); blit();
    },
  });

  return { shots, cues };
}
