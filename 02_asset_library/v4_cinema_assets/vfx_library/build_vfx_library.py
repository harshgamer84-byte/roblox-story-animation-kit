#!/usr/bin/env python3
"""
v4 Cinema 3D VFX Library Generator (Blender 4.x -> .glb, .blend & Roblox .rbxmx + QA Showcase)
----------------------------------------------------------------------------------------------
Builds all 12 reusable 3D VFX asset kits requested for high-end Roblox story animations:
  1. vfx_water_splash       - Splash crown, flying droplets, foam collar & concentric ripple rings
  2. vfx_lightning_bolt     - Branching jagged electric bolts + arc glow + ground spark ring
  3. vfx_fire_flame         - Layered emissive fire tongues + rising sparks & embers
  4. vfx_flowing_water      - Rippled translucent water sheet + rain streak array
  5. vfx_rocks_debris       - Sculpted boulders, shattered rock chunks & crater rim
  6. vfx_gas_smoke_air      - Billowing gas/smoke clouds + wind/air swirl ribbons + speed lines
  7. vfx_shatter_crack      - Exploding Voronoi shards + dark jagged surface crack mesh
  8. vfx_bobbing_float      - Animated levitation/bobbing energy rings + floating dust motes
  9. vfx_burn_smoke_char    - Charred carbon surface + glowing ember burn-edge + dark smoke plume
 10. vfx_power_aura         - Vertical anime/Roblox power-up column + orbiting aura shards
 11. vfx_portal_vortex      - Swirling glowing dimensional portal + cosmic event horizon
 12. vfx_shockwave_impact   - Expanding shockwave torus + radial dust cones + hit-flash star

Run inside Blender 4.x:
  LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a blender --background --python build_vfx_library.py
"""
import json
import math
import random
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

_PYENV_SP = "/opt/pyenv/versions/3.12.16/lib/python3.12/site-packages"
if Path(_PYENV_SP).exists() and _PYENV_SP not in sys.path:
    sys.path.append(_PYENV_SP)

import bpy
import bmesh
from mathutils import Vector, Euler

OUT_BASE = Path("/home/antigravity/roblox-story-animation-kit/02_asset_library/v4_cinema_assets/vfx_library")
GLB_DIR = OUT_BASE / "glb"
RBX_DIR = OUT_BASE / "rbxmx"
for d in (OUT_BASE, GLB_DIR, RBX_DIR):
    d.mkdir(parents=True, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, emission=0.0, emission_color=None, roughness=0.35, metallic=0.0, alpha=1.0, transmission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs and transmission > 0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission > 0:
        ec = emission_color if emission_color else color
        bsdf.inputs["Emission Color"].default_value = (*ec, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if alpha < 0.99:
        mat.blend_method = "BLEND"
    return mat


def add_mesh_obj(name, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), parent=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.scale = scale
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def make_ico(name, radius, subdiv, mat, loc=(0, 0, 0), scale=(1, 1, 1), noise=0.0, seed=1, parent=None):
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    if noise > 0:
        for v in bm.verts:
            f = 1.0 + rng.uniform(-noise, noise)
            v.co *= f
    return add_mesh_obj(name, bm, mat, loc=loc, scale=scale, parent=parent)


def make_cone(name, r1, r2, depth, segs, mat, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    return add_mesh_obj(name, bm, mat, loc=loc, rot=rot, scale=scale, parent=parent)


def make_torus_ring(name, major_r, minor_r, seg_u, seg_v, mat, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), parent=None):
    bm = bmesh.new()
    rings = []
    for i in range(seg_u):
        theta = 2.0 * math.pi * i / seg_u
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(seg_v):
            phi = 2.0 * math.pi * j / seg_v
            cp, sp = math.cos(phi), math.sin(phi)
            x = (major_r + minor_r * cp) * ct
            y = (major_r + minor_r * cp) * st
            z = minor_r * sp
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for i in range(seg_u):
        ni = (i + 1) % seg_u
        for j in range(seg_v):
            nj = (j + 1) % seg_v
            bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
    return add_mesh_obj(name, bm, mat, loc=loc, rot=rot, scale=scale, parent=parent)


def make_zigzag_bolt(name, pts, radius, mat, parent=None):
    bm = bmesh.new()
    segs = 6
    prev_ring = None
    for idx, pt in enumerate(pts):
        r = radius * (1.0 - 0.65 * (idx / max(1, len(pts) - 1)))
        tangent = (pts[min(idx + 1, len(pts) - 1)] - pts[max(idx - 1, 0)]).normalized()
        up = Vector((0, 1, 0)) if abs(tangent.y) < 0.9 else Vector((1, 0, 0))
        side1 = tangent.cross(up).normalized()
        side2 = tangent.cross(side1).normalized()
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            v = pt + (side1 * math.cos(a) + side2 * math.sin(a)) * r
            ring.append(bm.verts.new(v))
        if prev_ring:
            for k in range(segs):
                nk = (k + 1) % segs
                bm.faces.new((prev_ring[k], prev_ring[nk], ring[nk], ring[k]))
        prev_ring = ring
    return add_mesh_obj(name, bm, mat, parent=parent)


def build_vfx_water_splash(root):
    m_water = make_mat("WaterSplash", (0.20, 0.72, 0.98), emission=0.45, roughness=0.06, alpha=0.82, transmission=0.6)
    m_foam = make_mat("WaterFoam", (0.88, 0.96, 1.0), emission=0.9, roughness=0.25, alpha=0.92)
    # Concentric ripple rings
    for i, r in enumerate([0.45, 0.85, 1.25]):
        make_torus_ring(f"Ripple_{i}", r, 0.035 - i * 0.007, 28, 10, m_foam if i == 0 else m_water, loc=(0, 0, 0.03), parent=root)
    # Splash crown petals
    for i in range(12):
        ang = 2 * math.pi * i / 12
        tilt = 0.45 + 0.15 * (i % 2)
        h = 0.75 + 0.25 * (i % 3)
        make_cone(
            f"SplashPetal_{i}", 0.16, 0.02, h, 10, m_water,
            loc=(math.cos(ang) * 0.42, math.sin(ang) * 0.42, h * 0.45),
            rot=(math.sin(ang) * tilt, -math.cos(ang) * tilt, ang),
            scale=(1.0, 0.45, 1.0), parent=root,
        )
    # Flying droplets
    rng = random.Random(42)
    for i in range(20):
        ang = rng.uniform(0, 2 * math.pi)
        rad = rng.uniform(0.35, 1.15)
        z = rng.uniform(0.55, 1.55)
        make_ico(f"Drop_{i}", rng.uniform(0.035, 0.085), 2, m_foam if i % 3 == 0 else m_water,
                 loc=(math.cos(ang) * rad, math.sin(ang) * rad, z), scale=(0.8, 0.8, 1.35), parent=root)


def build_vfx_lightning_bolt(root):
    m_core = make_mat("BoltCore", (0.85, 0.97, 1.0), emission=9.0, emission_color=(0.65, 0.90, 1.0), roughness=0.1)
    m_arc = make_mat("BoltArc", (0.20, 0.65, 1.0), emission=5.5, emission_color=(0.25, 0.72, 1.0), roughness=0.1)
    rng = random.Random(77)
    pts = [Vector((0.0, 0.0, 2.4))]
    for step in range(1, 10):
        z = 2.4 - step * (2.35 / 9.0)
        pts.append(Vector((rng.uniform(-0.32, 0.32), rng.uniform(-0.22, 0.22), z)))
    pts[-1] = Vector((0.0, 0.0, 0.05))
    make_zigzag_bolt("MainBolt", pts, 0.085, m_core, parent=root)
    # Branches
    for b_idx, start_i in enumerate([2, 4, 6]):
        bpts = [pts[start_i]]
        dx = 0.35 if b_idx % 2 == 0 else -0.35
        for s in range(1, 5):
            bpts.append(bpts[-1] + Vector((dx + rng.uniform(-0.14, 0.14), rng.uniform(-0.18, 0.18), -0.26)))
        make_zigzag_bolt(f"Branch_{b_idx}", bpts, 0.045, m_arc, parent=root)
    make_torus_ring("ImpactArc", 0.55, 0.04, 24, 8, m_arc, loc=(0, 0, 0.05), parent=root)
    make_ico("ImpactCore", 0.22, 2, m_core, loc=(0, 0, 0.14), scale=(1.2, 1.2, 0.5), parent=root)


def build_vfx_fire_flame(root):
    m_core = make_mat("FireCore", (1.0, 0.94, 0.55), emission=8.0, emission_color=(1.0, 0.85, 0.30))
    m_mid = make_mat("FireMid", (1.0, 0.42, 0.06), emission=5.5, emission_color=(1.0, 0.38, 0.04), alpha=0.92)
    m_outer = make_mat("FireOuter", (0.85, 0.12, 0.02), emission=3.2, emission_color=(0.95, 0.16, 0.02), alpha=0.80)
    make_cone("FlameCore", 0.30, 0.01, 1.15, 12, m_core, loc=(0, 0, 0.58), parent=root)
    for i in range(6):
        a = 2 * math.pi * i / 6
        make_cone(
            f"FlameTongue_{i}", 0.26, 0.01, 1.35 + 0.2 * (i % 2), 10, m_mid if i % 2 == 0 else m_outer,
            loc=(math.cos(a) * 0.22, math.sin(a) * 0.22, 0.65),
            rot=(math.sin(a) * 0.18, -math.cos(a) * 0.18, a), parent=root,
        )
    rng = random.Random(101)
    for i in range(18):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.1, 0.65)
        make_ico(f"Ember_{i}", rng.uniform(0.022, 0.048), 1, m_core,
                 loc=(math.cos(a) * r, math.sin(a) * r, rng.uniform(0.6, 2.0)), parent=root)


def build_vfx_flowing_water(root):
    m_surf = make_mat("WaterFlow", (0.10, 0.58, 0.92), emission=0.25, roughness=0.05, alpha=0.80, transmission=0.65)
    m_rain = make_mat("RainStreak", (0.75, 0.90, 1.0), emission=1.8, roughness=0.1, alpha=0.75)
    bm = bmesh.new()
    nx, ny = 24, 14
    verts = []
    for ix in range(nx):
        row = []
        for iy in range(ny):
            x = (ix / (nx - 1) - 0.5) * 2.2
            y = (iy / (ny - 1) - 0.5) * 1.4
            z = 0.08 + 0.06 * math.sin(x * 5.0 + y * 3.0) + 0.03 * math.cos(y * 7.0)
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for ix in range(nx - 1):
        for iy in range(ny - 1):
            bm.faces.new((verts[ix][iy], verts[ix + 1][iy], verts[ix + 1][iy + 1], verts[ix][iy + 1]))
    add_mesh_obj("WaterSurface", bm, m_surf, parent=root)
    rng = random.Random(202)
    for i in range(24):
        make_cone(
            f"Rain_{i}", 0.012, 0.005, rng.uniform(0.32, 0.55), 6, m_rain,
            loc=(rng.uniform(-0.95, 0.95), rng.uniform(-0.55, 0.55), rng.uniform(0.45, 1.9)),
            rot=(0.12, 0.08, 0), parent=root,
        )


def build_vfx_rocks_debris(root):
    m_rock = make_mat("RockDark", (0.28, 0.27, 0.26), roughness=0.88)
    m_rock_lt = make_mat("RockLight", (0.45, 0.42, 0.39), roughness=0.84)
    m_dust = make_mat("RockDust", (0.62, 0.57, 0.50), roughness=0.95, alpha=0.72)
    # Crater rim chunks
    for i in range(10):
        a = 2 * math.pi * i / 10
        make_ico(
            f"CraterRock_{i}", 0.24 + 0.08 * (i % 3), 2, m_rock if i % 2 == 0 else m_rock_lt,
            loc=(math.cos(a) * 0.72, math.sin(a) * 0.72, 0.14),
            scale=(1.2, 0.85, 0.65), noise=0.32, seed=300 + i, parent=root,
        )
    # Flying debris
    rng = random.Random(333)
    for i in range(14):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.15, 0.85)
        make_ico(
            f"FlyingShard_{i}", rng.uniform(0.07, 0.18), 1, m_rock_lt if i % 2 else m_rock,
            loc=(math.cos(a) * r, math.sin(a) * r, rng.uniform(0.45, 1.75)),
            scale=(1.3, 0.7, 0.9), noise=0.38, seed=400 + i, parent=root,
        )
    for i in range(6):
        a = 2 * math.pi * i / 6
        make_ico(f"CraterDust_{i}", 0.26, 2, m_dust, loc=(math.cos(a) * 0.45, math.sin(a) * 0.45, 0.24), noise=0.18, seed=450 + i, parent=root)


def build_vfx_gas_smoke_air(root):
    m_smoke = make_mat("GasSmoke", (0.72, 0.76, 0.80), roughness=0.95, alpha=0.82)
    m_gas = make_mat("ToxicGas", (0.35, 0.88, 0.48), emission=1.2, roughness=0.85, alpha=0.70)
    m_wind = make_mat("WindRibbon", (0.90, 0.96, 1.0), emission=2.2, roughness=0.2, alpha=0.80)
    # Billowing puffs
    puffs = [
        (0.0, 0.0, 0.35, 0.42), (-0.35, 0.15, 0.65, 0.36), (0.32, -0.10, 0.80, 0.38),
        (-0.10, -0.22, 1.15, 0.44), (0.18, 0.16, 1.48, 0.34), (0.0, 0.0, 1.75, 0.26),
    ]
    for i, (x, y, z, r) in enumerate(puffs):
        make_ico(f"SmokePuff_{i}", r, 2, m_gas if i in (1, 4) else m_smoke, loc=(x, y, z), noise=0.20, seed=500 + i, parent=root)
    # Swirling wind ribbons
    for i in range(3):
        make_torus_ring(
            f"WindSwirl_{i}", 0.65 + i * 0.18, 0.025, 28, 8, m_wind,
            loc=(0, 0, 0.45 + i * 0.52), rot=(0.25 * (i - 1), 0.18, i * 0.9),
            scale=(1.1, 0.85, 1.0), parent=root,
        )


def build_vfx_shatter_crack(root):
    m_glass = make_mat("ShatterGlass", (0.78, 0.93, 1.0), emission=0.8, roughness=0.05, alpha=0.78, transmission=0.75)
    m_crack = make_mat("CrackDark", (0.05, 0.05, 0.07), roughness=0.95)
    m_crack_glow = make_mat("CrackGlow", (1.0, 0.45, 0.10), emission=4.5)
    # Jagged ground crack star
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.15 * (i % 2)
        pts = [
            Vector((0, 0, 0.02)),
            Vector((math.cos(a + 0.08) * 0.42, math.sin(a + 0.08) * 0.42, 0.02)),
            Vector((math.cos(a - 0.05) * 0.85, math.sin(a - 0.05) * 0.85, 0.02)),
            Vector((math.cos(a + 0.04) * 1.18, math.sin(a + 0.04) * 1.18, 0.02)),
        ]
        make_zigzag_bolt(f"CrackLine_{i}", pts, 0.045, m_crack if i % 2 == 0 else m_crack_glow, parent=root)
    # Exploding Voronoi-like shards
    rng = random.Random(606)
    for i in range(22):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.15, 1.0)
        z = rng.uniform(0.25, 1.65)
        make_ico(
            f"GlassShard_{i}", rng.uniform(0.08, 0.20), 1, m_glass,
            loc=(math.cos(a) * r, math.sin(a) * r, z),
            scale=(1.6, 0.18, 1.1), noise=0.35, seed=620 + i, parent=root,
        )


def build_vfx_bobbing_float(root):
    m_ring = make_mat("FloatRing", (0.30, 0.90, 1.0), emission=4.5, roughness=0.15)
    m_orb = make_mat("FloatOrb", (0.95, 0.98, 1.0), emission=6.0, emission_color=(0.45, 0.92, 1.0))
    m_mote = make_mat("FloatMote", (0.65, 1.0, 0.95), emission=3.5)
    orb = make_ico("LevitationCore", 0.28, 3, m_orb, loc=(0, 0, 1.15), parent=root)
    # Keyframe smooth bobbing cycle (frames 1..48)
    for f, dz in [(1, 1.05), (24, 1.35), (48, 1.05)]:
        orb.location.z = dz
        orb.keyframe_insert("location", index=2, frame=f)
    for i, (r, z, rx) in enumerate([(0.68, 0.35, 0.0), (0.52, 0.85, 0.35), (0.45, 1.35, -0.35)]):
        ring = make_torus_ring(f"LevRing_{i}", r, 0.025, 32, 8, m_ring, loc=(0, 0, z), rot=(rx, 0.2 * i, 0), parent=root)
        for f, rz in [(1, 0.0), (48, math.tau)]:
            ring.rotation_euler.z = rz
            ring.keyframe_insert("rotation_euler", index=2, frame=f)
    rng = random.Random(707)
    for i in range(16):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.25, 0.85)
        make_ico(f"FloatMote_{i}", 0.032, 1, m_mote, loc=(math.cos(a) * r, math.sin(a) * r, rng.uniform(0.2, 1.9)), parent=root)


def build_vfx_burn_smoke_char(root):
    m_char = make_mat("CharredCarbon", (0.04, 0.04, 0.045), roughness=0.96)
    m_ember = make_mat("BurnEmberEdge", (1.0, 0.28, 0.02), emission=7.0, emission_color=(1.0, 0.32, 0.02))
    m_dark_smoke = make_mat("CharSmoke", (0.14, 0.14, 0.16), roughness=0.98, alpha=0.84)
    # Charred crater disc + glowing ember rim
    make_cone("CharScorch", 0.85, 0.78, 0.08, 24, m_char, loc=(0, 0, 0.04), parent=root)
    make_torus_ring("EmberBurnRing", 0.82, 0.045, 32, 10, m_ember, loc=(0, 0, 0.06), parent=root)
    # Charred cracking log/debris + flame licks + black smoke column
    for i in range(5):
        a = 2 * math.pi * i / 5
        make_ico(f"CharChunk_{i}", 0.16, 1, m_char, loc=(math.cos(a) * 0.32, math.sin(a) * 0.32, 0.14), noise=0.35, seed=800 + i, parent=root)
        make_cone(f"BurnLick_{i}", 0.10, 0.01, 0.45, 8, m_ember, loc=(math.cos(a) * 0.35, math.sin(a) * 0.35, 0.32), parent=root)
    for i in range(7):
        z = 0.55 + i * 0.26
        dx = 0.12 * math.sin(i * 1.1)
        make_ico(f"DarkSmoke_{i}", 0.22 + i * 0.035, 2, m_dark_smoke, loc=(dx, -dx * 0.5, z), noise=0.22, seed=850 + i, parent=root)


def build_vfx_power_aura(root):
    m_beam = make_mat("AuraBeam", (0.98, 0.78, 0.12), emission=5.5, emission_color=(1.0, 0.80, 0.15), alpha=0.72)
    m_shell = make_mat("AuraShell", (1.0, 0.96, 0.75), emission=8.0, alpha=0.55)
    make_cone("AuraPillar", 0.55, 0.42, 2.3, 20, m_beam, loc=(0, 0, 1.15), parent=root)
    make_torus_ring("AuraBaseRing", 0.95, 0.055, 32, 10, m_shell, loc=(0, 0, 0.08), parent=root)
    for i in range(10):
        a = 2 * math.pi * i / 10
        make_cone(
            f"AuraSpike_{i}", 0.10, 0.01, 0.85 + 0.3 * (i % 2), 6, m_shell if i % 2 else m_beam,
            loc=(math.cos(a) * 0.65, math.sin(a) * 0.65, 0.5 + 0.4 * (i % 3)),
            rot=(0.15 * math.sin(a), -0.15 * math.cos(a), a), parent=root,
        )


def build_vfx_portal_vortex(root):
    m_rim = make_mat("PortalRim", (0.58, 0.16, 1.0), emission=7.5, emission_color=(0.68, 0.22, 1.0))
    m_inner = make_mat("PortalInner", (0.12, 0.82, 1.0), emission=4.5, alpha=0.80)
    m_core = make_mat("PortalVoid", (0.02, 0.01, 0.06), roughness=0.05)
    make_torus_ring("PortalOuter", 0.92, 0.09, 36, 12, m_rim, loc=(0, 0, 1.15), rot=(math.pi / 2, 0, 0), parent=root)
    make_torus_ring("PortalSwirl", 0.64, 0.05, 32, 10, m_inner, loc=(0, 0.03, 1.15), rot=(math.pi / 2, 0, 0), parent=root)
    make_cone("PortalCore", 0.72, 0.72, 0.04, 28, m_core, loc=(0, 0, 1.15), rot=(math.pi / 2, 0, 0), parent=root)


def build_vfx_shockwave_impact(root):
    m_wave = make_mat("ShockRing", (1.0, 0.95, 0.85), emission=6.5, alpha=0.85)
    m_star = make_mat("HitStar", (1.0, 0.82, 0.15), emission=9.0)
    make_torus_ring("Shockwave1", 1.10, 0.055, 36, 10, m_wave, loc=(0, 0, 0.10), parent=root)
    make_torus_ring("Shockwave2", 0.65, 0.038, 32, 8, m_star, loc=(0, 0, 0.28), parent=root)
    for i in range(8):
        a = 2 * math.pi * i / 8
        make_cone(
            f"ImpactRay_{i}", 0.12, 0.01, 0.95, 6, m_star if i % 2 == 0 else m_wave,
            loc=(math.cos(a) * 0.50, math.sin(a) * 0.50, 0.75),
            rot=(math.pi / 2 - 0.3, 0, a - math.pi / 2), parent=root,
        )


VFX_BUILDERS = [
    ("vfx_water_splash", "Water Splash", build_vfx_water_splash, {"color": (60, 190, 255), "rate": 65, "speed": "6 12"}),
    ("vfx_lightning_bolt", "Lightning Arcs", build_vfx_lightning_bolt, {"color": (130, 220, 255), "rate": 45, "speed": "2 5"}),
    ("vfx_fire_flame", "Fire & Embers", build_vfx_fire_flame, {"color": (255, 110, 20), "rate": 80, "speed": "4 9"}),
    ("vfx_flowing_water", "Water & Rain", build_vfx_flowing_water, {"color": (40, 165, 240), "rate": 95, "speed": "8 15"}),
    ("vfx_rocks_debris", "Rocks & Crater", build_vfx_rocks_debris, {"color": (120, 112, 104), "rate": 40, "speed": "10 18"}),
    ("vfx_gas_smoke_air", "Gas / Smoke / Air", build_vfx_gas_smoke_air, {"color": (175, 195, 200), "rate": 50, "speed": "3 7"}),
    ("vfx_shatter_crack", "Shatter & Crack", build_vfx_shatter_crack, {"color": (200, 240, 255), "rate": 70, "speed": "9 16"}),
    ("vfx_bobbing_float", "Bobbing / Float", build_vfx_bobbing_float, {"color": (85, 235, 255), "rate": 30, "speed": "1 3"}),
    ("vfx_burn_smoke_char", "Burn / Smoke / Char", build_vfx_burn_smoke_char, {"color": (255, 80, 15), "rate": 60, "speed": "3 8"}),
    ("vfx_power_aura", "Power Aura", build_vfx_power_aura, {"color": (255, 205, 40), "rate": 90, "speed": "7 14"}),
    ("vfx_portal_vortex", "Portal Vortex", build_vfx_portal_vortex, {"color": (165, 65, 255), "rate": 75, "speed": "2 6"}),
    ("vfx_shockwave_impact", "Shockwave Impact", build_vfx_shockwave_impact, {"color": (255, 240, 190), "rate": 100, "speed": "12 22"}),
]


def write_rbxmx_vfx(slug: str, label: str, cfg: dict):
    """Export native Roblox Studio .rbxmx Model containing Part + ParticleEmitter + PointLight."""
    r, g, b = [c / 255.0 for c in cfg["color"]]
    xml = f"""<roblox version="4">
  <Item class="Model" referent="RBX0">
    <Properties>
      <string name="Name">{slug}</string>
    </Properties>
    <Item class="Part" referent="RBX1">
      <Properties>
        <string name="Name">VFXEmitterAnchor</string>
        <bool name="Anchored">true</bool>
        <bool name="CanCollide">false</bool>
        <float name="Transparency">1</float>
        <Vector3 name="Size"><X>2</X><Y>2</Y><Z>2</Z></Vector3>
        <CoordinateFrame name="CFrame">
          <X>0</X><Y>2</Y><Z>0</Z>
          <R00>1</R00><R01>0</R01><R02>0</R02>
          <R10>0</R10><R11>1</R11><R12>0</R12>
          <R20>0</R20><R21>0</R21><R22>1</R22>
        </CoordinateFrame>
      </Properties>
      <Item class="ParticleEmitter" referent="RBX2">
        <Properties>
          <string name="Name">{slug}_Emitter</string>
          <ColorSequence name="Color">0 {r:.3f} {g:.3f} {b:.3f} 0 1 1 1 1 0 </ColorSequence>
          <float name="LightEmission">0.85</float>
          <float name="Rate">{cfg['rate']}</float>
          <NumberRange name="Speed">{cfg['speed']} </NumberRange>
          <NumberRange name="Lifetime">0.4 1.2 </NumberRange>
          <Vector2 name="SpreadAngle"><X>45</X><Y>45</Y></Vector2>
          <bool name="Enabled">true</bool>
        </Properties>
      </Item>
      <Item class="PointLight" referent="RBX3">
        <Properties>
          <string name="Name">{slug}_Glow</string>
          <Color3 name="Color"><R>{r:.3f}</R><G>{g:.3f}</G><B>{b:.3f}</B></Color3>
          <float name="Brightness">2.4</float>
          <float name="Range">18</float>
          <bool name="Shadows">true</bool>
        </Properties>
      </Item>
    </Item>
  </Item>
</roblox>
"""
    (RBX_DIR / f"{slug}.rbxmx").write_text(xml)


def export_individual_glbs():
    manifest = []
    for slug, label, fn, cfg in VFX_BUILDERS:
        clear_scene()
        root = bpy.data.objects.new(slug, None)
        bpy.context.scene.collection.objects.link(root)
        fn(root)
        glb_path = GLB_DIR / f"{slug}.glb"
        bpy.ops.export_scene.gltf(filepath=str(glb_path), export_format="GLB", export_animations=True)
        write_rbxmx_vfx(slug, label, cfg)
        manifest.append({
            "slug": slug,
            "label": label,
            "glb": f"vfx_library/glb/{slug}.glb",
            "glb_bytes": glb_path.stat().st_size,
            "rbxmx": f"vfx_library/rbxmx/{slug}.rbxmx",
        })
    (OUT_BASE / "vfx_manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def render_vfx_showcase():
    """Render a 4x3 cinematic EEVEE studio showcase grid of all 12 VFX kits."""
    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16
    scene.eevee.use_bloom = True
    scene.eevee.bloom_threshold = 0.75
    scene.eevee.bloom_intensity = 0.18
    scene.eevee.use_gtao = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1200
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94

    # Dark moody studio world so emissive VFX pop
    world = bpy.data.worlds.new("VFXStudio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.025, 0.032, 0.052, 1.0)
    bg.inputs["Strength"].default_value = 0.8

    # Studio floor + key/rim light
    m_floor = make_mat("StudioFloor", (0.07, 0.08, 0.10), roughness=0.35, metallic=0.15)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=4, y_segments=4, size=14.0)
    add_mesh_obj("Floor", bm, m_floor, loc=(0, 0, 0))

    key = bpy.data.lights.new("KeySun", type="SUN")
    key.energy = 2.6
    key.color = (1.0, 0.95, 0.88)
    kobj = bpy.data.objects.new("KeySun", key)
    kobj.rotation_euler = (math.radians(48), 0, math.radians(32))
    scene.collection.objects.link(kobj)

    # Arrange 12 VFX kits in a 4x3 grid on pedestals
    m_ped = make_mat("Pedestal", (0.14, 0.16, 0.20), roughness=0.4, metallic=0.3)
    cols, spacing_x, spacing_y = 4, 3.2, 3.2
    for idx, (slug, label, fn, _) in enumerate(VFX_BUILDERS):
        r, c = divmod(idx, cols)
        x = (c - 1.5) * spacing_x
        y = (1.0 - r) * spacing_y
        make_cone(f"Ped_{slug}", 1.15, 1.22, 0.14, 24, m_ped, loc=(x, y, 0.07))
        root = bpy.data.objects.new(f"Showcase_{slug}", None)
        root.location = (x, y, 0.14)
        scene.collection.objects.link(root)
        fn(root)

    # Camera looking down at the 4x3 grid
    cam_d = bpy.data.cameras.new("ShowcaseCam")
    cam_d.lens = 42.0
    cam = bpy.data.objects.new("ShowcaseCam", cam_d)
    cam.location = (0.0, -11.5, 9.2)
    target = bpy.data.objects.new("Target", None)
    target.location = (0.0, -0.1, 0.7)
    scene.collection.objects.link(cam)
    scene.collection.objects.link(target)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = target
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    scene.camera = cam

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BASE / "v4_vfx_library_master.blend"))
    raw_img = OUT_BASE / "qa_vfx_showcase_raw.jpg"
    scene.render.filepath = str(raw_img)
    bpy.ops.render.render(write_still=True)
    return raw_img


def main():
    manifest = export_individual_glbs()
    raw_img = render_vfx_showcase()
    print(f"Exported {len(manifest)} 3D VFX kits (.glb + .rbxmx + master .blend) and rendered {raw_img}")


if __name__ == "__main__":
    main()
