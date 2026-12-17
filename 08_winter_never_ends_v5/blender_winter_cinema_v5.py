#!/usr/bin/env python3
"""
"In This Town, Winter Never Ends" — v5 Cinema Blender 4.x Hybrid Engine (Optimized)
===================================================================================
Full 25-Shot, 75.0-Second 3D Roblox Historical Cinema Short matching:
  - Uploaded Simo Häyhä Winter Camouflage & Peaceful Farmer character boards
  - Uploaded 75s 25-Shot Master Directing Blueprint
  - v4 Cinema Visual Pipeline: Poly Haven CC0 HDRIs, 1K PBR textures, realistic
    3D models (wooden_table_02, Barrel_01, rock_moss_set_01), reusable 3D VFX kits
    (vfx_fire_flame, vfx_gas_smoke_air, vfx_rocks_debris, vfx_shockwave_impact),
    EEVEE + GTAO + Bloom + real Depth of Field (f/1.8-f/3.2) + AgX Punchy +
    dynamic story-synced lighting shifts + soft feathered volumetric sunbeams &
    frost breath + smooth bokeh snow + Zone Collection Culling for fast rendering.

Profiles:
  --profile vm540  : 540x960 @ 24 fps (1800 frames), 6 EEVEE samples + GTAO + Bloom + DOF
  --profile vm720  : 720x1280 @ 24 fps (1800 frames), 12 EEVEE samples
  --profile gpu2k  : 1440x2560 @ 60 fps (4500 frames), 64 EEVEE samples (workstation GPU)

Modes:
  --mode preview_stills : Renders 1 hero keyframe per shot (all 25 shots) + 5x5 QA contact sheet
  --mode render         : Renders --start-frame .. --end-frame into --out-dir (parallel-safe!)
"""
import argparse
import math
import random
import sys
import time
from pathlib import Path

_PYENV_SP = "/opt/pyenv/versions/3.12.16/lib/python3.12/site-packages"
if Path(_PYENV_SP).exists() and _PYENV_SP not in sys.path:
    sys.path.append(_PYENV_SP)

KIT = Path("/home/antigravity/roblox-story-animation-kit")
V4_BASE = KIT / "02_asset_library/v4_cinema_assets"
MODELS_DIR = V4_BASE / "realistic_models"
TEX_DIR = V4_BASE / "pbr_textures"
HDRI_DIR = V4_BASE / "hdris"
VFX_GLB = V4_BASE / "vfx_library/glb"
EP_DIR = KIT / "08_winter_never_ends_v5"
QA_DIR = EP_DIR / "qa"

sys.path.insert(0, str(EP_DIR / "characters"))

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

import build_winter_cast as wc

DURATION_SEC = 75.0

# Exact 25-Shot Directing Table: (id, t0, t1, name, mood, active_zone)
SHOTS = [
    (1,  0.00,  3.00, "farmhouse_wide",      "golden_arctic",  "farm"),
    (2,  3.00,  5.80, "forest_corridor",     "arctic_rays",    "pine"),
    (3,  5.80,  8.60, "bino_glint_macro",    "arctic_rays",    "pine"),
    (4,  8.60, 11.60, "pine_ots_glint",      "arctic_rays",    "pine"),
    (5, 11.60, 14.60, "scout_breath_cu",     "arctic_cold",    "pine"),
    (6, 14.60, 17.50, "breath_rack_wide",    "arctic_cold",    "pine"),
    (7, 17.50, 20.40, "farmer_cloak_med",    "golden_arctic",  "farm"),
    (8, 20.40, 23.40, "epic_ridge_army",     "slate_overcast", "ridge"),
    (9, 23.40, 28.00, "commander_map_cu",    "slate_overcast", "ridge"),
    (10, 28.00, 31.50, "marching_boots_low", "slate_overcast", "ridge"),
    (11, 31.50, 36.80, "simo_snowblind_push","arctic_cold",    "pine"),
    (12, 36.80, 42.20, "iron_sight_rack_cu", "arctic_cold",    "pine"),
    (13, 42.20, 45.00, "snow_in_mouth_cu",   "arctic_cold",    "pine"),
    (14, 45.00, 47.50, "split_depth_patrol", "arctic_cold",    "pine"),
    (15, 47.50, 50.40, "scout_blink_whip",   "arctic_cold",    "pine"),
    (16, 50.40, 54.40, "artillery_barrage",  "artillery_fire", "pine"),
    (17, 54.40, 56.80, "calm_snow_brush",    "arctic_cold",    "pine"),
    (18, 56.80, 59.00, "vertigo_white_death","white_halo",     "pine"),
    (19, 59.00, 59.80, "march6_flash_dutch", "flash_shock",    "pine"),
    (20, 59.80, 61.00, "rifle_snow_macro",   "silent_blue",    "pine"),
    (21, 61.00, 64.20, "twilight_valley",    "twilight_dusk",  "pine"),
    (22, 64.20, 66.80, "hospital_medium",    "hospital_cool",  "hosp"),
    (23, 66.80, 71.20, "golden_dawn_eyes",   "dawn_shift",     "hosp"),
    (24, 71.20, 73.40, "farmer_sunset_cu",   "golden_sunset",  "farm"),
    (25, 73.40, 75.00, "loop_farmhouse_wide","golden_arctic",  "farm"),
]

Z_FARM = Vector((0.0, 0.0, 0.0))
Z_PINE = Vector((70.0, 0.0, 0.0))
Z_RIDGE = Vector((-70.0, 0.0, 0.0))
Z_HOSP = Vector((0.0, 80.0, 0.0))


# ==============================================================================
# HELPERS (MATH, RECURSIVE VISIBILITY, ZONE COLLECTION MANAGEMENT)
# ==============================================================================
def clamp01(u): return max(0.0, min(1.0, u))
def ease_in_out(u): u = clamp01(u); return u * u * (3.0 - 2.0 * u)
def ease_out_expo(u): u = clamp01(u); return 1.0 if u >= 1.0 else 1.0 - math.pow(2.0, -9.0 * u)
def lerp(a, b, u): return a + (b - a) * u
def vlerp(a: Vector, b: Vector, u: float) -> Vector: return a.lerp(b, clamp01(u))


def vfov_to_lens(vfov_deg: float, sensor_height_mm: float = 36.0) -> float:
    return (sensor_height_mm * 0.5) / math.tan(math.radians(vfov_deg * 0.5))


def aim_camera(cam_obj, pos: Vector, target: Vector, roll_deg: float = 0.0):
    cam_obj.location = pos
    direction = (target - pos).normalized()
    quat = direction.to_track_quat("-Z", "Y")
    if abs(roll_deg) > 1e-4:
        quat = quat @ Euler((0.0, 0.0, math.radians(roll_deg)), "XYZ").to_quaternion()
    cam_obj.rotation_euler = quat.to_euler("XYZ")


def set_visible(obj, vis: bool):
    """Recursively toggle render visibility on an object AND all its descendants!"""
    if obj is None:
        return
    obj.hide_render = not vis
    for ch in obj.children_recursive:
        ch.hide_render = not vis


def move_to_collection(objs, col):
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)


def import_gltf_light(path: Path, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, name="Asset"):
    if not path.exists():
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]
    h = bpy.data.objects.new(name, None)
    h.location = loc
    h.rotation_euler = rot
    h.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(h)
    for r in roots:
        r.parent = h
    return h


# ==============================================================================
# SOFT VOLUMETRIC & ARCTIC MATERIALS (FEATHERED EDGES — ZERO HARD POLYGONS!)
# ==============================================================================
def make_snow_mat(name="Arctic_Snow", base=(0.88, 0.93, 0.99), roughness=0.42):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.25
        bsdf.inputs["Coat Roughness"].default_value = 0.18
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.55; n1.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.30; bmp.inputs["Distance"].default_value = 0.08
    nt.links.new(n1.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_soft_volumetric_mat(name, color, max_alpha=0.22, emit=1.6, edge_power=2.6):
    """Feathered radial-facing volumetric shader — edges fade smoothly to 0% alpha!"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.blend_method = "BLEND"
    try:
        mat.shadow_method = "NONE"
    except Exception:
        pass
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = emit
    # Layer Weight Facing: 0 at center, 1 at silhouette edge -> invert -> power -> multiply max_alpha!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = edge_power
    nt.links.new(inv.outputs["Value"], pw.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = max_alpha
    nt.links.new(pw.outputs["Value"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_snow_terrain(name, center: Vector, size_x=48.0, size_y=48.0, segs=26, amp=0.50, seed=1, path_x=None):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=segs, y_segments=segs, size=0.5)
    for v in bm.verts:
        wx, wy = v.co.x * size_x, v.co.y * size_y
        h = (math.sin(wx * 0.24 + seed) * math.cos(wy * 0.21 - seed) * amp +
             math.sin(wx * 0.62 - wy * 0.48) * (amp * 0.30))
        if path_x is not None:
            h *= clamp01((abs(wx - path_x) - 1.8) / 3.5)
        v.co = Vector((wx, wy, h))
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.data.materials.append(make_snow_mat())
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ==============================================================================
# FAST SHARED-MESH SPRUCE TREE & LIGHTWEIGHT MARCHING SOLDIER
# ==============================================================================
def build_kollaa_spruce(name, loc, height=8.5, radius=1.9, seed=1):
    """Merged 3-mesh snow-laden spruce tree (1 trunk + 1 green foliage + 1 snow caps) for 4x speed!"""
    rng = random.Random(seed)
    m_bark = wc.make_winter_mat("Kollaa_Bark", (0.12, 0.075, 0.05), roughness=0.88, tex_slug="bark_brown_02", tex_blend=0.45, tex_scale=2.2, snow_dust=0.22)
    m_needle = wc.make_winter_mat("Kollaa_SpruceNeedles", (0.04, 0.10, 0.058), roughness=0.80, snow_dust=0.72)
    m_snowcap = make_snow_mat("Kollaa_BranchSnow", (0.90, 0.94, 0.99), roughness=0.45)

    grp = bpy.data.objects.new(name, None)
    grp.location = loc
    grp.rotation_euler.z = rng.uniform(0, math.tau)
    bpy.context.scene.collection.objects.link(grp)

    wc.add_cyl(f"{name}_Trunk", radius * 0.12, radius * 0.035, height * 0.92, 8, m_bark, loc=(0, 0, height * 0.46), parent=grp)

    bm_n, bm_s = bmesh.new(), bmesh.new()
    for i in range(5):
        frac = i / 4.0
        z = height * (0.24 + frac * 0.66)
        r = radius * (1.0 - frac * 0.68) * rng.uniform(0.92, 1.08)
        hc = height * (0.28 - frac * 0.09)
        res_n = bmesh.ops.create_cone(bm_n, cap_ends=True, cap_tris=False, segments=8, radius1=r, radius2=r * 0.12, depth=hc)
        bmesh.ops.translate(bm_n, verts=res_n["verts"], vec=(0, 0, z))
        res_s = bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=8, radius1=r * 0.95, radius2=r * 0.08, depth=hc * 0.44)
        bmesh.ops.translate(bm_s, verts=res_s["verts"], vec=(0, 0, z + hc * 0.24))

    for suffix, bm_x, mat_x in [("Needles", bm_n, m_needle), ("Snow", bm_s, m_snowcap)]:
        m = bpy.data.meshes.new(f"{name}_{suffix}_M")
        bm_x.to_mesh(m); bm_x.free()
        for p in m.polygons: p.use_smooth = True
        o = bpy.data.objects.new(f"{name}_{suffix}", m)
        o.data.materials.append(mat_x)
        bpy.context.scene.collection.objects.link(o)
        o.parent = grp
    return grp


def build_light_army_soldier(cid, loc, rot_z=0.0, scale=0.96):
    """Lightweight 6-object animated marching soldier sharing 1 global material set (10x faster than 40-obj rig!)."""
    m_coat = wc.make_winter_mat("SharedArmy_Coat", (0.12, 0.14, 0.11), roughness=0.84, snow_dust=0.38)
    m_hat = wc.make_winter_mat("SharedArmy_Hat", (0.14, 0.11, 0.085), roughness=0.88, snow_dust=0.40)
    m_skin = wc.make_winter_mat("SharedArmy_Skin", (0.93, 0.77, 0.64), roughness=0.40)
    m_boot = wc.make_winter_mat("SharedArmy_Boot", (0.10, 0.07, 0.05), roughness=0.52)

    root = bpy.data.objects.new(cid, None)
    root.location = loc
    root.rotation_euler.z = rot_z
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)

    wc.add_box(f"{cid}_Torso", (0.88, 0.48, 0.92), 0.05, m_coat, loc=(0, 0, 1.30), segs=2, parent=root)
    wc.add_roblox_head(f"{cid}_Head", 0.27, 0.48, m_skin, loc=(0, 0, 2.00), parent=root)
    wc.add_box(f"{cid}_Hat", (0.60, 0.56, 0.28), 0.05, m_hat, loc=(0, 0, 2.24), segs=2, parent=root)
    arm_l = wc.add_box(f"{cid}_ArmL", (0.34, 0.34, 0.76), 0.04, m_coat, loc=(-0.58, 0, 1.26), segs=2, parent=root)
    arm_r = wc.add_box(f"{cid}_ArmR", (0.34, 0.34, 0.76), 0.04, m_coat, loc=(0.58, 0, 1.26), segs=2, parent=root)
    leg_l = wc.add_box(f"{cid}_LegL", (0.38, 0.42, 0.84), 0.04, m_coat, loc=(-0.22, 0, 0.44), segs=2, parent=root)
    leg_r = wc.add_box(f"{cid}_LegR", (0.38, 0.42, 0.84), 0.04, m_coat, loc=(0.22, 0, 0.44), segs=2, parent=root)
    wc.add_box(f"{cid}_BootL", (0.40, 0.50, 0.20), 0.03, m_boot, loc=(0, -0.04, -0.34), segs=2, parent=leg_l)
    wc.add_box(f"{cid}_BootR", (0.40, 0.50, 0.20), 0.03, m_boot, loc=(0, -0.04, -0.34), segs=2, parent=leg_r)
    return {"root": root, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r}


# ==============================================================================
# ARCHITECTURAL SETS (FARMHOUSE & FIELD HOSPITAL)
# ==============================================================================
def build_finnish_farmhouse(center: Vector):
    m_log = wc.make_winter_mat("Cabin_Logs", (0.18, 0.105, 0.06), roughness=0.76, tex_slug="bark_brown_02", tex_blend=0.40, tex_scale=1.6, snow_dust=0.22)
    m_plank = wc.make_winter_mat("Cabin_Planks", (0.22, 0.13, 0.075), roughness=0.72, tex_slug="wood_planks", tex_blend=0.38, tex_scale=2.2)
    m_stone = wc.make_winter_mat("Cabin_Stone", (0.20, 0.20, 0.22), roughness=0.82, tex_slug="medieval_blocks_03", tex_blend=0.45, snow_dust=0.35)
    m_snow = make_snow_mat("Cabin_RoofSnow", (0.91, 0.95, 1.0), roughness=0.40)
    m_win = wc.make_winter_mat("Cabin_WarmWindow", (1.0, 0.64, 0.20), roughness=0.12, emit=11.0)
    m_trim = wc.make_winter_mat("Cabin_Trim", (0.11, 0.068, 0.04), roughness=0.68)

    grp = bpy.data.objects.new("Finnish_Farmhouse", None)
    grp.location = center + Vector((0.0, 5.2, 0.0))
    bpy.context.scene.collection.objects.link(grp)

    wc.add_box("Cab_Found", (7.4, 6.0, 0.55), 0.05, m_stone, loc=(0, 0, 0.275), parent=grp)
    wc.add_box("Cab_Core", (6.8, 5.4, 3.6), 0.08, m_log, loc=(0, 0, 2.30), parent=grp)
    for lz in [0.85 + i * 0.42 for i in range(8)]:
        wc.add_cyl(f"Cab_LogF_{lz:.2f}", 0.19, 0.19, 7.35, 8, m_log, loc=(0, -2.72, lz), rot=(0, math.pi / 2, 0), parent=grp)

    for side, sy, ang in [("F", -1.75, 32), ("B", 1.75, -32)]:
        wc.add_box(f"Cab_Roof_{side}", (8.2, 4.4, 0.24), 0.04, m_plank, loc=(0, sy, 4.95), rot=(math.radians(ang), 0, 0), parent=grp)
        wc.add_box(f"Cab_RoofSnow_{side}", (8.4, 4.5, 0.36), 0.14, m_snow, loc=(0, sy, 5.22), rot=(math.radians(ang), 0, 0), parent=grp)
    wc.add_box("Cab_RidgeSnow", (8.45, 0.65, 0.40), 0.16, m_snow, loc=(0, 0, 6.22), parent=grp)

    wc.add_box("Cab_Chimney", (0.95, 0.95, 2.5), 0.06, m_stone, loc=(1.9, 0.6, 6.1), parent=grp)
    m_smoke = make_soft_volumetric_mat("Chimney_Smoke", (0.85, 0.90, 0.98), max_alpha=0.35, emit=0.75, edge_power=2.2)
    smoke_puffs = [wc.add_sphere(f"Cab_Smoke_{i}", 0.40 + i * 0.15, m_smoke, loc=(1.9 + i * 0.22, 0.6, 7.6 + i * 0.85), subdiv=2, parent=grp) for i in range(5)]

    wc.add_box("Cab_Porch", (4.0, 2.0, 0.38), 0.04, m_plank, loc=(0, -3.75, 0.32), parent=grp)
    wc.add_box("Cab_Step1", (2.4, 0.65, 0.20), 0.03, m_plank, loc=(0, -4.95, 0.12), parent=grp)
    wc.add_box("Cab_PorchCanopy", (4.3, 2.2, 0.20), 0.04, m_plank, loc=(0, -3.75, 3.15), rot=(math.radians(14), 0, 0), parent=grp)
    wc.add_box("Cab_PorchSnow", (4.4, 2.3, 0.26), 0.10, m_snow, loc=(0, -3.75, 3.36), rot=(math.radians(14), 0, 0), parent=grp)
    for px in (-1.8, 1.8):
        wc.add_box(f"Cab_Post_{px}", (0.22, 0.22, 2.68), 0.03, m_trim, loc=(px, -4.55, 1.72), parent=grp)
    wc.add_box("Cab_Door", (1.28, 0.14, 2.35), 0.03, m_plank, loc=(0, -2.85, 1.72), parent=grp)
    for wx in (-2.25, 2.25):
        wc.add_box(f"Cab_WinFrame_{wx}", (1.32, 0.18, 1.24), 0.03, m_trim, loc=(wx, -2.84, 2.15), parent=grp)
        wc.add_box(f"Cab_WinGlass_{wx}", (1.10, 0.08, 1.02), 0.0, m_win, loc=(wx, -2.88, 2.15), parent=grp)
        wc.add_box(f"Cab_WinMulV_{wx}", (0.06, 0.14, 1.04), 0.0, m_trim, loc=(wx, -2.90, 2.15), parent=grp)
        wc.add_box(f"Cab_WinMulH_{wx}", (1.12, 0.14, 0.06), 0.0, m_trim, loc=(wx, -2.90, 2.15), parent=grp)
        wc.add_box(f"Cab_WinSnow_{wx}", (1.38, 0.26, 0.12), 0.05, m_snow, loc=(wx, -2.92, 1.54), parent=grp)

    pl = bpy.data.lights.new("Cab_PorchGlow", type="POINT")
    pl.energy = 680.0; pl.color = (1.0, 0.64, 0.22); pl.shadow_soft_size = 0.65
    plo = bpy.data.objects.new("Cab_PorchGlow", pl); plo.location = (0, -3.55, 2.65)
    bpy.context.scene.collection.objects.link(plo); plo.parent = grp

    for fx in (-6.5, -4.2, 4.2, 6.5):
        wc.add_cyl(f"FencePost_{fx}", 0.09, 0.08, 1.25, 8, m_log, loc=(fx, -6.2, 0.6), parent=grp)
    for side, fx in [("L", -5.35), ("R", 5.35)]:
        for fz in (0.55, 0.98):
            wc.add_box(f"FenceRail_{side}_{fz}", (2.6, 0.10, 0.12), 0.02, m_log, loc=(fx, -6.2, fz), parent=grp)

    m_smock = wc.make_winter_mat("Porch_WhiteCloak", (0.92, 0.95, 0.99), roughness=0.78)
    wc.add_box("Cab_Bench", (1.6, 0.55, 0.55), 0.03, m_plank, loc=(-1.35, -3.85, 0.72), parent=grp)
    cloak_prop = wc.add_box("Folded_White_Cloak", (0.72, 0.44, 0.24), 0.09, m_smock, loc=(-1.35, -3.85, 1.12), parent=grp)
    return grp, smoke_puffs, cloak_prop


def build_field_hospital(center: Vector):
    m_wall = wc.make_winter_mat("Hosp_TimberWall", (0.24, 0.16, 0.10), roughness=0.76, tex_slug="wood_planks", tex_blend=0.35, tex_scale=1.8)
    m_floor = wc.make_winter_mat("Hosp_Floor", (0.16, 0.11, 0.065), roughness=0.68, tex_slug="wood_planks", tex_blend=0.40, tex_scale=2.2)
    m_bed = wc.make_winter_mat("Hosp_BedWood", (0.12, 0.08, 0.05), roughness=0.60)
    m_sheet = wc.make_winter_mat("Hosp_Linen", (0.86, 0.88, 0.90), roughness=0.85)
    m_blanket = wc.make_winter_mat("Hosp_Blanket", (0.24, 0.28, 0.34), roughness=0.90)
    m_frost_glass = wc.make_winter_mat("Hosp_FrostedWindow", (0.85, 0.92, 1.0), roughness=0.18, emit=6.5)

    grp = bpy.data.objects.new("Field_Hospital", None)
    grp.location = center
    bpy.context.scene.collection.objects.link(grp)

    wc.add_box("Hosp_Floor", (10.0, 10.0, 0.2), 0.0, m_floor, loc=(0, 0, -0.1), parent=grp)
    wc.add_box("Hosp_BackWall", (10.0, 0.3, 5.2), 0.0, m_wall, loc=(0, 3.6, 2.6), parent=grp)
    wc.add_box("Hosp_LeftWall", (0.3, 10.0, 5.2), 0.0, m_wall, loc=(-3.6, 0, 2.6), parent=grp)
    wc.add_box("Hosp_RightWall", (0.3, 10.0, 5.2), 0.0, m_wall, loc=(3.6, 0, 2.6), parent=grp)
    wc.add_box("Hosp_Ceiling", (10.0, 10.0, 0.2), 0.0, m_wall, loc=(0, 0, 5.1), parent=grp)

    wc.add_box("Hosp_WinGlow", (0.12, 2.4, 2.2), 0.0, m_frost_glass, loc=(3.42, 0.6, 2.55), parent=grp)
    for wy in (-0.55, 0.6, 1.75):
        wc.add_box(f"Hosp_MulV_{wy}", (0.18, 0.08, 2.25), 0.01, m_bed, loc=(3.38, wy, 2.55), parent=grp)
    for wz in (1.48, 2.55, 3.62):
        wc.add_box(f"Hosp_MulH_{wz}", (0.18, 2.45, 0.08), 0.01, m_bed, loc=(3.38, 0.6, wz), parent=grp)

    m_ray = make_soft_volumetric_mat("Hosp_WindowRays", (0.95, 0.90, 0.78), max_alpha=0.14, emit=1.8, edge_power=2.0)
    for i, ry in enumerate((-0.1, 0.65, 1.35)):
        wc.add_cyl(f"Hosp_SunRay_{i}", 0.55, 0.95, 4.6, 12, m_ray, loc=(1.1, ry, 1.65), rot=(0, math.radians(66), 0), parent=grp)

    wc.add_box("Hosp_BedFrame", (1.65, 2.85, 0.45), 0.04, m_bed, loc=(-0.4, 0.8, 0.55), parent=grp)
    wc.add_box("Hosp_Headboard", (1.72, 0.16, 1.35), 0.04, m_bed, loc=(-0.4, 2.25, 0.95), parent=grp)
    wc.add_box("Hosp_Mattress", (1.52, 2.68, 0.28), 0.08, m_sheet, loc=(-0.4, 0.8, 0.88), parent=grp)
    wc.add_box("Hosp_Pillow", (0.95, 0.58, 0.22), 0.10, m_sheet, loc=(-0.4, 1.82, 1.08), parent=grp)
    wc.add_box("Hosp_Blanket", (1.56, 1.95, 0.32), 0.10, m_blanket, loc=(-0.4, 0.35, 1.04), parent=grp)
    wc.add_box("Hosp_Stand", (0.68, 0.68, 0.78), 0.03, m_bed, loc=(-1.75, 1.75, 0.39), parent=grp)

    # Peaceful Simo Farmer lying face-up in bed (head propped on pillow at Y=1.82, facing up toward morning sun!)
    simo_bed, face_bed, _ = wc.build_simo_farmer("Simo_Hospital", loc=center + Vector((-0.4, -0.10, 1.15)), rot_z=0.0, scale=0.95, with_lantern=False)
    simo_bed.rotation_euler = (math.radians(-82), 0.0, 0.0)
    wc.set_expression(face_bed, "calm")
    wc.set_blink(face_bed, 1.0)

    dl = bpy.data.lights.new("Hosp_WindowSun", type="AREA")
    dl.energy = 620.0; dl.size = 2.2; dl.color = (0.58, 0.78, 1.0)
    dlo = bpy.data.objects.new("Hosp_WindowSun", dl)
    dlo.location = center + Vector((3.0, 0.6, 2.65))
    dlo.rotation_euler = (0, math.radians(62), 0)
    bpy.context.scene.collection.objects.link(dlo)
    return grp, simo_bed, face_bed, dlo, m_frost_glass, m_ray


# ==============================================================================
# BUILD WORLD WITH ZONE COLLECTION CULLING
# ==============================================================================
def build_entire_world(fps: int, samples: int, soft_shadows: bool):
    wc.clear_scene()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.fps = fps
    sc.frame_start = 1
    sc.frame_end = int(round(DURATION_SEC * fps))

    sc.eevee.taa_render_samples = samples
    sc.eevee.use_gtao = (samples >= 2)
    sc.eevee.gtao_distance = 1.0
    sc.eevee.gtao_factor = 1.15
    sc.eevee.use_gtao_bent_normals = False
    sc.eevee.use_gtao_bounce = False
    sc.eevee.bokeh_max_size = 14
    sc.eevee.use_bloom = True
    sc.eevee.bloom_threshold = 0.85
    sc.eevee.bloom_radius = 6.0
    sc.eevee.bloom_intensity = 0.22
    sc.eevee.use_soft_shadows = soft_shadows
    sc.eevee.shadow_cube_size = "256" if not soft_shadows else "512"
    sc.eevee.shadow_cascade_size = "512" if not soft_shadows else "1024"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0

    # World HDRI Node Tree
    world = bpy.data.worlds.new("ArcticCinemaWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    env_node = nt.nodes.new("ShaderNodeTexEnvironment")
    tc_w = nt.nodes.new("ShaderNodeTexCoord")
    mp_w = nt.nodes.new("ShaderNodeMapping")
    mix_w = nt.nodes.new("ShaderNodeMix")
    mix_w.data_type = "RGBA"; mix_w.blend_type = "MULTIPLY"
    mix_w.inputs["Factor"].default_value = 0.35
    mix_w.inputs["B"].default_value = (0.72, 0.84, 1.0, 1.0)
    nt.links.new(tc_w.outputs["Generated"], mp_w.inputs["Vector"])
    nt.links.new(mp_w.outputs["Vector"], env_node.inputs["Vector"])
    nt.links.new(env_node.outputs["Color"], mix_w.inputs["A"])
    nt.links.new(mix_w.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    hdri_imgs = {}
    for key, pat in [
        ("golden",   "golden_hour_sunset__*.hdr"),
        ("sunny",    "sunny_suburban_day__*.hdr"),
        ("overcast", "moody_overcast_drama__*.hdr"),
        ("night",    "dark_horror_night__*.hdr"),
        ("climax",   "dramatic_climax_sunset__*.hdr"),
        ("indoor",   "indoor_studio_soft__*.hdr"),
    ]:
        found = sorted(HDRI_DIR.glob(pat))
        if found:
            hdri_imgs[key] = bpy.data.images.load(str(found[0]), check_existing=True)

    # Global Lights (Always Active)
    sun_d = bpy.data.lights.new("CinemaSun", type="SUN")
    sun_d.energy = 3.2; sun_d.angle = math.radians(2.0)
    sun_o = bpy.data.objects.new("CinemaSun", sun_d)
    sc.collection.objects.link(sun_o)

    rim_d = bpy.data.lights.new("ArcticRim", type="SUN")
    rim_d.energy = 1.1; rim_d.color = (0.55, 0.78, 1.0)
    rim_o = bpy.data.objects.new("ArcticRim", rim_d)
    rim_o.rotation_euler = (math.radians(55), 0, math.radians(150))
    sc.collection.objects.link(rim_o)

    # Create 4 Zone Collections for instant Zone Culling!
    zone_cols = {}
    for zkey in ("farm", "pine", "ridge", "hosp"):
        c = bpy.data.collections.new(f"Zone_{zkey}")
        sc.collection.children.link(c)
        zone_cols[zkey] = c

    # ---------------- ZONE A: FARMHOUSE ----------------
    before = set(bpy.data.objects)
    make_snow_terrain("Snow_Farm", Z_FARM, 46, 46, 24, 0.40, seed=10, path_x=0.0)
    cabin, smoke_puffs, cloak_prop = build_finnish_farmhouse(Z_FARM)
    for i, (tx, ty, th, tr) in enumerate([
        (-7.6, 4.5, 9.2, 2.2), (-10.2, 9.0, 10.5, 2.4), (-5.5, 11.8, 9.8, 2.2),
        (7.4, 4.2, 8.8, 2.1), (10.0, 8.5, 11.0, 2.5), (5.2, 12.2, 9.5, 2.2),
        (-9.0, -2.5, 7.6, 1.9), (8.8, -3.2, 8.0, 2.0), (0.5, 14.5, 11.5, 2.6),
    ]):
        build_kollaa_spruce(f"FarmTree_{i}", Z_FARM + Vector((tx, ty, -0.15)), th, tr, seed=100 + i)
    simo_farm, face_farm, _ = wc.build_simo_farmer(
        "Simo_FarmHero", loc=Z_FARM + Vector((-0.65, -0.35, 0.02)), rot_z=math.radians(18), scale=1.0, with_lantern=True, lantern_energy=155.0
    )
    move_to_collection([o for o in bpy.data.objects if o not in before], zone_cols["farm"])

    # ---------------- ZONE B: KOLLAA PINE CORRIDOR & SNOW BLIND ----------------
    before = set(bpy.data.objects)
    make_snow_terrain("Snow_Kollaa", Z_PINE + Vector((0, 12, 0)), 52, 68, 28, 0.50, seed=20, path_x=0.0)
    rng_t = random.Random(1939)
    for i in range(28):
        side = -1 if i % 2 == 0 else 1
        ty = -10.0 + (i // 2) * 3.4 + rng_t.uniform(-0.6, 0.6)
        tx = side * rng_t.uniform(4.8, 11.5)
        build_kollaa_spruce(f"KollaaPine_{i}", Z_PINE + Vector((tx, ty, -0.25)), rng_t.uniform(8.2, 12.8), rng_t.uniform(1.8, 2.5), seed=200 + i)
    for i in range(10):
        tx = -14.0 + i * 3.1
        build_kollaa_spruce(f"KollaaBackPine_{i}", Z_PINE + Vector((tx, 34.5 + rng_t.uniform(-1.5, 3.0), -0.3)), rng_t.uniform(10.0, 14.0), 2.5, seed=300 + i)

    rock_gltf = MODELS_DIR / "rock_moss_set_01/rock_moss_set_01_1k.gltf"
    import_gltf_light(rock_gltf, loc=Z_PINE + Vector((-4.2, 4.0, -0.1)), scale=1.35, name="Kollaa_Rock_L")
    import_gltf_light(rock_gltf, loc=Z_PINE + Vector((4.2, 17.5, -0.1)), rot=(0, 0, 1.2), scale=1.55, name="Kollaa_Rock_R")

    m_godray = make_soft_volumetric_mat("Arctic_GodRay", (0.95, 0.97, 1.0), max_alpha=0.14, emit=2.6, edge_power=2.8)
    godrays = []
    for i, gy in enumerate((0.5, 5.5, 11.0, 16.5)):
        gr = wc.add_cyl(f"GodRay_{i}", 0.55, 1.9, 14.0, 14, m_godray,
                        loc=Z_PINE + Vector((-1.6 + i * 0.75, gy, 4.6)),
                        rot=(math.radians(8), math.radians(-32), 0))
        godrays.append(gr)

    scout, face_scout, bino_scout = wc.build_invading_soldier(
        "Scout_Hero", role="scout", loc=Z_PINE + Vector((0.0, 2.5, 0.0)), rot_z=0.0, scale=0.94, with_bino=True, bino_glint=True
    )
    glint_obj = bpy.data.objects.get("Scout_Hero_Binoculars_GlintStar")
    if glint_obj:
        glint_obj.scale = (0.30, 0.30, 0.30)

    m_breath = make_soft_volumetric_mat("Frost_Breath_Mist", (0.94, 0.97, 1.0), max_alpha=0.52, emit=1.25, edge_power=2.2)
    scout_breath = [wc.add_sphere(f"ScoutBreath_{i}", 0.14 + i * 0.045, m_breath, loc=Z_PINE + Vector((0, 2.8, 1.92)), subdiv=2) for i in range(5)]

    m_snow_b = make_snow_mat("SnowBlind_Snow", (0.90, 0.94, 0.99), roughness=0.40)
    wc.add_sphere("SnowBlind_FrontMound", 1.85, m_snow_b, loc=Z_PINE + Vector((0.0, 20.6, 0.32)), scale=(1.8, 0.88, 0.55), subdiv=3)
    wc.add_sphere("SnowBlind_SideL", 1.35, m_snow_b, loc=Z_PINE + Vector((-2.1, 21.8, 0.42)), scale=(1.1, 1.3, 0.65), subdiv=3)
    wc.add_sphere("SnowBlind_SideR", 1.35, m_snow_b, loc=Z_PINE + Vector((2.1, 21.8, 0.42)), scale=(1.1, 1.3, 0.65), subdiv=3)

    simo_white, face_white, _ = wc.build_simo_white_death(
        "Simo_WhiteHero", loc=Z_PINE + Vector((0.0, 22.0, -0.25)), rot_z=0.0, scale=1.0, rifle_mode="aiming"
    )
    m_sparkle = wc.make_winter_mat("SnowPinch", (0.96, 0.98, 1.0), roughness=0.25, emit=0.55)
    snow_pinch = wc.add_sphere("Simo_SnowPinch", 0.095, m_sparkle, loc=Vector((-0.60, -0.06, 0.81)), subdiv=2, parent=simo_white, bone="Forearm_L")

    patrol_breath = []
    patrol_soldiers = []
    for i, (px, py) in enumerate([(-2.0, 11.2), (0.5, 10.2), (2.4, 12.0)]):
        ps = build_light_army_soldier(f"PatrolSoldier_{i}", Z_PINE + Vector((px, py, 0.0)), rot_z=math.radians(-15 + i * 18), scale=0.98)
        patrol_soldiers.append(ps["root"])
        for j in range(3):
            pb = wc.add_sphere(f"PatrolBreath_{i}_{j}", 0.25 + j * 0.08, m_breath, loc=Z_PINE + Vector((px, py - 0.5, 2.0 + j * 0.25)), subdiv=2)
            patrol_breath.append((pb, Z_PINE + Vector((px, py - 0.45, 1.95)), i * 0.7 + j * 0.35))

    wc.build_iron_sight_rifle(
        "Rifle_InSnow_Macro", scale=1.05,
        loc=Z_PINE + Vector((14.0, 22.0, 0.22)),
        rot=(math.radians(8), math.radians(16), math.radians(-28))
    )
    wc.add_sphere("RifleSnowDrift_1", 0.95, m_snow_b, loc=Z_PINE + Vector((14.0, 22.0, -0.25)), scale=(1.5, 1.6, 0.48), subdiv=3)
    wc.add_sphere("RifleSnowDrift_2", 0.45, m_snow_b, loc=Z_PINE + Vector((14.3, 22.4, 0.08)), scale=(1.3, 0.9, 0.32), subdiv=2)

    vfx_artillery = []
    art_lights = []
    m_fnt = make_soft_volumetric_mat("ArtSnowFountain_Mat", (0.96, 0.97, 1.0), max_alpha=0.72, emit=1.1, edge_power=1.8)
    for i, (ax, ay, sc_v) in enumerate([(-4.5, 26.5, 2.4), (3.8, 28.0, 2.8), (0.0, 31.0, 3.2)]):
        for o in (
            import_gltf_light(VFX_GLB / "vfx_fire_flame.glb", loc=Z_PINE + Vector((ax, ay, 0.5)), scale=sc_v, name=f"ArtFire_{i}"),
            import_gltf_light(VFX_GLB / "vfx_gas_smoke_air.glb", loc=Z_PINE + Vector((ax, ay, 2.8)), scale=sc_v * 1.15, name=f"ArtSmoke_{i}"),
            import_gltf_light(VFX_GLB / "vfx_rocks_debris.glb", loc=Z_PINE + Vector((ax, ay, 1.2)), scale=sc_v * 0.85, name=f"ArtDebris_{i}"),
            wc.add_cyl(f"ArtSnowFountain_{i}", 0.7, 2.6, 8.5, 12, m_fnt, loc=Z_PINE + Vector((ax + 1.2, ay - 1.0, 4.0))),
        ):
            if o:
                vfx_artillery.append(o)
        al = bpy.data.lights.new(f"ArtLight_{i}", type="POINT")
        al.energy = 0.0; al.color = (1.0, 0.46, 0.12); al.shadow_soft_size = 1.5
        alo = bpy.data.objects.new(f"ArtLight_{i}", al)
        alo.location = Z_PINE + Vector((ax, ay - 2.0, 4.5))
        sc.collection.objects.link(alo)
        art_lights.append(alo)

    halo_l = bpy.data.lights.new("WhiteDeath_HaloLight", type="POINT")
    halo_l.energy = 0.0; halo_l.color = (0.72, 0.92, 1.0); halo_l.shadow_soft_size = 0.6
    halo_lo = bpy.data.objects.new("WhiteDeath_HaloLight", halo_l)
    halo_lo.location = Z_PINE + Vector((0.0, 23.4, 2.35))
    sc.collection.objects.link(halo_lo)

    shock_vfx = import_gltf_light(VFX_GLB / "vfx_shockwave_impact.glb", loc=Z_PINE + Vector((0.0, 21.0, 1.5)), scale=1.8, name="March6_Shockwave")
    m_flash = wc.make_winter_mat("March6_FlashStar", (1.0, 0.84, 0.48), emit=18.0)
    flash_core = wc.add_sphere("March6_FlashCore", 0.35, m_flash, loc=Z_PINE + Vector((0.0, 21.0, 1.5)), subdiv=2)
    move_to_collection([o for o in bpy.data.objects if o not in before], zone_cols["pine"])

    # ---------------- ZONE C: INVASION RIDGE & MAP TABLE ----------------
    before = set(bpy.data.objects)
    make_snow_terrain("Snow_Ridge", Z_RIDGE + Vector((0, 10, 0)), 64, 64, 26, 0.60, seed=30, path_x=0.0)
    for i in range(12):
        side = -1 if i % 2 == 0 else 1
        build_kollaa_spruce(f"RidgePine_{i}", Z_RIDGE + Vector((side * (10.5 + (i % 3) * 2.5), -4.0 + i * 3.8, -0.3)), 9.5, 2.3, seed=400 + i)

    commander, face_cmd, _ = wc.build_invading_soldier(
        "Commander_Hero", role="commander", loc=Z_RIDGE + Vector((0.0, 0.0, 0.0)), rot_z=0.0, scale=1.09
    )
    cmd_table = import_gltf_light(MODELS_DIR / "wooden_table_02/wooden_table_02_1k.gltf", loc=Z_RIDGE + Vector((0.0, -1.25, 0.0)), scale=1.15, name="Cmd_MapTable")
    cmd_barrel = import_gltf_light(MODELS_DIR / "Barrel_01/Barrel_01_1k.gltf", loc=Z_RIDGE + Vector((1.65, -0.6, 0.0)), scale=1.1, name="Cmd_Barrel")
    m_map = wc.make_winter_mat("Tactical_Map", (0.82, 0.76, 0.62), roughness=0.80)
    m_pin = wc.make_winter_mat("Map_PinRed", (0.85, 0.12, 0.12), roughness=0.35, emit=0.8)
    map_objs = [wc.add_box("Valley_Map", (1.05, 0.72, 0.015), 0.002, m_map, loc=Z_RIDGE + Vector((0.0, -1.25, 0.88)))]
    for px, py in [(-0.22, -1.18), (0.05, -1.32), (0.28, -1.12), (-0.08, -1.05)]:
        map_objs.append(wc.add_cyl(f"MapPin_{px}", 0.018, 0.006, 0.08, 8, m_pin, loc=Z_RIDGE + Vector((px, py, 0.92))))
    cmd_props = [commander, cmd_table, cmd_barrel] + map_objs
    cmd_breath = [wc.add_sphere(f"CmdBreath_{i}", 0.12 + i * 0.04, m_breath, loc=Z_RIDGE + Vector((0, -0.35, 2.0)), subdiv=2) for i in range(4)]

    army_soldiers = []
    for row in range(4):
        for col in range(5):
            ax = (col - 2) * 1.95 + (row % 2) * 0.45
            ay = 4.2 + row * 2.5
            sd = build_light_army_soldier(f"Army_{row}_{col}", Z_RIDGE + Vector((ax, ay, 0.0)), rot_z=0.0, scale=0.96)
            army_soldiers.append((sd, Z_RIDGE + Vector((ax, ay, 0.0)), (row * 5 + col) * 0.45))
    move_to_collection([o for o in bpy.data.objects if o not in before], zone_cols["ridge"])

    # ---------------- ZONE D: 1940 FINNISH FIELD HOSPITAL ----------------
    before = set(bpy.data.objects)
    hosp_grp, simo_bed, face_bed, hosp_sun, m_hosp_win, m_hosp_ray = build_field_hospital(Z_HOSP)
    move_to_collection([o for o in bpy.data.objects if o not in before], zone_cols["hosp"])

    # ---------------- CAMERA & SOFT ROUND BOKEH SNOWFLAKES ----------------
    cam_data = bpy.data.cameras.new("CinemaCam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 36.0
    cam_data.clip_start = 0.08
    cam_data.clip_end = 250.0
    cam_data.dof.use_dof = True
    cam_obj = bpy.data.objects.new("CinemaCam", cam_data)
    sc.collection.objects.link(cam_obj)
    sc.camera = cam_obj

    m_flake = make_soft_volumetric_mat("Snowflake_Bokeh", (0.97, 0.99, 1.0), max_alpha=0.82, emit=1.6, edge_power=1.6)
    snowflakes = []
    rng_s = random.Random(2026)
    for i in range(24):
        r_fl = rng_s.uniform(0.010, 0.022)
        fl = wc.add_sphere(f"Snowflake_{i}", r_fl, m_flake, loc=(0, 0, -50), subdiv=2)
        snowflakes.append({
            "obj": fl, "ox": rng_s.uniform(-3.6, 3.6), "oy": rng_s.uniform(1.3, 9.2),
            "oz": rng_s.uniform(-2.6, 3.2), "spd": rng_s.uniform(0.55, 1.30), "phase": rng_s.uniform(0, math.tau),
        })

    return {
        "scene": sc, "cam": cam_obj, "cam_data": cam_data, "zone_cols": zone_cols,
        "world_bg": bg, "world_env": env_node, "world_mp": mp_w, "world_mix": mix_w, "hdri_imgs": hdri_imgs,
        "sun": sun_o, "rim": rim_o,
        "simo_farm": simo_farm, "face_farm": face_farm, "smoke_puffs": smoke_puffs, "cloak_prop": cloak_prop,
        "scout": scout, "face_scout": face_scout, "bino_scout": bino_scout, "glint_obj": glint_obj, "scout_breath": scout_breath,
        "simo_white": simo_white, "face_white": face_white, "snow_pinch": snow_pinch,
        "patrol_soldiers": patrol_soldiers, "patrol_breath": patrol_breath,
        "godrays": godrays, "vfx_artillery": vfx_artillery, "art_lights": art_lights,
        "halo_lo": halo_lo, "shock_vfx": shock_vfx, "flash_core": flash_core,
        "commander": commander, "face_cmd": face_cmd, "cmd_props": cmd_props, "cmd_breath": cmd_breath, "army_soldiers": army_soldiers,
        "simo_bed": simo_bed, "face_bed": face_bed, "hosp_sun": hosp_sun, "m_hosp_win": m_hosp_win, "m_hosp_ray": m_hosp_ray,
        "snowflakes": snowflakes,
    }


# ==============================================================================
# LIGHTING SHIFT ENGINE
# ==============================================================================
def apply_lighting_mood(ctx, mood: str, u_shot: float):
    sc = ctx["scene"]
    bg = ctx["world_bg"]
    env = ctx["world_env"]
    mp = ctx["world_mp"]
    wmix = ctx["world_mix"]
    sun = ctx["sun"]
    rim = ctx["rim"]
    imgs = ctx["hdri_imgs"]

    mood_changed = (ctx.get("last_mood") != mood)
    ctx["last_mood"] = mood

    if mood_changed:
        for al in ctx["art_lights"]:
            al.data.energy = 0.0
        ctx["halo_lo"].data.energy = 0.0
        for o in ctx["vfx_artillery"]:
            set_visible(o, mood == "artillery_fire")
        set_visible(ctx["shock_vfx"], mood == "flash_shock")
        set_visible(ctx["flash_core"], mood == "flash_shock")

    def set_world(hdri_key, strength, mix_fac, tint_rgb, rot_deg=None):
        if not mood_changed:
            return
        img = imgs.get(hdri_key)
        if img and env.image != img:
            env.image = img
        if rot_deg is not None:
            mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_deg))
        bg.inputs["Strength"].default_value = strength
        wmix.inputs["Factor"].default_value = mix_fac
        wmix.inputs["B"].default_value = (*tint_rgb, 1.0)

    if mood == "golden_arctic":
        set_world("golden", 0.68, 0.44, (0.52, 0.72, 1.0), rot_deg=145)
        if mood_changed:
            sun.data.energy = 2.5; sun.data.color = (0.76, 0.88, 1.0)
            sun.rotation_euler = (math.radians(62), 0, math.radians(-42))
            rim.data.energy = 0.9; rim.data.color = (1.0, 0.76, 0.48)
            sc.view_settings.exposure = 0.04
            sc.eevee.bloom_threshold = 0.84; sc.eevee.bloom_intensity = 0.22
    elif mood == "arctic_rays":
        set_world("sunny", 0.85, 0.32, (0.74, 0.88, 1.0), rot_deg=35)
        if mood_changed:
            sun.data.energy = 4.0; sun.data.color = (1.0, 0.96, 0.88)
            sun.rotation_euler = (math.radians(72), 0, math.radians(-58))
            rim.data.energy = 1.1; rim.data.color = (0.58, 0.82, 1.0)
            sc.view_settings.exposure = 0.0
            sc.eevee.bloom_threshold = 0.84; sc.eevee.bloom_intensity = 0.24
    elif mood == "arctic_cold":
        set_world("overcast", 0.74, 0.45, (0.62, 0.80, 1.0))
        if mood_changed:
            sun.data.energy = 2.9; sun.data.color = (0.86, 0.93, 1.0)
            sun.rotation_euler = (math.radians(64), 0, math.radians(-48))
            rim.data.energy = 1.3; rim.data.color = (0.52, 0.78, 1.0)
            sc.view_settings.exposure = 0.0
            sc.eevee.bloom_threshold = 0.88; sc.eevee.bloom_intensity = 0.16
    elif mood == "slate_overcast":
        set_world("overcast", 0.62, 0.55, (0.54, 0.64, 0.78))
        if mood_changed:
            sun.data.energy = 2.1; sun.data.color = (0.76, 0.82, 0.94)
            sun.rotation_euler = (math.radians(52), 0, math.radians(-25))
            rim.data.energy = 1.2; rim.data.color = (0.48, 0.68, 0.95)
            sc.view_settings.exposure = -0.10
            sc.eevee.bloom_threshold = 0.90; sc.eevee.bloom_intensity = 0.14
    elif mood == "artillery_fire":
        set_world("climax", 0.34, 0.40, (0.65, 0.55, 0.72))
        if mood_changed:
            sun.data.energy = 1.0; sun.data.color = (0.55, 0.68, 0.95)
            rim.data.energy = 0.7
            sc.view_settings.exposure = 0.08
            sc.eevee.bloom_threshold = 0.65; sc.eevee.bloom_intensity = 0.34
        p1 = 0.5 + 0.5 * math.sin(u_shot * math.pi * 3.0)
        p2 = 0.5 + 0.5 * math.cos(u_shot * math.pi * 4.0)
        ctx["art_lights"][0].data.energy = 9000.0 * (0.4 + 0.6 * p1)
        ctx["art_lights"][1].data.energy = 11000.0 * (0.4 + 0.6 * p2)
        ctx["art_lights"][2].data.energy = 13000.0 * (0.5 + 0.5 * p1)
    elif mood == "white_halo":
        set_world("night", 0.38, 0.50, (0.45, 0.72, 1.0))
        if mood_changed:
            sun.data.energy = 1.6; sun.data.color = (0.76, 0.90, 1.0)
            sun.rotation_euler = (math.radians(48), 0, math.radians(-165))
            sc.view_settings.exposure = 0.12
            sc.eevee.bloom_threshold = 0.68; sc.eevee.bloom_intensity = 0.38
        ctx["halo_lo"].data.energy = 2400.0 * (0.7 + 0.6 * u_shot)
    elif mood == "flash_shock":
        set_world("climax", 0.85, 0.25, (1.0, 0.90, 0.72))
        if mood_changed:
            sun.data.energy = 3.2; sun.data.color = (1.0, 0.88, 0.65)
            sc.eevee.bloom_threshold = 0.58; sc.eevee.bloom_intensity = 0.44
        ctx["halo_lo"].data.energy = 4200.0 * (1.0 - 0.50 * u_shot)
        sc.view_settings.exposure = lerp(0.55, 0.12, u_shot)
    elif mood == "silent_blue":
        set_world("overcast", 0.58, 0.58, (0.58, 0.74, 0.96))
        if mood_changed:
            sun.data.energy = 2.0; sun.data.color = (0.78, 0.88, 1.0)
            sun.rotation_euler = (math.radians(66), 0, math.radians(-30))
            sc.view_settings.exposure = -0.06
            sc.eevee.bloom_threshold = 0.88; sc.eevee.bloom_intensity = 0.14
    elif mood == "twilight_dusk":
        set_world("night", 0.52, 0.55, (0.44, 0.58, 0.88))
        if mood_changed:
            sun.data.energy = 1.3; sun.data.color = (0.62, 0.76, 1.0)
            sun.rotation_euler = (math.radians(74), 0, math.radians(-125))
            sc.view_settings.exposure = -0.14
            sc.eevee.bloom_threshold = 0.85; sc.eevee.bloom_intensity = 0.18
    elif mood == "hospital_cool":
        set_world("indoor", 0.28, 0.35, (0.68, 0.84, 1.0))
        if mood_changed:
            sun.data.energy = 0.4
            ctx["hosp_sun"].data.energy = 680.0
            ctx["hosp_sun"].data.color = (0.64, 0.82, 1.0)
            sc.view_settings.exposure = 0.05
            sc.eevee.bloom_threshold = 0.82; sc.eevee.bloom_intensity = 0.22
    elif mood == "dawn_shift":
        # Keep world static per shot so HDRI cubemap never rebakes; animate hosp_sun & window light smoothly!
        set_world("golden", 0.42, 0.22, (1.0, 0.86, 0.68))
        w = ease_in_out(u_shot)
        if mood_changed:
            sun.data.energy = 0.35
            sc.eevee.bloom_threshold = 0.84
        ctx["hosp_sun"].data.energy = lerp(420.0, 880.0, w)
        ctx["hosp_sun"].data.color = (lerp(0.62, 1.0, w), lerp(0.80, 0.76, w), lerp(1.0, 0.36, w))
        bsdf_w = ctx["m_hosp_win"].node_tree.nodes.get("Principled BSDF")
        if bsdf_w:
            col_w = (lerp(0.75, 1.0, w), lerp(0.88, 0.80, w), lerp(1.0, 0.44, w), 1.0)
            bsdf_w.inputs["Base Color"].default_value = col_w
            bsdf_w.inputs["Emission Color"].default_value = col_w
            bsdf_w.inputs["Emission Strength"].default_value = lerp(4.5, 9.5, w)
        em_r = ctx["m_hosp_ray"].node_tree.nodes.get("Emission")
        if em_r:
            em_r.inputs["Color"].default_value = (lerp(0.72, 1.0, w), lerp(0.85, 0.78, w), lerp(1.0, 0.42, w), 1.0)
            em_r.inputs["Strength"].default_value = lerp(1.1, 2.2, w)
        sc.view_settings.exposure = lerp(-0.08, 0.04, w)
        sc.eevee.bloom_intensity = lerp(0.16, 0.24, w)
    elif mood == "golden_sunset":
        set_world("golden", 1.05, 0.18, (1.0, 0.88, 0.72), rot_deg=15)
        if mood_changed:
            sun.data.energy = 4.4; sun.data.color = (1.0, 0.78, 0.46)
            sun.rotation_euler = (math.radians(74), 0, math.radians(-35))
            rim.data.energy = 0.9; rim.data.color = (0.68, 0.84, 1.0)
            sc.view_settings.exposure = 0.08
            sc.eevee.bloom_threshold = 0.82; sc.eevee.bloom_intensity = 0.24


# ==============================================================================
# FRAME CHOREOGRAPHY (ALL 25 SHOTS!)
# ==============================================================================
def pose_bone(arm, bname, rx=0.0, ry=0.0, rz=0.0):
    pb = arm.pose.bones.get(bname)
    if pb:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (rx, ry, rz)


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, 0.0)


def animate_breath(puffs, origin: Vector, t: float, active: bool = True, scale_mul: float = 1.0):
    for i, p in enumerate(puffs):
        p.hide_render = not active
        if not active:
            continue
        cyc = (t * 0.65 + i * 0.20) % 1.0
        p.location = origin + Vector((math.sin(t * 2.1 + i) * 0.06 * cyc, -0.22 - cyc * 0.68, cyc * 0.56))
        s = (0.45 + cyc * 1.35) * math.sin(math.pi * cyc) * scale_mul
        p.scale = (max(0.01, s), max(0.01, s), max(0.01, s * 0.85))


def evaluate_frame(ctx, frame_idx: int, fps: int):
    t = (frame_idx - 1) / float(fps)
    shot_id, t0, t1, sname, mood, active_zone = SHOTS[-1]
    for sh in SHOTS:
        if sh[1] <= t < sh[2]:
            shot_id, t0, t1, sname, mood, active_zone = sh
            break
    u = clamp01((t - t0) / max(1e-5, t1 - t0))

    # ZONE COLLECTION CULLING
    for zkey, zcol in ctx["zone_cols"].items():
        zcol.hide_render = (zkey != active_zone)

    apply_lighting_mood(ctx, mood, u)

    cam = ctx["cam"]
    cd = ctx["cam_data"]
    simo_f = ctx["simo_farm"]
    simo_w = ctx["simo_white"]
    scout = ctx["scout"]
    cmd = ctx["commander"]
    reset_pose(simo_f); reset_pose(simo_w); reset_pose(scout); reset_pose(cmd)

    breath = math.sin(t * 2.2) * 0.025
    pose_bone(simo_f, "Torso", rx=breath)
    pose_bone(simo_f, "HairFlow_Back", rx=0.06 + math.sin(t * 3.1) * 0.04)
    pose_bone(simo_f, "HairFlow_L", rz=0.04 * math.sin(t * 2.8))
    pose_bone(simo_f, "HairFlow_R", rz=-0.04 * math.sin(t * 2.8))
    for i, sp in enumerate(ctx["smoke_puffs"]):
        cyc = (t * 0.22 + i / 5.0) % 1.0
        sp.location = Vector((1.9 + cyc * 1.35, 0.6 + math.sin(t + i) * 0.22, 7.45 + cyc * 3.8))
        sc_s = 0.55 + cyc * 1.65
        sp.scale = (sc_s, sc_s, sc_s * 0.85)

    # IMPORTANT: Set parent Scout visibility FIRST, then hide binoculars & glint children AFTER!
    set_visible(scout, shot_id in (3, 4, 5, 6, 15))
    set_visible(ctx["bino_scout"], shot_id in (3, 4))
    set_visible(ctx["glint_obj"], shot_id in (3, 4))
    ctx["snow_pinch"].hide_render = (shot_id != 13)
    for pr in ctx["patrol_soldiers"]:
        set_visible(pr, shot_id == 14)
    # Hide Commander & Map Table during Shot 10 low boots tracking so camera never clips Commander!
    for cp in ctx["cmd_props"]:
        set_visible(cp, shot_id != 10)

    animate_breath(ctx["scout_breath"], Z_PINE + Vector((0.0, 2.15, 1.92)), t, active=(shot_id in (5, 6)), scale_mul=1.20)
    animate_breath(ctx["cmd_breath"], Z_RIDGE + Vector((0.0, -0.32, 1.98)), t, active=(shot_id == 9), scale_mul=0.90)
    for pb, base_o, ph in ctx["patrol_breath"]:
        pb.hide_render = (shot_id != 14)
        if shot_id == 14:
            cyc = (t * 0.6 + ph) % 1.0
            pb.location = base_o + Vector((0, -cyc * 0.55, cyc * 0.72))
            s = (0.4 + cyc * 1.45) * math.sin(math.pi * cyc)
            pb.scale = (max(0.01, s), max(0.01, s), max(0.01, s))

    for gr in ctx["godrays"]:
        gr.hide_render = (shot_id not in (2, 4))

    if shot_id in (8, 10):
        for sd, base_p, ph in ctx["army_soldiers"]:
            stride = math.sin(t * 5.2 + ph)
            sd["root"].location = base_p + Vector((0, -((t - 20.4) * 0.35), abs(stride) * 0.06))
            sd["leg_l"].rotation_euler.x = stride * 0.45
            sd["leg_r"].rotation_euler.x = -stride * 0.45
            sd["arm_l"].rotation_euler.x = -stride * 0.30
            sd["arm_r"].rotation_euler.x = stride * 0.30

    def auto_blink(local_u: float, trigger_u: float = 0.55) -> float:
        d = abs(local_u - trigger_u)
        return max(0.0, 1.0 - d / 0.045) if d < 0.045 else 0.0

    # Baseline clean states + soft arctic HairFlow breeze
    wc.set_blink(ctx["face_white"], 0.0)
    wc.set_blink(ctx["face_farm"], 0.0)
    wc.set_blink(ctx["face_scout"], 0.0)
    wc.set_blink(ctx["face_cmd"], 0.0)
    wc.set_expression(ctx["face_white"], "sniper_focus")
    wc.set_expression(ctx["face_scout"], "nervous_scan")
    wc.set_expression(ctx["face_cmd"], "smug_sneer", look=(-0.35, 0.0))
    wc.set_expression(ctx["face_farm"], "warm_smile")

    # Gentle natural HairFlow sway on Simo Farmer & floppy EarFlap sway on Scout
    breeze = math.sin(t * 2.6) * 0.06
    pose_bone(simo_f, "HairFlow_Back", rx=0.06 + breeze * 0.8)
    pose_bone(simo_f, "HairFlow_L", rz=breeze); pose_bone(simo_f, "HairFlow_R", rz=-breeze)
    pose_bone(scout, "HairFlow_L", rz=breeze * 1.4); pose_bone(scout, "HairFlow_R", rz=-breeze * 1.4)

    vfov, fstop, focus_dist = 42.0, 2.4, 6.0
    LOOP_CAM_POS = Z_FARM + Vector((-2.8, -10.8, 2.55))
    LOOP_CAM_TGT = Z_FARM + Vector((0.0, 2.8, 2.55))

    if shot_id == 1:
        vfov = 44.0; fstop = 2.4
        wc.set_expression(ctx["face_farm"], "warm_smile", look=(-0.12, 0.02))
        wc.set_blink(ctx["face_farm"], auto_blink(u, 0.62))
        pos = vlerp(LOOP_CAM_POS, Z_FARM + Vector((-1.9, -7.8, 2.25)), ease_in_out(u))
        tgt = vlerp(LOOP_CAM_TGT, Z_FARM + Vector((0.0, 2.2, 2.35)), ease_in_out(u))
        aim_camera(cam, pos, tgt)
        focus_dist = (Z_FARM + Vector((0.0, 1.5, 2.0)) - pos).length
        pose_bone(simo_f, "Arm_R", rx=-0.35)

    elif shot_id == 2:
        vfov = 48.0; fstop = 2.6
        pos = vlerp(Z_PINE + Vector((0.2, -9.5, 1.45)), Z_PINE + Vector((-0.2, -2.5, 1.75)), ease_in_out(u))
        tgt = Z_PINE + Vector((0.0, 16.0, 3.2))
        aim_camera(cam, pos, tgt)
        focus_dist = 10.0

    elif shot_id == 3:
        # Macro Glint Insert: crisp view of Scout + twin binoculars + razor starburst glint!
        vfov = 30.0; fstop = 1.8
        scout.rotation_euler.z = 0.0
        wc.set_expression(ctx["face_scout"], "nervous_scan", look=(math.sin(t * 2.4) * 0.45, 0.05))
        pose_bone(scout, "Arm_L", rx=-1.35, rz=0.32); pose_bone(scout, "Forearm_L", rx=-0.95)
        pose_bone(scout, "Arm_R", rx=-1.35, rz=-0.32); pose_bone(scout, "Forearm_R", rx=-0.95)
        eu = ease_out_expo(u)
        pos = vlerp(Z_PINE + Vector((0.95, -0.85, 2.02)), Z_PINE + Vector((0.68, -0.05, 1.96)), eu)
        tgt = Z_PINE + Vector((0.04, 2.20, 1.94))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length
        if ctx["glint_obj"]:
            gs = 0.16 + 0.18 * math.sin(u * math.pi)
            ctx["glint_obj"].scale = (gs, gs, gs)
            ctx["glint_obj"].rotation_euler.y = u * 1.4

    elif shot_id == 4:
        vfov = 36.0; fstop = 2.0
        scout.rotation_euler.z = 0.0
        wc.set_expression(ctx["face_scout"], "nervous_scan", look=(math.sin(t * 3.1) * 0.55, 0.0))
        pose_bone(scout, "Arm_L", rx=-1.35, rz=0.32); pose_bone(scout, "Arm_R", rx=-1.35, rz=-0.32)
        pos = Z_PINE + Vector((-2.4 + math.sin(t * 2.4) * 0.14, -6.2 + u * 1.5, 2.15 + math.cos(t * 1.9) * 0.07))
        tgt = Z_PINE + Vector((0.0, 2.4, 1.94))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length
        if ctx["glint_obj"]:
            gs = 0.45 + 0.25 * math.sin(t * 7.0)
            ctx["glint_obj"].scale = (gs, gs, gs)

    elif shot_id == 5:
        # Expressive 3/4 CU of freezing shivering Scout: chattering teeth, frost blush & rattling floppy ear-flaps!
        vfov = 33.0; fstop = 1.8
        scout.rotation_euler.z = 0.0
        shiv = math.sin(t * 30.0)
        wc.set_expression(ctx["face_scout"], "shiver_cold", look=(-0.35 + shiv * 0.08, 0.06))
        wc.set_blink(ctx["face_scout"], auto_blink(u, 0.48))
        pose_bone(scout, "Torso", ry=shiv * 0.028, rx=0.06)
        pose_bone(scout, "Head", rz=0.22 + shiv * 0.025)
        pose_bone(scout, "HairFlow_L", rz=0.14 + shiv * 0.16); pose_bone(scout, "HairFlow_R", rz=-0.14 - shiv * 0.16)
        pose_bone(scout, "Arm_L", rx=-0.65, rz=0.32); pose_bone(scout, "Arm_R", rx=-0.65, rz=-0.32)
        pos = vlerp(Z_PINE + Vector((-2.05, 0.95, 1.98)), Z_PINE + Vector((-1.55, 1.15, 1.94)), ease_in_out(u))
        tgt = Z_PINE + Vector((-0.05, 2.25, 1.88))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length

    elif shot_id == 6:
        vfov = 40.0; fstop = 2.0
        scout.rotation_euler.z = math.pi
        wc.set_expression(ctx["face_white"], "sniper_focus")
        pos = Z_PINE + Vector((-1.15, 0.8, 2.00))
        tgt = Z_PINE + Vector((0.0, 22.0, 1.55))
        aim_camera(cam, pos, tgt)
        focus_dist = lerp(2.2, 21.2, ease_in_out(clamp01((u - 0.15) / 0.65)))

    elif shot_id == 7:
        vfov = 38.0; fstop = 2.2
        wc.set_expression(ctx["face_farm"], "warm_smile" if u < 0.38 else "quiet_resolve", look=(-0.20 + u * 0.40, 0.0))
        wc.set_blink(ctx["face_farm"], auto_blink(u, 0.42))
        pose_bone(simo_f, "Arm_R", rx=-0.25 + u * 0.35)
        pose_bone(simo_f, "Arm_L", rx=-0.30 - u * 0.85, rz=0.20)
        head_turn = lerp(0.18, -0.26, ease_in_out(u))
        pose_bone(simo_f, "Head", rz=head_turn)
        pose_bone(simo_f, "HairFlow_Back", rx=0.10, rz=-head_turn * 0.45)
        ctx["cloak_prop"].location = Vector((-1.35, -3.85, 1.12 + ease_in_out(clamp01((u - 0.35) / 0.6)) * 0.45))
        pos = vlerp(Z_FARM + Vector((-2.9, -4.1, 1.75)), Z_FARM + Vector((0.8, -4.2, 1.72)), ease_in_out(u))
        tgt = Z_FARM + Vector((-0.65, -0.35, 1.52))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length

    elif shot_id == 8:
        vfov = 50.0; fstop = 3.2
        wc.set_expression(ctx["face_cmd"], "smug_sneer", look=(0.0, 0.05))
        pos = vlerp(Z_RIDGE + Vector((0.0, -2.5, 3.2)), Z_RIDGE + Vector((-2.5, -9.5, 6.2)), ease_in_out(u))
        tgt = Z_RIDGE + Vector((0.0, 10.5, 1.6))
        aim_camera(cam, pos, tgt)
        focus_dist = 13.0

    elif shot_id == 9:
        # Arrogant Commander: smug sneer -> furious shouting bark with live syllable lip-sync!
        eu = ease_out_expo(u)
        vfov = lerp(42.0, 32.0, eu); fstop = 2.0
        wave = math.sin(u * math.pi * 2.0) * 0.45
        lip = 0.5 + 0.5 * math.sin(t * 26.0) * math.cos(t * 9.5)
        if u < 0.16:
            wc.set_expression(ctx["face_cmd"], "smug_sneer", look=(-0.35, -0.05))
        elif u < 0.88:
            wc.set_expression(ctx["face_cmd"], "angry_shout", look=(0.05, -0.08), talk_open=0.35 + 0.65 * lip)
        else:
            wc.set_expression(ctx["face_cmd"], "determined", look=(0.10, -0.05))
        pose_bone(cmd, "Torso", rx=0.10 if u > 0.2 else 0.02)
        pose_bone(cmd, "Arm_R", rx=-1.15, rz=-0.35 + wave)
        pose_bone(cmd, "Forearm_R", rx=-0.45)
        pose_bone(cmd, "Arm_L", rx=-0.75)
        pose_bone(cmd, "Head", rx=0.14 + lip * 0.05, rz=-0.12 + wave * 0.25)
        pos = vlerp(Z_RIDGE + Vector((1.95, -4.15, 2.22)), Z_RIDGE + Vector((1.25, -3.15, 2.12)), eu)
        tgt = Z_RIDGE + Vector((0.0, -0.35, 1.82))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length

    elif shot_id == 10:
        vfov = 46.0; fstop = 2.4
        pos = vlerp(Z_RIDGE + Vector((0.4, -0.5, 0.52)), Z_RIDGE + Vector((0.6, -2.8, 0.62)), u)
        tgt = Z_RIDGE + Vector((0.0, 5.2, 0.72))
        aim_camera(cam, pos, tgt)
        focus_dist = 4.6

    elif shot_id == 11:
        vfov = lerp(38.0, 32.0, ease_in_out(u)); fstop = 2.0
        wc.set_expression(ctx["face_white"], "sniper_focus", look=(math.sin(u * math.pi) * 0.22, 0.0))
        wc.set_blink(ctx["face_white"], auto_blink(u, 0.70))
        simo_w.location = Z_PINE + Vector((0.0, 22.0, lerp(0.05, -0.38, ease_in_out(u))))
        pose_bone(simo_w, "Torso", rx=lerp(0.05, 0.24, ease_in_out(u)))
        pose_bone(simo_w, "Arm_L", rx=-1.05, rz=0.22); pose_bone(simo_w, "Arm_R", rx=-1.05, rz=-0.22)
        pos = vlerp(Z_PINE + Vector((1.4, 16.5, 1.85)), Z_PINE + Vector((0.65, 18.6, 1.55)), ease_in_out(u))
        tgt = Z_PINE + Vector((0.0, 22.0, 1.48))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length

    elif shot_id == 12:
        vfov = 26.0; fstop = 1.8
        wc.set_expression(ctx["face_white"], "sniper_focus", look=(0.0, -0.05))
        simo_w.location = Z_PINE + Vector((0.0, 22.0, -0.32))
        pose_bone(simo_w, "Arm_L", rx=-1.28, rz=0.35); pose_bone(simo_w, "Arm_R", rx=-1.22, rz=-0.25)
        pose_bone(simo_w, "Head", rx=0.10, rz=0.06)
        pos = Z_PINE + Vector((0.36, 19.75, 1.42))
        tgt = Z_PINE + Vector((0.12, 21.85, 1.56))
        aim_camera(cam, pos, tgt)
        focus_dist = lerp(0.62, 2.22, ease_in_out(clamp01((u - 0.18) / 0.62)))

    elif shot_id == 13:
        vfov = 30.0; fstop = 1.8
        wc.set_expression(ctx["face_white"], "determined", look=(-0.10, -0.08))
        wc.set_blink(ctx["face_white"], auto_blink(u, 0.45))
        simo_w.location = Z_PINE + Vector((0.0, 22.0, -0.32))
        lift = ease_in_out(clamp01(u * 1.25))
        pose_bone(simo_w, "Arm_L", rx=lerp(-0.45, -1.55, lift), rz=lerp(0.10, 0.42, lift))
        pose_bone(simo_w, "Forearm_L", rx=lerp(-0.25, -1.15, lift))
        pose_bone(simo_w, "Arm_R", rx=-0.65)
        pos = vlerp(Z_PINE + Vector((-0.55, 19.8, 1.78)), Z_PINE + Vector((-0.32, 20.35, 1.72)), ease_in_out(u))
        tgt = Z_PINE + Vector((0.0, 22.0, 1.66))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length

    elif shot_id == 14:
        vfov = 36.0; fstop = 2.0
        wc.set_expression(ctx["face_white"], "sniper_focus")
        simo_w.location = Z_PINE + Vector((0.0, 22.0, -0.32))
        pose_bone(simo_w, "Arm_L", rx=-1.2, rz=0.3); pose_bone(simo_w, "Arm_R", rx=-1.2, rz=-0.2)
        pos = Z_PINE + Vector((0.82, 23.65, 1.75))
        tgt = Z_PINE + Vector((-0.10, 14.5, 1.68))
        aim_camera(cam, pos, tgt)
        focus_dist = (Z_PINE + Vector((0.0, 22.0, 1.68)) - pos).length

    elif shot_id == 15:
        # Scout Whip-Zoom: 1-frame snap into VIRAL O-SHOCK with trembling shrunk pupils, sweat drop & bouncing ear-flaps!
        eu = ease_out_expo(u)
        vfov = lerp(44.0, 28.0, eu); fstop = 1.8
        scout.rotation_euler.z = 0.0
        jitter = math.sin(t * 48.0) * 0.08
        if u < 0.08:
            wc.set_expression(ctx["face_scout"], "nervous_scan", look=(0.0, 0.0))
        else:
            wc.set_expression(ctx["face_scout"], "O_shock", look=(jitter, jitter * 0.6))
        recoil = math.exp(-u * 6.5)
        pose_bone(scout, "Arm_L", rx=-1.12, rz=-0.38); pose_bone(scout, "Arm_R", rx=-1.02, rz=0.38)
        pose_bone(scout, "Torso", rx=-0.18)
        pose_bone(scout, "Head", rx=-0.12 - recoil * 0.14)
        pose_bone(scout, "HairFlow_L", rz=-0.32 - recoil * 0.35); pose_bone(scout, "HairFlow_R", rz=0.32 + recoil * 0.35)
        shake = math.exp(-u * 9.0) * 0.08 * math.sin(t * 58.0)
        pos = vlerp(Z_PINE + Vector((0.95, -0.8, 1.96)), Z_PINE + Vector((0.45, 0.35, 1.94)), eu) + Vector((shake, 0, shake * 0.6))
        tgt = Z_PINE + Vector((0.0, 2.45, 1.93))
        aim_camera(cam, pos, tgt, roll_deg=shake * 28.0)
        focus_dist = (tgt - pos).length

    elif shot_id == 16:
        vfov = 48.0; fstop = 2.8
        shx = math.sin(t * 42.0) * 0.24 * (0.5 + 0.5 * math.sin(u * math.pi * 2.0))
        shz = math.cos(t * 51.0) * 0.18
        pos = Z_PINE + Vector((0.0 + shx, 12.5, 2.4 + shz))
        tgt = Z_PINE + Vector((0.0, 28.5, 4.2))
        aim_camera(cam, pos, tgt, roll_deg=shx * 9.0)
        focus_dist = 16.0
        for idx, vo in enumerate(ctx["vfx_artillery"]):
            sc_anim = 1.0 + 0.35 * math.sin(t * 6.5 + idx)
            vo.scale = (sc_anim * 2.2, sc_anim * 2.2, sc_anim * 2.5)

    elif shot_id == 17:
        vfov = 36.0; fstop = 2.0
        wc.set_expression(ctx["face_white"], "determined", look=(-0.18, -0.10))
        wc.set_blink(ctx["face_white"], auto_blink(u, 0.50))
        simo_w.location = Z_PINE + Vector((0.0, 22.0, -0.25))
        brush = math.sin(u * math.pi * 2.0) * 0.35
        pose_bone(simo_w, "Arm_L", rx=-1.15, rz=0.55 + brush)
        pose_bone(simo_w, "Forearm_L", rx=-0.85)
        pos = vlerp(Z_PINE + Vector((-0.9, 18.8, 1.85)), Z_PINE + Vector((-0.55, 19.6, 1.78)), ease_in_out(u))
        tgt = Z_PINE + Vector((0.0, 22.0, 1.72))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length

    elif shot_id == 18:
        # EXACT HITCHCOCK DOLLY-ZOOM (32° -> 62°) locking Simo's piercing blue eyes!
        eu = ease_in_out(u)
        vfov0, vfov1 = 32.0, 62.0
        vfov = lerp(vfov0, vfov1, eu); fstop = 1.8
        wc.set_expression(ctx["face_white"], "sniper_focus", look=(0.0, 0.04))
        simo_w.location = Z_PINE + Vector((0.0, 22.0, -0.20))
        d0 = 3.25
        d_cur = d0 * math.tan(math.radians(vfov0 * 0.5)) / math.tan(math.radians(vfov * 0.5))
        tgt = Z_PINE + Vector((0.0, 22.0, 1.82))
        pos = tgt + Vector((0.0, -d_cur, -0.02))
        aim_camera(cam, pos, tgt)
        focus_dist = d_cur

    elif shot_id == 19:
        vfov = 42.0; fstop = 2.2
        shx = math.sin(t * 68.0) * 0.22
        pos = Z_PINE + Vector((shx, 16.8, 1.65 + shx * 0.4))
        tgt = Z_PINE + Vector((0.0, 21.2, 1.55))
        aim_camera(cam, pos, tgt, roll_deg=-6.0 + shx * 10.0)
        focus_dist = 4.2
        fs = 0.25 + u * 0.75
        ctx["flash_core"].scale = (fs, fs, fs)
        if ctx["shock_vfx"]:
            ctx["shock_vfx"].scale = (0.9 + u * 2.2, 0.9 + u * 2.2, 0.9 + u * 2.2)

    elif shot_id == 20:
        vfov = 28.0; fstop = 1.8
        pos = vlerp(Z_PINE + Vector((13.05, 20.55, 0.45)), Z_PINE + Vector((13.15, 20.40, 0.85)), ease_in_out(u))
        tgt = Z_PINE + Vector((14.0, 22.0, 0.25))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length

    elif shot_id == 21:
        vfov = 46.0; fstop = 2.8
        pos = vlerp(Z_PINE + Vector((-1.5, -5.5, 11.2)), Z_PINE + Vector((1.5, 1.0, 12.2)), ease_in_out(u))
        tgt = Z_PINE + Vector((0.0, 25.0, 3.0))
        aim_camera(cam, pos, tgt)
        focus_dist = 26.0

    elif shot_id == 22:
        vfov = 36.0; fstop = 2.0
        wc.set_expression(ctx["face_bed"], "calm")
        wc.set_blink(ctx["face_bed"], 1.0)
        pos = vlerp(Z_HOSP + Vector((1.95, -0.85, 2.35)), Z_HOSP + Vector((1.45, -0.25, 2.15)), ease_in_out(u))
        tgt = Z_HOSP + Vector((-0.4, 1.45, 1.25))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length

    elif shot_id == 23:
        # Golden Dawn CU: Steel-blue -> radiant March 13 gold as Simo's eyes slowly open into a gentle warm smile!
        vfov = 34.0; fstop = 1.8
        open_p = ease_in_out(clamp01((u - 0.22) / 0.34))
        wc.set_expression(ctx["face_bed"], "warm_smile" if u > 0.56 else "calm", look=(0.05, 0.08))
        wc.set_blink(ctx["face_bed"], 1.0 - open_p)
        pos = vlerp(Z_HOSP + Vector((0.35, 0.72, 2.92)), Z_HOSP + Vector((0.15, 0.98, 2.68)), ease_in_out(u))
        tgt = Z_HOSP + Vector((-0.4, 1.76, 1.30))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length

    elif shot_id == 24:
        # Heartwarming Epilogue CU: radiant curved smile + live gentle lip-sync on "Good to be home."!
        vfov = 34.0; fstop = 2.0
        lip = (0.5 + 0.5 * math.sin(t * 22.0)) if (0.28 < u < 0.80) else 0.0
        wc.set_expression(ctx["face_farm"], "warm_smile", look=(-0.10 + u * 0.14, 0.04), talk_open=lip * 0.72)
        wc.set_blink(ctx["face_farm"], auto_blink(u, 0.86))
        pose_bone(simo_f, "Arm_R", rx=lerp(-0.20, -0.78, ease_in_out(u)))
        pose_bone(simo_f, "Head", rz=lerp(-0.14, 0.08, ease_in_out(u)))
        pos = vlerp(Z_FARM + Vector((-1.75, -3.25, 1.92)), Z_FARM + Vector((-1.25, -2.75, 1.88)), ease_in_out(u))
        tgt = Z_FARM + Vector((-0.55, -0.35, 1.72))
        aim_camera(cam, pos, tgt)
        focus_dist = (tgt - pos).length

    elif shot_id == 25:
        vfov = 44.0; fstop = 2.4
        wc.set_expression(ctx["face_farm"], "warm_smile", look=(-0.12, 0.02))
        pose_bone(simo_f, "Arm_R", rx=-0.35)
        pos = vlerp(Z_FARM + Vector((-1.9, -7.8, 2.25)), LOOP_CAM_POS, ease_in_out(u))
        tgt = vlerp(Z_FARM + Vector((0.0, 2.2, 2.35)), LOOP_CAM_TGT, ease_in_out(u))
        aim_camera(cam, pos, tgt)
        focus_dist = (Z_FARM + Vector((0.0, 1.5, 2.0)) - pos).length

    cd.lens = vfov_to_lens(vfov, cd.sensor_height)
    cd.dof.use_dof = (shot_id in (6, 12, 14)) or (ctx["scene"].eevee.taa_render_samples >= 4)
    cd.dof.aperture_fstop = fstop
    cd.dof.focus_distance = max(0.3, focus_dist)

    cam_mat = Matrix.Translation(cam.location) @ cam.rotation_euler.to_matrix().to_4x4()
    show_snow = (shot_id not in (22, 23))
    for fl in ctx["snowflakes"]:
        fl["obj"].hide_render = not show_snow
        if not show_snow:
            continue
        dz = ((fl["oz"] - t * fl["spd"]) % 5.6) - 2.6
        dx = fl["ox"] + math.sin(t * 1.4 + fl["phase"]) * 0.45
        fl["obj"].location = cam_mat @ Vector((dx, dz, -fl["oy"]))


def make_contact_sheet(still_paths, out_jpg: Path):
    from PIL import Image, ImageDraw
    imgs = [Image.open(p) for p in still_paths if p.exists()]
    if not imgs:
        return
    cols, rows = 5, 5
    tw, th = 270, 480
    sheet = Image.new("RGB", (cols * tw, rows * th), (10, 14, 22))
    draw = ImageDraw.Draw(sheet)
    for idx, im in enumerate(imgs[:25]):
        r, c = divmod(idx, cols)
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (c * tw, r * th))
        sh = SHOTS[idx]
        draw.rectangle([c * tw, r * th, c * tw + tw, r * th + 24], fill=(8, 12, 20))
        draw.text((c * tw + 6, r * th + 5), f"S{sh[0]:02d} {sh[3]} ({sh[1]:.1f}s)", fill=(255, 230, 120))
    sheet.save(out_jpg, quality=90)
    print(f"[CONTACT SHEET] Saved {out_jpg}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["preview_stills", "render"], default="preview_stills")
    ap.add_argument("--profile", choices=["vm_turbo", "vm540", "vm720", "gpu2k"], default="vm540")
    ap.add_argument("--shots", type=str, default="", help="Optional comma-separated shot IDs to re-render in preview_stills")
    ap.add_argument("--start-frame", type=int, default=1)
    ap.add_argument("--end-frame", type=int, default=0)
    ap.add_argument("--out-dir", type=Path, default=Path("/home/antigravity/work_cache/winter_v5/frames"))
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = ap.parse_args(argv)

    prof = {
        "vm_turbo": (432, 768, 24, 1, False),
        "vm540":    (480, 854, 24, 4, False),
        "vm720":    (720, 1280, 24, 12, False),
        "gpu2k":    (1440, 2560, 60, 64, True),
    }[args.profile]
    res_x, res_y, fps, samples, soft_sh = prof

    ctx = build_entire_world(fps, samples, soft_sh)
    sc = ctx["scene"]
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94

    if args.mode == "preview_stills":
        stills_dir = QA_DIR / "shot_stills"
        stills_dir.mkdir(parents=True, exist_ok=True)
        only = {int(x) for x in args.shots.split(",") if x.strip()} if args.shots else None
        paths = []
        t_start = time.time()
        rendered_n = 0
        for sh in SHOTS:
            sid, t0, t1, sname, _, _ = sh
            out_p = stills_dir / f"shot_{sid:02d}_{sname}.jpg"
            paths.append(out_p)
            if only and sid not in only:
                continue
            t_mid = t0 + (t1 - t0) * (0.68 if sid in (13, 18, 23) else 0.50)
            f_idx = max(1, min(int(round(DURATION_SEC * fps)), int(round(t_mid * fps)) + 1))
            evaluate_frame(ctx, f_idx, fps)
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            rendered_n += 1
        elapsed = time.time() - t_start
        print(f"[BENCHMARK] {rendered_n} stills rendered in {elapsed:.1f}s ({elapsed/max(1,rendered_n):.2f}s/frame at {res_x}x{res_y}, {samples} spp)", flush=True)
        make_contact_sheet(paths, QA_DIR / "qa_winter_25shots_sheet.jpg")
        return

    # Persistent-context animation render (keeps EEVEE GLSL shaders & textures resident across frames!)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    f_end = args.end_frame if args.end_frame > 0 else int(round(DURATION_SEC * fps))
    sc.frame_start = args.start_frame
    sc.frame_end = f_end
    sc.render.filepath = str(args.out_dir / "frame_")
    sc.render.use_file_extension = True
    sc.render.use_overwrite = False
    sc.render.use_placeholder = False

    t0_r = time.time()
    counter = {"n": 0}

    def _on_frame(scene, depsgraph=None):
        evaluate_frame(ctx, scene.frame_current, fps)
        counter["n"] += 1
        if counter["n"] % 60 == 0 or scene.frame_current == f_end:
            rate = (time.time() - t0_r) / max(1, counter["n"])
            print(f"[ANIM] frame {scene.frame_current}/{f_end} ({rate:.2f}s/frame)", flush=True)

    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(_on_frame)
    # Initialize start frame state before render begins
    evaluate_frame(ctx, args.start_frame, fps)
    bpy.ops.render.render(animation=True)
    total_s = time.time() - t0_r
    print(f"[DONE] Rendered {args.start_frame}..{f_end} ({counter['n']} frames) in {total_s:.1f}s ({total_s/max(1,counter['n']):.2f}s/frame)", flush=True)


if __name__ == "__main__":
    main()
