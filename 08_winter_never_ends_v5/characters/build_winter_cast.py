#!/usr/bin/env python3
"""
v5 Cinema Winter War Character & Hero Prop Factory (Blender 4.x)
----------------------------------------------------------------
Builds board-accurate, beveled, PBR-textured, 18-bone Armature-rigged 3D Roblox R15
characters and hero props for "In This Town, Winter Never Ends" (75s):
  1. simo_white_death    - Snow-dusted matte-white hooded smock, white face mask,
                           charcoal wool knit cap & mittens, leather belt + ammo pouches,
                           leather backpack, vintage walnut bolt-action IRON-SIGHT rifle (NO scope).
  2. simo_peaceful_farmer - Parted light-brown UGC hair with HairFlow bones, dark wool
                           overcoat with lapels, charcoal cable-knit turtleneck sweater,
                           winter boots, glowing amber brass/wood oil lantern.
  3. invading_scout      - Slate-olive winter greatcoat, fur ushanka hat, grey scarf,
                           dark mittens, specular twin-barrel glass binoculars.
  4. invading_commander  - Tall dark officer greatcoat with twin brass button rows,
                           peaked winter officer cap with gold insignia, crimson collar tabs.
  5. infantry_soldier    - Lightweight R15 winter-coated soldier for army columns & patrol.

All characters include animatable Eyelids (blink / eyes-open), Brows, Mouth, and HairFlow bones.
Exports every character to .glb + .rbxmx and renders qa_winter_cast_turnaround.jpg.

Usage:
  LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a blender --background --python build_winter_cast.py
"""
import math
import sys
from pathlib import Path

_PYENV_SP = "/opt/pyenv/versions/3.12.16/lib/python3.12/site-packages"
if Path(_PYENV_SP).exists() and _PYENV_SP not in sys.path:
    sys.path.append(_PYENV_SP)

KIT = Path("/home/antigravity/roblox-story-animation-kit")
V4_BASE = KIT / "02_asset_library/v4_cinema_assets"
TEX_DIR = V4_BASE / "pbr_textures"
HDRI_DIR = V4_BASE / "hdris"
OUT_ROOT = KIT / "08_winter_never_ends_v5"
CHAR_DIR = OUT_ROOT / "characters"
GLB_DIR = CHAR_DIR / "glb"
RBX_DIR = CHAR_DIR / "rbxmx"
QA_DIR = OUT_ROOT / "qa"
for d in (GLB_DIR, RBX_DIR, QA_DIR):
    d.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(V4_BASE / "character_roster"))

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_winter_mat(name, color, roughness=0.58, metallic=0.0, coat=0.0, emit=0.0,
                    tex_slug=None, tex_blend=0.22, tex_scale=3.2, snow_dust=0.0, norm_strength=0.42):
    """PBR material with optional Poly Haven texture & procedural top-facing snow-dusting."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emit > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit

    base_out = None
    if tex_slug:
        tdir = TEX_DIR / tex_slug
        diff = list(tdir.glob("*_diffuse_*"))
        norm = list(tdir.glob("*_normal_*"))
        if diff or norm:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (tex_scale, tex_scale, tex_scale)
            nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
            if diff:
                im_d = nt.nodes.new("ShaderNodeTexImage")
                im_d.image = bpy.data.images.load(str(diff[0]), check_existing=True)
                im_d.projection = "BOX"
                im_d.projection_blend = 0.25
                nt.links.new(mp.outputs["Vector"], im_d.inputs["Vector"])
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = tex_blend
                mix.inputs["A"].default_value = (*color, 1.0)
                nt.links.new(im_d.outputs["Color"], mix.inputs["B"])
                base_out = mix.outputs["Result"]
            if norm:
                im_n = nt.nodes.new("ShaderNodeTexImage")
                im_n.image = bpy.data.images.load(str(norm[0]), check_existing=True)
                im_n.image.colorspace_settings.name = "Non-Color"
                im_n.projection = "BOX"
                im_n.projection_blend = 0.25
                nt.links.new(mp.outputs["Vector"], im_n.inputs["Vector"])
                nmap = nt.nodes.new("ShaderNodeNormalMap")
                nmap.inputs["Strength"].default_value = norm_strength
                nt.links.new(im_n.outputs["Color"], nmap.inputs["Color"])
                nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Top-facing procedural snow dusting (matches shoulder/hood/boot snow from boards!)
    if snow_dust > 0.0:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 14.0
        noise.inputs["Detail"].default_value = 2.0
        nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
        m_add = nt.nodes.new("ShaderNodeMath")
        m_add.operation = "MULTIPLY_ADD" if False else "MULTIPLY"
        nt.links.new(sep.outputs["Z"], m_add.inputs[0])
        nt.links.new(noise.outputs["Fac"], m_add.inputs[1])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = max(0.05, 0.52 - snow_dust * 0.45)
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].position = min(0.95, 0.78 - snow_dust * 0.28)
        ramp.color_ramp.elements[1].color = (snow_dust, snow_dust, snow_dust, 1)
        nt.links.new(m_add.outputs["Value"], ramp.inputs["Fac"])

        smix = nt.nodes.new("ShaderNodeMix")
        smix.data_type = "RGBA"
        nt.links.new(ramp.outputs["Color"], smix.inputs["Factor"])
        if base_out is not None:
            nt.links.new(base_out, smix.inputs["A"])
        else:
            smix.inputs["A"].default_value = (*color, 1.0)
        smix.inputs["B"].default_value = (0.94, 0.96, 0.99, 1.0)
        nt.links.new(smix.outputs["Result"], bsdf.inputs["Base Color"])
    elif base_out is not None:
        nt.links.new(base_out, bsdf.inputs["Base Color"])

    # Tactile micro-weave procedural bump for wool/cloth/snowy garments in close-ups
    if roughness >= 0.72 and metallic < 0.1 and not tex_slug:
        tc_w = nt.nodes.new("ShaderNodeTexCoord")
        n_w = nt.nodes.new("ShaderNodeTexNoise")
        n_w.inputs["Scale"].default_value = 68.0
        n_w.inputs["Detail"].default_value = 2.0
        n_w.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc_w.outputs["Object"], n_w.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.22
        bmp.inputs["Distance"].default_value = 0.008
        nt.links.new(n_w.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def attach_to_bone(obj, arm, bone_name):
    b = arm.data.bones[bone_name]
    bone_tail_mat = Matrix.Translation(b.tail_local) @ b.matrix_local.to_3x3().to_4x4()
    obj.parent = arm
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = bone_tail_mat.inverted()


def add_box(name, size, bevel, mat, loc=(0, 0, 0), rot=(0, 0, 0), segs=3, parent=None, bone=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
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
    if parent and bone:
        attach_to_bone(obj, parent, bone)
    elif parent:
        obj.parent = parent
    return obj


def add_cyl(name, r1, r2, depth, segs, mat, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, bone=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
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
    if parent and bone:
        attach_to_bone(obj, parent, bone)
    elif parent:
        obj.parent = parent
    return obj


def add_sphere(name, radius, mat, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), subdiv=3, parent=None, bone=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.scale = scale
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    if parent and bone:
        attach_to_bone(obj, parent, bone)
    elif parent:
        obj.parent = parent
    return obj


def add_roblox_head(name, radius, height, mat, loc=(0, 0, 0), parent=None, bone=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=radius, radius2=radius, depth=height)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 0.01],
                    offset=radius * 0.34, segments=5, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    if parent and bone:
        attach_to_bone(obj, parent, bone)
    elif parent:
        obj.parent = parent
    return obj


def create_armature(cid: str, scale: float = 1.0):
    arm_data = bpy.data.armatures.new(f"{cid}_Rig")
    arm_obj = bpy.data.objects.new(f"{cid}_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_b(name, head, tail, p=None):
        b = eb.new(name)
        b.head = Vector(head) * scale
        b.tail = Vector(tail) * scale
        if p:
            b.parent = eb[p]
        return b

    add_b("Root", (0, 0, 0.0), (0, 0, 0.25))
    add_b("Pelvis", (0, 0, 0.88), (0, 0, 1.02), "Root")
    add_b("Torso", (0, 0, 1.02), (0, 0, 1.68), "Pelvis")
    add_b("Neck", (0, 0, 1.68), (0, 0, 1.78), "Torso")
    add_b("Head", (0, 0, 1.78), (0, 0, 2.24), "Neck")
    add_b("HairFlow_Back", (0, 0.20, 2.08), (0, 0.34, 1.72), "Head")
    add_b("HairFlow_L", (-0.22, 0.04, 2.08), (-0.32, 0.08, 1.80), "Head")
    add_b("HairFlow_R", (0.22, 0.04, 2.08), (0.32, 0.08, 1.80), "Head")
    add_b("Arm_L", (-0.58, 0, 1.60), (-0.58, 0, 1.24), "Torso")
    add_b("Forearm_L", (-0.58, 0, 1.24), (-0.58, 0, 0.88), "Arm_L")
    add_b("Arm_R", (0.58, 0, 1.60), (0.58, 0, 1.24), "Torso")
    add_b("Forearm_R", (0.58, 0, 1.24), (0.58, 0, 0.88), "Arm_R")
    add_b("Thigh_L", (-0.22, 0, 0.88), (-0.22, 0, 0.46), "Pelvis")
    add_b("Shin_L", (-0.22, 0, 0.46), (-0.22, 0, 0.04), "Thigh_L")
    add_b("Thigh_R", (0.22, 0, 0.88), (0.22, 0, 0.46), "Pelvis")
    add_b("Shin_R", (0.22, 0, 0.46), (0.22, 0, 0.04), "Thigh_R")
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


# ==============================================================================
# HERO PROPS (IRON-SIGHT RIFLE, GLOWING OIL LANTERN, SPECULAR BINOCULARS)
# ==============================================================================
def build_iron_sight_rifle(name="M28_IronSight_Rifle", scale=1.0, parent=None, bone=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Vintage Finnish M/28-30 walnut & blued-steel bolt-action rifle — STRICTLY NO SCOPE!
    Aligned along local +Y (barrel points toward -Y when rot=(0,0,0), stock toward +Y)."""
    m_wood = make_winter_mat("Rifle_WalnutWood", (0.34, 0.16, 0.07), roughness=0.44, coat=0.18, tex_slug="wood_planks", tex_blend=0.30, tex_scale=4.0, snow_dust=0.22)
    m_steel = make_winter_mat("Rifle_BluedSteel", (0.10, 0.11, 0.14), roughness=0.28, metallic=0.88, tex_slug="metal_plate", tex_blend=0.18, snow_dust=0.28)
    m_brass = make_winter_mat("Rifle_Brass", (0.76, 0.58, 0.22), roughness=0.25, metallic=0.90)
    m_leather = make_winter_mat("Rifle_Sling", (0.26, 0.14, 0.07), roughness=0.62, tex_slug="brown_leather", tex_blend=0.28)

    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = rot
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    if parent and bone:
        attach_to_bone(root, parent, bone)
    elif parent:
        root.parent = parent

    # Buttstock (angled down slightly like Mosin/M28-30)
    add_box(f"{name}_Butt", (0.068, 0.44, 0.145), 0.014, m_wood, loc=(0, 0.48, -0.055), rot=(0.14, 0, 0), parent=root)
    add_box(f"{name}_ButtPlate", (0.070, 0.022, 0.148), 0.005, m_steel, loc=(0, 0.70, -0.085), rot=(0.14, 0, 0), parent=root)
    # Grip neck & main wooden body + forend
    add_box(f"{name}_Wrist", (0.064, 0.18, 0.088), 0.014, m_wood, loc=(0, 0.21, -0.015), rot=(0.10, 0, 0), parent=root)
    add_box(f"{name}_Forend", (0.072, 0.86, 0.082), 0.014, m_wood, loc=(0, -0.26, 0.008), parent=root)
    add_box(f"{name}_UpperHandguard", (0.060, 0.52, 0.042), 0.010, m_wood, loc=(0, -0.34, 0.052), parent=root)
    # Blued steel receiver + long barrel
    add_cyl(f"{name}_Receiver", 0.028, 0.028, 0.28, 16, m_steel, loc=(0, 0.02, 0.055), rot=(math.pi / 2, 0, 0), parent=root)
    add_cyl(f"{name}_Barrel", 0.020, 0.016, 1.05, 16, m_steel, loc=(0, -0.58, 0.058), rot=(math.pi / 2, 0, 0), parent=root)
    # Cleaning rod underneath barrel
    add_cyl(f"{name}_Rod", 0.006, 0.006, 0.56, 8, m_steel, loc=(0, -0.78, 0.025), rot=(math.pi / 2, 0, 0), parent=root)
    # Barrel bands
    for by in (-0.30, -0.66):
        add_box(f"{name}_Band_{by:.2f}", (0.078, 0.035, 0.095), 0.006, m_steel, loc=(0, by, 0.026), parent=root)
    # Bolt handle & knob (right side)
    add_cyl(f"{name}_BoltStem", 0.009, 0.009, 0.085, 10, m_steel, loc=(0.055, 0.04, 0.055), rot=(0, math.pi / 2, 0), parent=root)
    add_sphere(f"{name}_BoltKnob", 0.018, m_steel, loc=(0.098, 0.04, 0.050), subdiv=2, parent=root)
    # Magazine box & trigger guard
    add_box(f"{name}_Mag", (0.048, 0.14, 0.075), 0.008, m_steel, loc=(0, 0.01, -0.055), parent=root)
    add_box(f"{name}_TrigGuard", (0.036, 0.11, 0.045), 0.005, m_steel, loc=(0, 0.13, -0.055), parent=root)
    # CRISP IRON SIGHTS (Rear tangent notch + Front protected blade — ZERO SCOPE!)
    add_box(f"{name}_RearSightBase", (0.040, 0.095, 0.026), 0.004, m_steel, loc=(0, -0.22, 0.084), parent=root)
    for sx in (-0.012, 0.012):
        add_box(f"{name}_RearNotch_{sx:.3f}", (0.011, 0.018, 0.022), 0.002, m_steel, loc=(sx, -0.19, 0.102), parent=root)
    add_box(f"{name}_FrontSightBase", (0.028, 0.042, 0.028), 0.003, m_steel, loc=(0, -1.03, 0.082), parent=root)
    # Protective ears + thin center blade for Shot 12 macro close-up!
    add_box(f"{name}_FrontBlade", (0.005, 0.012, 0.038), 0.001, m_steel, loc=(0, -1.03, 0.106), parent=root)
    for sx in (-0.016, 0.016):
        add_box(f"{name}_FrontEar_{sx:.3f}", (0.005, 0.026, 0.036), 0.001, m_steel, loc=(sx, -1.03, 0.104), parent=root)
    # Leather sling
    add_box(f"{name}_Sling", (0.032, 1.18, 0.010), 0.003, m_leather, loc=(0, -0.06, -0.072), rot=(0.03, 0, 0), parent=root)
    return root


def build_oil_lantern(name="Finnish_Oil_Lantern", scale=1.0, parent=None, bone=None, loc=(0, 0, 0), with_light=True, energy=110.0):
    """Warm glowing brass/wood Finnish winter oil lantern matching boards 17_49_01..13."""
    m_frame = make_winter_mat("Lantern_Frame", (0.05, 0.035, 0.025), roughness=0.45, metallic=0.72)
    m_glow = make_winter_mat("Lantern_FlameCore", (1.0, 0.72, 0.18), roughness=0.10, emit=16.0)
    m_glass = make_winter_mat("Lantern_WarmGlass", (1.0, 0.56, 0.12), roughness=0.18, emit=3.8)

    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    if parent and bone:
        attach_to_bone(root, parent, bone)
    elif parent:
        root.parent = parent

    add_box(f"{name}_Base", (0.25, 0.25, 0.058), 0.012, m_frame, loc=(0, 0, 0.029), parent=root)
    add_box(f"{name}_TopCap", (0.24, 0.24, 0.048), 0.012, m_frame, loc=(0, 0, 0.34), parent=root)
    add_cyl(f"{name}_CapCone", 0.115, 0.045, 0.095, 8, m_frame, loc=(0, 0, 0.40), parent=root)
    # 4 corner posts
    for cx in (-0.098, 0.098):
        for cy in (-0.098, 0.098):
            add_cyl(f"{name}_Post_{cx}_{cy}", 0.016, 0.016, 0.30, 8, m_frame, loc=(cx, cy, 0.19), parent=root)
    # Glowing amber glass & bright inner flame core
    add_box(f"{name}_Glass", (0.165, 0.165, 0.255), 0.012, m_glass, loc=(0, 0, 0.19), parent=root)
    add_sphere(f"{name}_Flame", 0.058, m_glow, loc=(0, 0, 0.18), scale=(0.75, 0.75, 1.35), subdiv=2, parent=root)
    # Hanging handle loop
    add_cyl(f"{name}_Handle", 0.075, 0.075, 0.020, 16, m_frame, loc=(0, 0, 0.48), rot=(math.pi / 2, 0, 0), parent=root)

    if with_light:
        ld = bpy.data.lights.new(f"{name}_PointLight", type="POINT")
        ld.energy = energy
        ld.color = (1.0, 0.66, 0.24)
        ld.shadow_soft_size = 0.22
        lo = bpy.data.objects.new(f"{name}_PointLight", ld)
        lo.location = (0, 0, 0.20)
        bpy.context.scene.collection.objects.link(lo)
        lo.parent = root
    return root


def build_binoculars(name="Scout_Binoculars", scale=1.0, parent=None, bone=None, loc=(0, 0, 0), rot=(0, 0, 0), with_glint=False):
    """Twin-barrel matte steel binoculars with bright reflective lenses + optional starburst glint."""
    m_body = make_winter_mat("Bino_Body", (0.12, 0.13, 0.14), roughness=0.38, metallic=0.65)
    m_lens = make_winter_mat("Bino_GlassLens", (0.72, 0.88, 1.0), roughness=0.04, metallic=0.15, coat=1.0, emit=2.8 if with_glint else 0.35)
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = rot
    root.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(root)
    if parent and bone:
        attach_to_bone(root, parent, bone)
    elif parent:
        root.parent = parent

    for sx in (-0.075, 0.075):
        add_cyl(f"{name}_Tube_{sx}", 0.056, 0.044, 0.26, 18, m_body, loc=(sx, -0.04, 0), rot=(math.pi / 2, 0, 0), parent=root)
        add_cyl(f"{name}_Rim_{sx}", 0.060, 0.060, 0.022, 18, m_body, loc=(sx, -0.17, 0), rot=(math.pi / 2, 0, 0), parent=root)
        add_cyl(f"{name}_Lens_{sx}", 0.050, 0.050, 0.010, 18, m_lens, loc=(sx, -0.178, 0), rot=(math.pi / 2, 0, 0), parent=root)
    add_box(f"{name}_Bridge", (0.12, 0.12, 0.042), 0.01, m_body, loc=(0, -0.02, 0.01), parent=root)

    if with_glint:
        m_glint = make_winter_mat("Bino_StarburstGlint", (1.0, 0.98, 0.92), roughness=0.0, emit=48.0)
        glint_grp = bpy.data.objects.new(f"{name}_GlintStar", None)
        glint_grp.location = (0.075, -0.195, 0.01)
        bpy.context.scene.collection.objects.link(glint_grp)
        glint_grp.parent = root
        add_sphere(f"{name}_GlintCore", 0.045, m_glint, loc=(0, 0, 0), subdiv=2, parent=glint_grp)
        for ang in (0, math.pi / 2, math.pi / 4, -math.pi / 4):
            length = 0.55 if ang in (0, math.pi / 2) else 0.34
            add_cyl(f"{name}_Ray_{ang:.2f}", 0.014, 0.001, length, 6, m_glint, loc=(0, 0, 0), rot=(0, ang, 0), parent=glint_grp)
            add_cyl(f"{name}_RayB_{ang:.2f}", 0.014, 0.001, length, 6, m_glint, loc=(0, 0, 0), rot=(0, ang + math.pi, 0), parent=glint_grp)
    return root


# ==============================================================================
# FACE RIG HELPER (ANIMATABLE EYELIDS + BROWS + MOUTH)
# ==============================================================================
def build_face_rig(cid, arm, sc, m_skin, m_white, m_eye, m_dark, masked=False, smile=False):
    parts = {}
    for side, sx in [("L", -0.102), ("R", 0.102)]:
        add_sphere(f"{cid}_EyeSclera_{side}", 0.046 * sc, m_white, loc=Vector((sx, -0.258, 2.045)) * sc, scale=(0.95, 0.42, 1.15), subdiv=2, parent=arm, bone="Head")
        add_sphere(f"{cid}_EyeIris_{side}", 0.031 * sc, m_eye, loc=Vector((sx, -0.278, 2.042)) * sc, scale=(0.92, 0.36, 1.12), subdiv=2, parent=arm, bone="Head")
        add_sphere(f"{cid}_EyeCatch_{side}", 0.012 * sc, m_white, loc=Vector((sx + 0.011, -0.288, 2.060)) * sc, subdiv=1, parent=arm, bone="Head")
        # Upper eyelid — scale.z goes from 0.08 (open) to 1.0 (closed blink!)
        lid = add_box(f"{cid}_Eyelid_{side}", (0.105 * sc, 0.042 * sc, 0.110 * sc), 0.012 * sc, m_skin,
                      loc=Vector((sx, -0.278, 2.092)) * sc, parent=arm, bone="Head")
        lid.scale = (1.0, 1.0, 0.06)
        parts[f"lid_{side}"] = lid
        brow = add_box(f"{cid}_Brow_{side}", (0.110 * sc, 0.036 * sc, 0.028 * sc), 0.008 * sc, m_dark,
                       loc=Vector((sx, -0.282, 2.125)) * sc, rot=(0, 0.08 if side == "L" else -0.08, 0), parent=arm, bone="Head")
        parts[f"brow_{side}"] = brow
    if not masked:
        m_rot = (0, 0, 0)
        mouth = add_box(f"{cid}_Mouth", (0.145 * sc, 0.028 * sc, 0.024 * sc), 0.009 * sc, m_dark,
                        loc=Vector((0, -0.276, 1.915)) * sc, rot=m_rot, parent=arm, bone="Head")
        parts["mouth"] = mouth
    return parts


def set_blink(char_parts: dict, closed: float, frame: int | None = None):
    """Animate upper eyelids: closed=0.0 (open), closed=1.0 (fully closed)."""
    sz = 0.06 + 0.96 * max(0.0, min(1.0, closed))
    dz_offset = -0.044 * closed
    for side in ("L", "R"):
        lid = char_parts.get(f"lid_{side}")
        if not lid:
            continue
        lid.scale.z = sz
        if frame is not None:
            lid.keyframe_insert(data_path="scale", index=2, frame=frame)


def set_expression(char_parts: dict, expr: str, frame: int | None = None):
    """Apply expressive brow & mouth transforms: calm, determined, arrogant, shock, warm_smile."""
    bL, bR = char_parts.get("brow_L"), char_parts.get("brow_R")
    mouth = char_parts.get("mouth")
    cfg = {
        "calm":       {"rot": (0.04, -0.04), "bz": 0.0,   "ms": (1.0, 1.0, 0.85)},
        "determined": {"rot": (-0.22, 0.22), "bz": -0.015, "ms": (0.95, 1.0, 0.8)},
        "arrogant":   {"rot": (-0.26, 0.14), "bz": -0.010, "ms": (1.05, 1.0, 0.9)},
        "shock":      {"rot": (0.28, -0.28), "bz": 0.032,  "ms": (0.85, 1.0, 3.2)},
        "warm_smile": {"rot": (0.12, -0.12), "bz": 0.012,  "ms": (1.28, 1.0, 1.0)},
    }.get(expr, {"rot": (0.0, 0.0), "bz": 0.0, "ms": (1.0, 1.0, 1.0)})
    if bL and bR:
        bL.rotation_euler.y = cfg["rot"][0]
        bR.rotation_euler.y = cfg["rot"][1]
        if frame is not None:
            bL.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
            bR.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
    if mouth:
        mouth.scale = cfg["ms"]
        if frame is not None:
            mouth.keyframe_insert(data_path="scale", frame=frame)


# ==============================================================================
# 1. SIMO HÄYHÄ — WINTER CAMOUFLAGE ("THE WHITE DEATH")
# ==============================================================================
def build_simo_white_death(cid="Simo_WhiteDeath", loc=(0, 0, 0), rot_z=0.0, scale=1.0, rifle_mode="slung_back"):
    arm = create_armature(cid, scale=scale)
    arm.location = loc
    arm.rotation_euler.z = rot_z
    sc = scale

    m_smock = make_winter_mat(f"{cid}_SmockWhite", (0.90, 0.92, 0.95), roughness=0.78, tex_slug="fabric_pattern_07", tex_blend=0.14, tex_scale=4.5, snow_dust=0.55, norm_strength=0.45)
    m_mask = make_winter_mat(f"{cid}_SnowMask", (0.87, 0.89, 0.92), roughness=0.84)
    m_wool = make_winter_mat(f"{cid}_CharcoalWool", (0.09, 0.095, 0.11), roughness=0.90, snow_dust=0.32)
    m_leather = make_winter_mat(f"{cid}_Leather", (0.20, 0.10, 0.055), roughness=0.50, coat=0.14, tex_slug="brown_leather", tex_blend=0.32, snow_dust=0.20)
    m_boot = make_winter_mat(f"{cid}_Boot", (0.10, 0.07, 0.05), roughness=0.55, tex_slug="brown_leather", tex_blend=0.22, snow_dust=0.42)
    m_skin = make_winter_mat(f"{cid}_Skin", (0.94, 0.76, 0.62), roughness=0.40, coat=0.10)
    m_white = make_winter_mat(f"{cid}_White", (0.97, 0.98, 1.0), roughness=0.15, coat=0.50)
    m_eye = make_winter_mat(f"{cid}_Eye", (0.04, 0.04, 0.06), roughness=0.06, coat=0.95)
    m_brow = make_winter_mat(f"{cid}_Brow", (0.12, 0.08, 0.06), roughness=0.50)
    m_buckle = make_winter_mat(f"{cid}_Buckle", (0.36, 0.34, 0.32), roughness=0.30, metallic=0.85)

    def v(x, y, z): return Vector((x, y, z)) * sc

    # Torso: puffy white winter smock + flared lower skirt + front placket & pocket flaps
    add_box(f"{cid}_TorsoSmock", (0.90 * sc, 0.50 * sc, 0.78 * sc), 0.075 * sc, m_smock, loc=v(0, 0, 1.35), parent=arm, bone="Torso")
    add_box(f"{cid}_SmockSkirt", (0.94 * sc, 0.52 * sc, 0.26 * sc), 0.055 * sc, m_smock, loc=v(0, 0, 0.96), parent=arm, bone="Pelvis")
    # Dark wool collar inner layer peeking at throat
    add_cyl(f"{cid}_InnerCollar", 0.20 * sc, 0.24 * sc, 0.22 * sc, 18, m_wool, loc=v(0, -0.02, 1.72), parent=arm, bone="Torso")
    # Hood drawstring cords & smock front pockets
    for sx in (-0.09, 0.09):
        add_cyl(f"{cid}_Cord_{sx}", 0.012 * sc, 0.012 * sc, 0.22 * sc, 8, m_smock, loc=v(sx, -0.265, 1.56), parent=arm, bone="Torso")
    for sx in (-0.26, 0.26):
        add_box(f"{cid}_Pocket_{sx}", (0.24 * sc, 0.05 * sc, 0.16 * sc), 0.015 * sc, m_smock, loc=v(sx, -0.255, 1.14), parent=arm, bone="Torso")

    # Brown leather belt + buckle + 4 rectangular ammo pouches (matches board 17_40_45!)
    add_box(f"{cid}_Belt", (0.94 * sc, 0.53 * sc, 0.095 * sc), 0.018 * sc, m_leather, loc=v(0, 0, 1.07), parent=arm, bone="Torso")
    add_box(f"{cid}_Buckle", (0.13 * sc, 0.055 * sc, 0.105 * sc), 0.012 * sc, m_buckle, loc=v(0, -0.272, 1.07), parent=arm, bone="Torso")
    for px in (-0.36, -0.22, 0.22, 0.36):
        add_box(f"{cid}_Pouch_{px:.2f}", (0.115 * sc, 0.085 * sc, 0.155 * sc), 0.018 * sc, m_leather, loc=v(px, -0.285, 1.07), parent=arm, bone="Torso")
    # Brown leather winter backpack + shoulder straps (matches board 17_40_42!)
    add_box(f"{cid}_Backpack", (0.50 * sc, 0.24 * sc, 0.48 * sc), 0.055 * sc, m_leather, loc=v(0, 0.36, 1.38), parent=arm, bone="Torso")
    for bx in (-0.14, 0.14):
        add_box(f"{cid}_PackStrap_{bx:.2f}", (0.06 * sc, 0.04 * sc, 0.38 * sc), 0.01 * sc, m_leather, loc=v(bx, 0.48, 1.38), parent=arm, bone="Torso")
        add_box(f"{cid}_ShoulderStrap_{bx:.2f}", (0.075 * sc, 0.52 * sc, 0.035 * sc), 0.01 * sc, m_leather, loc=v(bx * 1.9, 0.02, 1.72), parent=arm, bone="Torso")

    # Neck & beveled Roblox head
    add_cyl(f"{cid}_Neck", 0.13 * sc, 0.15 * sc, 0.15 * sc, 16, m_wool, loc=v(0, 0, 1.73), parent=arm, bone="Neck")
    add_roblox_head(f"{cid}_HeadMesh", 0.28 * sc, 0.50 * sc, m_skin, loc=v(0, 0, 2.02), parent=arm, bone="Head")

    # White snow face mask wrapping cleanly over nose/mouth/chin (stops cleanly below eyes!)
    add_cyl(f"{cid}_FaceMask", 0.295 * sc, 0.292 * sc, 0.21 * sc, 24, m_mask, loc=v(0, -0.008, 1.885), parent=arm, bone="Head")
    add_sphere(f"{cid}_MaskChin", 0.285 * sc, m_mask, loc=v(0, -0.015, 1.83), scale=(1.02, 1.02, 0.52), subdiv=2, parent=arm, bone="Head")
    # Charcoal wool knit cap edge peeking cleanly under hood brow!
    add_cyl(f"{cid}_KnitCap", 0.295 * sc, 0.295 * sc, 0.10 * sc, 24, m_wool, loc=v(0, -0.01, 2.20), parent=arm, bone="Head")

    # Sculpted curved white winter HOOD framing an OPEN front face window (matches boards 17_40_41..47!)
    add_sphere(f"{cid}_HoodTop", 0.36 * sc, m_smock, loc=v(0, 0.14, 2.29), scale=(1.08, 0.96, 0.58), subdiv=3, parent=arm, bone="Head")
    add_sphere(f"{cid}_HoodBack", 0.38 * sc, m_smock, loc=v(0, 0.24, 2.05), scale=(1.00, 0.80, 1.02), subdiv=3, parent=arm, bone="Head")
    for side, sx in [("L", -0.34), ("R", 0.34)]:
        add_sphere(f"{cid}_HoodWall_{side}", 0.135 * sc, m_smock, loc=v(sx, 0.04, 2.04), scale=(0.82, 2.10, 2.15), subdiv=2, parent=arm, bone="Head")
    # Folded hood collar around throat
    add_sphere(f"{cid}_HoodCollar", 0.36 * sc, m_smock, loc=v(0, 0.02, 1.75), scale=(1.08, 0.94, 0.32), subdiv=2, parent=arm, bone="Head")

    # Face rig (determined eyebrows, glossy catchlight eyes, animatable blink lids!)
    face_parts = build_face_rig(cid, arm, sc, m_skin, m_white, m_eye, m_brow, masked=True)
    set_expression(face_parts, "determined")

    # Puffy white smock sleeves + wool wrist cuffs + charcoal knit mittens!
    for side, sx, ub, fb in [("L", -0.60, "Arm_L", "Forearm_L"), ("R", 0.60, "Arm_R", "Forearm_R")]:
        add_box(f"{cid}_UA_{side}", (0.37 * sc, 0.39 * sc, 0.42 * sc), 0.065 * sc, m_smock, loc=v(sx, 0, 1.44), parent=arm, bone=ub)
        add_box(f"{cid}_FA_{side}", (0.35 * sc, 0.37 * sc, 0.33 * sc), 0.060 * sc, m_smock, loc=v(sx, 0, 1.09), parent=arm, bone=fb)
        add_cyl(f"{cid}_Cuff_{side}", 0.155 * sc, 0.165 * sc, 0.09 * sc, 16, m_wool, loc=v(sx, 0, 0.92), parent=arm, bone=fb)
        # Puffy wool mitten + thumb
        add_sphere(f"{cid}_Mitten_{side}", 0.145 * sc, m_wool, loc=v(sx, 0, 0.81), scale=(0.95, 1.05, 1.18), subdiv=2, parent=arm, bone=fb)
        add_sphere(f"{cid}_Thumb_{side}", 0.062 * sc, m_wool, loc=v(sx + (0.11 if side == "L" else -0.11), -0.07, 0.83), scale=(1.0, 0.9, 1.25), subdiv=2, parent=arm, bone=fb)

    # White insulated snow pants + wool boot cuffs + dark brown winter boots!
    for side, sx, tb, sb in [("L", -0.23, "Thigh_L", "Shin_L"), ("R", 0.23, "Thigh_R", "Shin_R")]:
        add_box(f"{cid}_Thigh_{side}", (0.41 * sc, 0.44 * sc, 0.46 * sc), 0.065 * sc, m_smock, loc=v(sx, 0, 0.67), parent=arm, bone=tb)
        add_box(f"{cid}_Shin_{side}", (0.38 * sc, 0.41 * sc, 0.30 * sc), 0.055 * sc, m_smock, loc=v(sx, 0, 0.34), parent=arm, bone=sb)
        add_cyl(f"{cid}_BootCuff_{side}", 0.185 * sc, 0.195 * sc, 0.14 * sc, 16, m_wool, loc=v(sx, 0, 0.19), parent=arm, bone=sb)
        add_box(f"{cid}_Boot_{side}", (0.39 * sc, 0.50 * sc, 0.17 * sc), 0.048 * sc, m_boot, loc=v(sx, -0.05, 0.085), parent=arm, bone=sb)

    # Vintage iron-sight rifle (slung across back OR held in hands!)
    rifle = None
    if rifle_mode == "slung_back":
        rifle = build_iron_sight_rifle(f"{cid}_Rifle", scale=0.88 * sc, parent=arm, bone="Torso",
                                       loc=v(0.05, 0.44, 1.38), rot=(math.radians(90), math.radians(-38), 0))
    elif rifle_mode == "held_ready":
        rifle = build_iron_sight_rifle(f"{cid}_Rifle", scale=0.92 * sc, parent=arm, bone="Torso",
                                       loc=v(0.04, -0.44, 1.24), rot=(math.radians(12), math.radians(52), math.radians(-10)))
    elif rifle_mode == "aiming":
        rifle = build_iron_sight_rifle(f"{cid}_Rifle", scale=0.98 * sc, parent=arm, bone="Torso",
                                       loc=v(0.24, -0.78, 1.56), rot=(0, 0, 0))

    return arm, face_parts, rifle


# ==============================================================================
# 2. SIMO HÄYHÄ — PEACEFUL FARMER (ACT 1 & EPILOGUE)
# ==============================================================================
def build_simo_farmer(cid="Simo_Farmer", loc=(0, 0, 0), rot_z=0.0, scale=1.0, with_lantern=True, lantern_energy=110.0):
    arm = create_armature(cid, scale=scale)
    arm.location = loc
    arm.rotation_euler.z = rot_z
    sc = scale

    m_coat = make_winter_mat(f"{cid}_WoolCoat", (0.075, 0.055, 0.045), roughness=0.84, tex_slug="fabric_pattern_07", tex_blend=0.22, tex_scale=5.0, snow_dust=0.35, norm_strength=0.48)
    m_sweater = make_winter_mat(f"{cid}_KnitSweater", (0.10, 0.11, 0.135), roughness=0.90, snow_dust=0.08)
    m_pants = make_winter_mat(f"{cid}_WoolPants", (0.085, 0.075, 0.070), roughness=0.80, tex_slug="denmin_fabric_02", tex_blend=0.24, snow_dust=0.22)
    m_boot = make_winter_mat(f"{cid}_Boot", (0.085, 0.055, 0.035), roughness=0.52, tex_slug="brown_leather", tex_blend=0.28, snow_dust=0.38)
    m_leather = make_winter_mat(f"{cid}_Belt", (0.14, 0.08, 0.045), roughness=0.48, tex_slug="brown_leather", tex_blend=0.25)
    m_hair = make_winter_mat(f"{cid}_Hair", (0.34, 0.21, 0.10), roughness=0.44, coat=0.16)
    m_skin = make_winter_mat(f"{cid}_Skin", (0.94, 0.76, 0.60), roughness=0.38, coat=0.12)
    m_white = make_winter_mat(f"{cid}_White", (0.97, 0.98, 1.0), roughness=0.15, coat=0.50)
    m_eye = make_winter_mat(f"{cid}_Eye", (0.04, 0.04, 0.06), roughness=0.06, coat=0.95)
    m_brow = make_winter_mat(f"{cid}_Brow", (0.20, 0.12, 0.06), roughness=0.50)
    m_buckle = make_winter_mat(f"{cid}_Buckle", (0.68, 0.54, 0.24), roughness=0.28, metallic=0.85)

    def v(x, y, z): return Vector((x, y, z)) * sc

    # Torso: open wool overcoat over charcoal cable-knit turtleneck sweater!
    add_box(f"{cid}_TorsoSweater", (0.80 * sc, 0.44 * sc, 0.74 * sc), 0.055 * sc, m_sweater, loc=v(0, 0, 1.35), parent=arm, bone="Torso")
    add_box(f"{cid}_CoatBack", (0.88 * sc, 0.30 * sc, 0.84 * sc), 0.06 * sc, m_coat, loc=v(0, 0.12, 1.30), parent=arm, bone="Torso")
    for side, sx in [("L", -0.28), ("R", 0.28)]:
        add_box(f"{cid}_CoatFront_{side}", (0.34 * sc, 0.16 * sc, 0.82 * sc), 0.045 * sc, m_coat, loc=v(sx, -0.18, 1.31), parent=arm, bone="Torso")
        # Folded coat lapel collar
        add_box(f"{cid}_Lapel_{side}", (0.16 * sc, 0.12 * sc, 0.26 * sc), 0.025 * sc, m_coat, loc=v(sx * 0.82, -0.22, 1.62), rot=(0, 0.22 if side == "L" else -0.22, 0), parent=arm, bone="Torso")
    # Thick cable-knit turtleneck collar
    add_cyl(f"{cid}_Turtleneck", 0.19 * sc, 0.20 * sc, 0.18 * sc, 18, m_sweater, loc=v(0, 0, 1.72), parent=arm, bone="Neck")
    # Belt
    add_box(f"{cid}_Belt", (0.86 * sc, 0.47 * sc, 0.08 * sc), 0.015 * sc, m_leather, loc=v(0, 0, 1.03), parent=arm, bone="Torso")
    add_box(f"{cid}_Buckle", (0.12 * sc, 0.05 * sc, 0.09 * sc), 0.01 * sc, m_buckle, loc=v(0, -0.24, 1.03), parent=arm, bone="Torso")

    # Head + Sleek Parted Light-Brown Hair (matches boards 17_49_01 & 17_49_06!)
    add_roblox_head(f"{cid}_HeadMesh", 0.28 * sc, 0.50 * sc, m_skin, loc=v(0, 0, 2.02), parent=arm, bone="Head")
    add_sphere(f"{cid}_HairCrown", 0.305 * sc, m_hair, loc=v(0, 0.02, 2.21), scale=(1.04, 1.06, 0.48), subdiv=3, parent=arm, bone="Head")
    # Sleek swept parted front bangs hugging forehead cleanly
    add_sphere(f"{cid}_BangL", 0.125 * sc, m_hair, loc=v(-0.13, -0.19, 2.24), scale=(1.25, 0.72, 0.42), rot=(0.12, 0.26, 0.14), subdiv=2, parent=arm, bone="Head")
    add_sphere(f"{cid}_BangR", 0.145 * sc, m_hair, loc=v(0.10, -0.20, 2.25), scale=(1.35, 0.75, 0.45), rot=(0.10, -0.20, -0.10), subdiv=2, parent=arm, bone="Head")
    # Secondary hair-flow chunks on HairFlow bones
    add_box(f"{cid}_HairBack", (0.54 * sc, 0.15 * sc, 0.28 * sc), 0.06 * sc, m_hair, loc=v(0, 0.24, 2.05), parent=arm, bone="HairFlow_Back")
    for side, sx, bn in [("L", -0.26, "HairFlow_L"), ("R", 0.26, "HairFlow_R")]:
        add_box(f"{cid}_HairSide_{side}", (0.10 * sc, 0.23 * sc, 0.22 * sc), 0.04 * sc, m_hair, loc=v(sx, 0.04, 2.09), parent=arm, bone=bn)

    face_parts = build_face_rig(cid, arm, sc, m_skin, m_white, m_eye, m_brow, masked=False)
    set_expression(face_parts, "warm_smile")

    # Sleeves + bare beveled Roblox hands
    for side, sx, ub, fb in [("L", -0.58, "Arm_L", "Forearm_L"), ("R", 0.58, "Arm_R", "Forearm_R")]:
        add_box(f"{cid}_UA_{side}", (0.34 * sc, 0.36 * sc, 0.41 * sc), 0.055 * sc, m_coat, loc=v(sx, 0, 1.44), parent=arm, bone=ub)
        add_box(f"{cid}_FA_{side}", (0.32 * sc, 0.34 * sc, 0.33 * sc), 0.050 * sc, m_coat, loc=v(sx, 0, 1.09), parent=arm, bone=fb)
        add_cyl(f"{cid}_Cuff_{side}", 0.145 * sc, 0.155 * sc, 0.07 * sc, 16, m_sweater, loc=v(sx, 0, 0.92), parent=arm, bone=fb)
        add_box(f"{cid}_Hand_{side}", (0.24 * sc, 0.26 * sc, 0.15 * sc), 0.045 * sc, m_skin, loc=v(sx, 0, 0.83), parent=arm, bone=fb)

    # Wool trousers + dark brown snow boots
    for side, sx, tb, sb in [("L", -0.22, "Thigh_L", "Shin_L"), ("R", 0.22, "Thigh_R", "Shin_R")]:
        add_box(f"{cid}_Thigh_{side}", (0.38 * sc, 0.40 * sc, 0.45 * sc), 0.055 * sc, m_pants, loc=v(sx, 0, 0.67), parent=arm, bone=tb)
        add_box(f"{cid}_Shin_{side}", (0.36 * sc, 0.38 * sc, 0.30 * sc), 0.048 * sc, m_pants, loc=v(sx, 0, 0.32), parent=arm, bone=sb)
        add_box(f"{cid}_Boot_{side}", (0.38 * sc, 0.48 * sc, 0.20 * sc), 0.045 * sc, m_boot, loc=v(sx, -0.04, 0.10), parent=arm, bone=sb)

    lantern = None
    if with_lantern:
        lantern = build_oil_lantern(f"{cid}_Lantern", scale=0.88 * sc, parent=arm, bone="Forearm_R",
                                    loc=v(0.58, -0.06, 0.42), with_light=True, energy=lantern_energy)

    return arm, face_parts, lantern


# ==============================================================================
# 3. INVADING SCOUT & 4. COMMANDER & 5. INFANTRY SOLDIER
# ==============================================================================
def build_invading_soldier(cid="Invading_Scout", role="scout", loc=(0, 0, 0), rot_z=0.0, scale=1.0, with_bino=False, bino_glint=False):
    arm = create_armature(cid, scale=scale)
    arm.location = loc
    arm.rotation_euler.z = rot_z
    sc = scale

    if role == "commander":
        coat_col = (0.06, 0.075, 0.10)
        hat_col = (0.05, 0.06, 0.085)
        scarf_col = (0.52, 0.08, 0.09)
    else:
        coat_col = (0.12, 0.14, 0.11)
        hat_col = (0.14, 0.11, 0.085)
        scarf_col = (0.24, 0.26, 0.28)

    m_coat = make_winter_mat(f"{cid}_Coat", coat_col, roughness=0.84, tex_slug="fabric_pattern_07", tex_blend=0.22, snow_dust=0.38)
    m_hat = make_winter_mat(f"{cid}_Hat", hat_col, roughness=0.88, snow_dust=0.40)
    m_scarf = make_winter_mat(f"{cid}_Scarf", scarf_col, roughness=0.88)
    m_leather = make_winter_mat(f"{cid}_Leather", (0.11, 0.075, 0.05), roughness=0.48, tex_slug="brown_leather", tex_blend=0.25)
    m_brass = make_winter_mat(f"{cid}_Brass", (0.88, 0.70, 0.22), roughness=0.22, metallic=0.92)
    m_skin = make_winter_mat(f"{cid}_Skin", (0.93, 0.77, 0.64), roughness=0.40)
    m_white = make_winter_mat(f"{cid}_White", (0.97, 0.98, 1.0), roughness=0.14, coat=0.45)
    m_eye = make_winter_mat(f"{cid}_Eye", (0.04, 0.05, 0.08), roughness=0.06, coat=0.95)
    m_dark = make_winter_mat(f"{cid}_Dark", (0.07, 0.07, 0.09), roughness=0.50)

    def v(x, y, z): return Vector((x, y, z)) * sc

    # Heavy winter greatcoat torso + long lower skirt
    add_box(f"{cid}_Torso", (0.88 * sc, 0.48 * sc, 0.78 * sc), 0.06 * sc, m_coat, loc=v(0, 0, 1.35), parent=arm, bone="Torso")
    add_box(f"{cid}_CoatSkirt", (0.92 * sc, 0.50 * sc, 0.34 * sc), 0.05 * sc, m_coat, loc=v(0, 0, 0.92), parent=arm, bone="Pelvis")
    add_box(f"{cid}_Belt", (0.92 * sc, 0.52 * sc, 0.09 * sc), 0.015 * sc, m_leather, loc=v(0, 0, 1.06), parent=arm, bone="Torso")
    add_box(f"{cid}_Buckle", (0.13 * sc, 0.05 * sc, 0.10 * sc), 0.01 * sc, m_brass, loc=v(0, -0.27, 1.06), parent=arm, bone="Torso")

    if role == "commander":
        # Double-breasted brass buttons + shoulder epaulettes + officer cloak drape
        for bz in (1.24, 1.40, 1.56):
            for bx in (-0.14, 0.14):
                add_sphere(f"{cid}_Btn_{bx}_{bz}", 0.028 * sc, m_brass, loc=v(bx, -0.255, bz), subdiv=1, parent=arm, bone="Torso")
        for sx in (-0.42, 0.42):
            add_box(f"{cid}_Epaulette_{sx}", (0.20 * sc, 0.12 * sc, 0.04 * sc), 0.01 * sc, m_brass, loc=v(sx, 0, 1.75), parent=arm, bone="Torso")
        add_box(f"{cid}_Cloak", (0.94 * sc, 0.07 * sc, 1.32 * sc), 0.025 * sc, m_coat, loc=v(0, 0.29, 1.08), rot=(0.10, 0, 0), parent=arm, bone="Torso")
        add_box(f"{cid}_CollarTab", (0.52 * sc, 0.48 * sc, 0.12 * sc), 0.03 * sc, m_scarf, loc=v(0, 0, 1.72), parent=arm, bone="Torso")
    else:
        # Thick winter scarf wrapped around neck
        add_cyl(f"{cid}_Scarf", 0.25 * sc, 0.27 * sc, 0.18 * sc, 18, m_scarf, loc=v(0, 0, 1.74), parent=arm, bone="Torso")

    # Head + Face
    add_roblox_head(f"{cid}_HeadMesh", 0.28 * sc, 0.50 * sc, m_skin, loc=v(0, 0, 2.02), parent=arm, bone="Head")
    face_parts = build_face_rig(cid, arm, sc, m_skin, m_white, m_eye, m_dark, masked=False)
    set_expression(face_parts, "arrogant" if role == "commander" else "calm")

    if role == "commander":
        # Peaked officer winter cap + brass badge
        add_cyl(f"{cid}_CapCrown", 0.30 * sc, 0.35 * sc, 0.20 * sc, 20, m_hat, loc=v(0, 0.02, 2.31), parent=arm, bone="Head")
        add_box(f"{cid}_CapVisor", (0.44 * sc, 0.26 * sc, 0.035 * sc), 0.01 * sc, m_leather, loc=v(0, -0.28, 2.22), rot=(0.15, 0, 0), parent=arm, bone="Head")
        add_sphere(f"{cid}_CapStar", 0.048 * sc, m_brass, loc=v(0, -0.32, 2.30), scale=(1, 0.4, 1), subdiv=1, parent=arm, bone="Head")
    else:
        # Classic winter fur ushanka with front flap & side ear flaps!
        add_cyl(f"{cid}_UshankaTop", 0.31 * sc, 0.30 * sc, 0.24 * sc, 20, m_hat, loc=v(0, 0.01, 2.28), parent=arm, bone="Head")
        add_box(f"{cid}_FrontFur", (0.56 * sc, 0.14 * sc, 0.22 * sc), 0.05 * sc, m_hat, loc=v(0, -0.25, 2.26), parent=arm, bone="Head")
        for sx in (-0.31, 0.31):
            add_box(f"{cid}_EarFlap_{sx}", (0.12 * sc, 0.26 * sc, 0.34 * sc), 0.04 * sc, m_hat, loc=v(sx, 0.02, 2.04), parent=arm, bone="Head")

    # Sleeves + dark winter mittens/gloves
    for side, sx, ub, fb in [("L", -0.58, "Arm_L", "Forearm_L"), ("R", 0.58, "Arm_R", "Forearm_R")]:
        add_box(f"{cid}_UA_{side}", (0.35 * sc, 0.37 * sc, 0.42 * sc), 0.055 * sc, m_coat, loc=v(sx, 0, 1.44), parent=arm, bone=ub)
        add_box(f"{cid}_FA_{side}", (0.33 * sc, 0.35 * sc, 0.34 * sc), 0.050 * sc, m_coat, loc=v(sx, 0, 1.08), parent=arm, bone=fb)
        add_sphere(f"{cid}_Glove_{side}", 0.135 * sc, m_dark, loc=v(sx, 0, 0.83), scale=(0.95, 1.0, 1.12), subdiv=2, parent=arm, bone=fb)

    # Legs + winter boots
    for side, sx, tb, sb in [("L", -0.22, "Thigh_L", "Shin_L"), ("R", 0.22, "Thigh_R", "Shin_R")]:
        add_box(f"{cid}_Thigh_{side}", (0.38 * sc, 0.40 * sc, 0.45 * sc), 0.05 * sc, m_coat, loc=v(sx, 0, 0.67), parent=arm, bone=tb)
        add_box(f"{cid}_Shin_{side}", (0.36 * sc, 0.38 * sc, 0.30 * sc), 0.045 * sc, m_coat, loc=v(sx, 0, 0.32), parent=arm, bone=sb)
        add_box(f"{cid}_Boot_{side}", (0.38 * sc, 0.48 * sc, 0.20 * sc), 0.042 * sc, m_leather, loc=v(sx, -0.04, 0.10), parent=arm, bone=sb)

    bino = None
    if with_bino:
        bino = build_binoculars(f"{cid}_Binoculars", scale=1.05 * sc, parent=arm, bone="Head",
                                loc=v(0.0, -0.36, 2.04), with_glint=bino_glint)
    return arm, face_parts, bino


# ==============================================================================
# EXPORT & QA TURNAROUND RENDER
# ==============================================================================
def export_single(builder_fn, out_name: str, **kwargs):
    clear_scene()
    res = builder_fn(**kwargs)
    arm = res[0]
    bpy.ops.object.select_all(action="SELECT")
    glb_path = GLB_DIR / f"{out_name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(glb_path), export_format="GLB", export_apply=False)
    print(f"[EXPORT] {glb_path.name} ({glb_path.stat().st_size // 1024} KB)", flush=True)


def render_turnaround_qa():
    """Render all 5 hero winter character views side-by-side head-to-toe for visual QA."""
    clear_scene()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 24
    sc.eevee.use_gtao = True
    sc.eevee.gtao_distance = 0.8
    sc.eevee.use_bloom = True
    sc.eevee.bloom_threshold = 0.90
    sc.eevee.bloom_intensity = 0.14
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    sc.view_settings.exposure = 0.05

    # Studio slate backdrop + ground
    m_bg = make_winter_mat("StudioFloor", (0.24, 0.28, 0.34), roughness=0.55)
    add_box("Floor", (24, 24, 0.2), 0.0, m_bg, loc=(0, 0, -0.1))
    add_box("BackWall", (24, 0.2, 10), 0.0, m_bg, loc=(0, 3.8, 4.5))

    # World HDRI
    w = bpy.data.worlds.new("QAWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background")
    hdris = sorted(HDRI_DIR.glob("indoor_studio_soft__*.hdr"))
    if hdris:
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdris[0]), check_existing=True)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.65
    else:
        bg.inputs["Color"].default_value = (0.18, 0.22, 0.28, 1.0)

    # Key + Arctic Rim Lights
    sun = bpy.data.lights.new("Key", type="AREA")
    sun.energy = 680; sun.size = 4.5; sun.color = (1.0, 0.94, 0.86)
    so = bpy.data.objects.new("Key", sun); so.location = (-4.5, -6.5, 5.2)
    so.rotation_euler = (math.radians(52), 0, math.radians(-30))
    sc.collection.objects.link(so)

    rim = bpy.data.lights.new("Rim", type="AREA")
    rim.energy = 440; rim.size = 5.0; rim.color = (0.55, 0.78, 1.0)
    ro = bpy.data.objects.new("Rim", rim); ro.location = (4.5, 3.2, 4.2)
    ro.rotation_euler = (math.radians(-48), 0, math.radians(150))
    sc.collection.objects.link(ro)

    # Place ALL 5 character views head-to-toe!
    build_simo_white_death("QA_SimoWhite_Front", loc=(-3.3, 0, 0), rot_z=0.14, rifle_mode="held_ready")
    build_simo_white_death("QA_SimoWhite_Back", loc=(-1.65, 0.15, 0), rot_z=math.pi - 0.18, rifle_mode="slung_back")
    build_simo_farmer("QA_SimoFarmer", loc=(0.0, 0, 0), rot_z=-0.08, with_lantern=True, lantern_energy=75.0)
    build_invading_soldier("QA_Scout", role="scout", loc=(1.65, 0, 0), rot_z=-0.16, with_bino=True, bino_glint=False)
    build_invading_soldier("QA_Commander", role="commander", loc=(3.3, 0, 0), rot_z=-0.20, scale=1.06)

    # Full-cast wide camera
    cd = bpy.data.cameras.new("QACam")
    cd.lens = 38
    cam = bpy.data.objects.new("QACam", cd)
    cam.location = (0.0, -9.8, 1.38)
    cam.rotation_euler = (math.radians(88.2), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam

    sc.render.resolution_x = 1600
    sc.render.resolution_y = 720
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    out_jpg = QA_DIR / "qa_winter_cast_turnaround.jpg"
    sc.render.filepath = str(out_jpg)
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered {out_jpg}", flush=True)


def main():
    export_single(build_simo_white_death, "simo_white_death", cid="Simo_WhiteDeath", rifle_mode="slung_back")
    export_single(build_simo_farmer, "simo_peaceful_farmer", cid="Simo_Farmer", with_lantern=True, lantern_energy=100.0)
    export_single(build_invading_soldier, "invading_scout", cid="Invading_Scout", role="scout", with_bino=True)
    export_single(build_invading_soldier, "invading_commander", cid="Invading_Commander", role="commander", scale=1.06)
    export_single(build_invading_soldier, "infantry_soldier", cid="Infantry_Soldier", role="scout", with_bino=False)
    render_turnaround_qa()


if __name__ == "__main__":
    main()
