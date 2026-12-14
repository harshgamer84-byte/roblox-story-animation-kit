#!/usr/bin/env python3
"""
v4 Cinema Roblox Blender 4.x Renderer & Visual Upgrade Proof
------------------------------------------------------------
Combines:
  - Authentic Beveled Armature-Rigged v4 Roblox Characters (with Hair-Flow & Acting Poses)
  - Real Poly Haven CC0 Realistic 3D Models (street_lamp_01, tree_small_02, jacaranda_tree,
    wooden_picnic_table, Barrel_01, Lantern_01, WetFloorSign_01, potted_plant_02, rock_moss_set_01)
  - Real Poly Haven CC0 1K PBR Texture Sets (asphalt, concrete, red brick, plaster, wood, grass)
  - Real Poly Haven CC0 HDRI Sky Domes (golden_hour_sunset & neon_night_street)
  - Reusable v4 3D VFX Kits (vfx_power_aura, vfx_lightning_bolt, vfx_shatter_crack)
  - Cinematic EEVEE + GTAO + Bloom + Depth of Field + AgX Punchy + Dynamic Lighting Shifts

Usage:
  LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a blender --background --python cinema_roblox_renderer.py
"""
import math
import sys
from pathlib import Path

_PYENV_SP = "/opt/pyenv/versions/3.12.16/lib/python3.12/site-packages"
if Path(_PYENV_SP).exists() and _PYENV_SP not in sys.path:
    sys.path.append(_PYENV_SP)

V4_BASE = Path("/home/antigravity/roblox-story-animation-kit/02_asset_library/v4_cinema_assets")
ROSTER_DIR = V4_BASE / "character_roster"
MODELS_DIR = V4_BASE / "realistic_models"
TEX_DIR = V4_BASE / "pbr_textures"
HDRI_DIR = V4_BASE / "hdris"
VFX_GLB = V4_BASE / "vfx_library" / "glb"
ENV_DIR = V4_BASE / "roblox_environments"
OUT_DIR = Path("/home/antigravity/roblox-story-animation-kit/07_roblox_studio_and_cinema_pipeline/blender_cinema")
for d in (ENV_DIR, OUT_DIR):
    d.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(ROSTER_DIR))

import bpy
import bmesh
from mathutils import Vector

import build_character_factory as cf


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_tiled_pbr_mat(name, slug, tint=(1.0, 1.0, 1.0), scale=(4.0, 4.0, 4.0), roughness_fallback=0.65, tint_fac=0.15):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness_fallback

    tdir = TEX_DIR / slug
    diff = list(tdir.glob("*_diffuse_*"))
    norm = list(tdir.glob("*_normal_*"))
    rgh = list(tdir.glob("*_roughness_*"))

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    if diff:
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(diff[0]), check_existing=True)
        im.projection = "BOX"
        im.projection_blend = 0.2
        nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = tint_fac
        nt.links.new(im.outputs["Color"], mix.inputs["A"])
        mix.inputs["B"].default_value = (*tint, 1.0)
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    if rgh:
        im_r = nt.nodes.new("ShaderNodeTexImage")
        im_r.image = bpy.data.images.load(str(rgh[0]), check_existing=True)
        im_r.image.colorspace_settings.name = "Non-Color"
        im_r.projection = "BOX"
        nt.links.new(mp.outputs["Vector"], im_r.inputs["Vector"])
        nt.links.new(im_r.outputs["Color"], bsdf.inputs["Roughness"])
    if norm:
        im_n = nt.nodes.new("ShaderNodeTexImage")
        im_n.image = bpy.data.images.load(str(norm[0]), check_existing=True)
        im_n.image.colorspace_settings.name = "Non-Color"
        im_n.projection = "BOX"
        nt.links.new(mp.outputs["Vector"], im_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.75
        nt.links.new(im_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_box(name, size, loc, mat, bevel=0.04, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def import_gltf_asset(path: Path, loc=(0, 0, 0), rot_z=0.0, scale=1.0, name_prefix="Asset"):
    if not path.exists():
        print(f"  [WARN] missing gltf: {path}")
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]
    holder = bpy.data.objects.new(name_prefix, None)
    holder.location = loc
    holder.rotation_euler.z = rot_z
    holder.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(holder)
    for r in roots:
        r.parent = holder
    return holder


def build_architectural_house(name, x, y, rot_z, wall_mat, roof_mat, trim_mat, glass_mat):
    """Detailed Roblox-proportion cinematic house with porch, recessed windows, roof overhang & trim."""
    grp = bpy.data.objects.new(name, None)
    grp.location = (x, y, 0.0)
    grp.rotation_euler.z = rot_z
    bpy.context.scene.collection.objects.link(grp)

    def part(pname, sz, loc, mat, bev=0.04, rot=(0, 0, 0)):
        o = add_box(f"{name}_{pname}", sz, loc, mat, bevel=bev, rot=rot)
        o.parent = grp
        return o

    # Foundation + main walls
    part("Foundation", (6.8, 5.8, 0.45), (0, 0, 0.225), trim_mat, 0.03)
    part("MainBody", (6.4, 5.4, 4.4), (0, 0, 2.65), wall_mat, 0.06)
    part("RoofCornice", (7.1, 6.1, 0.32), (0, 0, 4.95), trim_mat, 0.04)
    # Pitched gable roof
    part("RoofSlopeL", (7.2, 3.8, 0.28), (0, -1.55, 5.95), roof_mat, 0.03, rot=(math.radians(28), 0, 0))
    part("RoofSlopeR", (7.2, 3.8, 0.28), (0, 1.55, 5.95), roof_mat, 0.03, rot=(math.radians(-28), 0, 0))
    part("RoofRidge", (7.25, 0.45, 0.35), (0, 0, 6.75), trim_mat, 0.05)
    # Front Porch + Columns + Door
    part("PorchDeck", (3.2, 1.5, 0.30), (0, -3.35, 0.15), trim_mat, 0.03)
    part("PorchCanopy", (3.4, 1.7, 0.22), (0, -3.35, 2.95), roof_mat, 0.03)
    for px in (-1.45, 1.45):
        part(f"Col_{px}", (0.20, 0.20, 2.65), (px, -3.95, 1.58), trim_mat, 0.02)
    part("DoorFrame", (1.35, 0.18, 2.45), (0, -2.72, 1.60), trim_mat, 0.02)
    part("Door", (1.12, 0.14, 2.28), (0, -2.74, 1.54), roof_mat, 0.02)
    # Recessed glowing windows with mullions
    for wx in (-2.05, 2.05):
        for wz in (1.95, 3.85):
            part(f"WinFrame_{wx}_{wz}", (1.35, 0.18, 1.18), (wx, -2.72, wz), trim_mat, 0.02)
            part(f"WinGlass_{wx}_{wz}", (1.12, 0.08, 0.96), (wx, -2.75, wz), glass_mat, 0.0)
            part(f"WinMullV_{wx}_{wz}", (0.06, 0.14, 0.98), (wx, -2.77, wz), trim_mat, 0.0)
            part(f"WinMullH_{wx}_{wz}", (1.14, 0.14, 0.06), (wx, -2.77, wz), trim_mat, 0.0)
    return grp


def set_lighting_mood(scene, mood: str):
    """Apply Lighting Shift Preset (Golden Hour vs Neon Night Twist) with real Poly Haven HDRI."""
    world = scene.world or bpy.data.worlds.new("CinemaWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Remove previous dynamic lights
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)

    if mood == "golden_hour":
        hdris = sorted(HDRI_DIR.glob("golden_hour_sunset__*.hdr"))
        bg.inputs["Strength"].default_value = 1.15
        scene.view_settings.exposure = 0.05
        scene.eevee.bloom_threshold = 0.85
        scene.eevee.bloom_intensity = 0.16
        # Warm golden key sun + cool sky rim
        s = bpy.data.lights.new("SunKey", type="SUN")
        s.energy = 4.6
        s.color = (1.0, 0.84, 0.62)
        s.angle = math.radians(1.6)
        so = bpy.data.objects.new("SunKey", s)
        so.rotation_euler = (math.radians(66), 0, math.radians(-38))
        scene.collection.objects.link(so)

        rim = bpy.data.lights.new("RimLight", type="AREA")
        rim.energy = 320.0
        rim.color = (0.55, 0.78, 1.0)
        rim.size = 4.0
        ro = bpy.data.objects.new("RimLight", rim)
        ro.location = (4.5, 4.0, 5.5)
        ro.rotation_euler = (math.radians(-40), 0, math.radians(145))
        scene.collection.objects.link(ro)
    else:
        # Dramatic Neon Night / Betrayal Twist Lighting Shift!
        hdris = sorted(HDRI_DIR.glob("neon_night_street__*.hdr"))
        bg.inputs["Strength"].default_value = 0.42
        scene.view_settings.exposure = -0.15
        scene.eevee.bloom_threshold = 0.62
        scene.eevee.bloom_intensity = 0.34
        # Cold blue moonlight key
        s = bpy.data.lights.new("MoonKey", type="SUN")
        s.energy = 1.25
        s.color = (0.48, 0.66, 1.0)
        s.angle = math.radians(2.2)
        so = bpy.data.objects.new("MoonKey", s)
        so.rotation_euler = (math.radians(52), 0, math.radians(42))
        scene.collection.objects.link(so)
        # Warm streetlamp pool light
        lp = bpy.data.lights.new("StreetLampPool", type="POINT")
        lp.energy = 420.0
        lp.color = (1.0, 0.72, 0.34)
        lp.shadow_soft_size = 0.35
        lpo = bpy.data.objects.new("StreetLampPool", lp)
        lpo.location = (-3.2, 2.4, 3.8)
        scene.collection.objects.link(lpo)
        # Dramatic crimson-violet VFX backlight
        vp = bpy.data.lights.new("VFXBackLight", type="POINT")
        vp.energy = 680.0
        vp.color = (0.35, 0.75, 1.0)
        vpo = bpy.data.objects.new("VFXBackLight", vp)
        vpo.location = (1.5, 3.6, 2.2)
        scene.collection.objects.link(vpo)

    if hdris:
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdris[0]), check_existing=True)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.85, 0.55, 0.35, 1.0) if mood == "golden_hour" else (0.04, 0.06, 0.14, 1.0)


def build_and_render_showcase():
    clear_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 12
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 1.1
    scene.eevee.use_bloom = True
    scene.eevee.shadow_cube_size = "1024"
    scene.eevee.shadow_cascade_size = "2048"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94

    # 1. REAL POLY HAVEN PBR MATERIALS
    m_asphalt = make_tiled_pbr_mat("PBR_Asphalt", "asphalt_02", (0.75, 0.78, 0.82), (4.5, 14.0, 1.0), 0.72, 0.18)
    m_sidewalk = make_tiled_pbr_mat("PBR_Sidewalk", "concrete_floor_worn_001", (0.95, 0.95, 0.95), (2.5, 12.0, 1.0), 0.65, 0.10)
    m_grass = make_tiled_pbr_mat("PBR_Grass", "aerial_grass_rock", (0.55, 0.85, 0.45), (8.0, 12.0, 1.0), 0.88, 0.35)
    m_brick = make_tiled_pbr_mat("PBR_Brick", "red_brick_03", (0.95, 0.85, 0.80), (2.2, 2.2, 2.2), 0.78, 0.15)
    m_plaster = make_tiled_pbr_mat("PBR_Plaster", "beige_wall_001", (0.96, 0.90, 0.78), (2.0, 2.0, 2.0), 0.72, 0.20)
    m_roof = make_tiled_pbr_mat("PBR_Roof", "wood_planks", (0.38, 0.24, 0.18), (2.5, 2.5, 2.5), 0.75, 0.45)
    m_trim = cf.make_pbr_mat("TrimWhite", (0.92, 0.92, 0.90), roughness=0.40)
    m_stripe = cf.make_pbr_mat("RoadStripe", (0.95, 0.84, 0.25), roughness=0.55)
    m_white_paint = cf.make_pbr_mat("Crosswalk", (0.92, 0.93, 0.95), roughness=0.55)
    m_win_warm = cf.make_pbr_mat("WarmWindow", (1.0, 0.82, 0.48), roughness=0.10, coat=0.9, emit=2.6)

    # 2. CINEMATIC TOWN STREET ARCHITECTURE
    add_box("RoadAsphalt", (8.2, 46.0, 0.20), (0, 8.0, -0.10), m_asphalt, bevel=0.0)
    for sx in (-6.6, 6.6):
        add_box(f"Sidewalk_{sx}", (5.0, 46.0, 0.32), (sx, 8.0, 0.04), m_sidewalk, bevel=0.04)
        add_box(f"Lawn_{sx}", (18.0, 46.0, 0.18), (sx * 2.5, 8.0, -0.02), m_grass, bevel=0.0)
    # Crosswalk & road lines
    for i in range(-3, 4):
        add_box(f"Crosswalk_{i}", (0.55, 2.2, 0.02), (i * 1.05, 1.5, 0.01), m_white_paint, bevel=0.0)
    for y in range(6, 28, 4):
        add_box(f"CenterLine_{y}", (0.16, 1.8, 0.02), (0, y, 0.01), m_stripe, bevel=0.0)

    # Detailed Houses flanking the street
    build_architectural_house("House_Left_1", -9.2, 6.8, math.radians(-90), m_brick, m_roof, m_trim, m_win_warm)
    build_architectural_house("House_Right_1", 9.2, 8.2, math.radians(90), m_plaster, m_roof, m_trim, m_win_warm)
    build_architectural_house("House_Left_2", -9.2, 16.5, math.radians(-90), m_plaster, m_roof, m_trim, m_win_warm)
    build_architectural_house("House_Right_2", 9.2, 18.0, math.radians(90), m_brick, m_roof, m_trim, m_win_warm)

    # Export clean reusable PBR Town Street environment GLB BEFORE heavy external Poly Haven trees
    bpy.ops.export_scene.gltf(filepath=str(ENV_DIR / "cinema_town_street_v4.glb"), export_format="GLB")

    # 3. IMPORT REAL POLY HAVEN CC0 REALISTIC 3D MODELS!
    import_gltf_asset(MODELS_DIR / "street_lamp_01" / "street_lamp_01_1k.gltf", (-4.3, 3.2, 0.20), math.radians(90), 1.15, "PH_StreetLamp_L")
    import_gltf_asset(MODELS_DIR / "street_lamp_01" / "street_lamp_01_1k.gltf", (4.3, 11.5, 0.20), math.radians(-90), 1.15, "PH_StreetLamp_R")
    import_gltf_asset(MODELS_DIR / "tree_small_02" / "tree_small_02_1k.gltf", (-6.4, 11.2, 0.08), 0.3, 1.35, "PH_Tree_L")
    import_gltf_asset(MODELS_DIR / "jacaranda_tree" / "jacaranda_tree_1k.gltf", (7.4, 13.5, 0.08), -0.5, 0.85, "PH_Jacaranda_R")
    import_gltf_asset(MODELS_DIR / "wooden_picnic_table" / "wooden_picnic_table_1k.gltf", (-5.5, 1.5, 0.20), math.radians(82), 0.95, "PH_PicnicTable")
    import_gltf_asset(MODELS_DIR / "Barrel_01" / "Barrel_01_1k.gltf", (4.6, 5.2, 0.20), 0.2, 1.1, "PH_Barrel")
    import_gltf_asset(MODELS_DIR / "WetFloorSign_01" / "WetFloorSign_01_1k.gltf", (-2.6, 3.4, 0.01), math.radians(22), 1.25, "PH_WetSign")
    import_gltf_asset(MODELS_DIR / "potted_plant_02" / "potted_plant_02_1k.gltf", (4.5, 3.4, 0.20), 0.0, 1.4, "PH_Plant")
    import_gltf_asset(MODELS_DIR / "rock_moss_set_01" / "rock_moss_set_01_1k.gltf", (-5.2, 8.6, 0.05), 0.8, 1.2, "PH_Rocks")

    # 4. PLACE BEVELED ARMATURE-RIGGED v4 ROBLOX CHARACTERS IN CINEMATIC ACTING POSES!
    roster = {c["id"]: c for c in cf.CHARACTER_ROSTER}
    cf.build_character(roster["hero_hoodie_blue"], location=(-0.65, 0.4, 0.0), rot_z=math.radians(-18), pose_name="hero_confident")
    cf.build_character(roster["mayor_suit_tophat"], location=(1.15, 2.2, 0.0), rot_z=math.radians(24), pose_name="pointing_accuse")
    cf.build_character(roster["anime_swordsman_white"], location=(-2.35, 5.4, 0.0), rot_z=math.radians(-12), pose_name="power_up_aura")
    villain = cf.build_character(roster["cursed_villain_crimson"], location=(1.65, 6.6, 0.0), rot_z=math.radians(16), pose_name="power_up_aura")

    # 5. CAMERA WITH DEPTH OF FIELD (56 deg viral vertical Short framing!)
    cam_d = bpy.data.cameras.new("CinemaCam")
    cam_d.lens = 36.0
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = 5.4
    cam_d.dof.aperture_fstop = 2.8
    cam = bpy.data.objects.new("CinemaCam", cam_d)
    cam.location = (-0.25, -4.6, 1.65)
    tgt = bpy.data.objects.new("CamTarget", None)
    tgt.location = (0.15, 1.8, 1.55)
    scene.collection.objects.link(cam)
    scene.collection.objects.link(tgt)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = tgt
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    scene.camera = cam

    # RENDER 1: GOLDEN HOUR CINEMA TOWN STREET
    set_lighting_mood(scene, "golden_hour")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "v4_cinema_town_master.blend"))
    day_out = OUT_DIR / "qa_v4_cinema_day_golden.jpg"
    scene.render.filepath = str(day_out)
    bpy.ops.render.render(write_still=True)

    # RENDER 2: DYNAMIC LIGHTING SHIFT -> NEON NIGHT TWIST + LIVE 3D VFX!
    import_gltf_asset(VFX_GLB / "vfx_lightning_bolt.glb", (1.65, 6.2, 0.05), 0.0, 1.8, "VFX_Lightning")
    import_gltf_asset(VFX_GLB / "vfx_power_aura.glb", (-2.35, 5.4, 0.02), 0.0, 1.15, "VFX_Aura")
    import_gltf_asset(VFX_GLB / "vfx_shatter_crack.glb", (0.2, 3.2, 0.02), 0.3, 1.15, "VFX_Crack")
    set_lighting_mood(scene, "neon_night")
    night_out = OUT_DIR / "qa_v4_cinema_night_shift.jpg"
    scene.render.filepath = str(night_out)
    bpy.ops.render.render(write_still=True)

    print(f"[OK] Rendered v4 Cinema Golden Hour: {day_out} & Night Lighting Shift + VFX: {night_out}")


if __name__ == "__main__":
    build_and_render_showcase()
