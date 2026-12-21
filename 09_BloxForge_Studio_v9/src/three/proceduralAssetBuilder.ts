import * as THREE from 'three';
import type { ProceduralAssetBlueprint, ProceduralPartSpec } from '../types/studio';

export interface BuiltProceduralAsset {
  group: THREE.Group;
  dispose: () => void;
}

function createGeometryForPart(part: ProceduralPartSpec): THREE.BufferGeometry {
  switch (part.shape) {
    case 'cylinder':
      return new THREE.CylinderGeometry(0.5, 0.5, 1, 18);
    case 'sphere':
      return new THREE.SphereGeometry(0.5, 18, 14);
    case 'cone':
      return new THREE.ConeGeometry(0.5, 1, 16);
    case 'torus':
      return new THREE.TorusGeometry(0.5, 0.16, 12, 24);
    case 'capsule':
      return new THREE.CapsuleGeometry(0.32, 0.45, 8, 16);
    case 'box':
    default:
      return new THREE.BoxGeometry(1, 1, 1);
  }
}

/**
 * Assemble a real PBR Three.js Group from a multi-part ProceduralAssetBlueprint
 * (created in the 3D Asset Forge, generated from an AI prompt, or extracted from video).
 */
export function buildProceduralAssetGroup(
  blueprint: ProceduralAssetBlueprint
): BuiltProceduralAsset {
  const group = new THREE.Group();
  group.name = `procedural:${blueprint.id}`;

  const geometries: THREE.BufferGeometry[] = [];
  const materials: THREE.Material[] = [];

  for (const part of blueprint.parts) {
    const geo = createGeometryForPart(part);
    geometries.push(geo);

    const hasEmissive = Boolean(part.emissiveHex && (part.emissiveIntensity ?? 0) > 0);
    const mat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(part.colorHex || '#94A3B8'),
      roughness: Math.max(0.05, Math.min(1, part.roughness ?? 0.5)),
      metalness: Math.max(0, Math.min(1, part.metalness ?? 0.2)),
      ...(hasEmissive
        ? {
            emissive: new THREE.Color(part.emissiveHex),
            emissiveIntensity: Math.max(0, Math.min(4, part.emissiveIntensity ?? 1.2)),
          }
        : {}),
    });
    materials.push(mat);

    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = part.label || part.id;
    mesh.position.set(part.position[0], part.position[1], part.position[2]);
    mesh.rotation.set(part.rotation[0], part.rotation[1], part.rotation[2]);
    mesh.scale.set(part.scale[0], part.scale[1], part.scale[2]);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    group.add(mesh);
  }

  return {
    group,
    dispose: () => {
      for (const g of geometries) g.dispose();
      for (const m of materials) m.dispose();
    },
  };
}
