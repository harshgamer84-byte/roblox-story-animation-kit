#!/usr/bin/env python3
"""
v5.2 Expressive Cinema Winter War Character & Hero Prop Factory (Blender 4.x)
-----------------------------------------------------------------------------
Upgraded for maximum Pixar / viral-Roblox-cinema appeal, unmistakable silhouette
& color differentiation, and rich multi-shape facial expressions:

  1. simo_white_death     - Draped peaked matte-white cloth snow hood (board-accurate),
                            charcoal knit cap & inner scarf, snow face-mask, intense
                            piercing Arctic-blue eyes with double catchlights & angled
                            chestnut brows, brown knee patch, leather belt + flap pouches,
                            vintage walnut bolt-action IRON-SIGHT rifle (STRICTLY NO SCOPE).
  2. simo_peaceful_farmer - Warm honey-peach complexion + subtle rosy winter cheeks,
                            lush multi-lock parted golden-chestnut UGC hair (HairFlow),
                            genuine curved upward Roblox smile, 3D braided cable-knit
                            turtleneck sweater, tailored dark-espresso wool coat with
                            stitched lapels, classic C-grip hands, glowing brass oil lantern.
  3. invading_scout       - Distinct slimmer/shorter rookie silhouette (0.94x), frost-nipped
                            rosy cheeks, big warm amber-hazel eyes, oversized fluffy fur
                            ushanka with bouncy floppy ear-flaps (HairFlow_L/R), crimson
                            & cream striped knit scarf with hanging tail, olive quilted coat,
                            twin-barrel binoculars, comic sweat-drop & full O_shock / shiver rig.
  4. invading_commander   - Tall broad imposing officer silhouette (1.09x), weathered skin,
                            sculpted thick handlebar mustache, bushy salt-and-pepper brows,
                            peaked navy cap with crimson band + gold chin-cord + star,
                            crimson stand-collar, gold epaulettes, diagonal Sam Browne belt,
                            chest medals, flowing cape, smug_sneer + angry_shout lip-sync rig.
  5. infantry_soldier     - Distinct domed steel-olive winter helmet + diagonal rolled wool
                            bedroll strap + rugged field greatcoat for army columns.

Multi-shape expressive face rig (6 sculpted mouth states + upper/lower eyelids +
eye-look + pupil scale + brow height/tilt + cheek blush + comic sweat-drop).

Usage:
  DISPLAY=:99 LP_NUM_THREADS=2 MESA_GL_VERSION_OVERRIDE=4.5 blender -b --python build_winter_cast.py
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
                    tex_slug=None, tex_blend=0.22, tex_scale=3.2, snow_dust=0.0,
                    norm_strength=0.42, sss=0.0):
    """PBR material with optional Poly Haven texture, subtle subsurface warmth, & top snow-dusting."""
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
    if sss > 0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.03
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

    if snow_dust > 0.0:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 14.0
        noise.inputs["Detail"].default_value = 2.0
        nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])
        m_add = nt.nodes.new("ShaderNodeMath")
        m_add.operation = "MULTIPLY"
        nt.links.new(sep.outputs["Z"], m_add.inputs[0])
        nt.links.new(noise.outputs["Fac"], m_add.inputs[1])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = max(0.05, 0.54 - snow_dust * 0.45)
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].position = min(0.95, 0.80 - snow_dust * 0.28)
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

    if roughness >= 0.72 and metallic < 0.1 and not tex_slug:
        tc_w = nt.nodes.new("ShaderNodeTexCoord")
        n_w = nt.nodes.new("ShaderNodeTexNoise")
        n_w.inputs["Scale"].default_value = 68.0
        n_w.inputs["Detail"].default_value = 2.0
        n_w.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc_w.outputs["Object"], n_w.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.20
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


def add_empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, bone=None):
    obj = bpy.data.objects.new(name, None)
    obj.location = loc
    obj.rotation_euler = rot
    bpy.context.scene.collection.objects.link(obj)
    if parent and bone:
        attach_to_bone(obj, parent, bone)
    elif parent:
        obj.parent = parent
    return obj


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


def add_arc_mesh(name, pts, radius, mat, loc=(0, 0, 0), rot=(0, 0, 0), segs=10, parent=None, bone=None):
    """Build a smooth rounded 3D tube along a list of 3D control points (great for curved smiles & mustaches!)."""
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            tang = (Vector(pts[1]) - p).normalized()
        elif i == len(pts) - 1:
            tang = (p - Vector(pts[i - 1])).normalized()
        else:
            tang = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((0, 1, 0))
        u_ax = tang.cross(up).normalized()
        v_ax = tang.cross(u_ax).normalized()
        # Subtle taper at ends for Pixar-like crispness
        t_frac = i / max(1, len(pts) - 1)
        end_taper = 0.62 + 0.38 * math.sin(math.pi * t_frac)
        r = radius * end_taper
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            v_pos = p + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * r
            ring.append(bm.verts.new(v_pos))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    # End caps
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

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


def add_roblox_head(name, radius, height, mat, loc=(0, 0, 0), parent=None, bone=None):
    """Appealing iconic rounded-cylinder Roblox head with soft generous top/bottom bevels."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=36, radius1=radius, radius2=radius, depth=height)
    bmesh.ops.bevel(
        bm,
        geom=[e for e in bm.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 0.01],
        offset=radius * 0.40,
        segments=6,
        affect="EDGES",
        clamp_overlap=True,
    )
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


def create_armature(cid: str, scale: float = 1.0, shoulder_w: float = 0.58):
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
    add_b("HairFlow_L", (-0.24, 0.04, 2.08), (-0.34, 0.08, 1.80), "Head")
    add_b("HairFlow_R", (0.24, 0.04, 2.08), (0.34, 0.08, 1.80), "Head")
    add_b("Arm_L", (-shoulder_w, 0, 1.60), (-shoulder_w, 0, 1.24), "Torso")
    add_b("Forearm_L", (-shoulder_w, 0, 1.24), (-shoulder_w, 0, 0.88), "Arm_L")
    add_b("Arm_R", (shoulder_w, 0, 1.60), (shoulder_w, 0, 1.24), "Torso")
    add_b("Forearm_R", (shoulder_w, 0, 1.24), (shoulder_w, 0, 0.88), "Arm_R")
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
    """Vintage Finnish M/28-30 walnut & blued-steel bolt-action rifle — STRICTLY NO SCOPE!"""
    m_wood = make_winter_mat("Rifle_WalnutWood", (0.36, 0.17, 0.07), roughness=0.42, coat=0.20, tex_slug="wood_planks", tex_blend=0.30, tex_scale=4.0, snow_dust=0.22)
    m_steel = make_winter_mat("Rifle_BluedSteel", (0.10, 0.11, 0.14), roughness=0.28, metallic=0.88, tex_slug="metal_plate", tex_blend=0.18, snow_dust=0.28)
    m_leather = make_winter_mat("Rifle_Sling", (0.26, 0.14, 0.07), roughness=0.62, tex_slug="brown_leather", tex_blend=0.28)

    root = add_empty(name, loc=loc, rot=rot, parent=parent, bone=bone)
    root.scale = (scale, scale, scale)

    add_box(f"{name}_Butt", (0.068, 0.44, 0.145), 0.014, m_wood, loc=(0, 0.48, -0.055), rot=(0.14, 0, 0), parent=root)
    add_box(f"{name}_ButtPlate", (0.070, 0.022, 0.148), 0.005, m_steel, loc=(0, 0.70, -0.085), rot=(0.14, 0, 0), parent=root)
    add_box(f"{name}_Wrist", (0.064, 0.18, 0.088), 0.014, m_wood, loc=(0, 0.21, -0.015), rot=(0.10, 0, 0), parent=root)
    add_box(f"{name}_Forend", (0.072, 0.86, 0.082), 0.014, m_wood, loc=(0, -0.26, 0.008), parent=root)
    add_box(f"{name}_UpperHandguard", (0.060, 0.52, 0.042), 0.010, m_wood, loc=(0, -0.34, 0.052), parent=root)
    add_cyl(f"{name}_Receiver", 0.028, 0.028, 0.28, 16, m_steel, loc=(0, 0.02, 0.055), rot=(math.pi / 2, 0, 0), parent=root)
    add_cyl(f"{name}_Barrel", 0.020, 0.016, 1.05, 16, m_steel, loc=(0, -0.58, 0.058), rot=(math.pi / 2, 0, 0), parent=root)
    add_cyl(f"{name}_Rod", 0.006, 0.006, 0.56, 8, m_steel, loc=(0, -0.78, 0.025), rot=(math.pi / 2, 0, 0), parent=root)
    for by in (-0.30, -0.66):
        add_box(f"{name}_Band_{by:.2f}", (0.078, 0.035, 0.095), 0.006, m_steel, loc=(0, by, 0.026), parent=root)
    add_cyl(f"{name}_BoltStem", 0.009, 0.009, 0.085, 10, m_steel, loc=(0.055, 0.04, 0.055), rot=(0, math.pi / 2, 0), parent=root)
    add_sphere(f"{name}_BoltKnob", 0.018, m_steel, loc=(0.098, 0.04, 0.050), subdiv=2, parent=root)
    add_box(f"{name}_Mag", (0.048, 0.14, 0.075), 0.008, m_steel, loc=(0, 0.01, -0.055), parent=root)
    add_box(f"{name}_TrigGuard", (0.036, 0.11, 0.045), 0.005, m_steel, loc=(0, 0.13, -0.055), parent=root)
    add_box(f"{name}_RearSightBase", (0.040, 0.095, 0.026), 0.004, m_steel, loc=(0, -0.22, 0.084), parent=root)
    for sx in (-0.012, 0.012):
        add_box(f"{name}_RearNotch_{sx:.3f}", (0.011, 0.018, 0.022), 0.002, m_steel, loc=(sx, -0.19, 0.102), parent=root)
    add_box(f"{name}_FrontSightBase", (0.028, 0.042, 0.028), 0.003, m_steel, loc=(0, -1.03, 0.082), parent=root)
    add_box(f"{name}_FrontBlade", (0.005, 0.012, 0.038), 0.001, m_steel, loc=(0, -1.03, 0.106), parent=root)
    for sx in (-0.016, 0.016):
        add_box(f"{name}_FrontEar_{sx:.3f}", (0.005, 0.026, 0.036), 0.001, m_steel, loc=(sx, -1.03, 0.104), parent=root)
    add_box(f"{name}_Sling", (0.032, 1.18, 0.010), 0.003, m_leather, loc=(0, -0.06, -0.072), rot=(0.03, 0, 0), parent=root)
    return root


def build_oil_lantern(name="Finnish_Oil_Lantern", scale=1.0, parent=None, bone=None, loc=(0, 0, 0), with_light=True, energy=110.0):
    """Warm glowing brass/wood Finnish winter oil lantern matching boards 17_49_01..13."""
    m_frame = make_winter_mat("Lantern_Frame", (0.06, 0.04, 0.025), roughness=0.42, metallic=0.72)
    m_glow = make_winter_mat("Lantern_FlameCore", (1.0, 0.74, 0.20), roughness=0.10, emit=16.0)
    m_glass = make_winter_mat("Lantern_WarmGlass", (1.0, 0.58, 0.14), roughness=0.18, emit=3.8)

    root = add_empty(name, loc=loc, parent=parent, bone=bone)
    root.scale = (scale, scale, scale)

    add_box(f"{name}_Base", (0.25, 0.25, 0.058), 0.012, m_frame, loc=(0, 0, 0.029), parent=root)
    add_box(f"{name}_TopCap", (0.24, 0.24, 0.048), 0.012, m_frame, loc=(0, 0, 0.34), parent=root)
    add_cyl(f"{name}_CapCone", 0.115, 0.045, 0.095, 8, m_frame, loc=(0, 0, 0.40), parent=root)
    for cx in (-0.098, 0.098):
        for cy in (-0.098, 0.098):
            add_cyl(f"{name}_Post_{cx}_{cy}", 0.016, 0.016, 0.30, 8, m_frame, loc=(cx, cy, 0.19), parent=root)
    add_box(f"{name}_Glass", (0.165, 0.165, 0.255), 0.012, m_glass, loc=(0, 0, 0.19), parent=root)
    add_sphere(f"{name}_Flame", 0.058, m_glow, loc=(0, 0, 0.18), scale=(0.75, 0.75, 1.35), subdiv=2, parent=root)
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
    root = add_empty(name, loc=loc, rot=rot, parent=parent, bone=bone)
    root.scale = (scale, scale, scale)

    for sx in (-0.075, 0.075):
        add_cyl(f"{name}_Tube_{sx}", 0.056, 0.044, 0.26, 18, m_body, loc=(sx, -0.04, 0), rot=(math.pi / 2, 0, 0), parent=root)
        add_cyl(f"{name}_Rim_{sx}", 0.060, 0.060, 0.022, 18, m_body, loc=(sx, -0.17, 0), rot=(math.pi / 2, 0, 0), parent=root)
        add_cyl(f"{name}_Lens_{sx}", 0.050, 0.050, 0.010, 18, m_lens, loc=(sx, -0.178, 0), rot=(math.pi / 2, 0, 0), parent=root)
    add_box(f"{name}_Bridge", (0.12, 0.12, 0.042), 0.01, m_body, loc=(0, -0.02, 0.01), parent=root)

    if with_glint:
        m_glint = make_winter_mat("Bino_StarburstGlint", (1.0, 0.98, 0.92), roughness=0.0, emit=48.0)
        glint_grp = add_empty(f"{name}_GlintStar", loc=(0.075, -0.195, 0.01), parent=root)
        add_sphere(f"{name}_GlintCore", 0.045, m_glint, loc=(0, 0, 0), subdiv=2, parent=glint_grp)
        for ang in (0, math.pi / 2, math.pi / 4, -math.pi / 4):
            length = 0.55 if ang in (0, math.pi / 2) else 0.34
            add_cyl(f"{name}_Ray_{ang:.2f}", 0.014, 0.001, length, 6, m_glint, loc=(0, 0, 0), rot=(0, ang, 0), parent=glint_grp)
            add_cyl(f"{name}_RayB_{ang:.2f}", 0.014, 0.001, length, 6, m_glint, loc=(0, 0, 0), rot=(0, ang + math.pi, 0), parent=glint_grp)
    return root


# ==============================================================================
# EXPRESSIVE v5.2 FACE RIG (APPEALING EYES, BLUSH, UPPER+LOWER LIDS, 6 MOUTHS!)
# ==============================================================================
def build_face_rig(
    cid,
    arm,
    sc,
    m_skin,
    m_white,
    iris_color=(0.14, 0.28, 0.44),
    brow_color=(0.20, 0.12, 0.06),
    blush_color=(0.94, 0.48, 0.45),
    masked=False,
    eye_scale=1.0,
    brow_thick=1.0,
    with_blush=True,
    with_mustache=False,
    mustache_color=(0.18, 0.19, 0.21),
    with_sweat=False,
):
    """Build a Pixar/viral-Roblox expressive face rig with colored irises, double catchlights,
    upper & lower eyelids, vertical+rotational eyebrows, cheek blush, and 6 true 3D mouth shapes."""
    m_iris = make_winter_mat(f"{cid}_Iris", iris_color, roughness=0.05, coat=1.0, emit=0.08)
    m_pupil = make_winter_mat(f"{cid}_Pupil", (0.015, 0.015, 0.022), roughness=0.03, coat=1.0)
    m_catch = make_winter_mat(f"{cid}_Catchlight", (1.0, 1.0, 1.0), roughness=0.0, emit=0.65)
    m_brow = make_winter_mat(f"{cid}_BrowMat", brow_color, roughness=0.52)
    m_lash = make_winter_mat(f"{cid}_Lash", (0.04, 0.03, 0.03), roughness=0.35)
    m_mouth_dark = make_winter_mat(f"{cid}_MouthLine", (0.14, 0.06, 0.06), roughness=0.35)
    m_cavity = make_winter_mat(f"{cid}_MouthCavity", (0.16, 0.03, 0.04), roughness=0.45)
    m_teeth = make_winter_mat(f"{cid}_Teeth", (0.98, 0.98, 0.96), roughness=0.14, coat=0.45, emit=0.06)
    m_tongue = make_winter_mat(f"{cid}_Tongue", (0.86, 0.30, 0.36), roughness=0.32)
    m_blush = make_winter_mat(f"{cid}_Blush", blush_color, roughness=0.55)

    parts = {"sc": sc, "masked": masked, "mouths": {}}

    eye_y = -0.266 * sc
    eye_z = 2.046 * sc
    parts["eye_base_z"] = eye_z
    parts["brow_base_z"] = 2.138 * sc

    for side, sx in [("L", -0.106), ("R", 0.106)]:
        ex = sx * sc
        # Curved glossy sclera dome (larger & more appealing!)
        scl = add_sphere(
            f"{cid}_EyeSclera_{side}",
            0.054 * sc * eye_scale,
            m_white,
            loc=(ex, eye_y, eye_z),
            scale=(0.94, 0.42, 1.24),
            subdiv=2,
            parent=arm,
            bone="Head",
        )
        parts[f"sclera_{side}"] = scl
        parts[f"sclera_base_scale_{side}"] = Vector(scl.scale)

        # EyeLook pivot holds colored iris + dark pupil + double catchlights!
        look_grp = add_empty(f"{cid}_EyeLook_{side}", loc=(ex, eye_y - 0.017 * sc, eye_z - 0.002 * sc), parent=arm, bone="Head")
        parts[f"look_{side}"] = look_grp
        parts[f"look_base_{side}"] = Vector(look_grp.location)

        iris = add_sphere(
            f"{cid}_EyeIris_{side}",
            0.036 * sc * eye_scale,
            m_iris,
            loc=(0, 0, 0),
            scale=(0.92, 0.36, 1.22),
            subdiv=2,
            parent=look_grp,
        )
        pupil = add_sphere(
            f"{cid}_EyePupil_{side}",
            0.023 * sc * eye_scale,
            m_pupil,
            loc=(0, -0.007 * sc, 0),
            scale=(0.90, 0.35, 1.18),
            subdiv=2,
            parent=look_grp,
        )
        # Double catchlight sparkle (big top-left + tiny bottom-right!)
        add_sphere(
            f"{cid}_EyeCatchA_{side}",
            0.0125 * sc * eye_scale,
            m_catch,
            loc=(0.013 * sc * eye_scale, -0.013 * sc, 0.020 * sc * eye_scale),
            scale=(0.95, 0.5, 1.10),
            subdiv=1,
            parent=look_grp,
        )
        add_sphere(
            f"{cid}_EyeCatchB_{side}",
            0.0055 * sc * eye_scale,
            m_catch,
            loc=(-0.010 * sc * eye_scale, -0.012 * sc, -0.016 * sc * eye_scale),
            scale=(1.0, 0.5, 1.0),
            subdiv=1,
            parent=look_grp,
        )
        parts[f"iris_{side}"] = iris
        parts[f"pupil_{side}"] = pupil

        # Crisp dark upper lash rim for expressive readability
        lash = add_box(
            f"{cid}_Lash_{side}",
            (0.106 * sc * eye_scale, 0.026 * sc, 0.015 * sc),
            0.005 * sc,
            m_lash,
            loc=(ex, eye_y - 0.018 * sc, eye_z + 0.056 * sc * eye_scale),
            parent=arm,
            bone="Head",
        )
        parts[f"lash_{side}"] = lash

        # Upper eyelid (pivoted from top edge so scaling Z closes downward cleanly with sleek dark lash rim!)
        lid_piv = add_empty(f"{cid}_LidPivot_{side}", loc=(ex, eye_y - 0.017 * sc, eye_z + 0.068 * sc * eye_scale), parent=arm, bone="Head")
        add_box(
            f"{cid}_Eyelid_{side}",
            (0.114 * sc * eye_scale, 0.030 * sc, 0.136 * sc * eye_scale),
            0.014 * sc,
            m_skin,
            loc=(0, 0, -0.068 * sc * eye_scale),
            parent=lid_piv,
        )
        add_box(
            f"{cid}_LidCrease_{side}",
            (0.108 * sc * eye_scale, 0.033 * sc, 0.013 * sc),
            0.004 * sc,
            m_lash,
            loc=(0, -0.002 * sc, -0.130 * sc * eye_scale),
            parent=lid_piv,
        )
        lid_piv.scale = (1.0, 1.0, 0.04)
        parts[f"lid_{side}"] = lid_piv

        # Lower eyelid (pivoted from bottom edge so warm smiles & fierce squints raise the lower lid!)
        low_piv = add_empty(f"{cid}_LowLidPivot_{side}", loc=(ex, eye_y - 0.017 * sc, eye_z - 0.068 * sc * eye_scale), parent=arm, bone="Head")
        add_box(
            f"{cid}_LowEyelid_{side}",
            (0.112 * sc * eye_scale, 0.030 * sc, 0.088 * sc * eye_scale),
            0.014 * sc,
            m_skin,
            loc=(0, 0, 0.044 * sc * eye_scale),
            parent=low_piv,
        )
        low_piv.scale = (1.0, 1.0, 0.03)
        parts[f"low_lid_{side}"] = low_piv

        # Sculpted arched eyebrow (curved slightly for warmth & clear emotion silhouette!)
        brow_pts = [
            (-0.058 * sc, 0.006 * sc, -0.006 * sc),
            (-0.022 * sc, 0.0, 0.007 * sc),
            (0.022 * sc, 0.0, 0.007 * sc),
            (0.058 * sc, 0.006 * sc, -0.004 * sc),
        ]
        if side == "R":
            brow_pts = [(-p[0], p[1], p[2]) for p in brow_pts]
        brow = add_arc_mesh(
            f"{cid}_Brow_{side}",
            brow_pts,
            0.0155 * sc * brow_thick,
            m_brow,
            loc=(ex, eye_y - 0.024 * sc, parts["brow_base_z"]),
            parent=arm,
            bone="Head",
        )
        parts[f"brow_{side}"] = brow
        parts[f"brow_base_loc_{side}"] = Vector(brow.location)

        # Warm rosy cold-weather cheek blush (huge boost in charm & likeability!)
        if with_blush and not masked:
            add_sphere(
                f"{cid}_Blush_{side}",
                0.046 * sc,
                m_blush,
                loc=((sx * 1.48) * sc, -0.252 * sc, 1.958 * sc),
                scale=(1.25, 0.28, 0.65),
                subdiv=2,
                parent=arm,
                bone="Head",
            )

    if with_sweat:
        m_sweat = make_winter_mat(f"{cid}_SweatDrop", (0.48, 0.85, 1.0), roughness=0.06, coat=1.0, emit=0.35)
        sw = add_sphere(
            f"{cid}_Sweat",
            0.030 * sc,
            m_sweat,
            loc=(0.245 * sc, -0.235 * sc, 2.13 * sc),
            scale=(0.68, 0.52, 1.55),
            subdiv=2,
            parent=arm,
            bone="Head",
        )
        sw.scale = (0.001, 0.001, 0.001)
        parts["sweat"] = sw

    if not masked:
        m_loc = (0, -0.278 * sc, 1.916 * sc)
        # 1. WARM SMILE (Genuine upward curved Roblox smile matching 17_49_01.png!)
        smile_pts = [
            (-0.088 * sc, 0.016 * sc, 0.028 * sc),
            (-0.048 * sc, 0.004 * sc, 0.004 * sc),
            (0.0, 0.0, -0.004 * sc),
            (0.048 * sc, 0.004 * sc, 0.004 * sc),
            (0.088 * sc, 0.016 * sc, 0.028 * sc),
        ]
        parts["mouths"]["smile"] = add_arc_mesh(f"{cid}_Mouth_Smile", smile_pts, 0.0125 * sc, m_mouth_dark, loc=m_loc, parent=arm, bone="Head")

        # 2. CALM / SOFT NEUTRAL (Gentle friendly slight arc)
        calm_pts = [
            (-0.068 * sc, 0.010 * sc, 0.006 * sc),
            (-0.025 * sc, 0.002 * sc, 0.0),
            (0.025 * sc, 0.002 * sc, 0.0),
            (0.068 * sc, 0.010 * sc, 0.006 * sc),
        ]
        parts["mouths"]["calm"] = add_arc_mesh(f"{cid}_Mouth_Calm", calm_pts, 0.0115 * sc, m_mouth_dark, loc=m_loc, parent=arm, bone="Head")

        # 3. SMUG / ARROGANT SNEER (Asymmetric cocky upturn on one side!)
        smirk_pts = [
            (-0.074 * sc, 0.012 * sc, -0.012 * sc),
            (-0.020 * sc, 0.002 * sc, -0.006 * sc),
            (0.036 * sc, 0.004 * sc, 0.006 * sc),
            (0.086 * sc, 0.016 * sc, 0.034 * sc),
        ]
        parts["mouths"]["smirk"] = add_arc_mesh(f"{cid}_Mouth_Smirk", smirk_pts, 0.0125 * sc, m_mouth_dark, loc=m_loc, parent=arm, bone="Head")

        # 4. TALK / SHOUT OPEN ('D'-shaped mouth with dark interior, crisp white upper teeth & pink tongue!)
        talk_grp = add_empty(f"{cid}_Mouth_TalkOpen", loc=(0, -0.272 * sc, 1.914 * sc), parent=arm, bone="Head")
        add_box(f"{cid}_TalkCav", (0.148 * sc, 0.032 * sc, 0.086 * sc), 0.018 * sc, m_cavity, loc=(0, 0, 0), parent=talk_grp)
        add_box(f"{cid}_TalkTeeth", (0.122 * sc, 0.022 * sc, 0.026 * sc), 0.007 * sc, m_teeth, loc=(0, -0.010 * sc, 0.024 * sc), parent=talk_grp)
        add_sphere(f"{cid}_TalkTongue", 0.036 * sc, m_tongue, loc=(0, -0.008 * sc, -0.024 * sc), scale=(1.35, 0.45, 0.65), subdiv=2, parent=talk_grp)
        parts["mouths"]["talk_open"] = talk_grp

        # 5. WIDE SHOCK 'O' (Tall open oval gasp cleanly above chin/scarf, with teeth & tongue!)
        shock_grp = add_empty(f"{cid}_Mouth_ShockO", loc=(0, -0.274 * sc, 1.918 * sc), parent=arm, bone="Head")
        add_sphere(f"{cid}_ShockCav", 0.062 * sc, m_cavity, loc=(0, 0, 0), scale=(0.88, 0.36, 1.15), subdiv=2, parent=shock_grp)
        add_box(f"{cid}_ShockTeeth", (0.066 * sc, 0.018 * sc, 0.019 * sc), 0.005 * sc, m_teeth, loc=(0, -0.015 * sc, 0.040 * sc), parent=shock_grp)
        add_sphere(f"{cid}_ShockTongue", 0.032 * sc, m_tongue, loc=(0, -0.013 * sc, -0.034 * sc), scale=(1.05, 0.42, 0.68), subdiv=2, parent=shock_grp)
        parts["mouths"]["shock_o"] = shock_grp

        # 6. FREEZING SHIVER (Bold clenched chattering white teeth with dark lip outline!)
        shiv_grp = add_empty(f"{cid}_Mouth_Shiver", loc=(0, -0.274 * sc, 1.916 * sc), parent=arm, bone="Head")
        add_box(f"{cid}_ShivOutline", (0.156 * sc, 0.028 * sc, 0.062 * sc), 0.014 * sc, m_mouth_dark, loc=(0, 0.004 * sc, 0), parent=shiv_grp)
        add_box(f"{cid}_ShivTeeth", (0.136 * sc, 0.024 * sc, 0.042 * sc), 0.009 * sc, m_teeth, loc=(0, -0.008 * sc, 0), parent=shiv_grp)
        add_box(f"{cid}_ShivSeam", (0.132 * sc, 0.016 * sc, 0.007 * sc), 0.001 * sc, m_mouth_dark, loc=(0, -0.016 * sc, 0), parent=shiv_grp)
        parts["mouths"]["shiver"] = shiv_grp

        # Optional sculpted handlebar mustache (for Commander!)
        if with_mustache:
            m_stache = make_winter_mat(f"{cid}_Mustache", mustache_color, roughness=0.62)
            stache_grp = add_empty(f"{cid}_MustacheGrp", loc=(0, -0.285 * sc, 1.960 * sc), parent=arm, bone="Head")
            for side, sign in [("L", -1.0), ("R", 1.0)]:
                s_pts = [
                    (0.0, -0.004 * sc, 0.008 * sc),
                    (sign * 0.055 * sc, 0.002 * sc, 0.006 * sc),
                    (sign * 0.115 * sc, 0.018 * sc, -0.012 * sc),
                    (sign * 0.145 * sc, 0.034 * sc, -0.002 * sc),
                ]
                add_arc_mesh(f"{cid}_Stache_{side}", s_pts, 0.024 * sc, m_stache, loc=(0, 0, 0), parent=stache_grp)
            parts["mustache"] = stache_grp

    return parts


def set_blink(char_parts: dict, closed: float, frame: int | None = None):
    """Animate upper eyelids smoothly: closed=0.0 (open), closed=1.0 (fully closed)."""
    c = max(0.0, min(1.0, closed))
    sz = 0.04 + 0.96 * c
    for side in ("L", "R"):
        lid = char_parts.get(f"lid_{side}")
        if not lid:
            continue
        lid.scale.z = sz
        if frame is not None:
            lid.keyframe_insert(data_path="scale", index=2, frame=frame)


def set_expression(
    char_parts: dict,
    expr: str,
    frame: int | None = None,
    look: tuple[float, float] = (0.0, 0.0),
    talk_open: float = 0.0,
):
    """
    Apply full expressive face state (facing -Y: positive rot.y tilts Left brow inner DOWN (angry V);
    negative rot.y tilts Left brow inner UP (worried/shocked /\\)):
      - 'warm_smile'   : genuine curved Roblox smile + gentle Duchenne lower-lid rise + warm brows
      - 'calm'         : soft relaxed neutral mouth + relaxed brows
      - 'quiet_resolve': slight serene determination + steady gaze
      - 'determined' / 'sniper_focus': fierce V-angled brows + lower-lid squint + locked eyes
      - 'arrogant' / 'smug_sneer': left brow slammed down, right brow cocked high + half-lid + smirk
      - 'angry_shout'  : slammed-down furious V-brows + wide open D-shout mouth with teeth + squint
      - 'nervous_scan' : worried raised inner brows + darting eyes + tight mouth
      - 'shiver_cold'  : worried high brows + trembling shrunk pupils + chattering teeth + sweat
      - 'shock' / 'O_shock': huge expanded sclera + shrunk pupils + sky-high worried brows + tall O mouth + sweat!
    """
    sc = char_parts.get("sc", 1.0)
    presets = {
        "warm_smile":    {"rot": (-0.12, 0.12),  "dz": (0.012, 0.012),  "up": 0.04, "lo": 0.25, "scl": 1.02, "pup": 1.06, "mouth": "smile",     "sweat": False},
        "calm":          {"rot": (-0.02, 0.02),  "dz": (0.0, 0.0),      "up": 0.04, "lo": 0.03, "scl": 1.00, "pup": 1.00, "mouth": "calm",      "sweat": False},
        "quiet_resolve": {"rot": (0.10, -0.10),  "dz": (-0.006, -0.006),"up": 0.08, "lo": 0.14, "scl": 1.00, "pup": 1.00, "mouth": "calm",      "sweat": False},
        "determined":    {"rot": (0.30, -0.30),  "dz": (-0.020, -0.020),"up": 0.16, "lo": 0.24, "scl": 0.98, "pup": 0.95, "mouth": "calm",      "sweat": False},
        "sniper_focus":  {"rot": (0.36, -0.36),  "dz": (-0.024, -0.024),"up": 0.22, "lo": 0.30, "scl": 0.96, "pup": 0.92, "mouth": "calm",      "sweat": False},
        "arrogant":      {"rot": (0.28, 0.16),   "dz": (-0.018, 0.028), "up": 0.28, "lo": 0.14, "scl": 0.98, "pup": 0.94, "mouth": "smirk",     "sweat": False},
        "smug_sneer":    {"rot": (0.28, 0.18),   "dz": (-0.018, 0.030), "up": 0.28, "lo": 0.16, "scl": 0.98, "pup": 0.94, "mouth": "smirk",     "sweat": False},
        "angry_shout":   {"rot": (0.42, -0.42),  "dz": (-0.026, -0.026),"up": 0.14, "lo": 0.34, "scl": 1.04, "pup": 0.88, "mouth": "talk_open", "sweat": False},
        "nervous_scan":  {"rot": (-0.20, 0.20),  "dz": (0.014, 0.014),  "up": 0.06, "lo": 0.10, "scl": 1.05, "pup": 0.88, "mouth": "calm",      "sweat": False},
        "shiver_cold":   {"rot": (-0.28, 0.28),  "dz": (0.020, 0.020),  "up": 0.12, "lo": 0.26, "scl": 1.04, "pup": 0.76, "mouth": "shiver",    "sweat": True},
        "shock":         {"rot": (-0.34, 0.34),  "dz": (0.038, 0.038),  "up": 0.02, "lo": 0.02, "scl": 1.24, "pup": 0.54, "mouth": "shock_o",   "sweat": True},
        "O_shock":       {"rot": (-0.34, 0.34),  "dz": (0.038, 0.038),  "up": 0.02, "lo": 0.02, "scl": 1.24, "pup": 0.54, "mouth": "shock_o",   "sweat": True},
    }
    cfg = presets.get(expr, presets["calm"])

    # Eyebrows (BOTH rotation AND Z height!)
    for idx, side in enumerate(("L", "R")):
        b = char_parts.get(f"brow_{side}")
        base_loc = char_parts.get(f"brow_base_loc_{side}")
        if b and base_loc is not None:
            b.rotation_euler.y = cfg["rot"][idx]
            b.location = Vector((base_loc.x, base_loc.y, base_loc.z + cfg["dz"][idx] * sc))
            if frame is not None:
                b.keyframe_insert(data_path="rotation_euler", index=1, frame=frame)
                b.keyframe_insert(data_path="location", index=2, frame=frame)

        low = char_parts.get(f"low_lid_{side}")
        if low:
            low.scale.z = max(0.02, cfg["lo"])
            if frame is not None:
                low.keyframe_insert(data_path="scale", index=2, frame=frame)

        up = char_parts.get(f"lid_{side}")
        if up and up.scale.z < 0.65:
            up.scale.z = max(0.02, cfg["up"])

        scl = char_parts.get(f"sclera_{side}")
        sbase = char_parts.get(f"sclera_base_scale_{side}")
        if scl and sbase is not None:
            scl.scale = Vector((sbase.x * cfg["scl"], sbase.y, sbase.z * cfg["scl"]))

        pup = char_parts.get(f"pupil_{side}")
        if pup:
            ps = cfg["pup"]
            pup.scale = (0.90 * ps, 0.35, 1.18 * ps)

        lk = char_parts.get(f"look_{side}")
        lbase = char_parts.get(f"look_base_{side}")
        if lk and lbase is not None:
            lx = max(-1.0, min(1.0, look[0])) * 0.018 * sc
            lz = max(-1.0, min(1.0, look[1])) * 0.015 * sc
            lk.location = Vector((lbase.x + lx, lbase.y, lbase.z + lz))

    sw = char_parts.get("sweat")
    if sw:
        sw.scale = (0.68, 0.52, 1.55) if cfg["sweat"] else (0.001, 0.001, 0.001)

    mouths = char_parts.get("mouths", {})
    if mouths:
        active_m = cfg["mouth"]
        if talk_open > 0.22 and active_m not in ("shock_o", "shiver"):
            active_m = "talk_open"
        for mname, mobj in mouths.items():
            if mname == active_m:
                if mname == "talk_open":
                    amp = max(0.45, min(1.35, 0.45 + talk_open * 0.90)) if talk_open > 0 else 1.05
                    mobj.scale = (1.0, 1.0, amp)
                else:
                    mobj.scale = (1.0, 1.0, 1.0)
            else:
                mobj.scale = (0.001, 0.001, 0.001)

        st = char_parts.get("mustache")
        if st:
            st.rotation_euler.y = -0.06 if active_m == "smirk" else 0.0
            st.scale = (1.05, 1.0, 1.05) if active_m == "talk_open" else (1.0, 1.0, 1.0)


# ==============================================================================
# 1. SIMO HÄYHÄ — WINTER CAMOUFLAGE ("THE WHITE DEATH")
# ==============================================================================
def build_simo_white_death(cid="Simo_WhiteDeath", loc=(0, 0, 0), rot_z=0.0, scale=1.0, rifle_mode="slung_back"):
    arm = create_armature(cid, scale=scale, shoulder_w=0.58)
    arm.location = loc
    arm.rotation_euler.z = rot_z
    sc = scale

    m_smock = make_winter_mat(f"{cid}_SmockWhite", (0.90, 0.92, 0.95), roughness=0.80, tex_slug="fabric_pattern_07", tex_blend=0.16, tex_scale=4.8, snow_dust=0.52, norm_strength=0.45)
    m_mask = make_winter_mat(f"{cid}_SnowMask", (0.87, 0.89, 0.93), roughness=0.86)
    m_wool = make_winter_mat(f"{cid}_CharcoalWool", (0.10, 0.10, 0.11), roughness=0.90, snow_dust=0.28)
    m_scarf_dark = make_winter_mat(f"{cid}_DarkScarf", (0.14, 0.13, 0.12), roughness=0.92, snow_dust=0.18)
    m_leather = make_winter_mat(f"{cid}_Leather", (0.24, 0.12, 0.06), roughness=0.48, coat=0.14, tex_slug="brown_leather", tex_blend=0.34, snow_dust=0.18)
    m_boot = make_winter_mat(f"{cid}_Boot", (0.12, 0.08, 0.055), roughness=0.55, tex_slug="brown_leather", tex_blend=0.22, snow_dust=0.45)
    m_skin = make_winter_mat(f"{cid}_Skin", (0.96, 0.78, 0.61), roughness=0.38, coat=0.10, sss=0.18)
    m_white = make_winter_mat(f"{cid}_White", (0.98, 0.99, 1.0), roughness=0.12, coat=0.55)
    m_buckle = make_winter_mat(f"{cid}_Buckle", (0.38, 0.36, 0.34), roughness=0.28, metallic=0.86)

    def v(x, y, z): return Vector((x, y, z)) * sc

    # Insulated white hooded smock + lower coat skirt + front placket & pocket flaps
    add_box(f"{cid}_TorsoSmock", (0.88 * sc, 0.48 * sc, 0.78 * sc), 0.075 * sc, m_smock, loc=v(0, 0, 1.35), parent=arm, bone="Torso")
    add_box(f"{cid}_SmockSkirt", (0.93 * sc, 0.51 * sc, 0.28 * sc), 0.055 * sc, m_smock, loc=v(0, 0, 0.95), parent=arm, bone="Pelvis")
    add_cyl(f"{cid}_InnerCollar", 0.20 * sc, 0.25 * sc, 0.22 * sc, 18, m_scarf_dark, loc=v(0, -0.02, 1.72), parent=arm, bone="Torso")
    add_box(f"{cid}_ScarfBackTail", (0.18 * sc, 0.07 * sc, 0.34 * sc), 0.025 * sc, m_scarf_dark, loc=v(0.16, 0.27, 1.55), rot=(0.12, 0, -0.08), parent=arm, bone="Torso")
    for sx in (-0.09, 0.09):
        add_cyl(f"{cid}_Cord_{sx}", 0.011 * sc, 0.011 * sc, 0.20 * sc, 8, m_smock, loc=v(sx, -0.255, 1.56), parent=arm, bone="Torso")
    for sx in (-0.26, 0.26):
        add_box(f"{cid}_Pocket_{sx}", (0.24 * sc, 0.05 * sc, 0.16 * sc), 0.015 * sc, m_smock, loc=v(sx, -0.248, 1.14), parent=arm, bone="Torso")

    # Brown leather belt + buckle + twin flap ammo pouches + cross-chest strap
    add_box(f"{cid}_Belt", (0.92 * sc, 0.52 * sc, 0.095 * sc), 0.018 * sc, m_leather, loc=v(0, 0, 1.07), parent=arm, bone="Torso")
    add_box(f"{cid}_Buckle", (0.13 * sc, 0.055 * sc, 0.105 * sc), 0.012 * sc, m_buckle, loc=v(0, -0.268, 1.07), parent=arm, bone="Torso")
    for px in (-0.34, -0.21, 0.21, 0.34):
        add_box(f"{cid}_Pouch_{px:.2f}", (0.112 * sc, 0.088 * sc, 0.155 * sc), 0.018 * sc, m_leather, loc=v(px, -0.280, 1.07), parent=arm, bone="Torso")
    add_box(f"{cid}_Backpack", (0.48 * sc, 0.22 * sc, 0.46 * sc), 0.055 * sc, m_leather, loc=v(0, 0.35, 1.38), parent=arm, bone="Torso")
    for bx in (-0.14, 0.14):
        add_box(f"{cid}_PackStrap_{bx:.2f}", (0.055 * sc, 0.04 * sc, 0.36 * sc), 0.01 * sc, m_leather, loc=v(bx, 0.46, 1.38), parent=arm, bone="Torso")
        add_box(f"{cid}_ShoulderStrap_{bx:.2f}", (0.072 * sc, 0.50 * sc, 0.032 * sc), 0.01 * sc, m_leather, loc=v(bx * 1.9, 0.02, 1.72), parent=arm, bone="Torso")

    # Neck & appealing rounded Roblox head
    add_cyl(f"{cid}_Neck", 0.13 * sc, 0.15 * sc, 0.15 * sc, 16, m_scarf_dark, loc=v(0, 0, 1.73), parent=arm, bone="Neck")
    add_roblox_head(f"{cid}_HeadMesh", 0.285 * sc, 0.51 * sc, m_skin, loc=v(0, 0, 2.02), parent=arm, bone="Head")

    # Contoured snow balaclava / face mask cleanly below eyes
    add_cyl(f"{cid}_FaceMask", 0.300 * sc, 0.295 * sc, 0.205 * sc, 28, m_mask, loc=v(0, -0.008, 1.882), parent=arm, bone="Head")
    add_sphere(f"{cid}_MaskChin", 0.288 * sc, m_mask, loc=v(0, -0.015, 1.828), scale=(1.02, 1.02, 0.50), subdiv=2, parent=arm, bone="Head")
    add_cyl(f"{cid}_KnitCap", 0.298 * sc, 0.298 * sc, 0.095 * sc, 28, m_wool, loc=v(0, -0.012, 2.205), parent=arm, bone="Head")

    # SEAMLESS CURVED & TAPERED CLOTH SNOW HOOD (continuous arched rim hugging cheeks cleanly!)
    add_sphere(f"{cid}_HoodCrown", 0.365 * sc, m_smock, loc=v(0, 0.04, 2.31), scale=(1.04, 1.10, 0.66), subdiv=3, parent=arm, bone="Head")
    add_sphere(f"{cid}_HoodPeak", 0.22 * sc, m_smock, loc=v(0, 0.06, 2.47), scale=(1.08, 1.15, 0.62), subdiv=2, parent=arm, bone="Head")
    add_sphere(f"{cid}_HoodBack", 0.38 * sc, m_smock, loc=v(0, 0.20, 2.05), scale=(1.02, 0.88, 1.06), subdiv=3, parent=arm, bone="Head")
    # Continuous curved arched cloth hood rim framing the open face window (like board 17_40_41!)
    hood_arch_pts = [
        (-0.345 * sc, -0.04 * sc, 1.77 * sc),
        (-0.340 * sc, -0.10 * sc, 2.02 * sc),
        (-0.280 * sc, -0.15 * sc, 2.24 * sc),
        (0.0, -0.18 * sc, 2.36 * sc),
        (0.280 * sc, -0.15 * sc, 2.24 * sc),
        (0.340 * sc, -0.10 * sc, 2.02 * sc),
        (0.345 * sc, -0.04 * sc, 1.77 * sc),
    ]
    add_arc_mesh(f"{cid}_HoodRimArch", hood_arch_pts, 0.072 * sc, m_smock, parent=arm, bone="Head")
    for side, sx in [("L", -0.32), ("R", 0.32)]:
        add_sphere(f"{cid}_HoodCheek_{side}", 0.145 * sc, m_smock, loc=v(sx, 0.06, 2.02), scale=(0.75, 1.85, 2.05), subdiv=2, parent=arm, bone="Head")
    add_box(f"{cid}_HoodMantle", (0.78 * sc, 0.52 * sc, 0.13 * sc), 0.055 * sc, m_smock, loc=v(0, 0.05, 1.74), parent=arm, bone="Torso")

    # Expressive face rig — SAME Arctic-blue eyes & chestnut brows as Peaceful Farmer Simo!
    face_parts = build_face_rig(
        cid, arm, sc, m_skin, m_white,
        iris_color=(0.14, 0.30, 0.48),
        brow_color=(0.22, 0.13, 0.06),
        masked=True,
        eye_scale=1.06,
        brow_thick=1.18,
        with_blush=False,
    )
    set_expression(face_parts, "sniper_focus")

    # Sleeves + ribbed wool cuffs + charcoal knit mittens
    for side, sx, ub, fb in [("L", -0.58, "Arm_L", "Forearm_L"), ("R", 0.58, "Arm_R", "Forearm_R")]:
        add_box(f"{cid}_UA_{side}", (0.36 * sc, 0.38 * sc, 0.42 * sc), 0.065 * sc, m_smock, loc=v(sx, 0, 1.44), parent=arm, bone=ub)
        add_box(f"{cid}_FA_{side}", (0.34 * sc, 0.36 * sc, 0.33 * sc), 0.060 * sc, m_smock, loc=v(sx, 0, 1.09), parent=arm, bone=fb)
        add_cyl(f"{cid}_Cuff_{side}", 0.152 * sc, 0.162 * sc, 0.095 * sc, 16, m_wool, loc=v(sx, 0, 0.92), parent=arm, bone=fb)
        add_sphere(f"{cid}_Mitten_{side}", 0.142 * sc, m_wool, loc=v(sx, 0, 0.81), scale=(0.95, 1.05, 1.18), subdiv=2, parent=arm, bone=fb)
        add_sphere(f"{cid}_Thumb_{side}", 0.060 * sc, m_wool, loc=v(sx + (0.105 if side == "L" else -0.105), -0.07, 0.83), scale=(1.0, 0.9, 1.25), subdiv=2, parent=arm, bone=fb)

    # White snow pants + iconic brown knee patch (board 17_40_41 side view!) + winter boots
    for side, sx, tb, sb in [("L", -0.22, "Thigh_L", "Shin_L"), ("R", 0.22, "Thigh_R", "Shin_R")]:
        add_box(f"{cid}_Thigh_{side}", (0.40 * sc, 0.43 * sc, 0.46 * sc), 0.065 * sc, m_smock, loc=v(sx, 0, 0.67), parent=arm, bone=tb)
        add_box(f"{cid}_Shin_{side}", (0.37 * sc, 0.40 * sc, 0.30 * sc), 0.055 * sc, m_smock, loc=v(sx, 0, 0.34), parent=arm, bone=sb)
        add_cyl(f"{cid}_BootCuff_{side}", 0.180 * sc, 0.190 * sc, 0.14 * sc, 16, m_wool, loc=v(sx, 0, 0.19), parent=arm, bone=sb)
        add_box(f"{cid}_Boot_{side}", (0.39 * sc, 0.50 * sc, 0.17 * sc), 0.048 * sc, m_boot, loc=v(sx, -0.05, 0.085), parent=arm, bone=sb)
    add_box(f"{cid}_KneePatch", (0.20 * sc, 0.04 * sc, 0.18 * sc), 0.015 * sc, m_leather, loc=v(0.22, -0.205, 0.46), parent=arm, bone="Shin_R")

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
# 2. SIMO HÄYHÄ — PEACEFUL FARMER (WARM, LIKEABLE, BOARD 17_49_01 ACCURATE!)
# ==============================================================================
def build_simo_farmer(cid="Simo_Farmer", loc=(0, 0, 0), rot_z=0.0, scale=1.0, with_lantern=True, lantern_energy=110.0):
    arm = create_armature(cid, scale=scale, shoulder_w=0.57)
    arm.location = loc
    arm.rotation_euler.z = rot_z
    sc = scale

    m_coat = make_winter_mat(f"{cid}_WoolCoat", (0.11, 0.072, 0.052), roughness=0.82, tex_slug="fabric_pattern_07", tex_blend=0.22, tex_scale=5.0, snow_dust=0.30, norm_strength=0.48)
    m_sweater = make_winter_mat(f"{cid}_KnitSweater", (0.13, 0.145, 0.17), roughness=0.88, snow_dust=0.06)
    m_rib = make_winter_mat(f"{cid}_KnitRib", (0.17, 0.19, 0.22), roughness=0.86)
    m_pants = make_winter_mat(f"{cid}_WoolPants", (0.095, 0.088, 0.085), roughness=0.80, tex_slug="denmin_fabric_02", tex_blend=0.24, snow_dust=0.20)
    m_boot = make_winter_mat(f"{cid}_Boot", (0.09, 0.06, 0.04), roughness=0.50, tex_slug="brown_leather", tex_blend=0.28, snow_dust=0.36)
    m_leather = make_winter_mat(f"{cid}_Belt", (0.18, 0.10, 0.05), roughness=0.46, tex_slug="brown_leather", tex_blend=0.25)
    m_hair = make_winter_mat(f"{cid}_Hair", (0.42, 0.26, 0.12), roughness=0.38, coat=0.22)
    m_skin = make_winter_mat(f"{cid}_Skin", (0.96, 0.78, 0.61), roughness=0.36, coat=0.12, sss=0.20)
    m_white = make_winter_mat(f"{cid}_White", (0.98, 0.99, 1.0), roughness=0.12, coat=0.55)
    m_buckle = make_winter_mat(f"{cid}_Buckle", (0.76, 0.60, 0.24), roughness=0.24, metallic=0.88)

    def v(x, y, z): return Vector((x, y, z)) * sc

    # Open wool overcoat over tactile 3D cable-knit charcoal turtleneck sweater!
    add_box(f"{cid}_TorsoSweater", (0.78 * sc, 0.44 * sc, 0.74 * sc), 0.055 * sc, m_sweater, loc=v(0, 0, 1.35), parent=arm, bone="Torso")
    # Raised 3D cable-knit vertical braids on chest (signature detail from board 17_49_01!)
    for rx in (-0.08, 0.0, 0.08):
        add_cyl(f"{cid}_CableBraid_{rx:.2f}", 0.022 * sc, 0.022 * sc, 0.62 * sc, 10, m_rib, loc=v(rx, -0.215, 1.38), parent=arm, bone="Torso")
    add_box(f"{cid}_CoatBack", (0.86 * sc, 0.30 * sc, 0.86 * sc), 0.06 * sc, m_coat, loc=v(0, 0.12, 1.29), parent=arm, bone="Torso")
    for side, sx in [("L", -0.28), ("R", 0.28)]:
        add_box(f"{cid}_CoatFront_{side}", (0.33 * sc, 0.17 * sc, 0.84 * sc), 0.045 * sc, m_coat, loc=v(sx, -0.17, 1.30), parent=arm, bone="Torso")
        add_box(f"{cid}_Lapel_{side}", (0.17 * sc, 0.12 * sc, 0.28 * sc), 0.028 * sc, m_coat, loc=v(sx * 0.82, -0.22, 1.62), rot=(0, 0.24 if side == "L" else -0.24, 0), parent=arm, bone="Torso")
        add_box(f"{cid}_CoatPocket_{side}", (0.18 * sc, 0.04 * sc, 0.12 * sc), 0.012 * sc, m_coat, loc=v(sx * 1.02, -0.255, 1.12), parent=arm, bone="Torso")
    # Cozy thick ribbed turtleneck collar
    add_cyl(f"{cid}_Turtleneck", 0.195 * sc, 0.205 * sc, 0.19 * sc, 20, m_sweater, loc=v(0, 0, 1.72), parent=arm, bone="Neck")
    add_box(f"{cid}_Belt", (0.84 * sc, 0.47 * sc, 0.075 * sc), 0.015 * sc, m_leather, loc=v(0, 0, 1.03), parent=arm, bone="Torso")
    add_box(f"{cid}_Buckle", (0.115 * sc, 0.05 * sc, 0.085 * sc), 0.01 * sc, m_buckle, loc=v(0, -0.24, 1.03), parent=arm, bone="Torso")

    # Head + LUSH SCULPTED GOLDEN-CHESTNUT PARTED UGC HAIR (matches board 17_49_01!)
    add_roblox_head(f"{cid}_HeadMesh", 0.285 * sc, 0.51 * sc, m_skin, loc=v(0, 0, 2.02), parent=arm, bone="Head")
    add_sphere(f"{cid}_HairCrown", 0.315 * sc, m_hair, loc=v(0, 0.03, 2.22), scale=(1.06, 1.08, 0.56), subdiv=3, parent=arm, bone="Head")
    # Sculpted curved swoop bangs (parted naturally off-center with volumetric locks!)
    bang_l_pts = [(-0.04 * sc, -0.22 * sc, 2.31 * sc), (-0.14 * sc, -0.25 * sc, 2.28 * sc), (-0.25 * sc, -0.17 * sc, 2.18 * sc)]
    bang_r_pts = [(-0.02 * sc, -0.22 * sc, 2.32 * sc), (0.12 * sc, -0.26 * sc, 2.30 * sc), (0.25 * sc, -0.16 * sc, 2.18 * sc)]
    bang_r2_pts = [(0.02 * sc, -0.23 * sc, 2.34 * sc), (0.17 * sc, -0.23 * sc, 2.27 * sc), (0.27 * sc, -0.09 * sc, 2.14 * sc)]
    add_arc_mesh(f"{cid}_BangLockL", bang_l_pts, 0.068 * sc, m_hair, parent=arm, bone="Head")
    add_arc_mesh(f"{cid}_BangLockR", bang_r_pts, 0.074 * sc, m_hair, parent=arm, bone="Head")
    add_arc_mesh(f"{cid}_BangLockR2", bang_r2_pts, 0.058 * sc, m_hair, parent=arm, bone="Head")
    # Layered volume on HairFlow bones for natural wind/head-turn bounce
    add_sphere(f"{cid}_HairBack", 0.29 * sc, m_hair, loc=v(0, 0.20, 2.06), scale=(1.04, 0.56, 0.88), subdiv=3, parent=arm, bone="HairFlow_Back")
    for side, sx, bn in [("L", -0.275, "HairFlow_L"), ("R", 0.275, "HairFlow_R")]:
        add_sphere(f"{cid}_HairSide_{side}", 0.115 * sc, m_hair, loc=v(sx, 0.04, 2.10), scale=(0.62, 1.35, 1.25), subdiv=2, parent=arm, bone=bn)

    # Warm, immediately likeable face rig (Arctic-blue eyes, rosy cheeks, curved Roblox smile!)
    face_parts = build_face_rig(
        cid, arm, sc, m_skin, m_white,
        iris_color=(0.14, 0.30, 0.48),
        brow_color=(0.24, 0.14, 0.07),
        blush_color=(0.95, 0.49, 0.46),
        masked=False,
        eye_scale=1.08,
        brow_thick=1.05,
        with_blush=True,
    )
    set_expression(face_parts, "warm_smile")

    # Sleeves + rolled knit cuffs + classic C-grip beveled Roblox hands
    for side, sx, ub, fb in [("L", -0.57, "Arm_L", "Forearm_L"), ("R", 0.57, "Arm_R", "Forearm_R")]:
        add_box(f"{cid}_UA_{side}", (0.34 * sc, 0.36 * sc, 0.41 * sc), 0.055 * sc, m_coat, loc=v(sx, 0, 1.44), parent=arm, bone=ub)
        add_box(f"{cid}_FA_{side}", (0.32 * sc, 0.34 * sc, 0.33 * sc), 0.050 * sc, m_coat, loc=v(sx, 0, 1.09), parent=arm, bone=fb)
        add_cyl(f"{cid}_Cuff_{side}", 0.145 * sc, 0.155 * sc, 0.08 * sc, 16, m_sweater, loc=v(sx, 0, 0.92), parent=arm, bone=fb)
        add_box(f"{cid}_Hand_{side}", (0.22 * sc, 0.24 * sc, 0.14 * sc), 0.048 * sc, m_skin, loc=v(sx, 0, 0.83), parent=arm, bone=fb)
        add_sphere(f"{cid}_Thumb_{side}", 0.055 * sc, m_skin, loc=v(sx + (0.095 if side == "L" else -0.095), -0.06, 0.84), subdiv=2, parent=arm, bone=fb)

    for side, sx, tb, sb in [("L", -0.22, "Thigh_L", "Shin_L"), ("R", 0.22, "Thigh_R", "Shin_R")]:
        add_box(f"{cid}_Thigh_{side}", (0.38 * sc, 0.40 * sc, 0.45 * sc), 0.055 * sc, m_pants, loc=v(sx, 0, 0.67), parent=arm, bone=tb)
        add_box(f"{cid}_Shin_{side}", (0.36 * sc, 0.38 * sc, 0.30 * sc), 0.048 * sc, m_pants, loc=v(sx, 0, 0.32), parent=arm, bone=sb)
        add_box(f"{cid}_Boot_{side}", (0.38 * sc, 0.48 * sc, 0.20 * sc), 0.045 * sc, m_boot, loc=v(sx, -0.04, 0.10), parent=arm, bone=sb)

    lantern = None
    if with_lantern:
        lantern = build_oil_lantern(f"{cid}_Lantern", scale=0.88 * sc, parent=arm, bone="Forearm_R",
                                    loc=v(0.57, -0.06, 0.42), with_light=True, energy=lantern_energy)

    return arm, face_parts, lantern


# ==============================================================================
# 3. INVADING SCOUT / 4. COMMANDER / 5. INFANTRY SOLDIER (HIGHLY DIFFERENTIATED!)
# ==============================================================================
def build_invading_soldier(cid="Invading_Scout", role="scout", loc=(0, 0, 0), rot_z=0.0, scale=1.0, with_bino=False, bino_glint=False):
    # Distinct silhouette scales & shoulder widths per role!
    if role == "commander":
        shoulder_w = 0.65
        torso_w = 0.96
    elif role == "scout":
        shoulder_w = 0.53
        torso_w = 0.80
    else:  # infantry
        shoulder_w = 0.58
        torso_w = 0.88

    arm = create_armature(cid, scale=scale, shoulder_w=shoulder_w)
    arm.location = loc
    arm.rotation_euler.z = rot_z
    sc = scale

    if role == "commander":
        coat_col = (0.055, 0.075, 0.115)     # Deep midnight officer navy
        hat_col = (0.045, 0.065, 0.105)
        accent_col = (0.62, 0.08, 0.09)      # Bold Imperial crimson
        skin_col = (0.87, 0.67, 0.53)        # Deeper weathered older complexion
        iris_col = (0.16, 0.20, 0.24)        # Cold steel-gray eyes
        brow_col = (0.18, 0.19, 0.22)        # Bushy salt-and-pepper brows
        blush_col = (0.78, 0.42, 0.36)
    elif role == "scout":
        coat_col = (0.16, 0.20, 0.13)        # Warm sage-olive field parka
        hat_col = (0.30, 0.22, 0.15)         # Fluffy warm chestnut sheepskin fur
        accent_col = (0.64, 0.13, 0.14)      # Pop burgundy-crimson scarf!
        skin_col = (0.98, 0.82, 0.70)        # Young rosy-pale complexion
        iris_col = (0.38, 0.23, 0.09)        # Big warm expressive amber-hazel eyes!
        brow_col = (0.28, 0.18, 0.10)        # Expressive light-brown brows
        blush_col = (0.98, 0.44, 0.46)       # Frost-nipped rosy rookie cheeks!
    else:  # infantry
        coat_col = (0.11, 0.13, 0.10)        # Dark winter olive-gray
        hat_col = (0.15, 0.18, 0.14)         # Matte steel winter helmet
        accent_col = (0.28, 0.26, 0.22)      # Rolled khaki wool bedroll
        skin_col = (0.90, 0.72, 0.57)
        iris_col = (0.14, 0.11, 0.09)
        brow_col = (0.15, 0.12, 0.09)
        blush_col = (0.88, 0.48, 0.45)

    m_coat = make_winter_mat(f"{cid}_Coat", coat_col, roughness=0.84, tex_slug="fabric_pattern_07", tex_blend=0.22, snow_dust=0.34)
    m_hat = make_winter_mat(f"{cid}_Hat", hat_col, roughness=0.90 if role == "scout" else 0.45, metallic=0.35 if role == "infantry" else 0.0, snow_dust=0.36)
    m_fur_trim = make_winter_mat(f"{cid}_FurTrim", (0.48, 0.38, 0.28), roughness=0.94, snow_dust=0.25)
    m_accent = make_winter_mat(f"{cid}_Accent", accent_col, roughness=0.86)
    m_cream = make_winter_mat(f"{cid}_CreamStripe", (0.90, 0.85, 0.76), roughness=0.88)
    m_leather = make_winter_mat(f"{cid}_Leather", (0.13, 0.08, 0.05), roughness=0.45, tex_slug="brown_leather", tex_blend=0.25)
    m_brass = make_winter_mat(f"{cid}_Brass", (0.92, 0.74, 0.24), roughness=0.20, metallic=0.94)
    m_skin = make_winter_mat(f"{cid}_Skin", skin_col, roughness=0.38, coat=0.10, sss=0.16)
    m_white = make_winter_mat(f"{cid}_White", (0.98, 0.99, 1.0), roughness=0.12, coat=0.55)
    m_dark = make_winter_mat(f"{cid}_Dark", (0.07, 0.07, 0.09), roughness=0.50)

    def v(x, y, z): return Vector((x, y, z)) * sc

    # Distinct torso & coat silhouette
    add_box(f"{cid}_Torso", (torso_w * sc, 0.48 * sc, 0.78 * sc), 0.06 * sc, m_coat, loc=v(0, 0, 1.35), parent=arm, bone="Torso")
    skirt_h = 0.40 if role == "commander" else 0.32
    add_box(f"{cid}_CoatSkirt", ((torso_w + 0.06) * sc, 0.51 * sc, skirt_h * sc), 0.05 * sc, m_coat, loc=v(0, 0, 0.90), parent=arm, bone="Pelvis")
    add_box(f"{cid}_Belt", ((torso_w + 0.04) * sc, 0.52 * sc, 0.09 * sc), 0.015 * sc, m_leather, loc=v(0, 0, 1.06), parent=arm, bone="Torso")
    add_box(f"{cid}_Buckle", (0.13 * sc, 0.05 * sc, 0.10 * sc), 0.01 * sc, m_brass, loc=v(0, -0.27, 1.06), parent=arm, bone="Torso")

    if role == "commander":
        # Double-breasted gleaming brass buttons + ornate gold shoulder epaulettes + Sam Browne cross-strap + medals + flowing cape!
        for bz in (1.22, 1.38, 1.54):
            for bx in (-0.16, 0.16):
                add_sphere(f"{cid}_Btn_{bx}_{bz}", 0.032 * sc, m_brass, loc=v(bx, -0.258, bz), subdiv=1, parent=arm, bone="Torso")
        # Diagonal Sam Browne leather chest strap
        add_box(f"{cid}_CrossStrap", (0.085 * sc, 0.52 * sc, 0.82 * sc), 0.012 * sc, m_leather, loc=v(0.0, 0.0, 1.38), rot=(0, math.radians(-38), 0), parent=arm, bone="Torso")
        # Chest ribbon medals (crimson & gold bar on left breast)
        add_box(f"{cid}_Medals", (0.18 * sc, 0.03 * sc, 0.065 * sc), 0.006 * sc, m_accent, loc=v(-0.26, -0.255, 1.56), parent=arm, bone="Torso")
        add_sphere(f"{cid}_MedalGold", 0.028 * sc, m_brass, loc=v(-0.26, -0.270, 1.49), scale=(1, 0.35, 1), subdiv=1, parent=arm, bone="Torso")
        # Bold wide gold braided epaulettes
        for sx in (-0.46, 0.46):
            add_box(f"{cid}_Epaulette_{sx}", (0.24 * sc, 0.15 * sc, 0.05 * sc), 0.015 * sc, m_brass, loc=v(sx, 0, 1.76), parent=arm, bone="Torso")
        # Flowing dramatic cape & high crimson officer stand-collar
        add_box(f"{cid}_Cloak", (1.06 * sc, 0.07 * sc, 1.42 * sc), 0.025 * sc, m_coat, loc=v(0, 0.30, 1.05), rot=(0.12, 0, 0), parent=arm, bone="Torso")
        add_box(f"{cid}_CollarTab", (0.56 * sc, 0.50 * sc, 0.15 * sc), 0.035 * sc, m_accent, loc=v(0, 0, 1.73), parent=arm, bone="Torso")
    elif role == "scout":
        # COZY CRIMSON & CREAM STRIPED KNIT SCARF + HANGING FRINGED TAIL (unmistakable silhouette & color pop!)
        add_cyl(f"{cid}_ScarfTop", 0.255 * sc, 0.275 * sc, 0.19 * sc, 20, m_accent, loc=v(0, 0, 1.74), parent=arm, bone="Torso")
        add_cyl(f"{cid}_ScarfStripe", 0.270 * sc, 0.278 * sc, 0.055 * sc, 20, m_cream, loc=v(0, 0, 1.74), parent=arm, bone="Torso")
        # Hanging scarf tail over left chest
        add_box(f"{cid}_ScarfTail", (0.16 * sc, 0.065 * sc, 0.44 * sc), 0.022 * sc, m_accent, loc=v(-0.20, -0.265, 1.48), rot=(-0.05, 0.08, 0), parent=arm, bone="Torso")
        add_box(f"{cid}_ScarfTailStripe", (0.164 * sc, 0.068 * sc, 0.065 * sc), 0.015 * sc, m_cream, loc=v(-0.20, -0.266, 1.36), rot=(-0.05, 0.08, 0), parent=arm, bone="Torso")
        # Slanted parka pockets + wooden toggle buttons
        for bz in (1.28, 1.46):
            add_box(f"{cid}_Toggle_{bz}", (0.09 * sc, 0.04 * sc, 0.028 * sc), 0.008 * sc, m_leather, loc=v(0.02, -0.255, bz), parent=arm, bone="Torso")
        for sx in (-0.23, 0.23):
            add_box(f"{cid}_ParkaPocket_{sx}", (0.20 * sc, 0.05 * sc, 0.15 * sc), 0.018 * sc, m_coat, loc=v(sx, -0.250, 1.15), parent=arm, bone="Torso")
    else:
        # Infantry: rolled khaki wool bedroll slung diagonally + dark neck gaiter
        add_cyl(f"{cid}_Gaiter", 0.23 * sc, 0.25 * sc, 0.16 * sc, 18, m_dark, loc=v(0, 0, 1.73), parent=arm, bone="Torso")
        add_cyl(f"{cid}_Bedroll", 0.105 * sc, 0.105 * sc, 0.96 * sc, 14, m_accent, loc=v(0.0, 0.02, 1.38), rot=(0, math.radians(42), 0), parent=arm, bone="Torso")

    # Head + Expressive Face Rig!
    add_roblox_head(f"{cid}_HeadMesh", 0.285 * sc, 0.51 * sc, m_skin, loc=v(0, 0, 2.02), parent=arm, bone="Head")
    face_parts = build_face_rig(
        cid, arm, sc, m_skin, m_white,
        iris_color=iris_col,
        brow_color=brow_col,
        blush_color=blush_col,
        masked=False,
        eye_scale=1.18 if role == "scout" else (0.94 if role == "commander" else 1.0),
        brow_thick=1.35 if role == "commander" else (0.95 if role == "scout" else 1.05),
        with_blush=(role == "scout"),
        with_mustache=(role == "commander"),
        mustache_color=(0.17, 0.18, 0.20),
        with_sweat=(role == "scout"),
    )
    if role == "commander":
        set_expression(face_parts, "smug_sneer", look=(-0.35, 0.0))
    elif role == "scout":
        set_expression(face_parts, "nervous_scan", look=(0.25, 0.0))
    else:
        set_expression(face_parts, "determined")

    # Distinct Headgear Silhouette per Role!
    if role == "commander":
        # Tall peaked navy officer cap + bold crimson band + gold chin-cord + shiny black visor + gold emblem
        add_cyl(f"{cid}_CapCrown", 0.305 * sc, 0.375 * sc, 0.21 * sc, 24, m_hat, loc=v(0, 0.02, 2.33), parent=arm, bone="Head")
        add_cyl(f"{cid}_CapCrimsonBand", 0.308 * sc, 0.312 * sc, 0.068 * sc, 24, m_accent, loc=v(0, 0.01, 2.24), parent=arm, bone="Head")
        add_box(f"{cid}_CapGoldCord", (0.56 * sc, 0.12 * sc, 0.025 * sc), 0.008 * sc, m_brass, loc=v(0, -0.285, 2.23), parent=arm, bone="Head")
        add_box(f"{cid}_CapVisor", (0.46 * sc, 0.28 * sc, 0.036 * sc), 0.012 * sc, m_dark, loc=v(0, -0.30, 2.20), rot=(0.18, 0, 0), parent=arm, bone="Head")
        add_sphere(f"{cid}_CapStar", 0.056 * sc, m_brass, loc=v(0, -0.34, 2.33), scale=(1.0, 0.38, 1.0), subdiv=1, parent=arm, bone="Head")
    elif role == "scout":
        # Oversized cozy fluffy fur Ushanka + BIG floppy animated ear-flaps on HairFlow_L/R + cute frost tuft!
        add_sphere(f"{cid}_UshankaDome", 0.335 * sc, m_hat, loc=v(0, 0.02, 2.29), scale=(1.04, 1.04, 0.68), subdiv=3, parent=arm, bone="Head")
        add_box(f"{cid}_FrontFur", (0.62 * sc, 0.16 * sc, 0.22 * sc), 0.065 * sc, m_fur_trim, loc=v(0, -0.255, 2.28), parent=arm, bone="Head")
        # Big floppy ear-flaps attached to HairFlow_L/R so they bounce when he shivers/recoils!
        for side, sx, bn, rot_y in [("L", -0.335, "HairFlow_L", 0.24), ("R", 0.335, "HairFlow_R", -0.24)]:
            add_box(f"{cid}_EarFlap_{side}", (0.14 * sc, 0.26 * sc, 0.38 * sc), 0.055 * sc, m_fur_trim,
                    loc=v(sx, 0.01, 2.02), rot=(0, rot_y, 0), parent=arm, bone=bn)
            # Little tied flap string
            add_cyl(f"{cid}_FlapTie_{side}", 0.012 * sc, 0.012 * sc, 0.14 * sc, 6, m_hat, loc=v(sx * 1.06, 0.0, 1.80), parent=arm, bone=bn)
    else:
        # Infantry: distinct domed steel-olive winter helmet with flared rim!
        add_sphere(f"{cid}_HelmetDome", 0.335 * sc, m_hat, loc=v(0, 0.01, 2.22), scale=(1.04, 1.08, 0.72), subdiv=3, parent=arm, bone="Head")
        add_cyl(f"{cid}_HelmetRim", 0.365 * sc, 0.335 * sc, 0.06 * sc, 24, m_hat, loc=v(0, 0.01, 2.18), parent=arm, bone="Head")

    # Sleeves + distinct cuffs & gloves
    for side, sx, ub, fb in [("L", -shoulder_w, "Arm_L", "Forearm_L"), ("R", shoulder_w, "Arm_R", "Forearm_R")]:
        arm_w = 0.38 if role == "commander" else (0.31 if role == "scout" else 0.34)
        add_box(f"{cid}_UA_{side}", (arm_w * sc, (arm_w + 0.02) * sc, 0.42 * sc), 0.055 * sc, m_coat, loc=v(sx, 0, 1.44), parent=arm, bone=ub)
        add_box(f"{cid}_FA_{side}", ((arm_w - 0.02) * sc, arm_w * sc, 0.34 * sc), 0.050 * sc, m_coat, loc=v(sx, 0, 1.08), parent=arm, bone=fb)
        if role == "scout":
            add_cyl(f"{cid}_FurCuff_{side}", 0.155 * sc, 0.165 * sc, 0.09 * sc, 14, m_fur_trim, loc=v(sx, 0, 0.92), parent=arm, bone=fb)
        elif role == "commander":
            add_cyl(f"{cid}_GoldCuff_{side}", 0.165 * sc, 0.170 * sc, 0.055 * sc, 14, m_accent, loc=v(sx, 0, 0.94), parent=arm, bone=fb)
        add_sphere(f"{cid}_Glove_{side}", 0.132 * sc, m_dark, loc=v(sx, 0, 0.82), scale=(0.95, 1.0, 1.12), subdiv=2, parent=arm, bone=fb)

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
# EXPORT & VISUAL QA (TURNAROUND + 4x3 EXPRESSIONS PORTRAIT GRID!)
# ==============================================================================
def export_single(builder_fn, out_name: str, **kwargs):
    clear_scene()
    builder_fn(**kwargs)
    bpy.ops.object.select_all(action="SELECT")
    glb_path = GLB_DIR / f"{out_name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(glb_path), export_format="GLB", export_apply=False)
    print(f"[EXPORT] {glb_path.name} ({glb_path.stat().st_size // 1024} KB)", flush=True)


def setup_studio_lighting(sc):
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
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
    sc.view_settings.exposure = 0.10

    m_bg = make_winter_mat("StudioFloor", (0.22, 0.26, 0.33), roughness=0.58)
    add_box("Floor", (32, 32, 0.2), 0.0, m_bg, loc=(0, 0, -0.1))
    add_box("BackWall", (32, 0.2, 12), 0.0, m_bg, loc=(0, 3.8, 5.0))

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
        bg.inputs["Strength"].default_value = 0.72
    else:
        bg.inputs["Color"].default_value = (0.20, 0.24, 0.30, 1.0)

    sun = bpy.data.lights.new("Key", type="AREA")
    sun.energy = 720; sun.size = 4.5; sun.color = (1.0, 0.94, 0.86)
    so = bpy.data.objects.new("Key", sun); so.location = (-4.5, -6.5, 5.2)
    so.rotation_euler = (math.radians(52), 0, math.radians(-30))
    sc.collection.objects.link(so)

    rim = bpy.data.lights.new("Rim", type="AREA")
    rim.energy = 480; rim.size = 5.0; rim.color = (0.55, 0.80, 1.0)
    ro = bpy.data.objects.new("Rim", rim); ro.location = (4.5, 3.2, 4.2)
    ro.rotation_euler = (math.radians(-48), 0, math.radians(150))
    sc.collection.objects.link(ro)


def render_turnaround_qa():
    """Render all 5 differentiated character silhouettes side-by-side head-to-toe!"""
    clear_scene()
    sc = bpy.context.scene
    setup_studio_lighting(sc)

    build_simo_white_death("QA_SimoWhite_Front", loc=(-4.0, 0, 0), rot_z=0.14, rifle_mode="held_ready")
    build_simo_farmer("QA_SimoFarmer", loc=(-2.0, 0, 0), rot_z=0.06, with_lantern=True, lantern_energy=75.0)
    build_invading_soldier("QA_Scout", role="scout", loc=(0.0, 0, 0), rot_z=-0.06, scale=0.94, with_bino=False)
    build_invading_soldier("QA_Commander", role="commander", loc=(2.05, 0, 0), rot_z=-0.16, scale=1.09)
    build_invading_soldier("QA_Infantry", role="infantry", loc=(4.05, 0, 0), rot_z=-0.20, scale=0.98)

    cd = bpy.data.cameras.new("QACam")
    cd.lens = 38
    cam = bpy.data.objects.new("QACam", cd)
    cam.location = (0.0, -10.8, 1.42)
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


def render_expressions_qa():
    """Render a 4x3 close-up portrait matrix proving rich facial appeal & unmistakable expressions!"""
    from PIL import Image, ImageDraw
    clear_scene()
    sc = bpy.context.scene
    setup_studio_lighting(sc)

    # Build the 4 hero characters spaced apart so each close-up is clean
    c_farm, f_farm, _ = build_simo_farmer("EX_Farmer", loc=(-9.0, 0, 0), rot_z=0.06, with_lantern=False)
    c_white, f_white, _ = build_simo_white_death("EX_White", loc=(-3.0, 0, 0), rot_z=0.05, rifle_mode="slung_back")
    c_scout, f_scout, _ = build_invading_soldier("EX_Scout", role="scout", loc=(3.0, 0, 0), rot_z=-0.05, scale=0.94, with_bino=False)
    c_cmd, f_cmd, _ = build_invading_soldier("EX_Cmd", role="commander", loc=(9.0, 0, 0), rot_z=-0.06, scale=1.09)

    cd = bpy.data.cameras.new("ExprCam")
    cd.lens = 68
    cam = bpy.data.objects.new("ExprCam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x = 360
    sc.render.resolution_y = 360
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90

    rows = [
        ("Simo Farmer", -9.0, 2.04, f_farm, [
            ("warm_smile", (0.0, 0.0), 0.0, 0.0, "WARM SMILE"),
            ("quiet_resolve", (-0.30, 0.05), 0.0, 0.0, "QUIET RESOLVE"),
            ("warm_smile", (0.15, 0.0), 0.72, 0.0, "TALKING HOME"),
        ]),
        ("Simo White Death", -3.0, 2.04, f_white, [
            ("sniper_focus", (0.0, 0.0), 0.0, 0.0, "SNIPER FOCUS"),
            ("determined", (0.30, 0.0), 0.0, 0.0, "SIDE GLANCE"),
            ("calm", (0.0, 0.0), 0.0, 0.92, "CALM BLINK"),
        ]),
        ("Invading Scout", 3.0, 1.92, f_scout, [
            ("nervous_scan", (0.45, 0.05), 0.0, 0.0, "NERVOUS SCAN"),
            ("shiver_cold", (-0.20, 0.10), 0.0, 0.0, "SHIVER COLD"),
            ("O_shock", (0.0, 0.0), 0.0, 0.0, "WIDE O-SHOCK!"),
        ]),
        ("Commander", 9.0, 2.22, f_cmd, [
            ("smug_sneer", (-0.35, 0.0), 0.0, 0.0, "SMUG SNEER"),
            ("angry_shout", (0.0, -0.05), 0.95, 0.0, "ANGRY SHOUT!"),
            ("determined", (0.35, 0.0), 0.0, 0.0, "STERN GLARE"),
        ]),
    ]

    grid = Image.new("RGB", (360 * 3, 360 * 4), (16, 18, 24))
    draw = ImageDraw.Draw(grid)
    for r_idx, (cname, cx, cz, fparts, states) in enumerate(rows):
        for c_idx, (expr, look, talk, blink, label) in enumerate(states):
            set_blink(fparts, 0.0)
            set_expression(fparts, expr, look=look, talk_open=talk)
            if blink > 0.0:
                set_blink(fparts, blink)
            cam.location = (cx + 0.16, -2.25, cz + 0.04)
            cam.rotation_euler = (math.radians(89.0), 0, math.radians(4.0))
            tmp = f"/tmp/expr_{r_idx}_{c_idx}.jpg"
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            im = Image.open(tmp)
            grid.paste(im, (c_idx * 360, r_idx * 360))
            draw.rectangle([c_idx * 360 + 6, r_idx * 360 + 6, c_idx * 360 + 250, r_idx * 360 + 28], fill=(0, 0, 0))
            draw.text((c_idx * 360 + 12, r_idx * 360 + 10), f"{cname}: {label}", fill=(255, 225, 80))

    out_expr = QA_DIR / "qa_winter_expressions_sheet.jpg"
    grid.save(out_expr, quality=92)
    print(f"[QA] Rendered {out_expr}", flush=True)


def main():
    export_single(build_simo_white_death, "simo_white_death", cid="Simo_WhiteDeath", rifle_mode="slung_back")
    export_single(build_simo_farmer, "simo_peaceful_farmer", cid="Simo_Farmer", with_lantern=True, lantern_energy=100.0)
    export_single(build_invading_soldier, "invading_scout", cid="Invading_Scout", role="scout", scale=0.94, with_bino=True)
    export_single(build_invading_soldier, "invading_commander", cid="Invading_Commander", role="commander", scale=1.09)
    export_single(build_invading_soldier, "infantry_soldier", cid="Infantry_Soldier", role="infantry", scale=0.98, with_bino=False)
    render_turnaround_qa()
    render_expressions_qa()


if __name__ == "__main__":
    main()
