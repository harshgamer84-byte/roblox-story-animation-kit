// Procedural Atmospheric SkyDome Shader + Animated Clouds + Stars + 10 Calibrated Lighting Mood Presets
import * as THREE from 'three';

export const SKY_PRESETS = {
  sunnyTown: {
    label: 'Sunny Classic Town',
    top: '#2D7DD2', mid: '#6EC1FF', horizon: '#DDF3FF', nadir: '#8BC34A',
    sunColor: '#FFF7D6', sunDir: [0.45, 0.65, 0.55], cloudCol: '#FFFFFF', cloudAmt: 0.48, stars: 0.0,
    fogColor: '#CBEAFF', fogDensity: 0.0085,
    keyColor: '#FFF4DC', keyInt: 3.1, rimColor: '#9ED4FF', rimInt: 1.1,
    hemiSky: '#B8E2FF', hemiGround: '#6E8B52', hemiInt: 0.95, exposure: 1.04,
  },
  goldenSunset: {
    label: 'Golden Hour Climax',
    top: '#28235C', mid: '#A84B6E', horizon: '#FF9E53', nadir: '#3A2328',
    sunColor: '#FFD17A', sunDir: [-0.65, 0.18, -0.74], cloudCol: '#FFC285', cloudAmt: 0.55, stars: 0.15,
    fogColor: '#F39C6B', fogDensity: 0.011,
    keyColor: '#FFAC66', keyInt: 3.4, rimColor: '#8B74FF', rimInt: 1.4,
    hemiSky: '#FFBE86', hemiGround: '#4A3142', hemiInt: 0.85, exposure: 1.02,
  },
  stormRain: {
    label: 'Closing Storm / Rain',
    top: '#182230', mid: '#324256', horizon: '#5E7287', nadir: '#1B242E',
    sunColor: '#A9C2D9', sunDir: [0.2, 0.55, 0.8], cloudCol: '#47596E', cloudAmt: 0.88, stars: 0.0,
    fogColor: '#4A5D72', fogDensity: 0.018,
    keyColor: '#A5C0DE', keyInt: 1.7, rimColor: '#6EE7FF', rimInt: 1.6,
    hemiSky: '#6C849E', hemiGround: '#24303D', hemiInt: 0.72, exposure: 0.95,
  },
  foggyMystery: {
    label: 'The Fog / Eerie Mystery',
    top: '#4F646B', mid: '#7E969B', horizon: '#BCCAC9', nadir: '#3A4A4F',
    sunColor: '#E5F2EE', sunDir: [0.3, 0.4, -0.8], cloudCol: '#CEDCD9', cloudAmt: 0.72, stars: 0.0,
    fogColor: '#A8BABA', fogDensity: 0.036,
    keyColor: '#D6EAE6', keyInt: 1.9, rimColor: '#80CBC4', rimInt: 1.2,
    hemiSky: '#B2C8C6', hemiGround: '#3E4C4D', hemiInt: 0.85, exposure: 0.96,
  },
  worldOnFire: {
    label: 'World On Fire / Apocalypse',
    top: '#1E0806', mid: '#781D0F', horizon: '#FF6A1A', nadir: '#2A0B05',
    sunColor: '#FFAA33', sunDir: [0.5, 0.25, -0.8], cloudCol: '#CC3B14', cloudAmt: 0.7, stars: 0.0,
    fogColor: '#A83214', fogDensity: 0.017,
    keyColor: '#FF7B29', keyInt: 3.5, rimColor: '#FFD54F', rimInt: 1.9,
    hemiSky: '#FF7043', hemiGround: '#3B1208', hemiInt: 0.75, exposure: 1.05,
  },
  nightNeon: {
    label: 'Night Neon / Anime Combat',
    top: '#040714', mid: '#0D1736', horizon: '#1C2D5E', nadir: '#050812',
    sunColor: '#DCEBFF', sunDir: [-0.4, 0.6, -0.68], cloudCol: '#243666', cloudAmt: 0.35, stars: 0.95,
    fogColor: '#0E1938', fogDensity: 0.014,
    keyColor: '#98C1FF', keyInt: 1.6, rimColor: '#00E5FF', rimInt: 2.6,
    hemiSky: '#35508C', hemiGround: '#101526', hemiInt: 0.55, exposure: 1.08,
  },
  bloodMoon: {
    label: 'Blood Moon Boss Reveal',
    top: '#0D0206', mid: '#380916', horizon: '#8F192B', nadir: '#120307',
    sunColor: '#FF2A42', sunDir: [0.0, 0.35, -0.94], cloudCol: '#59111E', cloudAmt: 0.52, stars: 0.75,
    fogColor: '#3D0C18', fogDensity: 0.016,
    keyColor: '#FF4B5C', keyInt: 2.5, rimColor: '#FF99A8', rimInt: 2.2,
    hemiSky: '#7A1C2E', hemiGround: '#170509', hemiInt: 0.55, exposure: 1.02,
  },
  snowyAlpine: {
    label: 'Snowy Mountain / Ski Slope',
    top: '#3B82C4', mid: '#8BC9F5', horizon: '#EEF8FF', nadir: '#D8ECFA',
    sunColor: '#FFFFFF', sunDir: [0.6, 0.58, 0.5], cloudCol: '#FFFFFF', cloudAmt: 0.4, stars: 0.0,
    fogColor: '#DCEFFA', fogDensity: 0.009,
    keyColor: '#FFFDF7', keyInt: 3.3, rimColor: '#BAE6FD', rimInt: 1.3,
    hemiSky: '#D6EEFF', hemiGround: '#9FBAD1', hemiInt: 1.05, exposure: 1.02,
  },
  marsSciFi: {
    label: 'Mars Project / Red Frontier',
    top: '#5E2417', mid: '#B04D2F', horizon: '#E68A5C', nadir: '#6E2E1D',
    sunColor: '#FFE5C4', sunDir: [0.55, 0.42, 0.72], cloudCol: '#D67B52', cloudAmt: 0.25, stars: 0.2,
    fogColor: '#C96843', fogDensity: 0.014,
    keyColor: '#FFC9A3', keyInt: 3.0, rimColor: '#FF8A65', rimInt: 1.3,
    hemiSky: '#E68D67', hemiGround: '#592517', hemiInt: 0.8, exposure: 1.0,
  },
  voidArena: {
    label: 'Void Arena / Spirit Duel',
    top: '#06060C', mid: '#141126', horizon: '#2C2252', nadir: '#080712',
    sunColor: '#B388FF', sunDir: [0.0, 0.85, -0.5], cloudCol: '#382B6B', cloudAmt: 0.3, stars: 0.85,
    fogColor: '#191433', fogDensity: 0.013,
    keyColor: '#E2D4FF', keyInt: 2.3, rimColor: '#00F5D4', rimInt: 2.4,
    hemiSky: '#5C4B99', hemiGround: '#110D21', hemiInt: 0.6, exposure: 1.08,
  },
};

const SKY_VERT = `
varying vec3 vWorldDir;
void main() {
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorldDir = normalize(position);
  gl_Position = projectionMatrix * viewMatrix * wp;
}`;

const SKY_FRAG = `
uniform vec3 uTop, uMid, uHorizon, uNadir, uSunColor, uSunDir, uCloudCol;
uniform float uCloudAmt, uStars, uTime;
varying vec3 vWorldDir;

float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }
float noise(vec2 p){
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
             mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm(vec2 p){
  float v = 0.0, a = 0.5;
  for(int i = 0; i < 4; i++){ v += a * noise(p); p *= 2.05; a *= 0.5; }
  return v;
}

void main() {
  vec3 d = normalize(vWorldDir);
  float y = d.y;
  vec3 col;
  if (y >= 0.0) {
    col = mix(uHorizon, uMid, smoothstep(0.0, 0.32, y));
    col = mix(col, uTop, smoothstep(0.28, 0.88, y));
  } else {
    col = mix(uHorizon, uNadir, smoothstep(0.0, -0.35, y));
  }

  // Sun / Moon disc + atmospheric glow halo
  vec3 sd = normalize(uSunDir);
  float sunDot = max(dot(d, sd), 0.0);
  col += uSunColor * pow(sunDot, 12.0) * 0.28;
  col += uSunColor * smoothstep(0.9965, 0.9985, sunDot) * 1.45;

  // Procedural stars (upper dome)
  if (uStars > 0.01 && y > 0.05) {
    vec2 sp = floor((d.xz / (y + 0.35)) * 120.0);
    float st = hash(sp);
    if (st > 0.992) {
      float tw = 0.65 + 0.35 * sin(uTime * 3.0 + st * 90.0);
      col += vec3(0.95, 0.97, 1.0) * uStars * tw * smoothstep(0.05, 0.3, y);
    }
  }

  // Layered procedural stylized clouds
  if (uCloudAmt > 0.01 && y > 0.02) {
    vec2 uv = (d.xz / (y + 0.22)) * 1.35 + vec2(uTime * 0.018, uTime * 0.007);
    float c = fbm(uv);
    float mask = smoothstep(1.0 - uCloudAmt, 1.0 - uCloudAmt + 0.32, c) * smoothstep(0.02, 0.18, y);
    col = mix(col, uCloudCol, mask * 0.78);
  }

  gl_FragColor = vec4(col, 1.0);
}`;

/**
 * Attach a complete procedural SkyDome, directional Sun/Moon light rig, rim light, hemisphere bounce, and calibrated fog.
 * Returns { sky, lights, uniforms, setMood(name), update(t) }.
 */
export function buildSkyAndLighting(scene, presetName = 'sunnyTown', shadowBox = 24, shadowMapSize = 2048) {
  const p = SKY_PRESETS[presetName] || SKY_PRESETS.sunnyTown;
  const uniforms = {
    uTop: { value: new THREE.Color(p.top) },
    uMid: { value: new THREE.Color(p.mid) },
    uHorizon: { value: new THREE.Color(p.horizon) },
    uNadir: { value: new THREE.Color(p.nadir) },
    uSunColor: { value: new THREE.Color(p.sunColor) },
    uSunDir: { value: new THREE.Vector3(...p.sunDir).normalize() },
    uCloudCol: { value: new THREE.Color(p.cloudCol) },
    uCloudAmt: { value: p.cloudAmt },
    uStars: { value: p.stars },
    uTime: { value: 0 },
  };
  const skyGeo = new THREE.SphereGeometry(220, 32, 20);
  const skyMat = new THREE.ShaderMaterial({
    uniforms,
    vertexShader: SKY_VERT,
    fragmentShader: SKY_FRAG,
    side: THREE.BackSide,
    depthWrite: false,
  });
  const sky = new THREE.Mesh(skyGeo, skyMat);
  sky.name = 'ProceduralSkyDome';
  scene.add(sky);

  const key = new THREE.DirectionalLight(p.keyColor, p.keyInt);
  key.position.set(p.sunDir[0] * 35, Math.max(8, p.sunDir[1] * 35), p.sunDir[2] * 35);
  key.castShadow = true;
  key.shadow.mapSize.set(shadowMapSize, shadowMapSize);
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.03;
  key.shadow.radius = 4;
  Object.assign(key.shadow.camera, {
    left: -shadowBox, right: shadowBox, top: shadowBox, bottom: -shadowBox, near: 1, far: 110,
  });
  key.shadow.camera.updateProjectionMatrix();
  scene.add(key, key.target);

  const rim = new THREE.DirectionalLight(p.rimColor, p.rimInt);
  rim.position.set(-p.sunDir[0] * 25, 14, -p.sunDir[2] * 25);
  scene.add(rim);

  const hemi = new THREE.HemisphereLight(p.hemiSky, p.hemiGround, p.hemiInt);
  scene.add(hemi);

  scene.fog = new THREE.FogExp2(p.fogColor, p.fogDensity);

  function setMood(name) {
    const m = SKY_PRESETS[name];
    if (!m) return;
    uniforms.uTop.value.set(m.top);
    uniforms.uMid.value.set(m.mid);
    uniforms.uHorizon.value.set(m.horizon);
    uniforms.uNadir.value.set(m.nadir);
    uniforms.uSunColor.value.set(m.sunColor);
    uniforms.uSunDir.value.set(...m.sunDir).normalize();
    uniforms.uCloudCol.value.set(m.cloudCol);
    uniforms.uCloudAmt.value = m.cloudAmt;
    uniforms.uStars.value = m.stars;
    key.color.set(m.keyColor);
    key.intensity = m.keyInt;
    key.position.set(m.sunDir[0] * 35, Math.max(8, m.sunDir[1] * 35), m.sunDir[2] * 35);
    rim.color.set(m.rimColor);
    rim.intensity = m.rimInt;
    rim.position.set(-m.sunDir[0] * 25, 14, -m.sunDir[2] * 25);
    hemi.color.set(m.hemiSky);
    hemi.groundColor.set(m.hemiGround);
    hemi.intensity = m.hemiInt;
    scene.fog = new THREE.FogExp2(m.fogColor, m.fogDensity);
  }

  return {
    sky,
    lights: { key, rim, hemi },
    uniforms,
    preset: p,
    setMood,
    update(t, cameraPos = null) {
      uniforms.uTime.value = t;
      if (cameraPos) sky.position.copy(cameraPos);
    },
  };
}
