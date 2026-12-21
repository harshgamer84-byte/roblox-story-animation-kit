import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildDeterministicBlueprintFromPrompt,
  createProceduralSceneObject,
  CURATED_INTERNET_3D_ASSETS,
  FORGE_STARTER_BLUEPRINTS,
  isBlockedIpAddress,
  normalizeProceduralBlueprint,
  validateExternalAssetUrl,
} from './assetForgeLogic';
import type { ProceduralPartSpec } from '../types/studio';

test('validateExternalAssetUrl blocks SSRF targets and non-HTTPS schemes', () => {
  assert.equal(validateExternalAssetUrl('http://example.com/model.glb').valid, false);
  assert.equal(validateExternalAssetUrl('file:///etc/passwd').valid, false);
  assert.equal(validateExternalAssetUrl('javascript:alert(1)').valid, false);
  assert.equal(validateExternalAssetUrl('https://localhost/model.glb').valid, false);
  assert.equal(validateExternalAssetUrl('https://127.0.0.1/model.glb').valid, false);
  assert.equal(validateExternalAssetUrl('https://169.254.169.254/latest/meta-data/').valid, false);
  assert.equal(validateExternalAssetUrl('https://10.0.0.5/secret.glb').valid, false);
  assert.equal(validateExternalAssetUrl('https://192.168.1.10/asset.glb').valid, false);
  assert.equal(validateExternalAssetUrl('https://[::1]/asset.glb').valid, false);
  assert.equal(validateExternalAssetUrl('https://user:pass@example.com/a.glb').valid, false);
});

test('validateExternalAssetUrl allows curated public HTTPS .glb asset URLs', () => {
  for (const item of CURATED_INTERNET_3D_ASSETS) {
    const res = validateExternalAssetUrl(item.url);
    assert.equal(res.valid, true, `Expected ${item.url} to be valid`);
    assert.ok(res.normalizedUrl?.startsWith('https://'));
  }
});

test('isBlockedIpAddress blocks private and metadata IPs while allowing public IPs', () => {
  assert.equal(isBlockedIpAddress('127.0.0.1'), true);
  assert.equal(isBlockedIpAddress('169.254.169.254'), true);
  assert.equal(isBlockedIpAddress('172.20.1.5'), true);
  assert.equal(isBlockedIpAddress('::ffff:127.0.0.1'), true);
  assert.equal(isBlockedIpAddress('185.199.108.133'), false);
});

test('normalizeProceduralBlueprint sanitizes colors, shapes, and bounds', () => {
  const bp = normalizeProceduralBlueprint(
    {
      name: 'Laser Torch',
      category: 'Gadget',
      parts: [
        {
          shape: 'invalid_shape',
          colorHex: '#abc',
          scale: [999, -2, 0.5],
          roughness: 5,
          metalness: -1,
          emissiveIntensity: 9,
        } as unknown as ProceduralPartSpec,
      ],
    },
    'ai_prompt'
  );
  assert.equal(bp.parts.length, 1);
  assert.equal(bp.parts[0].shape, 'box');
  assert.equal(bp.parts[0].colorHex, '#AABBCC');
  assert.equal(bp.parts[0].scale[0], 6);
  assert.equal(bp.parts[0].scale[1], 0.015);
  assert.equal(bp.parts[0].roughness, 1);
  assert.equal(bp.parts[0].metalness, 0);
  assert.equal(bp.parts[0].emissiveIntensity, 4);
});

test('buildDeterministicBlueprintFromPrompt & createProceduralSceneObject support hand attachment', () => {
  const bp = buildDeterministicBlueprintFromPrompt('glowing cyan ice katana', 'ai_prompt');
  assert.equal(bp.category, 'Weapon');
  assert.ok(bp.parts.length >= 3);
  const obj = createProceduralSceneObject(bp, [], { targetObjectId: 'actor-1', hand: 'right' });
  assert.equal(obj.kind, 'procedural');
  assert.equal(obj.attachedToObjectId, 'actor-1');
  assert.equal(obj.attachedHand, 'right');
  assert.ok(FORGE_STARTER_BLUEPRINTS.length >= 5);
});
