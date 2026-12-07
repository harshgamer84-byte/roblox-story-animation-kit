// Dual-aspect Block World 3D Engine (9:16 Shorts + 16:9 Longform, ACES filmic, soft shadows, bloom, vignette)
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const Q = new URLSearchParams(typeof location !== 'undefined' ? location.search : '');
export const IS_LONGFORM = Q.get('aspect') === '16:9';
export const W = IS_LONGFORM ? 1920 : 1080;
export const H = IS_LONGFORM ? 1080 : 1920;
export const RES = +(Q.get('res') || 1);
export const SHADOW = +(Q.get('shadow') || 2048);

export function makeEngine(canvas, { w = Math.round(W * RES), h = Math.round(H * RES) } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(w, h, false);
  renderer.setPixelRatio(1);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.04;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envMap = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

  const composer = new EffectComposer(renderer);
  composer.setSize(w, h);
  const rp = new RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera());
  composer.addPass(rp);
  const bloom = new UnrealBloomPass(new THREE.Vector2(w, h), 0.28, 0.55, 0.88);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());

  return {
    renderer, envMap, composer,
    render(scene, cam, look = {}) {
      rp.scene = scene;
      rp.camera = cam;
      bloom.strength = look.bloom ?? 0.28;
      bloom.threshold = look.bloomThreshold ?? 0.88;
      renderer.toneMappingExposure = look.exposure ?? 1.04;
      composer.render();
    },
  };
}

export function camera(fov = IS_LONGFORM ? 42 : 48) {
  return new THREE.PerspectiveCamera(fov, W / H, 0.1, 350);
}
