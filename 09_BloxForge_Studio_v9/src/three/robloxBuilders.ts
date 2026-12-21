import * as THREE from 'three';
import type {
  EnvironmentDioramaId,
  ExpressionId,
  RobloxCharacterAsset,
} from '../types/studio';
import {
  createGodRayTexture,
  createGroundTextures,
  createSnowflakeTexture,
  drawRobloxFaceCanvas,
} from './proceduralTextures';

export interface ArticulatedRobloxRig {
  root: THREE.Group;
  hips: THREE.Group;
  waistPivot: THREE.Group;
  torsoGroup: THREE.Group;
  neckPivot: THREE.Group;
  headGroup: THREE.Group;
  leftUpperArmPivot: THREE.Group;
  leftForearmPivot: THREE.Group;
  leftHandSocket: THREE.Group;
  rightUpperArmPivot: THREE.Group;
  rightForearmPivot: THREE.Group;
  rightHandSocket: THREE.Group;
  leftThighPivot: THREE.Group;
  leftShinPivot: THREE.Group;
  rightThighPivot: THREE.Group;
  rightShinPivot: THREE.Group;
  hairStrands: THREE.Mesh[];
  accessoryGroup: THREE.Group;
  faceCanvas: HTMLCanvasElement;
  faceTexture: THREE.CanvasTexture;
  partsForExplode: Array<{ obj: THREE.Object3D; basePos: THREE.Vector3; explodeOffset: THREE.Vector3 }>;
  dispose: () => void;
}

/**
 * Create a beveled Roblox limb or torso block via ExtrudeGeometry so silhouettes catch
 * crisp studio specular highlights instead of sharp default BoxGeometry edges.
 */
function createBeveledBlockGeometry(w: number, h: number, d: number, bevel = 0.045): THREE.ExtrudeGeometry {
  const hw = Math.max(0.02, w / 2 - bevel);
  const hh = Math.max(0.02, h / 2 - bevel);
  const r = Math.min(hw, hh) * 0.25;

  const shape = new THREE.Shape();
  shape.moveTo(-hw + r, -hh);
  shape.lineTo(hw - r, -hh);
  shape.quadraticCurveTo(hw, -hh, hw, -hh + r);
  shape.lineTo(hw, hh - r);
  shape.quadraticCurveTo(hw, hh, hw - r, hh);
  shape.lineTo(-hw + r, hh);
  shape.quadraticCurveTo(-hw, hh, -hw, hh - r);
  shape.lineTo(-hw, -hh + r);
  shape.quadraticCurveTo(-hw, -hh, -hw + r, -hh);

  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: Math.max(0.04, d - bevel * 2),
    bevelEnabled: true,
    bevelThickness: bevel,
    bevelSize: bevel,
    bevelSegments: 3,
    curveSegments: 8,
  });
  geo.center();
  return geo;
}

/**
 * Assemble a true R15 composite articulated procedural Roblox character rig
 * pivoted at bottom-center (y = 0) with split elbows, knees, waist, and neck,
 * varied PBR roughness/metalness, dynamic expressive face texture, and composite headgear.
 */
export function buildRobloxCharacterRig(
  spec: RobloxCharacterAsset,
  expression: ExpressionId,
  maxAnisotropy: number
): ArticulatedRobloxRig {
  const geometries: THREE.BufferGeometry[] = [];
  const materials: THREE.Material[] = [];
  const textures: THREE.Texture[] = [];

  const trackGeo = <T extends THREE.BufferGeometry>(g: T): T => {
    geometries.push(g);
    return g;
  };
  const trackMat = <T extends THREE.Material>(m: T): T => {
    materials.push(m);
    return m;
  };

  const root = new THREE.Group();
  root.name = `RobloxRig_${spec.id}`;

  const skinMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: spec.skinHex,
      roughness: 0.56,
      metalness: 0.02,
    })
  );
  const torsoMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: spec.torsoHex,
      roughness: spec.roughnessTorso,
      metalness: 0.12,
    })
  );
  const accentMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: spec.accentHex,
      roughness: 0.24,
      metalness: spec.metalnessAccent,
    })
  );
  const legsMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: spec.legsHex,
      roughness: 0.82,
      metalness: 0.08,
    })
  );
  const hairMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: spec.hairHex,
      roughness: 0.42,
      metalness: 0.14,
    })
  );
  const bootMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: '#111318',
      roughness: 0.34,
      metalness: 0.35,
    })
  );
  const furMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: '#E5E7EB',
      roughness: 0.94,
      metalness: 0.02,
    })
  );
  const steelMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: '#525E66',
      roughness: 0.36,
      metalness: 0.78,
    })
  );
  const goldBraidMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: '#EAB308',
      roughness: 0.26,
      metalness: 0.88,
    })
  );

  // Dynamic Face CanvasTexture
  const faceCanvas = document.createElement('canvas');
  faceCanvas.width = 512;
  faceCanvas.height = 512;
  drawRobloxFaceCanvas(faceCanvas, {
    expression,
    skinHex: spec.skinHex,
    irisColor: spec.irisHex ?? '#2563EB',
    browColor: spec.browHex ?? '#1E1918',
    blushIntensity: spec.blushIntensity ?? 0.42,
    blinkAmount: 0,
    lookX: 0,
    lookY: 0,
    mouthOpen: 0,
    facialHair: spec.facialHair ?? 'none',
    maskStyle: spec.maskStyle ?? 'none',
  });

  const faceTexture = new THREE.CanvasTexture(faceCanvas);
  faceTexture.colorSpace = THREE.SRGBColorSpace;
  faceTexture.anisotropy = maxAnisotropy;
  textures.push(faceTexture);

  const faceMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: 0xffffff,
      map: faceTexture,
      transparent: true,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      roughness: 0.42,
      metalness: 0.02,
    })
  );

  const partsForExplode: ArticulatedRobloxRig['partsForExplode'] = [];
  const registerExplode = (obj: THREE.Object3D, explodeOffset: [number, number, number]) => {
    partsForExplode.push({
      obj,
      basePos: obj.position.clone(),
      explodeOffset: new THREE.Vector3(...explodeOffset),
    });
  };

  // Hips / Pelvis Root (y = 1.16 grounds boots cleanly on y = 0)
  const hips = new THREE.Group();
  hips.position.set(0, 1.16, 0);
  root.add(hips);

  // Belt & Buckle (accent detail)
  const beltGeo = trackGeo(createBeveledBlockGeometry(1.18, 0.18, 0.62, 0.025));
  const beltMesh = new THREE.Mesh(beltGeo, bootMat);
  beltMesh.position.set(0, 0.04, 0);
  beltMesh.castShadow = true;
  beltMesh.receiveShadow = true;
  hips.add(beltMesh);

  const buckleGeo = trackGeo(createBeveledBlockGeometry(0.24, 0.16, 0.08, 0.02));
  const buckleMesh = new THREE.Mesh(buckleGeo, accentMat);
  buckleMesh.position.set(0, 0.04, 0.31);
  buckleMesh.castShadow = true;
  hips.add(buckleMesh);

  // True R15 Split Legs: Thigh -> Knee Cap -> Shin -> Boot
  const thighGeo = trackGeo(createBeveledBlockGeometry(0.5, 0.56, 0.52, 0.04));
  const kneeCapGeo = trackGeo(new THREE.SphereGeometry(0.245, 14, 12));
  const shinGeo = trackGeo(createBeveledBlockGeometry(0.47, 0.54, 0.5, 0.038));
  const bootGeo = trackGeo(createBeveledBlockGeometry(0.53, 0.28, 0.58, 0.035));

  const buildLeg = (side: -1 | 1) => {
    const thighPivot = new THREE.Group();
    thighPivot.position.set(side * 0.29, -0.02, 0);
    hips.add(thighPivot);
    registerExplode(thighPivot, [side * 0.28, -0.32, 0]);

    const thighMesh = new THREE.Mesh(thighGeo, legsMat);
    thighMesh.position.set(0, -0.27, 0);
    thighMesh.castShadow = true;
    thighMesh.receiveShadow = true;
    thighPivot.add(thighMesh);

    const kneeCap = new THREE.Mesh(kneeCapGeo, legsMat);
    kneeCap.position.set(0, -0.54, 0);
    kneeCap.scale.set(0.95, 0.78, 0.96);
    kneeCap.castShadow = true;
    thighPivot.add(kneeCap);

    const shinPivot = new THREE.Group();
    shinPivot.position.set(0, -0.54, 0);
    thighPivot.add(shinPivot);
    registerExplode(shinPivot, [side * 0.12, -0.26, 0]);

    const shinMesh = new THREE.Mesh(shinGeo, legsMat);
    shinMesh.position.set(0, -0.27, 0);
    shinMesh.castShadow = true;
    shinMesh.receiveShadow = true;
    shinPivot.add(shinMesh);

    const bootMesh = new THREE.Mesh(bootGeo, bootMat);
    bootMesh.position.set(0, -0.46, 0.025);
    bootMesh.castShadow = true;
    bootMesh.receiveShadow = true;
    shinPivot.add(bootMesh);

    return { thighPivot, shinPivot };
  };

  const { thighPivot: leftThighPivot, shinPivot: leftShinPivot } = buildLeg(-1);
  const { thighPivot: rightThighPivot, shinPivot: rightShinPivot } = buildLeg(1);

  // Waist Pivot -> Torso Group (allows natural forward lean, crouch, recoil & twist)
  const waistPivot = new THREE.Group();
  waistPivot.position.set(0, 0.14, 0);
  hips.add(waistPivot);

  const torsoGroup = new THREE.Group();
  waistPivot.add(torsoGroup);
  registerExplode(torsoGroup, [0, 0.22, 0]);

  const torsoGeo = trackGeo(createBeveledBlockGeometry(1.16, 1.16, 0.6, 0.055));
  const torsoMesh = new THREE.Mesh(torsoGeo, torsoMat);
  torsoMesh.position.set(0, 0.58, 0);
  torsoMesh.castShadow = true;
  torsoMesh.receiveShadow = true;
  torsoGroup.add(torsoMesh);

  // Chest placket / jacket trim
  const trimGeo = trackGeo(createBeveledBlockGeometry(0.28, 1.06, 0.08, 0.02));
  const trimMesh = new THREE.Mesh(trimGeo, accentMat);
  trimMesh.position.set(0, 0.58, 0.29);
  trimMesh.castShadow = true;
  torsoGroup.add(trimMesh);

  // Collar
  const collarGeo = trackGeo(new THREE.TorusGeometry(0.32, 0.075, 10, 20));
  const collarMesh = new THREE.Mesh(collarGeo, accentMat);
  collarMesh.rotation.x = Math.PI / 2;
  collarMesh.position.set(0, 1.16, 0);
  collarMesh.castShadow = true;
  torsoGroup.add(collarMesh);

  // True R15 Split Arms: UpperArm -> Elbow Joint -> Forearm -> Cuff -> Hand
  const upperArmGeo = trackGeo(createBeveledBlockGeometry(0.46, 0.52, 0.46, 0.04));
  const elbowCapGeo = trackGeo(new THREE.SphereGeometry(0.215, 14, 12));
  const forearmGeo = trackGeo(createBeveledBlockGeometry(0.43, 0.46, 0.43, 0.036));
  const cuffGeo = trackGeo(createBeveledBlockGeometry(0.47, 0.14, 0.47, 0.025));
  const handGeo = trackGeo(createBeveledBlockGeometry(0.35, 0.24, 0.35, 0.04));

  const buildArm = (side: -1 | 1) => {
    const upperArmPivot = new THREE.Group();
    upperArmPivot.position.set(side * 0.84, 1.04, 0);
    torsoGroup.add(upperArmPivot);
    registerExplode(upperArmPivot, [side * 0.52, 0.16, 0]);

    const upperArmMesh = new THREE.Mesh(upperArmGeo, torsoMat);
    upperArmMesh.position.set(0, -0.22, 0);
    upperArmMesh.castShadow = true;
    upperArmMesh.receiveShadow = true;
    upperArmPivot.add(upperArmMesh);

    const elbowCap = new THREE.Mesh(elbowCapGeo, torsoMat);
    elbowCap.position.set(0, -0.47, 0);
    elbowCap.scale.set(0.95, 0.78, 0.95);
    elbowCap.castShadow = true;
    upperArmPivot.add(elbowCap);

    const forearmPivot = new THREE.Group();
    forearmPivot.position.set(0, -0.47, 0);
    upperArmPivot.add(forearmPivot);
    registerExplode(forearmPivot, [side * 0.22, -0.18, 0]);

    const forearmMesh = new THREE.Mesh(forearmGeo, torsoMat);
    forearmMesh.position.set(0, -0.22, 0);
    forearmMesh.castShadow = true;
    forearmMesh.receiveShadow = true;
    forearmPivot.add(forearmMesh);

    const cuffMesh = new THREE.Mesh(cuffGeo, accentMat);
    cuffMesh.position.set(0, -0.4, 0);
    forearmPivot.add(cuffMesh);

    const handMesh = new THREE.Mesh(handGeo, skinMat);
    handMesh.position.set(0, -0.55, 0);
    handMesh.castShadow = true;
    forearmPivot.add(handMesh);

    const handSocket = new THREE.Group();
    handSocket.name = side < 0 ? 'leftHandSocket' : 'rightHandSocket';
    handSocket.position.set(0, -0.56, 0.08);
    forearmPivot.add(handSocket);

    return { upperArmPivot, forearmPivot, handSocket };
  };

  const {
    upperArmPivot: leftUpperArmPivot,
    forearmPivot: leftForearmPivot,
    handSocket: leftHandSocket,
  } = buildArm(-1);
  const {
    upperArmPivot: rightUpperArmPivot,
    forearmPivot: rightForearmPivot,
    handSocket: rightHandSocket,
  } = buildArm(1);

  // Neck Pivot -> Head Group (pitch/yaw/roll articulation)
  const neckPivot = new THREE.Group();
  neckPivot.position.set(0, 1.24, 0);
  torsoGroup.add(neckPivot);

  const neckGeo = trackGeo(new THREE.CylinderGeometry(0.18, 0.21, 0.16, 14));
  const neckMesh = new THREE.Mesh(neckGeo, skinMat);
  neckMesh.position.set(0, 0.02, 0);
  neckPivot.add(neckMesh);

  const headGroup = new THREE.Group();
  neckPivot.add(headGroup);
  registerExplode(headGroup, [0, 0.65, 0]);

  // LatheGeometry for iconic smooth beveled Roblox head silhouette
  const headPoints = [
    new THREE.Vector2(0.0, 0.0),
    new THREE.Vector2(0.28, 0.0),
    new THREE.Vector2(0.39, 0.08),
    new THREE.Vector2(0.41, 0.22),
    new THREE.Vector2(0.41, 0.56),
    new THREE.Vector2(0.37, 0.72),
    new THREE.Vector2(0.24, 0.78),
    new THREE.Vector2(0.0, 0.79),
  ];
  const headGeo = trackGeo(new THREE.LatheGeometry(headPoints, 28));
  const headMesh = new THREE.Mesh(headGeo, skinMat);
  headMesh.castShadow = true;
  headMesh.receiveShadow = true;
  headGroup.add(headMesh);

  // Curved transparent face decal sitting cleanly on front cylinder surface (zero seam / zero Z-fighting)
  const faceArcGeo = trackGeo(
    new THREE.CylinderGeometry(0.416, 0.416, 0.56, 28, 1, true, -Math.PI * 0.37, Math.PI * 0.74)
  );
  const facePlate = new THREE.Mesh(faceArcGeo, faceMat);
  facePlate.position.set(0, 0.385, 0);
  facePlate.renderOrder = 2;
  headGroup.add(facePlate);

  // Composite Headgear & Hair Silhouettes (all 9 styles cleanly seated above eyes)
  const hairStrands: THREE.Mesh[] = [];

  const addBaseHairCap = (includeBangs = true, isParted = false) => {
    // Full snug scalp crown hugging top & upper sides of the beveled head (leaves brows 100% clear)
    const hairCrownGeo = trackGeo(
      new THREE.SphereGeometry(0.452, 24, 16, 0, Math.PI * 2, 0, Math.PI * 0.48)
    );
    const hairCrown = new THREE.Mesh(hairCrownGeo, hairMat);
    hairCrown.scale.set(1.03, 0.85, 1.05);
    hairCrown.position.set(0, 0.565, -0.028);
    hairCrown.castShadow = true;
    headGroup.add(hairCrown);

    // Full back + temple coverage wrap
    const hairBackGeo = trackGeo(
      new THREE.CylinderGeometry(0.448, 0.432, 0.46, 22, 1, false, Math.PI * 0.46, Math.PI * 1.08)
    );
    const hairBack = new THREE.Mesh(hairBackGeo, hairMat);
    hairBack.position.set(0, 0.41, -0.015);
    hairBack.castShadow = true;
    headGroup.add(hairBack);

    // Rear hair flow locks tucked neatly behind the head (sway gently with hairWind)
    const strandCount = spec.hairStyle === 'long_sweep' ? 7 : 5;
    for (let i = 0; i < strandCount; i++) {
      const t = (i / (strandCount - 1)) * 2 - 1;
      const isLong = spec.hairStyle === 'long_sweep';
      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(t * 0.28, 0.68, -0.26),
        new THREE.Vector3(t * 0.31, isLong ? 0.34 : 0.47, isLong ? -0.46 : -0.42),
        new THREE.Vector3(t * 0.27, isLong ? -0.08 : 0.24, isLong ? -0.54 : -0.45),
      ]);
      const strandGeo = trackGeo(new THREE.TubeGeometry(curve, 10, isLong ? 0.072 : 0.062, 8, false));
      const strand = new THREE.Mesh(strandGeo, hairMat);
      strand.castShadow = true;
      strand.userData.baseIndex = i;
      headGroup.add(strand);
      hairStrands.push(strand);
    }

    if (includeBangs) {
      if (isParted) {
        // Sculpted modern viral-Roblox side-parted hair: voluminous left-to-right swoosh + snug sideburns
        const mainWave = new THREE.Mesh(
          trackGeo(createBeveledBlockGeometry(0.62, 0.19, 0.56, 0.075)),
          hairMat
        );
        mainWave.position.set(0.08, 0.81, 0.04);
        mainWave.rotation.set(0.08, 0, -0.14);
        mainWave.castShadow = true;
        headGroup.add(mainWave);

        const secondaryWave = new THREE.Mesh(
          trackGeo(createBeveledBlockGeometry(0.35, 0.16, 0.50, 0.065)),
          hairMat
        );
        secondaryWave.position.set(-0.24, 0.78, 0.02);
        secondaryWave.rotation.set(0.06, 0, 0.22);
        secondaryWave.castShadow = true;
        headGroup.add(secondaryWave);

        // Soft front curtain bangs curving cleanly along the upper forehead above the brows
        const sweepRight = new THREE.CatmullRomCurve3([
          new THREE.Vector3(-0.12, 0.83, 0.22),
          new THREE.Vector3(0.12, 0.78, 0.41),
          new THREE.Vector3(0.36, 0.65, 0.33),
        ]);
        const sweepRightMesh = new THREE.Mesh(
          trackGeo(new THREE.TubeGeometry(sweepRight, 10, 0.074, 8, false)),
          hairMat
        );
        sweepRightMesh.castShadow = true;
        headGroup.add(sweepRightMesh);
        hairStrands.push(sweepRightMesh);

        const sweepLeft = new THREE.CatmullRomCurve3([
          new THREE.Vector3(-0.18, 0.82, 0.21),
          new THREE.Vector3(-0.34, 0.73, 0.34),
          new THREE.Vector3(-0.42, 0.55, 0.22),
        ]);
        const sweepLeftMesh = new THREE.Mesh(
          trackGeo(new THREE.TubeGeometry(sweepLeft, 10, 0.065, 8, false)),
          hairMat
        );
        sweepLeftMesh.castShadow = true;
        headGroup.add(sweepLeftMesh);
        hairStrands.push(sweepLeftMesh);

        // Snug side locks framing both temples cleanly
        for (const sx of [-1, 1]) {
          const templeLock = new THREE.Mesh(
            trackGeo(createBeveledBlockGeometry(0.12, 0.34, 0.24, 0.04)),
            hairMat
          );
          templeLock.position.set(sx * 0.41, 0.48, 0.06);
          templeLock.rotation.z = sx * -0.06;
          templeLock.castShadow = true;
          headGroup.add(templeLock);
        }
      } else {
        for (let b = -1; b <= 1; b++) {
          const bangCurve = new THREE.CatmullRomCurve3([
            new THREE.Vector3(b * 0.16, 0.80, 0.18),
            new THREE.Vector3(b * 0.2, 0.72, 0.41),
            new THREE.Vector3(b * 0.24, 0.61, 0.44),
          ]);
          const bangGeo = trackGeo(new THREE.TubeGeometry(bangCurve, 8, 0.056, 7, false));
          const bang = new THREE.Mesh(bangGeo, hairMat);
          bang.castShadow = true;
          headGroup.add(bang);
          hairStrands.push(bang);
        }
      }
    }
  };

  if (spec.hairStyle === 'snow_hood') {
    // Insulated arctic parka hood shell + fluffy off-white fur trim + drawstrings
    const hoodShellGeo = trackGeo(
      new THREE.SphereGeometry(0.52, 24, 18, -Math.PI * 0.1, Math.PI * 2.2, 0, Math.PI * 0.74)
    );
    const hoodShell = new THREE.Mesh(hoodShellGeo, torsoMat);
    hoodShell.position.set(0, 0.44, -0.06);
    hoodShell.scale.set(1.04, 1.05, 1.12);
    hoodShell.castShadow = true;
    headGroup.add(hoodShell);

    const furRimGeo = trackGeo(new THREE.TorusGeometry(0.45, 0.095, 12, 26));
    const furRim = new THREE.Mesh(furRimGeo, furMat);
    furRim.position.set(0, 0.43, 0.25);
    furRim.scale.set(1.0, 1.08, 0.82);
    furRim.castShadow = true;
    headGroup.add(furRim);

    // Subtle front hair peek under fur trim
    const peekBang = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(0.44, 0.1, 0.14, 0.03)),
      hairMat
    );
    peekBang.position.set(0, 0.72, 0.34);
    headGroup.add(peekBang);

    // Hanging hood drawstrings
    for (const sx of [-0.22, 0.22]) {
      const cord = new THREE.Mesh(
        trackGeo(new THREE.CylinderGeometry(0.018, 0.018, 0.28, 6)),
        furMat
      );
      cord.position.set(sx, -0.02, 0.35);
      headGroup.add(cord);
    }
  } else if (spec.hairStyle === 'ushanka') {
    // Quilted winter ushanka crown + plush front fur flap + hinged fur earflaps + emblem
    const crownGeo = trackGeo(new THREE.CylinderGeometry(0.44, 0.47, 0.36, 20));
    const crown = new THREE.Mesh(crownGeo, torsoMat);
    crown.position.set(0, 0.76, -0.02);
    crown.castShadow = true;
    headGroup.add(crown);

    const topCap = new THREE.Mesh(
      trackGeo(new THREE.SphereGeometry(0.44, 18, 10, 0, Math.PI * 2, 0, Math.PI * 0.45)),
      torsoMat
    );
    topCap.position.set(0, 0.86, -0.02);
    topCap.scale.set(1, 0.42, 1);
    headGroup.add(topCap);

    const frontFlap = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(0.68, 0.29, 0.16, 0.04)),
      furMat
    );
    frontFlap.position.set(0, 0.77, 0.41);
    frontFlap.rotation.x = -0.1;
    frontFlap.castShadow = true;
    headGroup.add(frontFlap);

    const emblem = new THREE.Mesh(
      trackGeo(new THREE.OctahedronGeometry(0.068, 0)),
      accentMat
    );
    emblem.position.set(0, 0.78, 0.5);
    emblem.scale.set(1, 1, 0.45);
    headGroup.add(emblem);

    for (const sx of [-1, 1]) {
      const earFlap = new THREE.Mesh(
        trackGeo(createBeveledBlockGeometry(0.16, 0.56, 0.34, 0.045)),
        furMat
      );
      earFlap.position.set(sx * 0.46, 0.48, -0.02);
      earFlap.rotation.z = sx * -0.14;
      earFlap.castShadow = true;
      headGroup.add(earFlap);
    }
  } else if (spec.hairStyle === 'officer_cap') {
    // Peaked military/cinema officer cap: flared crown + band + glossy brim + gold braid + badge
    const capBand = new THREE.Mesh(
      trackGeo(new THREE.CylinderGeometry(0.435, 0.43, 0.17, 24)),
      bootMat
    );
    capBand.position.set(0, 0.72, 0);
    capBand.castShadow = true;
    headGroup.add(capBand);

    const capTop = new THREE.Mesh(
      trackGeo(new THREE.CylinderGeometry(0.54, 0.44, 0.2, 24)),
      torsoMat
    );
    capTop.position.set(0, 0.87, -0.02);
    capTop.rotation.x = -0.08;
    capTop.castShadow = true;
    headGroup.add(capTop);

    // Glossy peaked visor brim
    const brimMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#0B0D12', roughness: 0.12, metalness: 0.45 })
    );
    const brim = new THREE.Mesh(
      trackGeo(new THREE.CylinderGeometry(0.46, 0.49, 0.04, 20, 1, false, -Math.PI * 0.38, Math.PI * 0.76)),
      brimMat
    );
    brim.position.set(0, 0.65, 0.22);
    brim.rotation.x = 0.22;
    brim.castShadow = true;
    headGroup.add(brim);

    // Gold braid cord & center insignia badge
    const cord = new THREE.Mesh(
      trackGeo(new THREE.TorusGeometry(0.445, 0.022, 8, 22, Math.PI * 0.82)),
      goldBraidMat
    );
    cord.rotation.x = Math.PI / 2;
    cord.rotation.z = Math.PI * 0.09;
    cord.position.set(0, 0.69, 0.02);
    headGroup.add(cord);

    const badge = new THREE.Mesh(
      trackGeo(new THREE.CylinderGeometry(0.07, 0.055, 0.04, 6)),
      goldBraidMat
    );
    badge.rotation.x = Math.PI / 2;
    badge.position.set(0, 0.84, 0.46);
    headGroup.add(badge);

    // Short neatly cropped back hair under cap
    const cropHair = new THREE.Mesh(
      trackGeo(new THREE.CylinderGeometry(0.43, 0.41, 0.34, 18, 1, false, Math.PI * 0.56, Math.PI * 0.88)),
      hairMat
    );
    cropHair.position.set(0, 0.44, -0.02);
    headGroup.add(cropHair);
  } else if (spec.hairStyle === 'steel_helmet') {
    // Brushed steel combat helmet: domed shell + flared rim + tactical band + chinstrap
    const dome = new THREE.Mesh(
      trackGeo(new THREE.SphereGeometry(0.49, 24, 16, 0, Math.PI * 2, 0, Math.PI * 0.56)),
      steelMat
    );
    dome.position.set(0, 0.55, -0.01);
    dome.scale.set(1.03, 0.96, 1.07);
    dome.castShadow = true;
    headGroup.add(dome);

    const rim = new THREE.Mesh(
      trackGeo(new THREE.TorusGeometry(0.49, 0.045, 10, 26)),
      steelMat
    );
    rim.rotation.x = Math.PI / 2;
    rim.position.set(0, 0.57, -0.01);
    rim.scale.set(1.03, 1.08, 0.72);
    rim.castShadow = true;
    headGroup.add(rim);

    // Matte canvas helmet band
    const band = new THREE.Mesh(
      trackGeo(new THREE.CylinderGeometry(0.485, 0.495, 0.085, 24, 1, true)),
      bootMat
    );
    band.position.set(0, 0.66, -0.01);
    headGroup.add(band);

    // Chinstrap curve under jaw
    const strapCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-0.42, 0.54, 0.02),
      new THREE.Vector3(-0.34, 0.14, 0.22),
      new THREE.Vector3(0, 0.02, 0.34),
      new THREE.Vector3(0.34, 0.14, 0.22),
      new THREE.Vector3(0.42, 0.54, 0.02),
    ]);
    const strap = new THREE.Mesh(
      trackGeo(new THREE.TubeGeometry(strapCurve, 16, 0.022, 6, false)),
      bootMat
    );
    headGroup.add(strap);
  } else if (spec.hairStyle === 'hood_cowl') {
    const cowlShell = new THREE.Mesh(
      trackGeo(new THREE.SphereGeometry(0.51, 22, 16, 0, Math.PI * 2, 0, Math.PI * 0.72)),
      torsoMat
    );
    cowlShell.position.set(0, 0.45, -0.05);
    cowlShell.scale.set(1.04, 1.06, 1.12);
    cowlShell.castShadow = true;
    headGroup.add(cowlShell);

    const cowlRim = new THREE.Mesh(
      trackGeo(new THREE.TorusGeometry(0.43, 0.065, 10, 24)),
      accentMat
    );
    cowlRim.position.set(0, 0.44, 0.24);
    cowlRim.scale.set(1, 1.06, 0.7);
    headGroup.add(cowlRim);
  } else if (spec.hairStyle === 'cyber_visor') {
    addBaseHairCap(true, false);
    const visorGeo = trackGeo(
      new THREE.CylinderGeometry(0.455, 0.455, 0.16, 20, 1, true, -Math.PI * 0.42, Math.PI * 0.84)
    );
    const visorMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: spec.accentHex,
        emissive: spec.accentHex,
        emissiveIntensity: 0.75,
        roughness: 0.12,
        metalness: 0.85,
        side: THREE.DoubleSide,
      })
    );
    const visor = new THREE.Mesh(visorGeo, visorMat);
    visor.position.set(0, 0.46, 0.01);
    headGroup.add(visor);
  } else if (spec.hairStyle === 'parted_hair') {
    addBaseHairCap(true, true);
  } else {
    // spiky_flow or long_sweep
    addBaseHairCap(true, false);
  }

  // Hero Accessories (held items attached to rightForearmPivot so they track elbow bends!)
  const accessoryGroup = new THREE.Group();
  torsoGroup.add(accessoryGroup);

  if (spec.accessory === 'lantern') {
    const lanternHolder = new THREE.Group();
    lanternHolder.position.set(0.02, -0.68, 0.26);
    rightForearmPivot.add(lanternHolder);

    const frameMat = accentMat;
    const capGeo = trackGeo(new THREE.ConeGeometry(0.16, 0.12, 6));
    const cap = new THREE.Mesh(capGeo, frameMat);
    cap.position.y = 0.18;
    lanternHolder.add(cap);

    const baseGeo = trackGeo(new THREE.CylinderGeometry(0.14, 0.16, 0.06, 6));
    const base = new THREE.Mesh(baseGeo, frameMat);
    base.position.y = -0.14;
    lanternHolder.add(base);

    const coreGeo = trackGeo(new THREE.CylinderGeometry(0.1, 0.1, 0.26, 8));
    const coreMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#FDE68A',
        emissive: '#F59E0B',
        emissiveIntensity: 2.2,
        roughness: 0.2,
        metalness: 0.1,
      })
    );
    const core = new THREE.Mesh(coreGeo, coreMat);
    lanternHolder.add(core);
  } else if (spec.accessory === 'katana') {
    const swordGroup = new THREE.Group();
    swordGroup.position.set(0, -0.56, 0.18);
    swordGroup.rotation.x = Math.PI * 0.44;
    rightForearmPivot.add(swordGroup);

    const gripGeo = trackGeo(new THREE.CylinderGeometry(0.04, 0.045, 0.36, 8));
    const grip = new THREE.Mesh(gripGeo, bootMat);
    swordGroup.add(grip);

    const guardGeo = trackGeo(new THREE.CylinderGeometry(0.14, 0.14, 0.04, 12));
    const guard = new THREE.Mesh(guardGeo, accentMat);
    guard.position.y = 0.2;
    swordGroup.add(guard);

    const bladeGeo = trackGeo(createBeveledBlockGeometry(0.06, 1.45, 0.025, 0.008));
    const bladeMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#E2E8F0',
        roughness: 0.14,
        metalness: 0.96,
      })
    );
    const blade = new THREE.Mesh(bladeGeo, bladeMat);
    blade.position.y = 0.94;
    blade.castShadow = true;
    swordGroup.add(blade);
  } else if (spec.accessory === 'shoulder_pauldron') {
    const pauldronGeo = trackGeo(new THREE.SphereGeometry(0.38, 16, 12, 0, Math.PI * 2, 0, Math.PI * 0.55));
    const leftP = new THREE.Mesh(pauldronGeo, accentMat);
    leftP.position.set(-0.08, 0.16, 0);
    leftP.rotation.z = 0.35;
    leftP.castShadow = true;
    leftUpperArmPivot.add(leftP);

    const rightP = new THREE.Mesh(pauldronGeo, accentMat);
    rightP.position.set(0.08, 0.16, 0);
    rightP.rotation.z = -0.35;
    rightP.castShadow = true;
    rightUpperArmPivot.add(rightP);
  } else if (spec.accessory === 'cloak_scarf') {
    const tailCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0.24, 1.1, -0.25),
      new THREE.Vector3(0.32, 0.72, -0.48),
      new THREE.Vector3(0.22, 0.32, -0.62),
    ]);
    const tailGeo = trackGeo(new THREE.TubeGeometry(tailCurve, 12, 0.09, 8, false));
    const tail = new THREE.Mesh(tailGeo, accentMat);
    tail.castShadow = true;
    accessoryGroup.add(tail);
    hairStrands.push(tail);
  } else if (spec.accessory === 'backpack') {
    const packGeo = trackGeo(createBeveledBlockGeometry(0.76, 0.84, 0.36, 0.05));
    const pack = new THREE.Mesh(packGeo, bootMat);
    pack.position.set(0, 0.64, -0.45);
    pack.castShadow = true;
    accessoryGroup.add(pack);

    const thrusterGeo = trackGeo(new THREE.CylinderGeometry(0.11, 0.14, 0.3, 12));
    for (const sx of [-0.2, 0.2]) {
      const thr = new THREE.Mesh(thrusterGeo, accentMat);
      thr.position.set(sx, 0.34, -0.58);
      accessoryGroup.add(thr);
    }
  }

  return {
    root,
    hips,
    waistPivot,
    torsoGroup,
    neckPivot,
    headGroup,
    leftUpperArmPivot,
    leftForearmPivot,
    leftHandSocket,
    rightUpperArmPivot,
    rightForearmPivot,
    rightHandSocket,
    leftThighPivot,
    leftShinPivot,
    rightThighPivot,
    rightShinPivot,
    hairStrands,
    accessoryGroup,
    faceCanvas,
    faceTexture,
    partsForExplode,
    dispose: () => {
      geometries.forEach((g) => g.dispose());
      materials.forEach((m) => m.dispose());
      textures.forEach((t) => t.dispose());
    },
  };
}

export interface BuiltVolumetricGodRays {
  group: THREE.Group;
  update: (
    sunPosition: THREE.Vector3,
    lightColor: THREE.Color,
    keyIntensity: number,
    enabled: boolean
  ) => void;
  dispose: () => void;
}

/**
 * Soft feathered additive volumetric light shafts aligned along the live sun vector.
 * Lightweight enough to render cleanly on both GPU and software WebGL.
 */
export function buildVolumetricGodRays(): BuiltVolumetricGodRays {
  const group = new THREE.Group();
  group.name = 'VolumetricGodRays';

  const rayTexture = createGodRayTexture();
  const shaftGeo = new THREE.CylinderGeometry(0.42, 2.35, 13.5, 16, 1, true);
  // Shift origin so the cylinder extends downward along -Y from the sun source apex
  shaftGeo.translate(0, -6.75, 0);

  const materials: THREE.MeshBasicMaterial[] = [];
  const shaftOffsets: Array<{ x: number; z: number; scale: number; opacityMult: number }> = [
    { x: 0, z: 0, scale: 1.05, opacityMult: 1.0 },
    { x: -1.85, z: -0.9, scale: 0.84, opacityMult: 0.78 },
    { x: 1.75, z: -1.1, scale: 0.9, opacityMult: 0.82 },
    { x: -0.95, z: 1.35, scale: 0.72, opacityMult: 0.65 },
    { x: 1.25, z: 1.15, scale: 0.76, opacityMult: 0.68 },
  ];

  const shafts: Array<{ mesh: THREE.Mesh; offset: THREE.Vector3; opacityMult: number }> = [];
  for (const cfg of shaftOffsets) {
    const mat = new THREE.MeshBasicMaterial({
      color: 0xffe4b5,
      map: rayTexture,
      transparent: true,
      opacity: 0.14,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      side: THREE.DoubleSide,
    });
    materials.push(mat);
    const mesh = new THREE.Mesh(shaftGeo, mat);
    mesh.scale.set(cfg.scale, 1, cfg.scale);
    mesh.renderOrder = 6;
    group.add(mesh);
    shafts.push({
      mesh,
      offset: new THREE.Vector3(cfg.x, 0, cfg.z),
      opacityMult: cfg.opacityMult,
    });
  }

  const downVec = new THREE.Vector3(0, -1, 0);
  const targetCenter = new THREE.Vector3(0, 0.85, -0.35);
  const dirVec = new THREE.Vector3();
  const quat = new THREE.Quaternion();
  const rightVec = new THREE.Vector3();
  const fwdVec = new THREE.Vector3();
  const worldUp = new THREE.Vector3(0, 1, 0);
  const sunOrigin = new THREE.Vector3();
  const tinted = new THREE.Color();

  return {
    group,
    update: (sunPosition, lightColor, keyIntensity, enabled) => {
      group.visible = enabled && keyIntensity > 0.05;
      if (!group.visible) return;

      // Compute normalized light ray direction from sun toward stage center
      sunOrigin.copy(sunPosition);
      if (sunOrigin.lengthSq() < 0.01) {
        sunOrigin.set(6, 9, 5);
      }
      dirVec.subVectors(targetCenter, sunOrigin).normalize();
      quat.setFromUnitVectors(downVec, dirVec);

      // Build perpendicular basis for staggered shafts
      rightVec.crossVectors(dirVec, worldUp);
      if (rightVec.lengthSq() < 0.001) {
        rightVec.set(1, 0, 0);
      } else {
        rightVec.normalize();
      }
      fwdVec.crossVectors(rightVec, dirVec).normalize();

      // Blend light color slightly toward warm atmospheric scatter
      tinted.copy(lightColor).lerp(new THREE.Color(0xffffff), 0.18);
      const baseOpacity = Math.min(0.32, Math.max(0.09, 0.1 + keyIntensity * 0.045));

      for (let i = 0; i < shafts.length; i++) {
        const s = shafts[i];
        s.mesh.position
          .copy(sunOrigin)
          .addScaledVector(rightVec, s.offset.x)
          .addScaledVector(fwdVec, s.offset.z);
        s.mesh.quaternion.copy(quat);
        materials[i].color.copy(tinted);
        materials[i].opacity = baseOpacity * s.opacityMult;
      }
    },
    dispose: () => {
      shaftGeo.dispose();
      materials.forEach((m) => m.dispose());
      rayTexture.dispose();
    },
  };
}

export interface BuiltDiorama {
  group: THREE.Group;
  waterMesh?: THREE.Mesh;
  cabinGroup?: THREE.Group;
  snowSystem?: {
    points: THREE.Points;
    positions: Float32Array;
    speeds: Float32Array;
    phases: Float32Array;
  };
  sunbeamMaterials?: THREE.MeshBasicMaterial[];
  dispose: () => void;
}

/**
 * Build realistic multi-part PBR Roblox cinema environments (grounded at y = 0,
 * open horizons fading into scene fog rather than boxed rooms).
 */
export function buildEnvironmentDiorama(
  dioramaId: EnvironmentDioramaId,
  maxAnisotropy: number
): BuiltDiorama {
  const group = new THREE.Group();
  const geometries: THREE.BufferGeometry[] = [];
  const materials: THREE.Material[] = [];
  const textures: THREE.Texture[] = [];

  const trackGeo = <T extends THREE.BufferGeometry>(g: T): T => {
    geometries.push(g);
    return g;
  };
  const trackMat = <T extends THREE.Material>(m: T): T => {
    materials.push(m);
    return m;
  };

  const texKind =
    dioramaId === 'wet_alley'
      ? 'cobble'
      : dioramaId === 'magma_arena'
      ? 'magma'
      : dioramaId === 'storm_pier'
      ? 'wood'
      : dioramaId === 'arctic_pine_forest'
      ? 'snow'
      : dioramaId === 'suburban_town_street'
      ? 'asphalt_town'
      : dioramaId === 'wooden_interior_room'
      ? 'timber_floor'
      : 'stone';

  const groundTex = createGroundTextures(texKind, maxAnisotropy);
  textures.push(groundTex.map, groundTex.bumpMap, groundTex.roughnessMap);

  // Expansive grounded floor extending into fog
  const floorGeo = trackGeo(new THREE.CircleGeometry(28, 48));
  const floorMat = trackMat(
    new THREE.MeshStandardMaterial({
      color: 0xffffff,
      map: groundTex.map,
      bumpMap: groundTex.bumpMap,
      bumpScale: dioramaId === 'arctic_pine_forest' ? 0.05 : 0.08,
      roughnessMap: groundTex.roughnessMap,
      roughness:
        dioramaId === 'wet_alley'
          ? 0.55
          : dioramaId === 'arctic_pine_forest'
          ? 0.64
          : dioramaId === 'wooden_interior_room'
          ? 0.56
          : 0.82,
      metalness: dioramaId === 'wet_alley' ? 0.14 : 0.05,
    })
  );
  const floor = new THREE.Mesh(floorGeo, floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  group.add(floor);

  let waterMesh: THREE.Mesh | undefined;
  let cabinGroup: THREE.Group | undefined;
  let snowSystem: BuiltDiorama['snowSystem'];
  let sunbeamMaterials: THREE.MeshBasicMaterial[] | undefined;

  if (dioramaId === 'wet_alley') {
    // Reflective rain puddle offset at y = 0.025 (no Z-fighting)
    const puddleGeo = trackGeo(new THREE.CircleGeometry(2.3, 32));
    const puddleMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#203247',
        roughness: 0.08,
        metalness: 0.62,
        transparent: true,
        opacity: 0.72,
      })
    );
    const puddle = new THREE.Mesh(puddleGeo, puddleMat);
    puddle.rotation.x = -Math.PI / 2;
    puddle.position.set(1.3, 0.022, 1.1);
    puddle.receiveShadow = true;
    group.add(puddle);
    waterMesh = puddle;

    // Multi-part Cast-Iron Vintage Streetlamp (grounded landmark)
    const ironMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#1f242d', roughness: 0.38, metalness: 0.82 })
    );
    const lampGroup = new THREE.Group();
    lampGroup.position.set(-2.9, 0, -2.2);
    group.add(lampGroup);

    const plinth = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.28, 0.36, 0.75, 8)), ironMat);
    plinth.position.y = 0.375;
    plinth.castShadow = true;
    lampGroup.add(plinth);

    const pole = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.085, 0.13, 4.4, 10)), ironMat);
    pole.position.y = 2.6;
    pole.castShadow = true;
    lampGroup.add(pole);

    const arm = new THREE.Mesh(trackGeo(createBeveledBlockGeometry(1.1, 0.1, 0.1, 0.02)), ironMat);
    arm.position.set(0.45, 4.68, 0);
    lampGroup.add(arm);

    const bulbMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#FEF3C7',
        emissive: '#F59E0B',
        emissiveIntensity: 2.8,
        roughness: 0.15,
      })
    );
    const housing = new THREE.Mesh(trackGeo(new THREE.ConeGeometry(0.32, 0.24, 6)), ironMat);
    housing.position.set(0.92, 4.55, 0);
    lampGroup.add(housing);

    const bulb = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.18, 0.14, 0.34, 8)), bulbMat);
    bulb.position.set(0.92, 4.3, 0);
    lampGroup.add(bulb);

    // Clustered weathered wooden crates (composite framed crates)
    const crateMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#5b422e', roughness: 0.85, metalness: 0.04 })
    );
    const crateGeo = trackGeo(createBeveledBlockGeometry(0.95, 0.95, 0.95, 0.05));
    const crate1 = new THREE.Mesh(crateGeo, crateMat);
    crate1.position.set(2.9, 0.475, -2.1);
    crate1.rotation.y = 0.28;
    crate1.castShadow = true;
    crate1.receiveShadow = true;
    group.add(crate1);

    const crate2 = new THREE.Mesh(crateGeo, crateMat);
    crate2.scale.setScalar(0.75);
    crate2.position.set(3.55, 0.355, -1.2);
    crate2.rotation.y = -0.45;
    crate2.castShadow = true;
    group.add(crate2);
  } else if (dioramaId === 'magma_arena') {
    const rockMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#272429', roughness: 0.88, metalness: 0.12 })
    );
    const glowMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#FF7833',
        emissive: '#EA580C',
        emissiveIntensity: 2.6,
        roughness: 0.35,
      })
    );

    // Cracked central stone combat dais
    const dais = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(3.2, 3.6, 0.24, 12)), rockMat);
    dais.position.y = 0.12;
    dais.receiveShadow = true;
    group.add(dais);

    // Glowing magma fissure ring
    const ring = new THREE.Mesh(trackGeo(new THREE.TorusGeometry(3.35, 0.09, 8, 28)), glowMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.y = 0.06;
    group.add(ring);

    // Jagged basalt spires framing the horizon silhouette
    const spireGeo = trackGeo(new THREE.ConeGeometry(0.85, 4.4, 6));
    const spireConfigs: Array<[number, number, number, number]> = [
      [-4.2, -3.5, 1.15, 0.14],
      [4.4, -3.2, 0.95, -0.18],
      [-2.1, -5.2, 1.35, 0.08],
      [2.6, -5.0, 0.85, -0.12],
    ];
    for (const [x, z, s, tilt] of spireConfigs) {
      const spire = new THREE.Mesh(spireGeo, rockMat);
      spire.scale.set(s, s, s);
      spire.position.set(x, 2.0 * s, z);
      spire.rotation.z = tilt;
      spire.castShadow = true;
      group.add(spire);
    }
  } else if (dioramaId === 'storm_pier') {
    // Elevated weathered pier deck over surrounding water
    const deckMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: 0xffffff,
        map: groundTex.map,
        bumpMap: groundTex.bumpMap,
        bumpScale: 0.06,
        roughness: 0.78,
      })
    );
    const deck = new THREE.Mesh(trackGeo(createBeveledBlockGeometry(6.8, 0.26, 7.2, 0.04)), deckMat);
    deck.position.set(0, 0.13, -0.4);
    deck.receiveShadow = true;
    group.add(deck);

    // Surrounding ocean plane
    const oceanGeo = trackGeo(new THREE.PlaneGeometry(54, 54, 16, 16));
    const oceanMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#0e2842',
        roughness: 0.16,
        metalness: 0.58,
      })
    );
    const ocean = new THREE.Mesh(oceanGeo, oceanMat);
    ocean.rotation.x = -Math.PI / 2;
    ocean.position.y = 0.04;
    group.add(ocean);
    waterMesh = ocean;

    // Mooring bollards + harbor beacon
    const bollardMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#3b2d22', roughness: 0.84, metalness: 0.08 })
    );
    const ironMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#334155', roughness: 0.32, metalness: 0.85 })
    );
    for (const [bx, bz] of [
      [-2.8, 2.4],
      [2.8, 2.4],
      [-2.8, -3.1],
      [2.8, -3.1],
    ]) {
      const post = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.22, 0.24, 1.35, 10)), bollardMat);
      post.position.set(bx, 0.675, bz);
      post.castShadow = true;
      group.add(post);

      const cap = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.25, 0.25, 0.12, 10)), ironMat);
      cap.position.set(bx, 1.36, bz);
      group.add(cap);
    }
  } else if (dioramaId === 'arctic_pine_forest') {
    // 1. Sculpted snow-blind concealment mound & snowdrifts (grounded bottom-flush)
    const snowMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#EAF3FB',
        roughness: 0.62,
        metalness: 0.04,
      })
    );
    const frostRockMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#5C6C7D',
        roughness: 0.82,
        metalness: 0.08,
      })
    );

    const driftGeo = trackGeo(new THREE.SphereGeometry(1, 20, 14, 0, Math.PI * 2, 0, Math.PI * 0.52));
    const driftSpecs: Array<[number, number, number, number, number, number]> = [
      // Foreground-left snow-blind tactical mound
      [-2.85, 1.85, 2.25, 0.72, 1.45, 0.24],
      [-3.75, 1.35, 1.55, 0.56, 1.25, -0.18],
      // Rolling perimeter snowdrifts
      [3.8, 2.5, 2.4, 0.55, 1.5, -0.35],
      [-5.4, -3.2, 3.1, 0.92, 2.2, 0.42],
      [0.4, -6.2, 3.8, 0.85, 2.4, 0.08],
    ];
    for (const [dx, dz, sx, sy, sz, ry] of driftSpecs) {
      const mound = new THREE.Mesh(driftGeo, snowMat);
      mound.scale.set(sx, sy, sz);
      mound.position.set(dx, -0.02, dz);
      mound.rotation.y = ry;
      mound.receiveShadow = true;
      mound.castShadow = true;
      group.add(mound);
    }

    // Frosted boulder accents embedded near the snow-blind mound (kept clear of cabin porch)
    const rockGeo = trackGeo(new THREE.DodecahedronGeometry(0.45, 1));
    for (const [rx, rz, rs, ry] of [
      [-1.75, 2.25, 0.85, 0.4],
      [-3.95, 2.15, 1.15, 1.2],
      [-4.65, -0.85, 0.92, 2.1],
    ] as Array<[number, number, number, number]>) {
      const rock = new THREE.Mesh(rockGeo, frostRockMat);
      rock.scale.set(rs * 1.25, rs * 0.68, rs);
      rock.position.set(rx, rs * 0.24, rz);
      rock.rotation.y = ry;
      rock.castShadow = true;
      rock.receiveShadow = true;
      group.add(rock);
    }

    // 2. Frosted multi-tiered layered pine trees framing the clearing
    const barkMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#4A3424', roughness: 0.9, metalness: 0.04 })
    );
    const spruceDarkMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#1E4032', roughness: 0.84, metalness: 0.03 })
    );
    const spruceMidMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#275341', roughness: 0.8, metalness: 0.03 })
    );

    const trunkGeo = trackGeo(new THREE.CylinderGeometry(0.16, 0.24, 1.35, 8));
    const coneLower = trackGeo(new THREE.ConeGeometry(1.42, 1.65, 8));
    const coneMid = trackGeo(new THREE.ConeGeometry(1.12, 1.45, 8));
    const coneUpper = trackGeo(new THREE.ConeGeometry(0.82, 1.25, 8));
    const coneTip = trackGeo(new THREE.ConeGeometry(0.52, 0.98, 8));
    const snowCapLower = trackGeo(new THREE.ConeGeometry(1.14, 0.62, 8));
    const snowCapMid = trackGeo(new THREE.ConeGeometry(0.88, 0.56, 8));
    const snowCapUpper = trackGeo(new THREE.ConeGeometry(0.62, 0.48, 8));
    const snowCapTip = trackGeo(new THREE.ConeGeometry(0.4, 0.44, 8));

    const pinePlacements: Array<[number, number, number, number]> = [
      [-5.2, -2.4, 1.15, 0.2],
      [-6.8, -5.2, 1.35, 0.9],
      [-3.8, -5.4, 1.05, 1.7],
      [-1.4, -6.2, 1.28, 2.3],
      [1.3, -6.6, 1.18, 0.5],
      [-6.2, 0.8, 1.12, 1.4],
      [-5.4, 3.6, 0.96, 2.8],
      [6.4, -1.6, 1.22, 0.7],
      [5.8, 1.8, 1.04, 1.9],
      [7.4, -4.4, 1.32, 2.5],
      [-2.9, -8.1, 1.45, 0.3],
      [3.1, -8.5, 1.38, 1.1],
      [-8.2, -2.2, 1.42, 2.1],
      [8.2, -0.2, 1.26, 0.6],
    ];

    for (const [px, pz, scale, rotY] of pinePlacements) {
      const tree = new THREE.Group();
      tree.position.set(px, 0, pz);
      tree.rotation.y = rotY;
      tree.scale.setScalar(scale);

      const trunk = new THREE.Mesh(trunkGeo, barkMat);
      trunk.position.y = 0.675;
      trunk.castShadow = true;
      trunk.receiveShadow = true;
      tree.add(trunk);

      const t1 = new THREE.Mesh(coneLower, spruceDarkMat);
      t1.position.y = 1.78;
      t1.castShadow = true;
      t1.receiveShadow = true;
      tree.add(t1);

      const s1 = new THREE.Mesh(snowCapLower, snowMat);
      s1.position.y = 2.34;
      tree.add(s1);

      const t2 = new THREE.Mesh(coneMid, spruceMidMat);
      t2.position.y = 2.72;
      t2.castShadow = true;
      tree.add(t2);

      const s2 = new THREE.Mesh(snowCapMid, snowMat);
      s2.position.y = 3.2;
      tree.add(s2);

      const t3 = new THREE.Mesh(coneUpper, spruceDarkMat);
      t3.position.y = 3.56;
      t3.castShadow = true;
      tree.add(t3);

      const s3 = new THREE.Mesh(snowCapUpper, snowMat);
      s3.position.y = 3.98;
      tree.add(s3);

      const t4 = new THREE.Mesh(coneTip, spruceMidMat);
      t4.position.y = 4.26;
      t4.castShadow = true;
      tree.add(t4);

      const s4 = new THREE.Mesh(snowCapTip, snowMat);
      s4.position.y = 4.56;
      tree.add(s4);

      group.add(tree);
    }

    // 3. Toggleable Warm Finnish Log Cabin (hero background-right landmark)
    cabinGroup = new THREE.Group();
    cabinGroup.name = 'ArcticFinnishLogCabin';
    cabinGroup.position.set(4.45, 0, -4.65);
    cabinGroup.rotation.y = -0.44;
    group.add(cabinGroup);

    const logMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#7A4B2B', roughness: 0.84, metalness: 0.04 })
    );
    const logDarkMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#58331B', roughness: 0.88, metalness: 0.04 })
    );
    const cabinWindowGlowMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#FFF3C4',
        emissive: '#FF9E2C',
        emissiveIntensity: 2.35,
        roughness: 0.2,
      })
    );
    const roofTrimMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#422616', roughness: 0.86, metalness: 0.05 })
    );

    // Stone foundation plinth
    const foundation = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(4.5, 0.36, 3.6, 0.04)),
      frostRockMat
    );
    foundation.position.y = 0.18;
    foundation.receiveShadow = true;
    foundation.castShadow = true;
    cabinGroup.add(foundation);

    // Stacked notched horizontal round timber logs (front/back & left/right walls)
    const fbLogGeo = trackGeo(new THREE.CylinderGeometry(0.155, 0.155, 4.76, 10));
    fbLogGeo.rotateZ(Math.PI / 2);
    const sideLogGeo = trackGeo(new THREE.CylinderGeometry(0.155, 0.155, 3.86, 10));
    sideLogGeo.rotateX(Math.PI / 2);

    for (let tier = 0; tier < 8; tier++) {
      const y = 0.48 + tier * 0.28;
      const mat = tier % 2 === 0 ? logMat : logDarkMat;

      const frontLog = new THREE.Mesh(fbLogGeo, mat);
      frontLog.position.set(0, y, 1.56);
      frontLog.castShadow = true;
      frontLog.receiveShadow = true;
      cabinGroup.add(frontLog);

      const backLog = new THREE.Mesh(fbLogGeo, mat);
      backLog.position.set(0, y, -1.56);
      backLog.castShadow = true;
      cabinGroup.add(backLog);

      const leftLog = new THREE.Mesh(sideLogGeo, mat);
      leftLog.position.set(-2.06, y + 0.12, 0);
      leftLog.castShadow = true;
      cabinGroup.add(leftLog);

      const rightLog = new THREE.Mesh(sideLogGeo, mat);
      rightLog.position.set(2.06, y + 0.12, 0);
      rightLog.castShadow = true;
      cabinGroup.add(rightLog);
    }

    // Inner cabin core box so gaps between logs stay solid warm dark wood
    const cabinCore = new THREE.Mesh(
      trackGeo(new THREE.BoxGeometry(4.02, 2.32, 3.02)),
      logDarkMat
    );
    cabinCore.position.y = 1.52;
    cabinGroup.add(cabinCore);

    // Steep snow-covered gabled roof (two angled eaves + snow blanket)
    const roofSlabGeo = trackGeo(createBeveledBlockGeometry(5.25, 0.16, 2.58, 0.03));
    const snowRoofGeo = trackGeo(createBeveledBlockGeometry(5.32, 0.18, 2.62, 0.05));

    const leftRoof = new THREE.Mesh(roofSlabGeo, roofTrimMat);
    leftRoof.position.set(0, 3.36, -0.98);
    leftRoof.rotation.x = -0.62;
    leftRoof.castShadow = true;
    cabinGroup.add(leftRoof);

    const leftRoofSnow = new THREE.Mesh(snowRoofGeo, snowMat);
    leftRoofSnow.position.set(0, 3.49, -0.98);
    leftRoofSnow.rotation.x = -0.62;
    leftRoofSnow.receiveShadow = true;
    cabinGroup.add(leftRoofSnow);

    const rightRoof = new THREE.Mesh(roofSlabGeo, roofTrimMat);
    rightRoof.position.set(0, 3.36, 0.98);
    rightRoof.rotation.x = 0.62;
    rightRoof.castShadow = true;
    cabinGroup.add(rightRoof);

    const rightRoofSnow = new THREE.Mesh(snowRoofGeo, snowMat);
    rightRoofSnow.position.set(0, 3.49, 0.98);
    rightRoofSnow.rotation.x = 0.62;
    rightRoofSnow.receiveShadow = true;
    cabinGroup.add(rightRoofSnow);

    // Ridge beam & timber roof gable fill
    const ridgeBeam = new THREE.Mesh(
      trackGeo(new THREE.CylinderGeometry(0.14, 0.14, 5.4, 8)),
      roofTrimMat
    );
    ridgeBeam.rotation.z = Math.PI / 2;
    ridgeBeam.position.set(0, 4.02, 0);
    cabinGroup.add(ridgeBeam);
    const gableFill = new THREE.Mesh(
      trackGeo(new THREE.CylinderGeometry(0.01, 1.62, 1.38, 4)),
      logDarkMat
    );
    gableFill.scale.set(1.38, 1, 0.94);
    gableFill.rotation.y = Math.PI / 4;
    gableFill.position.set(0, 3.32, 0);
    cabinGroup.add(gableFill);

    // Stone chimney with frosted snow cap
    const chimney = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(0.68, 2.15, 0.68, 0.04)),
      frostRockMat
    );
    chimney.position.set(-1.15, 3.92, -0.58);
    chimney.castShadow = true;
    cabinGroup.add(chimney);

    const chimneyCap = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(0.78, 0.12, 0.78, 0.03)),
      snowMat
    );
    chimneyCap.position.set(-1.15, 5.02, -0.58);
    cabinGroup.add(chimneyCap);

    // Wooden porch deck + steps + framed door
    const porch = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(2.2, 0.24, 1.05, 0.03)),
      logDarkMat
    );
    porch.position.set(-0.65, 0.24, 2.15);
    porch.receiveShadow = true;
    cabinGroup.add(porch);

    const doorFrame = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(1.06, 1.92, 0.18, 0.03)),
      roofTrimMat
    );
    doorFrame.position.set(-0.65, 1.3, 1.72);
    cabinGroup.add(doorFrame);

    const doorPanel = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(0.86, 1.76, 0.14, 0.02)),
      logMat
    );
    doorPanel.position.set(-0.65, 1.28, 1.77);
    cabinGroup.add(doorPanel);

    // Warm glowing multi-pane windows (front-right + left side facing stage)
    const winFrameGeo = trackGeo(createBeveledBlockGeometry(1.12, 0.98, 0.18, 0.03));
    const winPaneGeo = trackGeo(new THREE.BoxGeometry(0.94, 0.8, 0.08));
    const mullionVGeo = trackGeo(new THREE.BoxGeometry(0.06, 0.82, 0.12));
    const mullionHGeo = trackGeo(new THREE.BoxGeometry(0.96, 0.06, 0.12));

    const addCabinWindow = (wx: number, wy: number, wz: number, rotY: number) => {
      const wg = new THREE.Group();
      wg.position.set(wx, wy, wz);
      wg.rotation.y = rotY;
      wg.add(new THREE.Mesh(winFrameGeo, roofTrimMat));
      const pane = new THREE.Mesh(winPaneGeo, cabinWindowGlowMat);
      pane.position.z = 0.06;
      wg.add(pane);
      const mv = new THREE.Mesh(mullionVGeo, roofTrimMat);
      mv.position.z = 0.09;
      wg.add(mv);
      const mh = new THREE.Mesh(mullionHGeo, roofTrimMat);
      mh.position.z = 0.09;
      wg.add(mh);
      cabinGroup!.add(wg);
    };
    addCabinWindow(0.98, 1.56, 1.7, 0);
    addCabinWindow(-2.18, 1.56, 0.0, -Math.PI / 2);

    // Warm glowing porch lantern + local PointLight spill
    const porchLantern = new THREE.Mesh(
      trackGeo(new THREE.CylinderGeometry(0.11, 0.09, 0.24, 8)),
      cabinWindowGlowMat
    );
    porchLantern.position.set(0.08, 2.08, 1.88);
    cabinGroup.add(porchLantern);

    const cabinLight = new THREE.PointLight('#FFAE52', 2.4, 9.5, 2);
    cabinLight.position.set(0.2, 2.0, 2.35);
    cabinGroup.add(cabinLight);

    // 4. Gentle falling Arctic snow particles
    const snowCount = 260;
    const snowPositions = new Float32Array(snowCount * 3);
    const snowSpeeds = new Float32Array(snowCount);
    const snowPhases = new Float32Array(snowCount);
    for (let i = 0; i < snowCount; i++) {
      // Deterministic pseudo-random distribution across the stage clearing
      const r1 = Math.sin(i * 12.9898 + 1.1) * 43758.5453;
      const r2 = Math.sin(i * 78.233 + 2.3) * 43758.5453;
      const r3 = Math.sin(i * 39.425 + 4.7) * 43758.5453;
      const fx = r1 - Math.floor(r1);
      const fy = r2 - Math.floor(r2);
      const fz = r3 - Math.floor(r3);
      snowPositions[i * 3] = (fx - 0.5) * 18;
      snowPositions[i * 3 + 1] = 0.2 + fy * 9.5;
      snowPositions[i * 3 + 2] = (fz - 0.5) * 16;
      snowSpeeds[i] = 0.55 + (i % 7) * 0.14;
      snowPhases[i] = fx * Math.PI * 2;
    }
    const snowGeo = trackGeo(new THREE.BufferGeometry());
    snowGeo.setAttribute('position', new THREE.BufferAttribute(snowPositions, 3));
    const snowTex = createSnowflakeTexture();
    textures.push(snowTex);
    const snowPointsMat = trackMat(
      new THREE.PointsMaterial({
        color: '#F8FBFF',
        map: snowTex,
        size: 0.24,
        transparent: true,
        opacity: 0.85,
        depthWrite: false,
      })
    );
    const snowPoints = new THREE.Points(snowGeo, snowPointsMat);
    group.add(snowPoints);
    snowSystem = {
      points: snowPoints,
      positions: snowPositions,
      speeds: snowSpeeds,
      phases: snowPhases,
    };
  } else if (dioramaId === 'suburban_town_street') {
    // 1. Paved Roblox town asphalt road, crosswalk & raised concrete sidewalks (zero Z-fighting)
    const asphaltMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#272C36', roughness: 0.78, metalness: 0.08 })
    );
    const sidewalkMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#A8B0BA', roughness: 0.86, metalness: 0.04 })
    );
    const stripeYellowMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#F5C443', roughness: 0.55, metalness: 0.05 })
    );
    const stripeWhiteMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#EAEFF5', roughness: 0.6, metalness: 0.04 })
    );

    const road = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(30, 0.04, 4.2)), asphaltMat);
    road.position.set(0, 0.02, 0.35);
    road.receiveShadow = true;
    group.add(road);

    // Yellow dashed centerline
    const dashGeo = trackGeo(new THREE.BoxGeometry(1.4, 0.014, 0.14));
    for (let dx = -12; dx <= 12; dx += 2.6) {
      const dash = new THREE.Mesh(dashGeo, stripeYellowMat);
      dash.position.set(dx, 0.047, 0.35);
      group.add(dash);
    }

    // Crosswalk bars near center stage
    const barGeo = trackGeo(new THREE.BoxGeometry(0.45, 0.014, 0.34));
    for (let cz = -1.25; cz <= 1.95; cz += 0.64) {
      const bar = new THREE.Mesh(barGeo, stripeWhiteMat);
      bar.position.set(-2.2, 0.047, cz);
      group.add(bar);
    }

    // North & south raised concrete sidewalks
    const sidewalkGeo = trackGeo(new THREE.BoxGeometry(30, 0.11, 1.55));
    const northWalk = new THREE.Mesh(sidewalkGeo, sidewalkMat);
    northWalk.position.set(0, 0.055, -2.52);
    northWalk.receiveShadow = true;
    group.add(northWalk);

    const southWalk = new THREE.Mesh(sidewalkGeo, sidewalkMat);
    southWalk.position.set(0, 0.055, 3.22);
    southWalk.receiveShadow = true;
    group.add(southWalk);

    // 2. Stylized multi-part Roblox suburban timber & brick houses
    const trimWhiteMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#EEF2F6', roughness: 0.72, metalness: 0.03 })
    );
    const warmWindowMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#FFF4C8',
        emissive: '#FFAF45',
        emissiveIntensity: 1.95,
        roughness: 0.22,
      })
    );
    const doorWoodMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#5A341E', roughness: 0.78, metalness: 0.05 })
    );
    const shutterMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#293548', roughness: 0.72, metalness: 0.08 })
    );
    const brickChimneyMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#7D3A2D', roughness: 0.88, metalness: 0.04 })
    );

    const houseSpecs: Array<{
      x: number;
      z: number;
      rotY: number;
      wallHex: string;
      roofHex: string;
      scale: number;
    }> = [
      { x: -6.2, z: -6.2, rotY: 0.04, wallHex: '#B64C3E', roofHex: '#333C4A', scale: 1.0 },
      { x: -1.1, z: -6.4, rotY: -0.02, wallHex: '#E5CFA8', roofHex: '#4E3629', scale: 1.06 },
      { x: 4.1, z: -6.2, rotY: -0.04, wallHex: '#5C7B96', roofHex: '#2B3544', scale: 0.98 },
      { x: 9.1, z: -6.3, rotY: -0.06, wallHex: '#C58B5B', roofHex: '#3D2F2A', scale: 1.02 },
    ];

    const houseBodyGeo = trackGeo(createBeveledBlockGeometry(3.8, 2.75, 3.2, 0.05));
    const porchStepGeo = trackGeo(createBeveledBlockGeometry(1.45, 0.24, 0.9, 0.03));
    const houseDoorGeo = trackGeo(createBeveledBlockGeometry(0.76, 1.56, 0.12, 0.02));
    const houseWinFrameGeo = trackGeo(createBeveledBlockGeometry(0.84, 0.88, 0.12, 0.02));
    const houseWinPaneGeo = trackGeo(new THREE.BoxGeometry(0.68, 0.72, 0.06));
    const roofPlateGeo = trackGeo(createBeveledBlockGeometry(4.35, 0.16, 2.42, 0.03));

    for (const h of houseSpecs) {
      const hg = new THREE.Group();
      hg.position.set(h.x, 0, h.z);
      hg.rotation.y = h.rotY;
      hg.scale.setScalar(h.scale);

      const wallMat = trackMat(
        new THREE.MeshStandardMaterial({ color: h.wallHex, roughness: 0.8, metalness: 0.04 })
      );
      const roofMat = trackMat(
        new THREE.MeshStandardMaterial({ color: h.roofHex, roughness: 0.85, metalness: 0.06 })
      );

      const body = new THREE.Mesh(houseBodyGeo, wallMat);
      body.position.y = 1.375;
      body.castShadow = true;
      body.receiveShadow = true;
      hg.add(body);

      // Pitched gabled roof
      const roofFront = new THREE.Mesh(roofPlateGeo, roofMat);
      roofFront.position.set(0, 3.36, 0.86);
      roofFront.rotation.x = 0.64;
      roofFront.castShadow = true;
      hg.add(roofFront);

      const roofBack = new THREE.Mesh(roofPlateGeo, roofMat);
      roofBack.position.set(0, 3.36, -0.86);
      roofBack.rotation.x = -0.64;
      roofBack.castShadow = true;
      hg.add(roofBack);

      const roofFill = new THREE.Mesh(
        trackGeo(new THREE.CylinderGeometry(0.01, 1.56, 1.25, 4)),
        wallMat
      );
      roofFill.scale.set(1.24, 1, 1.0);
      roofFill.rotation.y = Math.PI / 4;
      roofFill.position.set(0, 3.32, 0);
      hg.add(roofFill);

      // Chimney
      const chimney = new THREE.Mesh(
        trackGeo(createBeveledBlockGeometry(0.54, 1.5, 0.54, 0.03)),
        brickChimneyMat
      );
      chimney.position.set(1.15, 3.75, -0.45);
      chimney.castShadow = true;
      hg.add(chimney);

      // Front porch steps + door + porch awning
      const steps = new THREE.Mesh(porchStepGeo, sidewalkMat);
      steps.position.set(0, 0.12, 1.92);
      hg.add(steps);

      const door = new THREE.Mesh(houseDoorGeo, doorWoodMat);
      door.position.set(0, 0.98, 1.66);
      hg.add(door);

      const awning = new THREE.Mesh(
        trackGeo(createBeveledBlockGeometry(1.55, 0.12, 0.85, 0.02)),
        trimWhiteMat
      );
      awning.position.set(0, 1.98, 1.98);
      hg.add(awning);

      // Symmetrical glowing front windows with shutters (proud of front wall bevel)
      for (const wx of [-1.12, 1.12]) {
        const wf = new THREE.Mesh(houseWinFrameGeo, trimWhiteMat);
        wf.position.set(wx, 1.48, 1.66);
        hg.add(wf);

        const wp = new THREE.Mesh(houseWinPaneGeo, warmWindowMat);
        wp.position.set(wx, 1.48, 1.72);
        hg.add(wp);

        const sh = new THREE.Mesh(
          trackGeo(new THREE.BoxGeometry(0.18, 0.86, 0.07)),
          shutterMat
        );
        sh.position.set(wx + (wx < 0 ? -0.52 : 0.52), 1.48, 1.67);
        hg.add(sh);
      }

      group.add(hg);
    }

    // 3. White wooden picket fences along front yards
    const fencePostGeo = trackGeo(new THREE.BoxGeometry(0.1, 0.82, 0.1));
    const fencePicketGeo = trackGeo(new THREE.BoxGeometry(0.08, 0.72, 0.04));
    const fenceRailGeo = trackGeo(new THREE.BoxGeometry(3.4, 0.06, 0.05));

    for (const startX of [-8.2, -3.4, 1.4, 6.2]) {
      const fg = new THREE.Group();
      fg.position.set(startX, 0, -3.55);
      for (const px of [0, 1.7, 3.4]) {
        const post = new THREE.Mesh(fencePostGeo, trimWhiteMat);
        post.position.set(px, 0.41, 0);
        post.castShadow = true;
        fg.add(post);
      }
      for (const ry of [0.22, 0.56]) {
        const rail = new THREE.Mesh(fenceRailGeo, trimWhiteMat);
        rail.position.set(1.7, ry, 0);
        fg.add(rail);
      }
      for (let x = 0.22; x < 3.35; x += 0.26) {
        const picket = new THREE.Mesh(fencePicketGeo, trimWhiteMat);
        picket.position.set(x, 0.39, 0.02);
        fg.add(picket);
      }
      group.add(fg);
    }

    // 4. Vintage black iron streetlamps with glowing amber globes (capped at 3 local PointLights)
    const ironMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#1C222D', roughness: 0.36, metalness: 0.84 })
    );
    const globeGlowMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#FFF6D1',
        emissive: '#FFAA33',
        emissiveIntensity: 2.5,
        roughness: 0.14,
      })
    );
    const bushMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#2F663C', roughness: 0.86, metalness: 0.02 })
    );
    const lampPoleGeo = trackGeo(new THREE.CylinderGeometry(0.065, 0.1, 3.65, 10));
    const lampBaseGeo = trackGeo(new THREE.CylinderGeometry(0.18, 0.24, 0.5, 8));
    const lampGlobeGeo = trackGeo(new THREE.SphereGeometry(0.22, 12, 10));

    for (const [lx, lz] of [
      [-4.6, -2.15],
      [1.4, -2.15],
      [6.8, -2.15],
    ] as Array<[number, number]>) {
      const lamp = new THREE.Group();
      lamp.position.set(lx, 0.11, lz);
      const base = new THREE.Mesh(lampBaseGeo, ironMat);
      base.position.y = 0.25;
      base.castShadow = true;
      lamp.add(base);

      const pole = new THREE.Mesh(lampPoleGeo, ironMat);
      pole.position.y = 2.05;
      pole.castShadow = true;
      lamp.add(pole);

      const globe = new THREE.Mesh(lampGlobeGeo, globeGlowMat);
      globe.position.y = 4.02;
      lamp.add(globe);

      const cap = new THREE.Mesh(trackGeo(new THREE.ConeGeometry(0.26, 0.18, 8)), ironMat);
      cap.position.y = 4.24;
      lamp.add(cap);

      const pl = new THREE.PointLight('#FFBA60', 2.0, 8.5, 2);
      pl.position.y = 3.9;
      lamp.add(pl);

      group.add(lamp);
    }

    // Stylized yard bushes
    const bushGeo = trackGeo(new THREE.DodecahedronGeometry(0.42, 1));
    for (const [bx, bz, bs] of [
      [-4.1, -4.15, 1.0],
      [0.85, -4.15, 1.15],
      [5.75, -4.15, 0.95],
    ] as Array<[number, number, number]>) {
      const bush = new THREE.Mesh(bushGeo, bushMat);
      bush.scale.set(bs * 1.2, bs * 0.85, bs);
      bush.position.set(bx, 0.32 * bs, bz);
      bush.castShadow = true;
      group.add(bush);
    }
  } else if (dioramaId === 'wooden_interior_room') {
    // Cozy 3-wall timber room (open +Z front wall so OrbitControls is never occluded)
    const wallPlankMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#7D5130', roughness: 0.78, metalness: 0.04 })
    );
    const wainscotMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#58371E', roughness: 0.82, metalness: 0.04 })
    );
    const beamMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#452A17', roughness: 0.84, metalness: 0.05 })
    );
    const rugMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#7F2B2E', roughness: 0.92, metalness: 0.02 })
    );
    const rugBorderMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#C89B54', roughness: 0.88, metalness: 0.04 })
    );

    // Woven area rug offset cleanly above hardwood floor (y = 0.024, zero Z-fighting)
    const rugOuter = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(4.4, 0.024, 3.2)), rugBorderMat);
    rugOuter.position.set(0.1, 0.012, -0.55);
    rugOuter.receiveShadow = true;
    group.add(rugOuter);

    const rugInner = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(3.96, 0.012, 2.76)), rugMat);
    rugInner.position.set(0.1, 0.028, -0.55);
    rugInner.receiveShadow = true;
    group.add(rugInner);

    // Back wall (z = -4.2) & Right wall (x = 4.8) & Left wall with window opening (x = -4.8)
    const backWall = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(9.8, 4.7, 0.24)), wallPlankMat);
    backWall.position.set(0, 2.35, -4.2);
    backWall.receiveShadow = true;
    group.add(backWall);

    const backWainscot = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(9.7, 1.15, 0.08)), wainscotMat);
    backWainscot.position.set(0, 0.575, -4.04);
    backWainscot.receiveShadow = true;
    group.add(backWainscot);

    const rightWall = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.24, 4.7, 8.6)), wallPlankMat);
    rightWall.position.set(4.8, 2.35, 0.0);
    rightWall.receiveShadow = true;
    group.add(rightWall);

    const rightWainscot = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.08, 1.15, 8.5)), wainscotMat);
    rightWainscot.position.set(4.64, 0.575, 0.0);
    rightWainscot.receiveShadow = true;
    group.add(rightWainscot);

    // Left wall around frosted window cutout
    const leftWallMain = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.24, 4.7, 8.6)), wallPlankMat);
    leftWallMain.position.set(-4.8, 2.35, 0.0);
    leftWallMain.receiveShadow = true;
    group.add(leftWallMain);

    const leftWainscot = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.08, 1.15, 8.5)), wainscotMat);
    leftWainscot.position.set(-4.64, 0.575, 0.0);
    leftWainscot.receiveShadow = true;
    group.add(leftWainscot);

    // Corner vertical posts & exposed overhead timber ceiling rafters
    const postGeo = trackGeo(createBeveledBlockGeometry(0.28, 4.7, 0.28, 0.03));
    for (const [px, pz] of [
      [-4.65, -4.05],
      [4.65, -4.05],
      [-4.65, 4.1],
      [4.65, 4.1],
    ]) {
      const post = new THREE.Mesh(postGeo, beamMat);
      post.position.set(px, 2.35, pz);
      group.add(post);
    }

    const rafterGeo = trackGeo(createBeveledBlockGeometry(9.7, 0.24, 0.22, 0.03));
    for (const rz of [-3.6, -1.6, 0.4, 2.4]) {
      const rafter = new THREE.Mesh(rafterGeo, beamMat);
      rafter.position.set(0, 4.56, rz);
      group.add(rafter);
    }

    // Recessed Frosted Sunlight Window on Left Wall (x = -4.64, z = -1.2)
    const frostedWindowMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#FFF9E8',
        emissive: '#FFE4A8',
        emissiveIntensity: 2.1,
        roughness: 0.22,
      })
    );
    const winGroup = new THREE.Group();
    winGroup.position.set(-4.64, 2.55, -1.15);
    winGroup.rotation.y = Math.PI / 2;
    group.add(winGroup);

    const winFrame = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(2.35, 1.95, 0.18, 0.03)),
      beamMat
    );
    winGroup.add(winFrame);

    const winPane = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(2.06, 1.68, 0.08)), frostedWindowMat);
    winPane.position.z = 0.07;
    winGroup.add(winPane);

    // Window mullions + sill
    for (const mx of [-0.66, 0, 0.66]) {
      const mv = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.07, 1.72, 0.12)), beamMat);
      mv.position.set(mx, 0, 0.1);
      winGroup.add(mv);
    }
    const mh = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(2.1, 0.07, 0.12)), beamMat);
    mh.position.set(0, 0, 0.1);
    winGroup.add(mh);

    const sill = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(2.55, 0.12, 0.34, 0.02)),
      wainscotMat
    );
    sill.position.set(0, -1.0, 0.14);
    winGroup.add(sill);

    // Feathered diagonal volumetric window sunbeams streaming across the room floor
    const beamTex = createGodRayTexture();
    textures.push(beamTex);
    sunbeamMaterials = [];
    const sunbeamGeo = trackGeo(new THREE.PlaneGeometry(2.25, 5.8));
    for (const [offsetZ, tiltY, opacity] of [
      [-1.55, 0.08, 0.18],
      [-1.15, 0.0, 0.22],
      [-0.75, -0.08, 0.16],
    ] as Array<[number, number, number]>) {
      const sbMat = trackMat(
        new THREE.MeshBasicMaterial({
          color: '#FFE5B4',
          map: beamTex,
          transparent: true,
          opacity,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
          side: THREE.DoubleSide,
        })
      );
      sunbeamMaterials.push(sbMat);
      const beam = new THREE.Mesh(sunbeamGeo, sbMat);
      beam.position.set(-2.45, 1.65, offsetZ);
      beam.rotation.set(0, tiltY, -0.86);
      beam.renderOrder = 5;
      group.add(beam);
    }

    // Hero Indoor Props: Wooden Dialogue Table + Brass Lantern + Open Journal
    const tableGroup = new THREE.Group();
    tableGroup.position.set(-0.25, 0, -2.35);
    group.add(tableGroup);

    const tableTop = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(2.1, 0.14, 1.1, 0.03)),
      wainscotMat
    );
    tableTop.position.y = 0.88;
    tableTop.castShadow = true;
    tableTop.receiveShadow = true;
    tableGroup.add(tableTop);

    const legGeo = trackGeo(createBeveledBlockGeometry(0.11, 0.84, 0.11, 0.02));
    for (const [lx, lz] of [
      [-0.86, -0.38],
      [0.86, -0.38],
      [-0.86, 0.38],
      [0.86, 0.38],
    ]) {
      const leg = new THREE.Mesh(legGeo, beamMat);
      leg.position.set(lx, 0.42, lz);
      leg.castShadow = true;
      tableGroup.add(leg);
    }

    const brassMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#B4883C', roughness: 0.3, metalness: 0.82 })
    );
    const lanternFlameMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#FFF5CC',
        emissive: '#FF9E2C',
        emissiveIntensity: 2.5,
        roughness: 0.15,
      })
    );
    const lanternBase = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.14, 0.16, 0.08, 10)), brassMat);
    lanternBase.position.set(0.55, 0.99, -0.1);
    tableGroup.add(lanternBase);
    const lanternGlass = new THREE.Mesh(
      trackGeo(new THREE.CylinderGeometry(0.1, 0.11, 0.24, 10)),
      lanternFlameMat
    );
    lanternGlass.position.set(0.55, 1.15, -0.1);
    tableGroup.add(lanternGlass);
    const lanternCap = new THREE.Mesh(trackGeo(new THREE.ConeGeometry(0.15, 0.12, 10)), brassMat);
    lanternCap.position.set(0.55, 1.33, -0.1);
    tableGroup.add(lanternCap);

    const tableLight = new THREE.PointLight('#FFB457', 2.0, 8.0, 2);
    tableLight.position.set(0.55, 1.4, -0.05);
    tableGroup.add(tableLight);

    // Cozy Wooden Bed on the right side (x = 3.15, z = -2.45)
    const bedGroup = new THREE.Group();
    bedGroup.position.set(3.15, 0, -2.45);
    group.add(bedGroup);

    const mattressMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#EDE7DC', roughness: 0.88, metalness: 0.02 })
    );
    const quiltMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#395A7A', roughness: 0.9, metalness: 0.02 })
    );
    const bedFrame = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(2.05, 0.42, 2.55, 0.04)),
      wainscotMat
    );
    bedFrame.position.y = 0.28;
    bedFrame.castShadow = true;
    bedFrame.receiveShadow = true;
    bedGroup.add(bedFrame);

    const headboard = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(2.12, 1.28, 0.16, 0.04)),
      beamMat
    );
    headboard.position.set(0, 0.82, -1.24);
    headboard.castShadow = true;
    bedGroup.add(headboard);

    const mattress = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(1.88, 0.34, 2.38, 0.05)),
      mattressMat
    );
    mattress.position.set(0, 0.62, 0.02);
    mattress.receiveShadow = true;
    bedGroup.add(mattress);

    const quilt = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(1.94, 0.24, 1.65, 0.06)),
      quiltMat
    );
    quilt.position.set(0, 0.72, 0.4);
    quilt.receiveShadow = true;
    bedGroup.add(quilt);

    const pillow = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(1.22, 0.22, 0.56, 0.07)),
      mattressMat
    );
    pillow.position.set(0, 0.88, -0.78);
    bedGroup.add(pillow);

    // Tall wooden bookshelf + framed wall art on the back wall
    const shelfGroup = new THREE.Group();
    shelfGroup.position.set(-2.95, 0, -3.72);
    group.add(shelfGroup);

    const shelfBody = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(1.55, 2.55, 0.52, 0.04)),
      wainscotMat
    );
    shelfBody.position.y = 1.275;
    shelfBody.castShadow = true;
    shelfGroup.add(shelfBody);

    const bookColors = ['#A23B3B', '#2F5E7E', '#C28B3B', '#3E6B4C', '#6F4A7D'];
    const bookGeo = trackGeo(new THREE.BoxGeometry(0.14, 0.36, 0.32));
    for (let row = 0; row < 3; row++) {
      for (let b = 0; b < 5; b++) {
        const bMat = trackMat(
          new THREE.MeshStandardMaterial({
            color: bookColors[(row * 2 + b) % bookColors.length],
            roughness: 0.78,
          })
        );
        const book = new THREE.Mesh(bookGeo, bMat);
        book.position.set(-0.46 + b * 0.22, 0.78 + row * 0.62, 0.14);
        shelfGroup.add(book);
      }
    }

    // Framed picture on back wall
    const frameOuter = new THREE.Mesh(
      trackGeo(createBeveledBlockGeometry(1.65, 1.12, 0.1, 0.02)),
      beamMat
    );
    frameOuter.position.set(0.25, 2.75, -4.04);
    group.add(frameOuter);

    const canvasArtMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#466882', roughness: 0.65 })
    );
    const frameCanvas = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(1.42, 0.88, 0.06)), canvasArtMat);
    frameCanvas.position.set(0.25, 2.75, -3.99);
    group.add(frameCanvas);
  } else {
    // Stone Courtyard with columns & brazier fire pit
    const stoneMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#474c56', roughness: 0.84, metalness: 0.05 })
    );
    const ironMat = trackMat(
      new THREE.MeshStandardMaterial({ color: '#22262e', roughness: 0.34, metalness: 0.84 })
    );
    const colGeo = trackGeo(new THREE.CylinderGeometry(0.36, 0.42, 4.6, 12));
    const capGeo = trackGeo(createBeveledBlockGeometry(1.05, 0.26, 1.05, 0.04));

    for (const [cx, cz] of [
      [-3.4, -2.8],
      [3.4, -2.8],
    ]) {
      const col = new THREE.Mesh(colGeo, stoneMat);
      col.position.set(cx, 2.3, cz);
      col.castShadow = true;
      col.receiveShadow = true;
      group.add(col);

      const topCap = new THREE.Mesh(capGeo, stoneMat);
      topCap.position.set(cx, 4.62, cz);
      group.add(topCap);
    }

    // Iron fire brazier
    const brazierGroup = new THREE.Group();
    brazierGroup.position.set(-2.3, 0, 1.3);
    group.add(brazierGroup);

    const stand = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.18, 0.34, 0.9, 8)), ironMat);
    stand.position.y = 0.45;
    stand.castShadow = true;
    brazierGroup.add(stand);

    const bowl = new THREE.Mesh(trackGeo(new THREE.CylinderGeometry(0.55, 0.28, 0.32, 12)), ironMat);
    bowl.position.y = 1.02;
    bowl.castShadow = true;
    brazierGroup.add(bowl);

    const coalMat = trackMat(
      new THREE.MeshStandardMaterial({
        color: '#FB923C',
        emissive: '#EA580C',
        emissiveIntensity: 2.2,
        roughness: 0.5,
      })
    );
    const coals = new THREE.Mesh(trackGeo(new THREE.SphereGeometry(0.38, 12, 8)), coalMat);
    coals.scale.y = 0.42;
    coals.position.y = 1.12;
    brazierGroup.add(coals);
  }

  return {
    group,
    waterMesh,
    cabinGroup,
    snowSystem,
    sunbeamMaterials,
    dispose: () => {
      geometries.forEach((g) => g.dispose());
      materials.forEach((m) => m.dispose());
      textures.forEach((t) => t.dispose());
    },
  };
}
