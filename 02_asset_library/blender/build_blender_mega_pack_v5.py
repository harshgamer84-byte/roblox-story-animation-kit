"""
BloxForge Studio v5 Mega 3D Asset Pack Builder (Blender 4.0.2)
Generates 64 cinema-grade, multi-part, PBR-shaded, auto-grounded .glb assets
across 8 categories for direct 1-click loading into BloxForge Studio & Blender.
"""

import bpy
import bmesh
import math
import os
import json
from mathutils import Vector, Euler, Matrix

REPO_ROOT = "/home/antigravity/roblox-story-animation-kit"
OUT_ROOT = os.path.join(REPO_ROOT, "02_asset_library", "v5_blender_mega_pack")
os.makedirs(OUT_ROOT, exist_ok=True)


# ---------------------------------------------------------------------------
# Core Scene & Material Utilities (Blender 4.0.2)
# ---------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0


def make_mat(name, hex_color, roughness=0.55, metallic=0.0, emission_hex=None, emission_strength=0.0, alpha=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    r, g, b = hex_to_linear(hex_color)
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission_hex and emission_strength > 0:
        er, eg, eb = hex_to_linear(emission_hex)
        bsdf.inputs["Emission Color"].default_value = (er, eg, eb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 0.999:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = 'BLEND'
    return mat


def hex_to_linear(hex_str):
    h = hex_str.lstrip("#")
    srgb = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in srgb)


def add_bevel(obj, width=0.02, segments=2):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(32)


def set_smooth(obj, smooth=True):
    for poly in obj.data.polygons:
        poly.use_smooth = smooth


def add_box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel and bevel > 0:
        add_bevel(obj, width=min(bevel, min(size) * 0.28), segments=2)
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_cyl(name, radius, depth, loc=(0, 0, 0), rot=(0, 0, 0), verts=16, mat=None, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def add_cone(name, r1, r2, depth, loc=(0, 0, 0), rot=(0, 0, 0), verts=14, mat=None, smooth=False):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def add_sphere(name, radius, loc=(0, 0, 0), scale=(1, 1, 1), segs=16, rings=10, mat=None, smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def add_ico(name, radius, loc=(0, 0, 0), scale=(1, 1, 1), subdiv=1, mat=None, smooth=False):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    return obj


def add_torus(name, major_r, minor_r, loc=(0, 0, 0), rot=(0, 0, 0), major_seg=24, minor_seg=10, mat=None):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r, minor_radius=minor_r,
        major_segments=major_seg, minor_segments=minor_seg,
        location=loc, rotation=rot
    )
    obj = bpy.context.active_object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    return obj


def add_wheel(prefix, loc, radius=0.36, width=0.24, tire_mat=None, rim_mat=None):
    parts = []
    # Blender cylinder axis is Z -> rotate Y by 90 deg so wheel axle is along X
    tire = add_cyl(f"{prefix}_tire", radius, width, loc=loc, rot=(0, math.pi / 2, 0), verts=18, mat=tire_mat)
    rim = add_cyl(f"{prefix}_rim", radius * 0.62, width + 0.02, loc=loc, rot=(0, math.pi / 2, 0), verts=12, mat=rim_mat)
    hub = add_cyl(f"{prefix}_hub", radius * 0.22, width + 0.04, loc=loc, rot=(0, math.pi / 2, 0), verts=10, mat=tire_mat)
    parts.extend([tire, rim, hub])
    return parts


def finalize_and_export(category, slug, display_name, tags):
    """Apply modifiers, ground cleanly on Z=0 centered on X/Y, export GLB."""
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError(f"No meshes built for {slug}")

    # Convert modifiers cleanly
    bpy.ops.object.select_all(action='DESELECT')
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.convert(target='MESH')

    # Compute combined world bbox
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for obj in meshes:
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            min_v.x = min(min_v.x, wc.x)
            min_v.y = min(min_v.y, wc.y)
            min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x)
            max_v.y = max(max_v.y, wc.y)
            max_v.z = max(max_v.z, wc.z)

    cx = (min_v.x + max_v.x) * 0.5
    cy = (min_v.y + max_v.y) * 0.5
    shift = Vector((-cx, -cy, -min_v.z))
    rot_z180 = Matrix.Rotation(math.pi, 4, 'Z')
    for obj in meshes:
        obj.location += shift
    bpy.context.view_layer.update()
    for obj in meshes:
        obj.matrix_world = rot_z180 @ obj.matrix_world

    cat_dir = os.path.join(OUT_ROOT, category)
    os.makedirs(cat_dir, exist_ok=True)
    out_path = os.path.join(cat_dir, f"{slug}.glb")

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_materials='EXPORT',
    )
    size_bytes = os.path.getsize(out_path)
    dims = (round(max_v.x - min_v.x, 2), round(max_v.z - min_v.z, 2), round(max_v.y - min_v.y, 2))
    print(f"[GLB] {category}/{slug}.glb ({size_bytes/1024:.1f} KB) dims={dims}")
    return {
        "slug": slug,
        "name": display_name,
        "category": category,
        "tags": tags,
        "path": f"02_asset_library/v5_blender_mega_pack/{category}/{slug}.glb",
        "sizeBytes": size_bytes,
    }


# ---------------------------------------------------------------------------
# 1. VEHICLES (8 assets)
# ---------------------------------------------------------------------------

def build_police_cruiser():
    black = make_mat("PolBlack", "#151922", 0.28, 0.2)
    white = make_mat("PolWhite", "#E5E7EB", 0.30, 0.1)
    glass = make_mat("DarkGlass", "#1B2838", 0.08, 0.35)
    chrome = make_mat("Chrome", "#CBD5E1", 0.15, 0.92)
    tire = make_mat("Rubber", "#181A1F", 0.88, 0.02)
    head = make_mat("Headlight", "#FFFBEB", 0.1, 0.0, "#FEF3C7", 3.5)
    tail = make_mat("Taillight", "#DC2626", 0.15, 0.0, "#EF4444", 3.0)
    red_s = make_mat("SirenRed", "#EF4444", 0.12, 0.0, "#FF2222", 4.5)
    blue_s = make_mat("SirenBlue", "#3B82F6", 0.12, 0.0, "#2563EB", 4.5)

    # Lower body + white doors stripe + cabin
    add_box("Chassis", (1.92, 4.35, 0.62), (0, 0, 0.62), mat=black, bevel=0.06)
    add_box("DoorBand", (1.96, 1.85, 0.54), (0, -0.05, 0.64), mat=white, bevel=0.03)
    add_box("Cabin", (1.68, 2.05, 0.62), (0, -0.15, 1.2), mat=white, bevel=0.08)
    add_box("Windshield", (1.58, 2.12, 0.44), (0, -0.15, 1.22), mat=glass, bevel=0.04)
    add_box("SideGlass", (1.72, 1.72, 0.42), (0, -0.15, 1.22), mat=glass, bevel=0.03)
    # Bumpers + bullbar
    add_box("FrontBumper", (1.98, 0.28, 0.24), (0, 2.18, 0.44), mat=chrome, bevel=0.03)
    add_box("RearBumper", (1.98, 0.26, 0.24), (0, -2.18, 0.44), mat=chrome, bevel=0.03)
    add_box("BullBarTop", (0.95, 0.08, 0.08), (0, 2.34, 0.78), mat=black, bevel=0.015)
    for sx in (-0.42, 0.42):
        add_box(f"BullPost_{sx}", (0.08, 0.14, 0.42), (sx, 2.31, 0.62), mat=black, bevel=0.015)
        add_box(f"Head_{sx}", (0.36, 0.08, 0.18), (sx * 1.65, 2.18, 0.72), mat=head, bevel=0.01)
        add_box(f"Tail_{sx}", (0.38, 0.08, 0.18), (sx * 1.65, -2.18, 0.72), mat=tail, bevel=0.01)
    # Lightbar
    add_box("LightbarBase", (1.16, 0.26, 0.07), (0, -0.05, 1.54), mat=black, bevel=0.015)
    add_box("SirenR", (0.48, 0.22, 0.14), (-0.3, -0.05, 1.62), mat=red_s, bevel=0.02)
    add_box("SirenB", (0.48, 0.22, 0.14), (0.3, -0.05, 1.62), mat=blue_s, bevel=0.02)
    add_box("SirenC", (0.18, 0.22, 0.14), (0, -0.05, 1.62), mat=white, bevel=0.02)
    # Wheels
    for sx in (-0.94, 0.94):
        for sy in (-1.32, 1.32):
            add_wheel(f"W_{sx}_{sy}", (sx, sy, 0.36), 0.36, 0.24, tire, chrome)


def build_sports_supercar():
    red = make_mat("SuperRed", "#DC2626", 0.18, 0.35)
    carbon = make_mat("Carbon", "#171A21", 0.42, 0.45)
    glass = make_mat("SuperGlass", "#0F172A", 0.06, 0.4)
    gold_rim = make_mat("GoldRim", "#D4AF37", 0.2, 0.9)
    tire = make_mat("Tire", "#14161A", 0.88, 0.02)
    head = make_mat("LedWhite", "#E0F2FE", 0.1, 0.0, "#BAE6FD", 4.0)
    tail = make_mat("LedRed", "#EF4444", 0.1, 0.0, "#FF1E1E", 4.0)

    add_box("LowerHull", (2.06, 4.45, 0.48), (0, 0, 0.50), mat=red, bevel=0.08)
    add_box("FrontSplitter", (2.10, 0.45, 0.10), (0, 2.15, 0.26), mat=carbon, bevel=0.02)
    add_box("HoodSlope", (1.76, 1.45, 0.22), (0, 1.25, 0.76), rot=(0.14, 0, 0), mat=red, bevel=0.05)
    add_box("Canopy", (1.56, 1.85, 0.48), (0, -0.18, 0.96), mat=glass, bevel=0.10)
    add_box("RoofCap", (1.36, 1.15, 0.12), (0, -0.22, 1.18), mat=carbon, bevel=0.04)
    add_box("SideIntakeL", (0.14, 1.4, 0.26), (-1.02, -0.15, 0.52), mat=carbon, bevel=0.02)
    add_box("SideIntakeR", (0.14, 1.4, 0.26), (1.02, -0.15, 0.52), mat=carbon, bevel=0.02)
    # Spoiler
    add_box("WingBlade", (1.96, 0.34, 0.06), (0, -2.02, 1.12), rot=(-0.12, 0, 0), mat=carbon, bevel=0.015)
    for sx in (-0.65, 0.65):
        add_box(f"WingStrut_{sx}", (0.07, 0.22, 0.38), (sx, -1.96, 0.90), mat=carbon, bevel=0.01)
        add_box(f"Head_{sx}", (0.42, 0.12, 0.10), (sx * 1.1, 2.20, 0.62), mat=head, bevel=0.01)
    add_box("TailBar", (1.78, 0.08, 0.10), (0, -2.22, 0.64), mat=tail, bevel=0.01)
    for sx in (-0.32, 0.32):
        add_cyl(f"Exhaust_{sx}", 0.07, 0.25, (sx, -2.25, 0.34), (math.pi / 2, 0, 0), 12, carbon)
    for sx in (-0.98, 0.98):
        for sy in (-1.36, 1.38):
            add_wheel(f"SW_{sx}_{sy}", (sx, sy, 0.35), 0.35, 0.28, tire, gold_rim)


def build_city_pickup_truck():
    paint = make_mat("TruckBlue", "#1D4ED8", 0.32, 0.25)
    bed = make_mat("BedLiner", "#1E222B", 0.82, 0.1)
    glass = make_mat("Glass", "#1E293B", 0.08, 0.35)
    chrome = make_mat("Chrome", "#D1D5DB", 0.18, 0.9)
    tire = make_mat("OffroadTire", "#14161A", 0.9, 0.02)
    head = make_mat("Head", "#FEF3C7", 0.1, 0.0, "#FDE68A", 3.5)

    add_box("Chassis", (2.05, 4.9, 0.36), (0, 0, 0.56), mat=bed, bevel=0.03)
    add_box("Hood", (1.98, 1.55, 0.58), (0, 1.62, 0.96), mat=paint, bevel=0.06)
    add_box("Cab", (1.96, 1.65, 1.24), (0, 0.22, 1.32), mat=paint, bevel=0.06)
    add_box("Windshield", (1.82, 1.70, 0.52), (0, 0.22, 1.58), mat=glass, bevel=0.03)
    # Cargo bed walls
    add_box("BedFloor", (1.92, 1.85, 0.14), (0, -1.52, 0.76), mat=bed, bevel=0.02)
    add_box("BedWallL", (0.16, 1.88, 0.58), (-0.92, -1.52, 1.02), mat=paint, bevel=0.03)
    add_box("BedWallR", (0.16, 1.88, 0.58), (0.92, -1.52, 1.02), mat=paint, bevel=0.03)
    add_box("Tailgate", (1.96, 0.14, 0.58), (0, -2.42, 1.02), mat=paint, bevel=0.03)
    # Roll bar
    add_box("RollTop", (1.65, 0.10, 0.10), (0, -0.72, 1.92), mat=chrome, bevel=0.02)
    for sx in (-0.78, 0.78):
        add_cyl(f"RollPost_{sx}", 0.05, 0.68, (sx, -0.72, 1.58), (0, 0, 0), 10, chrome)
        add_box(f"Head_{sx}", (0.34, 0.10, 0.22), (sx * 0.92, 2.40, 0.98), mat=head, bevel=0.01)
    add_box("Grille", (1.05, 0.12, 0.32), (0, 2.40, 0.96), mat=chrome, bevel=0.02)
    for sx in (-1.02, 1.02):
        for sy in (-1.52, 1.52):
            add_wheel(f"TW_{sx}_{sy}", (sx, sy, 0.44), 0.44, 0.30, tire, chrome)


def build_armored_swat_van():
    navy = make_mat("SwatNavy", "#172033", 0.46, 0.35)
    steel = make_mat("SwatSteel", "#334155", 0.38, 0.72)
    glass = make_mat("ArmoredGlass", "#0F172A", 0.12, 0.4)
    tire = make_mat("HeavyTire", "#111317", 0.9, 0.02)
    strobe_b = make_mat("StrobeB", "#38BDF8", 0.1, 0.0, "#38BDF8", 4.5)
    head = make_mat("HeadW", "#FEF9C3", 0.1, 0.0, "#FEF08A", 3.8)

    add_box("MainHull", (2.25, 5.2, 1.65), (0, -0.1, 1.38), mat=navy, bevel=0.06)
    add_box("HoodNose", (2.15, 1.1, 0.95), (0, 2.65, 1.04), mat=navy, bevel=0.06)
    add_box("Windshield", (1.88, 0.14, 0.56), (0, 2.48, 1.78), rot=(0.22, 0, 0), mat=glass, bevel=0.02)
    add_box("ArmorRam", (2.28, 0.36, 0.52), (0, 3.25, 0.74), mat=steel, bevel=0.04)
    add_cyl("RoofHatch", 0.52, 0.22, (0, 0.2, 2.28), (0, 0, 0), 14, steel)
    add_box("RoofRack", (1.9, 3.4, 0.10), (0, -0.4, 2.24), mat=steel, bevel=0.02)
    for sx in (-0.82, 0.82):
        add_box(f"Strobe_{sx}", (0.28, 0.22, 0.16), (sx, 2.2, 2.28), mat=strobe_b, bevel=0.02)
        add_box(f"Head_{sx}", (0.34, 0.10, 0.20), (sx, 3.20, 1.14), mat=head, bevel=0.01)
    for sy in (-1.4, -0.2, 1.0):
        for sx in (-1.13, 1.13):
            add_box(f"Slit_{sx}_{sy}", (0.06, 0.52, 0.24), (sx, sy, 1.68), mat=glass, bevel=0.01)
    for sx in (-1.12, 1.12):
        for sy in (-1.75, 1.75):
            add_wheel(f"SW_{sx}_{sy}", (sx, sy, 0.48), 0.48, 0.34, tire, steel)


def build_school_bus():
    yellow = make_mat("BusYellow", "#F59E0B", 0.35, 0.12)
    black = make_mat("BusBlack", "#171920", 0.55, 0.15)
    glass = make_mat("BusGlass", "#1E293B", 0.1, 0.35)
    chrome = make_mat("Chrome", "#CBD5E1", 0.2, 0.85)
    stop_r = make_mat("StopRed", "#DC2626", 0.3, 0.1, "#EF4444", 1.8)
    head = make_mat("Head", "#FEF3C7", 0.1, 0.0, "#FDE68A", 3.2)

    add_box("BusBody", (2.35, 6.8, 1.95), (0, -0.4, 1.52), mat=yellow, bevel=0.08)
    add_box("BusHood", (2.15, 1.35, 1.05), (0, 3.52, 1.08), mat=yellow, bevel=0.08)
    add_box("BlackStripeL", (0.05, 6.82, 0.18), (-1.18, -0.4, 1.25), mat=black, bevel=0.01)
    add_box("BlackStripeR", (0.05, 6.82, 0.18), (1.18, -0.4, 1.25), mat=black, bevel=0.01)
    add_box("Windshield", (2.1, 0.14, 0.72), (0, 2.98, 1.92), mat=glass, bevel=0.02)
    for i in range(6):
        wy = -3.1 + i * 1.02
        for sx in (-1.18, 1.18):
            add_box(f"Win_{sx}_{i}", (0.06, 0.76, 0.58), (sx, wy, 1.92), mat=glass, bevel=0.01)
    add_box("FrontBumper", (2.4, 0.25, 0.28), (0, 4.24, 0.56), mat=black, bevel=0.02)
    add_box("StopSign", (0.06, 0.42, 0.42), (-1.36, 2.15, 1.52), mat=stop_r, bevel=0.01)
    for sx in (-0.82, 0.82):
        add_cyl(f"Head_{sx}", 0.14, 0.10, (sx, 4.20, 1.05), (math.pi / 2, 0, 0), 12, head)
    for sx in (-1.12, 1.12):
        for sy in (-2.2, 2.95):
            add_wheel(f"BW_{sx}_{sy}", (sx, sy, 0.48), 0.48, 0.30, black, chrome)


def build_rescue_helicopter():
    red = make_mat("HeliRed", "#DC2626", 0.28, 0.25)
    white = make_mat("HeliWhite", "#F1F5F9", 0.30, 0.15)
    glass = make_mat("HeliGlass", "#0F172A", 0.08, 0.45)
    dark = make_mat("HeliDark", "#1F2937", 0.45, 0.75)
    glow = make_mat("SearchLight", "#FFFBEB", 0.1, 0.0, "#FEF3C7", 4.0)

    # Skids
    for sx in (-0.95, 0.95):
        add_cyl(f"Skid_{sx}", 0.06, 3.3, (sx, 0.2, 0.08), (math.pi / 2, 0, 0), 10, dark)
        for sy in (-0.65, 0.95):
            add_cyl(f"Strut_{sx}_{sy}", 0.05, 0.65, (sx * 0.82, sy, 0.38), (0, -0.35 if sx > 0 else 0.35, 0), 8, dark)
    # Cabin fuselage + stripe + glass nose
    add_box("Fuselage", (1.72, 3.25, 1.38), (0, 0.35, 1.32), mat=red, bevel=0.22)
    add_box("WhiteStripe", (1.78, 3.1, 0.28), (0, 0.35, 1.25), mat=white, bevel=0.04)
    add_sphere("NoseGlass", 0.84, (0, 1.85, 1.30), (0.92, 1.05, 0.76), 16, 10, glass)
    add_box("SideWin", (1.76, 1.45, 0.56), (0, 0.55, 1.56), mat=glass, bevel=0.04)
    # Tail boom + stabilizer + tail rotor
    add_cone("TailBoom", 0.42, 0.16, 3.6, (0, -2.95, 1.52), (-math.pi / 2, 0, 0), 10, red, True)
    add_box("TailFin", (0.12, 0.65, 1.25), (0, -4.65, 1.88), rot=(-0.2, 0, 0), mat=white, bevel=0.03)
    add_box("TailBlade1", (0.04, 0.12, 0.95), (0.16, -4.68, 2.02), mat=dark, bevel=0.005)
    add_box("TailBlade2", (0.04, 0.95, 0.12), (0.16, -4.68, 2.02), mat=dark, bevel=0.005)
    # Main rotor mast + 4 blades
    add_cyl("RotorMast", 0.16, 0.55, (0, 0.15, 2.25), (0, 0, 0), 12, dark)
    for angle in (0, math.pi / 2):
        add_box(f"MainBlade_{angle:.1f}", (5.8, 0.22, 0.05), (0, 0.15, 2.48), (0, 0, angle), mat=dark, bevel=0.01)
    add_sphere("Spotlight", 0.14, (0, 2.55, 0.82), (1, 1, 1), 10, 8, glow)


def build_military_tank():
    olive = make_mat("TankOlive", "#3F4F3A", 0.72, 0.22)
    dark = make_mat("TankTrack", "#1E2226", 0.82, 0.45)
    steel = make_mat("TankSteel", "#4B5563", 0.45, 0.75)

    # Tracks left & right
    for sx in (-1.28, 1.28):
        add_box(f"Track_{sx}", (0.58, 4.45, 0.76), (sx, 0, 0.42), mat=dark, bevel=0.14)
        for i in range(6):
            add_cyl(f"RoadW_{sx}_{i}", 0.28, 0.62, (sx, -1.7 + i * 0.68, 0.34), (0, math.pi / 2, 0), 12, steel)
    # Sloped armored hull
    add_box("Hull", (2.18, 4.35, 0.72), (0, 0, 0.88), mat=olive, bevel=0.08)
    add_box("FrontGlacis", (2.14, 0.82, 0.42), (0, 2.25, 0.80), rot=(0.45, 0, 0), mat=olive, bevel=0.04)
    # Turret + cupola + long cannon barrel
    add_box("Turret", (1.68, 2.15, 0.64), (0, -0.15, 1.54), mat=olive, bevel=0.12)
    add_cyl("Cupola", 0.36, 0.24, (-0.36, -0.45, 1.94), (0, 0, 0), 12, steel)
    add_box("Mantlet", (0.78, 0.42, 0.38), (0, 1.05, 1.56), mat=steel, bevel=0.04)
    add_cyl("Barrel", 0.10, 3.15, (0, 2.65, 1.58), (math.pi / 2, 0, 0), 14, steel)
    add_cyl("MuzzleBrake", 0.15, 0.36, (0, 4.22, 1.58), (math.pi / 2, 0, 0), 12, dark)


def build_speed_motorcycle():
    body = make_mat("BikeOrange", "#EA580C", 0.22, 0.35)
    dark = make_mat("BikeDark", "#181B22", 0.55, 0.55)
    chrome = make_mat("BikeChrome", "#CBD5E1", 0.18, 0.9)
    head = make_mat("BikeLed", "#F0F9FF", 0.1, 0.0, "#7DD3FC", 4.0)

    add_wheel("FrontW", (0, 0.82, 0.34), 0.34, 0.16, dark, chrome)
    add_wheel("RearW", (0, -0.82, 0.34), 0.34, 0.22, dark, chrome)
    add_box("Engine", (0.36, 0.72, 0.44), (0, -0.05, 0.46), mat=chrome, bevel=0.03)
    add_box("Fairing", (0.44, 0.95, 0.42), (0, 0.42, 0.76), rot=(-0.22, 0, 0), mat=body, bevel=0.08)
    add_box("SeatTail", (0.34, 0.92, 0.20), (0, -0.48, 0.78), rot=(0.14, 0, 0), mat=dark, bevel=0.05)
    add_cyl("ForkL", 0.035, 0.78, (-0.12, 0.68, 0.68), (0.36, 0, 0), 8, chrome)
    add_cyl("ForkR", 0.035, 0.78, (0.12, 0.68, 0.68), (0.36, 0, 0), 8, chrome)
    add_cyl("Handlebar", 0.025, 0.76, (0, 0.52, 1.04), (0, math.pi / 2, 0), 10, dark)
    add_box("Headlight", (0.24, 0.10, 0.14), (0, 0.92, 0.86), mat=head, bevel=0.02)
    add_cyl("Exhaust", 0.055, 0.68, (0.24, -0.68, 0.42), (1.35, 0, 0), 10, chrome)


# ---------------------------------------------------------------------------
# 2. BUILDINGS & SETS (8 assets)
# ---------------------------------------------------------------------------

def build_roblox_school_building():
    brick = make_mat("SchoolBrick", "#993B32", 0.82, 0.04)
    stone = make_mat("SchoolStone", "#D6D3D1", 0.76, 0.05)
    roof = make_mat("SchoolRoof", "#334155", 0.68, 0.18)
    win = make_mat("SchoolWin", "#FEF3C7", 0.15, 0.1, "#FBBF24", 1.4)
    door = make_mat("SchoolDoor", "#451A03", 0.7, 0.08)

    add_box("Foundation", (9.2, 5.2, 0.45), (0, 0, 0.225), mat=stone, bevel=0.03)
    add_box("MainBlock", (8.8, 4.6, 4.4), (0, 0, 2.65), mat=brick, bevel=0.05)
    add_box("Cornice", (9.1, 4.9, 0.28), (0, 0, 4.92), mat=stone, bevel=0.03)
    add_box("CenterGable", (3.4, 4.85, 1.35), (0, 0, 5.55), mat=brick, bevel=0.04)
    add_cyl("SchoolClock", 0.46, 0.14, (0, 2.46, 5.55), (math.pi / 2, 0, 0), 16, stone)
    # Entrance columns & steps
    add_box("Steps", (3.2, 1.1, 0.36), (0, 2.75, 0.18), mat=stone, bevel=0.02)
    add_box("PorticoRoof", (3.4, 1.25, 0.22), (0, 2.75, 2.92), mat=stone, bevel=0.03)
    for sx in (-1.35, -0.65, 0.65, 1.35):
        add_cyl(f"Col_{sx}", 0.14, 2.5, (sx, 3.15, 1.6), (0, 0, 0), 12, stone)
    add_box("Doors", (1.28, 0.12, 2.1), (0, 2.32, 1.42), mat=door, bevel=0.02)
    # Windows 2 floors
    for floor_z in (1.75, 3.65):
        for wx in (-3.3, -2.1, 2.1, 3.3):
            add_box(f"Win_{wx}_{floor_z}", (0.82, 0.12, 1.05), (wx, 2.32, floor_z), mat=win, bevel=0.015)
    # Flagpole
    add_cyl("FlagPole", 0.045, 3.6, (3.8, 2.8, 1.8), (0, 0, 0), 10, stone)
    add_box("Flag", (0.95, 0.04, 0.56), (4.28, 2.8, 3.25), mat=roof, bevel=0.005)


def build_police_station():
    concrete = make_mat("PolConc", "#CBD5E1", 0.78, 0.06)
    blue = make_mat("PolAccent", "#1E40AF", 0.42, 0.2)
    dark = make_mat("PolTrim", "#1E293B", 0.52, 0.35)
    glass = make_mat("PolGlass", "#38BDF8", 0.12, 0.25, "#0EA5E9", 0.9)
    beacon = make_mat("PolBeacon", "#60A5FA", 0.1, 0.0, "#3B82F6", 3.2)

    add_box("Base", (8.2, 5.2, 0.35), (0, 0, 0.175), mat=dark, bevel=0.03)
    add_box("Body", (7.8, 4.8, 4.2), (0, 0, 2.45), mat=concrete, bevel=0.05)
    add_box("BlueBand", (7.92, 4.92, 0.52), (0, 0, 4.25), mat=blue, bevel=0.03)
    add_box("RoofSign", (3.6, 0.28, 0.72), (0, 2.1, 4.92), mat=blue, bevel=0.03)
    add_box("SignGlow", (3.2, 0.32, 0.34), (0, 2.12, 4.92), mat=beacon, bevel=0.01)
    add_box("EntryCanopy", (3.0, 1.35, 0.22), (0, 2.85, 2.65), mat=dark, bevel=0.03)
    add_box("LobbyGlass", (2.4, 0.16, 2.2), (0, 2.42, 1.45), mat=glass, bevel=0.02)
    for wx in (-2.75, 2.75):
        for wz in (1.7, 3.25):
            add_box(f"PWin_{wx}_{wz}", (1.35, 0.14, 0.95), (wx, 2.42, wz), mat=glass, bevel=0.02)
    add_cyl("DishBase", 0.12, 0.65, (2.6, -1.2, 4.85), (0, 0, 0), 10, dark)
    add_cone("Dish", 0.62, 0.08, 0.24, (2.6, -1.0, 5.28), (0.85, 0, 0), 16, concrete, True)


def build_bank_building_vault():
    marble = make_mat("BankMarble", "#E7E5E4", 0.62, 0.05)
    trim = make_mat("BankTrim", "#A8A29E", 0.72, 0.08)
    gold = make_mat("BankGold", "#D4AF37", 0.22, 0.90)
    dark = make_mat("BankDoor", "#1C1917", 0.45, 0.6)

    add_box("Steps1", (8.4, 6.2, 0.25), (0, 0.3, 0.125), mat=trim, bevel=0.02)
    add_box("Steps2", (7.8, 5.6, 0.25), (0, 0.15, 0.375), mat=trim, bevel=0.02)
    add_box("MainHall", (7.4, 4.8, 4.2), (0, -0.35, 2.6), mat=marble, bevel=0.05)
    add_box("Entablature", (7.8, 5.6, 0.42), (0, 0.1, 4.85), mat=marble, bevel=0.04)
    # Classical pediment triangle peaking cleanly at center
    add_box("RoofL", (4.2, 5.7, 0.28), (-1.85, 0.1, 5.62), rot=(0, -0.36, 0), mat=trim, bevel=0.03)
    add_box("RoofR", (4.2, 5.7, 0.28), (1.85, 0.1, 5.62), rot=(0, 0.36, 0), mat=trim, bevel=0.03)
    add_box("GoldCrest", (1.6, 0.18, 0.52), (0, 2.92, 5.32), mat=gold, bevel=0.02)
    for sx in (-3.0, -1.2, 1.2, 3.0):
        add_cyl(f"BCol_{sx}", 0.26, 4.1, (sx, 2.55, 2.55), (0, 0, 0), 14, marble)
        add_box(f"BCap_{sx}", (0.68, 0.68, 0.22), (sx, 2.55, 4.58), mat=trim, bevel=0.02)
    add_box("GrandDoor", (1.8, 0.18, 2.65), (0, 2.06, 1.82), mat=dark, bevel=0.03)
    add_box("DoorFrame", (2.1, 0.22, 2.85), (0, 2.02, 1.92), mat=gold, bevel=0.03)


def build_hospital_clinic():
    white = make_mat("HospWhite", "#F8FAFC", 0.58, 0.05)
    teal = make_mat("HospTeal", "#0D9488", 0.42, 0.12)
    glass = make_mat("HospGlass", "#BAE6FD", 0.12, 0.25, "#38BDF8", 0.85)
    red = make_mat("CrossRed", "#EF4444", 0.2, 0.0, "#EF4444", 2.8)

    add_box("Base", (8.6, 5.2, 0.28), (0, 0, 0.14), mat=teal, bevel=0.03)
    add_box("Main", (8.2, 4.8, 5.2), (0, 0, 2.88), mat=white, bevel=0.06)
    add_box("RoofBand", (8.35, 4.95, 0.38), (0, 0, 5.42), mat=teal, bevel=0.03)
    add_box("AmbCanopy", (3.6, 2.2, 0.24), (0, 3.35, 2.75), mat=white, bevel=0.03)
    for sx in (-1.55, 1.55):
        add_cyl(f"CanCol_{sx}", 0.14, 2.5, (sx, 4.25, 1.48), (0, 0, 0), 12, teal)
    # Glowing red cross emblem
    add_box("CrossV", (0.34, 0.14, 1.15), (0, 2.46, 4.35), mat=red, bevel=0.02)
    add_box("CrossH", (1.15, 0.14, 0.34), (0, 2.46, 4.35), mat=red, bevel=0.02)
    add_box("EntryGlass", (2.4, 0.14, 2.3), (0, 2.42, 1.42), mat=glass, bevel=0.02)
    for wz in (1.7, 3.15, 4.55):
        for wx in (-2.9, 2.9):
            add_box(f"HWin_{wx}_{wz}", (1.4, 0.14, 0.88), (wx, 2.42, wz), mat=glass, bevel=0.015)


def build_prison_cell_block():
    conc = make_mat("CellConc", "#64748B", 0.90, 0.04)
    iron = make_mat("CellIron", "#1E293B", 0.38, 0.82)
    mat_bed = make_mat("CellBed", "#E2E8F0", 0.85, 0.02)
    steel = make_mat("CellSteel", "#94A3B8", 0.25, 0.88)

    # Floor + 3 walls + ceiling slab (open front with bars for filming!)
    add_box("Floor", (3.8, 3.4, 0.22), (0, 0, 0.11), mat=conc, bevel=0.02)
    add_box("BackWall", (3.8, 0.22, 3.1), (0, -1.6, 1.66), mat=conc, bevel=0.02)
    add_box("LeftWall", (0.22, 3.4, 3.1), (-1.8, 0, 1.66), mat=conc, bevel=0.02)
    add_box("RightWall", (0.22, 3.4, 3.1), (1.8, 0, 1.66), mat=conc, bevel=0.02)
    add_box("TopBeam", (3.8, 0.26, 0.28), (0, 1.6, 3.08), mat=iron, bevel=0.02)
    # Front iron bars
    for i in range(11):
        bx = -1.55 + i * 0.31
        add_cyl(f"Bar_{i}", 0.032, 2.88, (bx, 1.6, 1.62), (0, 0, 0), 8, iron)
    add_box("LockBox", (0.26, 0.16, 0.34), (0.35, 1.6, 1.35), mat=iron, bevel=0.015)
    # Bunk bed on left wall
    add_box("BedFrame", (0.95, 2.05, 0.10), (-1.18, -0.35, 0.68), mat=iron, bevel=0.015)
    add_box("Mattress", (0.88, 1.96, 0.18), (-1.18, -0.35, 0.82), mat=mat_bed, bevel=0.04)
    add_box("Pillow", (0.65, 0.36, 0.14), (-1.18, -1.12, 0.96), mat=mat_bed, bevel=0.04)
    # Metal toilet/sink in back right corner
    add_cyl("Toilet", 0.24, 0.45, (1.28, -1.18, 0.44), (0, 0, 0), 12, steel)
    add_box("Sink", (0.48, 0.36, 0.24), (1.35, -0.45, 0.98), mat=steel, bevel=0.02)


def build_medieval_castle_tower():
    stone = make_mat("CastStone", "#6B7280", 0.88, 0.05)
    dark_s = make_mat("CastDark", "#374151", 0.86, 0.08)
    wood = make_mat("CastWood", "#4A2E1B", 0.82, 0.05)
    banner = make_mat("CastRed", "#B91C1C", 0.72, 0.04)
    flame = make_mat("TorchFlame", "#FDE047", 0.2, 0.0, "#F97316", 4.5)

    add_box("BasePlinth", (4.2, 4.2, 0.65), (0, 0, 0.325), mat=dark_s, bevel=0.05)
    add_box("TowerBody", (3.6, 3.6, 5.4), (0, 0, 3.3), mat=stone, bevel=0.06)
    add_box("ParapetFloor", (4.15, 4.15, 0.35), (0, 0, 6.15), mat=dark_s, bevel=0.04)
    # Crenellations around top
    for sx in (-1.8, -0.6, 0.6, 1.8):
        add_box(f"CrenF_{sx}", (0.65, 0.38, 0.75), (sx, 1.88, 6.68), mat=stone, bevel=0.03)
        add_box(f"CrenB_{sx}", (0.65, 0.38, 0.75), (sx, -1.88, 6.68), mat=stone, bevel=0.03)
    for sy in (-0.6, 0.6):
        add_box(f"CrenL_{sy}", (0.38, 0.65, 0.75), (-1.88, sy, 6.68), mat=stone, bevel=0.03)
        add_box(f"CrenR_{sy}", (0.38, 0.65, 0.75), (1.88, sy, 6.68), mat=stone, bevel=0.03)
    # Wooden gate + torches + crimson banner
    add_box("GateWood", (1.48, 0.18, 2.25), (0, 1.82, 1.55), mat=wood, bevel=0.03)
    add_box("Banner", (0.76, 0.06, 2.1), (0, 1.88, 4.35), mat=banner, bevel=0.01)
    for sx in (-1.15, 1.15):
        add_cyl(f"Torch_{sx}", 0.06, 0.55, (sx, 1.98, 2.35), (0.32, 0, 0), 8, wood)
        add_ico(f"Flame_{sx}", 0.14, (sx, 2.08, 2.66), (0.8, 0.8, 1.4), 1, flame)


def build_finnish_snow_cabin():
    log = make_mat("LogWood", "#5C3A21", 0.84, 0.04)
    snow = make_mat("CabinSnow", "#F1F5F9", 0.72, 0.02)
    stone = make_mat("ChimStone", "#4B5563", 0.88, 0.05)
    glow = make_mat("WarmWin", "#FEF3C7", 0.15, 0.0, "#F59E0B", 2.8)
    door = make_mat("DoorWood", "#3B2313", 0.78, 0.06)

    add_box("Foundation", (5.4, 4.4, 0.36), (0, 0, 0.18), mat=stone, bevel=0.04)
    # Stacked log courses
    for i in range(7):
        z = 0.54 + i * 0.34
        add_box(f"LogF_{i}", (5.3, 0.32, 0.32), (0, 1.85, z), mat=log, bevel=0.08)
        add_box(f"LogB_{i}", (5.3, 0.32, 0.32), (0, -1.85, z), mat=log, bevel=0.08)
        add_box(f"LogL_{i}", (0.32, 4.1, 0.32), (-2.35, 0, z), mat=log, bevel=0.08)
        add_box(f"LogR_{i}", (0.32, 4.1, 0.32), (2.35, 0, z), mat=log, bevel=0.08)
    add_box("CoreFill", (4.5, 3.5, 2.35), (0, 0, 1.55), mat=log, bevel=0.02)
    # Snow-covered pitched gable roof peaking cleanly at center ridge
    add_box("RoofSlope1", (5.9, 2.75, 0.24), (0, 1.05, 3.42), rot=(-0.55, 0, 0), mat=log, bevel=0.03)
    add_box("RoofSlope2", (5.9, 2.75, 0.24), (0, -1.05, 3.42), rot=(0.55, 0, 0), mat=log, bevel=0.03)
    add_box("SnowCap1", (6.0, 2.82, 0.22), (0, 1.08, 3.62), rot=(-0.55, 0, 0), mat=snow, bevel=0.08)
    add_box("SnowCap2", (6.0, 2.82, 0.22), (0, -1.08, 3.62), rot=(0.55, 0, 0), mat=snow, bevel=0.08)
    add_box("Chimney", (0.72, 0.72, 2.1), (1.45, -0.75, 4.05), mat=stone, bevel=0.04)
    add_box("Door", (0.96, 0.14, 1.85), (-0.95, 2.02, 1.28), mat=door, bevel=0.02)
    add_box("WinGlow", (1.15, 0.12, 0.92), (1.05, 2.02, 1.62), mat=glow, bevel=0.02)


def build_city_skyscraper_block():
    steel = make_mat("SkySteel", "#1E293B", 0.36, 0.72)
    glass = make_mat("SkyGlass", "#38BDF8", 0.10, 0.45, "#0284C7", 0.65)
    warm = make_mat("SkyWarm", "#FDE68A", 0.12, 0.15, "#F59E0B", 1.35)
    red_b = make_mat("AvBeacon", "#EF4444", 0.1, 0.0, "#EF4444", 4.5)

    add_box("Podium", (5.6, 5.6, 1.4), (0, 0, 0.7), mat=steel, bevel=0.04)
    add_box("TowerCore", (4.8, 4.8, 9.2), (0, 0, 5.9), mat=steel, bevel=0.06)
    # Lit glass window bands
    for f in range(7):
        z = 2.1 + f * 1.15
        m = warm if (f % 3 == 1) else glass
        add_box(f"Band_{f}", (4.92, 4.92, 0.68), (0, 0, z), mat=m, bevel=0.01)
    add_box("RoofDeck", (4.2, 4.2, 0.36), (0, 0, 10.68), mat=steel, bevel=0.03)
    add_cyl("Spire", 0.08, 2.4, (0, 0, 12.0), (0, 0, 0), 10, steel)
    add_sphere("Beacon", 0.14, (0, 0, 13.25), (1, 1, 1), 10, 8, red_b)


# ---------------------------------------------------------------------------
# 3. INTERIORS & FURNITURE (8 assets)
# ---------------------------------------------------------------------------

def build_classroom_desk_chair():
    wood = make_mat("DeskWood", "#B08252", 0.66, 0.04)
    metal = make_mat("DeskMetal", "#334155", 0.36, 0.8)
    paper = make_mat("Notebook", "#F8FAFC", 0.85, 0.0)
    cover = make_mat("CoverBlue", "#2563EB", 0.55, 0.05)

    # Desk
    add_box("DeskTop", (0.95, 0.62, 0.06), (0, 0.25, 0.76), mat=wood, bevel=0.015)
    add_box("Cubby", (0.82, 0.48, 0.14), (0, 0.25, 0.66), mat=metal, bevel=0.01)
    for sx in (-0.42, 0.42):
        for sy in (0.0, 0.50):
            add_cyl(f"DLeg_{sx}_{sy}", 0.022, 0.74, (sx, sy, 0.37), (0, 0, 0), 8, metal)
    # Notebook on desk
    add_box("Book", (0.28, 0.34, 0.025), (-0.12, 0.24, 0.805), rot=(0, 0, 0.18), mat=cover, bevel=0.005)
    add_box("Pages", (0.26, 0.32, 0.02), (-0.12, 0.24, 0.81), rot=(0, 0, 0.18), mat=paper, bevel=0.002)
    # Chair behind desk
    add_box("Seat", (0.48, 0.46, 0.05), (0, -0.34, 0.46), mat=wood, bevel=0.015)
    add_box("Backrest", (0.48, 0.05, 0.36), (0, -0.55, 0.74), mat=wood, bevel=0.015)
    for sx in (-0.20, 0.20):
        add_cyl(f"CLegF_{sx}", 0.018, 0.45, (sx, -0.14, 0.225), (0, 0, 0), 8, metal)
        add_cyl(f"CLegB_{sx}", 0.018, 0.84, (sx, -0.54, 0.42), (0, 0, 0), 8, metal)


def build_courtroom_judge_bench():
    mahog = make_mat("Mahogany", "#4A2218", 0.42, 0.06)
    trim = make_mat("TrimWood", "#6E3524", 0.38, 0.08)
    brass = make_mat("Brass", "#D4AF37", 0.22, 0.90)
    dark = make_mat("MicBlack", "#18181B", 0.4, 0.6)

    add_box("Platform", (3.2, 1.8, 0.28), (0, 0, 0.14), mat=mahog, bevel=0.02)
    add_box("FrontPanel", (2.8, 0.22, 1.18), (0, 0.62, 0.86), mat=mahog, bevel=0.03)
    add_box("SideL", (0.22, 1.35, 1.18), (-1.3, 0.02, 0.86), mat=mahog, bevel=0.03)
    add_box("SideR", (0.22, 1.35, 1.18), (1.3, 0.02, 0.86), mat=mahog, bevel=0.03)
    add_box("BenchTop", (2.96, 0.76, 0.10), (0, 0.42, 1.48), mat=trim, bevel=0.02)
    add_box("CarvedSeal", (0.58, 0.06, 0.58), (0, 0.75, 0.95), mat=brass, bevel=0.02)
    # Gavel + sounding block + mic
    add_cyl("SoundBlock", 0.11, 0.04, (0.62, 0.42, 1.55), (0, 0, 0), 14, trim)
    add_cyl("GavelHead", 0.045, 0.14, (0.62, 0.42, 1.62), (0, math.pi / 2, 0.4), 12, mahog)
    add_cyl("GavelHandle", 0.018, 0.26, (0.52, 0.32, 1.60), (math.pi / 2, 0, -0.8), 10, brass)
    add_cyl("MicStem", 0.012, 0.32, (-0.35, 0.48, 1.68), (-0.35, 0, 0), 8, dark)
    add_sphere("MicHead", 0.04, (-0.35, 0.38, 1.82), (1, 1, 1), 10, 8, brass)


def build_hospital_bed_monitor():
    white = make_mat("MedWhite", "#F1F5F9", 0.55, 0.06)
    teal = make_mat("MedTeal", "#14B8A6", 0.72, 0.02)
    steel = make_mat("MedSteel", "#94A3B8", 0.24, 0.88)
    screen = make_mat("EcgScreen", "#064E3B", 0.15, 0.1, "#10B981", 2.2)

    add_box("Frame", (1.06, 2.15, 0.14), (0, 0, 0.54), mat=steel, bevel=0.02)
    add_box("Mattress", (0.98, 2.04, 0.22), (0, 0, 0.72), mat=white, bevel=0.05)
    add_box("Blanket", (1.02, 1.38, 0.24), (0, -0.34, 0.74), mat=teal, bevel=0.05)
    add_box("Pillow", (0.72, 0.38, 0.15), (0, 0.76, 0.88), mat=white, bevel=0.05)
    add_box("Headboard", (1.08, 0.08, 0.78), (0, 1.08, 0.88), mat=white, bevel=0.02)
    add_box("Footboard", (1.08, 0.08, 0.56), (0, -1.08, 0.76), mat=white, bevel=0.02)
    for sx in (-0.48, 0.48):
        for sy in (-0.98, 0.98):
            add_cyl(f"BLeg_{sx}_{sy}", 0.035, 0.52, (sx, sy, 0.26), (0, 0, 0), 8, steel)
    # Vital monitor stand next to bed
    add_cyl("MonStand", 0.03, 1.35, (0.88, 0.65, 0.68), (0, 0, 0), 10, steel)
    add_cyl("MonBase", 0.26, 0.06, (0.88, 0.65, 0.03), (0, 0, 0), 12, steel)
    add_box("MonBox", (0.42, 0.22, 0.34), (0.88, 0.65, 1.48), rot=(0, 0, -0.35), mat=white, bevel=0.02)
    add_box("MonScreen", (0.34, 0.04, 0.24), (0.84, 0.54, 1.48), rot=(0, 0, -0.35), mat=screen, bevel=0.005)


def build_office_boss_desk():
    walnut = make_mat("Walnut", "#3E2723", 0.38, 0.08)
    leather = make_mat("Leather", "#18181B", 0.48, 0.08)
    metal = make_mat("DeskChrome", "#CBD5E1", 0.2, 0.9)
    screen = make_mat("MonBlue", "#1E3A8A", 0.1, 0.1, "#38BDF8", 1.8)
    lamp_g = make_mat("LampWarm", "#FEF3C7", 0.1, 0.0, "#FBBF24", 3.0)

    add_box("Top", (1.95, 0.92, 0.08), (0, 0.15, 0.76), mat=walnut, bevel=0.02)
    add_box("DrawerL", (0.48, 0.82, 0.72), (-0.68, 0.15, 0.36), mat=walnut, bevel=0.02)
    add_box("DrawerR", (0.48, 0.82, 0.72), (0.68, 0.15, 0.36), mat=walnut, bevel=0.02)
    # Dual monitors
    for sx, rz in ((-0.32, -0.18), (0.32, 0.18)):
        add_box(f"Mon_{sx}", (0.58, 0.05, 0.36), (sx, 0.36, 1.06), rot=(0, 0, rz), mat=leather, bevel=0.01)
        add_box(f"Scr_{sx}", (0.52, 0.03, 0.30), (sx, 0.33, 1.06), rot=(0, 0, rz), mat=screen, bevel=0.005)
        add_cyl(f"Stand_{sx}", 0.03, 0.18, (sx, 0.38, 0.86), (0, 0, 0), 8, metal)
    # Lamp
    add_cyl("LampBase", 0.10, 0.04, (0.78, 0.32, 0.82), (0, 0, 0), 10, metal)
    add_cyl("LampNeck", 0.018, 0.36, (0.78, 0.32, 0.98), (0.2, 0, 0), 8, metal)
    add_cone("LampShade", 0.12, 0.05, 0.14, (0.78, 0.25, 1.15), (0.3, 0, 0), 12, lamp_g, True)
    # Executive chair
    add_cyl("ChairPed", 0.04, 0.44, (0, -0.58, 0.24), (0, 0, 0), 10, metal)
    add_cyl("ChairBase", 0.34, 0.05, (0, -0.58, 0.04), (0, 0, 0), 5, metal)
    add_box("ChairSeat", (0.58, 0.56, 0.12), (0, -0.58, 0.48), mat=leather, bevel=0.04)
    add_box("ChairBack", (0.56, 0.12, 0.78), (0, -0.84, 0.88), mat=leather, bevel=0.04)


def build_cozy_bedroom_set():
    oak = make_mat("OakWood", "#7C5233", 0.72, 0.04)
    sheet = make_mat("Sheet", "#F8FAFC", 0.84, 0.0)
    quilt = make_mat("Quilt", "#3B82F6", 0.86, 0.0)
    rug = make_mat("Rug", "#991B1B", 0.92, 0.0)
    lamp = make_mat("BedLamp", "#FEF3C7", 0.2, 0.0, "#F59E0B", 2.4)

    add_box("Rug", (2.6, 2.4, 0.025), (0.15, 0, 0.0125), mat=rug, bevel=0.008)
    add_box("BedFrame", (1.65, 2.15, 0.28), (-0.25, 0, 0.26), mat=oak, bevel=0.03)
    add_box("Headboard", (1.72, 0.12, 1.05), (-0.25, -1.04, 0.62), mat=oak, bevel=0.03)
    add_box("Mattress", (1.55, 2.02, 0.24), (-0.25, 0, 0.48), mat=sheet, bevel=0.06)
    add_box("Blanket", (1.60, 1.38, 0.26), (-0.25, 0.32, 0.50), mat=quilt, bevel=0.06)
    for sx in (-0.62, 0.12):
        add_box(f"Pil_{sx}", (0.62, 0.38, 0.16), (sx, -0.74, 0.66), mat=sheet, bevel=0.05)
    # Nightstand + warm lamp
    add_box("Nightstand", (0.56, 0.48, 0.54), (1.02, -0.78, 0.27), mat=oak, bevel=0.02)
    add_cyl("LampStem", 0.06, 0.22, (1.02, -0.78, 0.65), (0, 0, 0), 10, oak)
    add_cone("LampShade", 0.18, 0.11, 0.24, (1.02, -0.78, 0.86), (0, 0, 0), 14, lamp, True)


def build_bank_vault_door():
    steel = make_mat("VaultSteel", "#64748B", 0.30, 0.88)
    dark = make_mat("VaultDark", "#1E293B", 0.42, 0.82)
    gold = make_mat("VaultBrass", "#D4AF37", 0.22, 0.92)
    green = make_mat("KeypadOk", "#10B981", 0.1, 0.0, "#10B981", 3.0)

    add_box("OuterFrame", (3.2, 0.55, 3.2), (0, 0, 1.6), mat=dark, bevel=0.06)
    add_cyl("MainDoor", 1.28, 0.42, (0, 0.16, 1.6), (math.pi / 2, 0, 0), 28, steel)
    add_torus("DoorRim", 1.26, 0.09, (0, 0.36, 1.6), (math.pi / 2, 0, 0), 28, 10, dark)
    add_torus("WheelRim", 0.42, 0.045, (0, 0.48, 1.6), (math.pi / 2, 0, 0), 20, 8, gold)
    for i in range(6):
        a = i * (math.pi / 3)
        add_cyl(f"Spoke_{i}", 0.025, 0.82, (0, 0.48, 1.6), (0, a, 0), 8, gold)
        add_cyl(f"Bolt_{i}", 0.06, 0.28, (math.cos(a) * 1.15, 0.26, 1.6 + math.sin(a) * 1.15), (0, a + math.pi / 2, 0), 10, gold)
    add_box("Keypad", (0.28, 0.12, 0.42), (1.36, 0.30, 1.55), mat=dark, bevel=0.015)
    add_box("KeypadLed", (0.16, 0.04, 0.08), (1.36, 0.37, 1.68), mat=green, bevel=0.005)


def build_dining_feast_table():
    wood = make_mat("FeastWood", "#5A3820", 0.64, 0.05)
    gold = make_mat("GobletGold", "#EAB308", 0.22, 0.90)
    plate = make_mat("PlateWhite", "#F1F5F9", 0.32, 0.05)
    flame = make_mat("CandleF", "#FEF08A", 0.1, 0.0, "#F97316", 4.0)

    add_box("TableTop", (2.6, 1.15, 0.10), (0, 0, 0.84), mat=wood, bevel=0.025)
    for sx in (-1.05, 1.05):
        for sy in (-0.42, 0.42):
            add_box(f"TLeg_{sx}_{sy}", (0.12, 0.12, 0.82), (sx, sy, 0.41), mat=wood, bevel=0.015)
    # 4 chairs
    for sx in (-0.65, 0.65):
        for sy, rotz in ((-0.88, 0), (0.88, math.pi)):
            add_box(f"ChS_{sx}_{sy}", (0.48, 0.46, 0.07), (sx, sy, 0.46), mat=wood, bevel=0.015)
            add_box(f"ChB_{sx}_{sy}", (0.48, 0.07, 0.52), (sx, sy + (-0.21 if sy < 0 else 0.21), 0.74), mat=wood, bevel=0.015)
            add_cyl(f"Plate_{sx}_{sy}", 0.16, 0.02, (sx, sy * 0.42, 0.90), (0, 0, 0), 14, plate)
            add_cyl(f"Gob_{sx}_{sy}", 0.045, 0.14, (sx + 0.18, sy * 0.38, 0.96), (0, 0, 0), 10, gold)
    # Center candelabra
    add_cyl("CandStem", 0.04, 0.36, (0, 0, 1.07), (0, 0, 0), 10, gold)
    add_box("CandArm", (0.44, 0.04, 0.04), (0, 0, 1.24), mat=gold, bevel=0.008)
    for cx in (-0.20, 0, 0.20):
        add_cyl(f"Wax_{cx}", 0.025, 0.14, (cx, 0, 1.32), (0, 0, 0), 8, plate)
        add_ico(f"Flm_{cx}", 0.04, (cx, 0, 1.42), (0.7, 0.7, 1.5), 1, flame)


def build_cinema_couch_tv_set():
    sofa = make_mat("SofaSlate", "#334155", 0.86, 0.02)
    wood = make_mat("TvWood", "#4A3121", 0.62, 0.05)
    dark = make_mat("TvBlack", "#111317", 0.28, 0.45)
    screen = make_mat("TvGlow", "#1D4ED8", 0.1, 0.1, "#60A5FA", 1.8)

    # Sofa
    add_box("SofaBase", (2.2, 0.92, 0.36), (0, -1.15, 0.22), mat=sofa, bevel=0.06)
    add_box("SofaBack", (2.2, 0.26, 0.62), (0, -1.48, 0.66), mat=sofa, bevel=0.06)
    for sx in (-1.0, 1.0):
        add_box(f"Arm_{sx}", (0.24, 0.92, 0.48), (sx, -1.15, 0.46), mat=sofa, bevel=0.05)
    # Coffee table
    add_box("CoffeeTop", (1.25, 0.62, 0.06), (0, 0.05, 0.42), mat=wood, bevel=0.015)
    for sx in (-0.54, 0.54):
        for sy in (-0.20, 0.30):
            add_cyl(f"CLeg_{sx}_{sy}", 0.03, 0.40, (sx, sy, 0.20), (0, 0, 0), 8, dark)
    # TV Console + flat screen
    add_box("TvStand", (1.9, 0.46, 0.48), (0, 1.25, 0.24), mat=wood, bevel=0.02)
    add_box("TvFrame", (1.68, 0.09, 0.96), (0, 1.28, 1.08), mat=dark, bevel=0.02)
    add_box("TvScreen", (1.58, 0.04, 0.86), (0, 1.22, 1.08), mat=screen, bevel=0.005)


# ---------------------------------------------------------------------------
# 4. WEAPONS & GEAR (8 assets)
# ---------------------------------------------------------------------------

def build_mosin_sniper_rifle():
    wood = make_mat("MosinWood", "#6B3E26", 0.72, 0.04)
    steel = make_mat("MosinSteel", "#272C36", 0.32, 0.88)
    brass = make_mat("MosinBrass", "#B4782B", 0.26, 0.88)

    # Mounted vertically-tilted on display bipod so easy to inspect & grab
    add_box("StockButt", (0.065, 0.48, 0.14), (0, -0.45, 0.28), rot=(-0.08, 0, 0), mat=wood, bevel=0.014)
    add_box("ForeStock", (0.062, 0.68, 0.09), (0, 0.14, 0.32), mat=wood, bevel=0.012)
    add_cyl("Barrel", 0.022, 0.98, (0, 0.42, 0.36), (math.pi / 2, 0, 0), 12, steel)
    add_box("Receiver", (0.068, 0.26, 0.085), (0, -0.06, 0.36), mat=steel, bevel=0.01)
    add_cyl("BoltHandle", 0.014, 0.09, (0.055, -0.10, 0.36), (0, math.pi / 2, 0), 8, steel)
    add_box("FrontSight", (0.018, 0.03, 0.055), (0, 0.88, 0.40), mat=steel, bevel=0.004)
    for by in (0.12, 0.42):
        add_box(f"Band_{by}", (0.072, 0.03, 0.10), (0, by, 0.33), mat=brass, bevel=0.005)
    # Stand
    add_box("StandBase", (0.28, 0.72, 0.04), (0, 0.0, 0.02), mat=steel, bevel=0.008)
    for sy in (-0.28, 0.28):
        add_cyl(f"StPost_{sy}", 0.016, 0.28, (0, sy, 0.16), (0, 0, 0), 8, steel)


def build_katana_glowing_blade():
    blade = make_mat("KatanaSteel", "#E2E8F0", 0.14, 0.94, "#38BDF8", 0.45)
    hilt = make_mat("KatanaWrap", "#1E1B4B", 0.82, 0.04)
    gold = make_mat("TsubaGold", "#D4AF37", 0.22, 0.92)
    stand = make_mat("KatStand", "#18181B", 0.45, 0.12)

    # Stand
    add_box("StandBase", (0.24, 0.95, 0.05), (0, 0, 0.025), mat=stand, bevel=0.01)
    for sy in (-0.36, 0.36):
        add_box(f"Crutch_{sy}", (0.06, 0.08, 0.34), (0, sy, 0.20), mat=stand, bevel=0.01)
    # Katana resting horizontally
    add_box("Blade", (0.018, 1.05, 0.052), (0, 0.22, 0.40), mat=blade, bevel=0.004)
    add_cyl("Tsuba", 0.075, 0.018, (0, -0.32, 0.40), (math.pi / 2, 0, 0), 14, gold)
    add_cyl("Hilt", 0.028, 0.36, (0, -0.51, 0.40), (math.pi / 2, 0, 0), 10, hilt)
    add_cyl("Pommel", 0.032, 0.035, (0, -0.70, 0.40), (math.pi / 2, 0, 0), 10, gold)


def build_medieval_greatsword_shield():
    steel = make_mat("KnightSteel", "#CBD5E1", 0.20, 0.92)
    gold = make_mat("KnightGold", "#EAB308", 0.22, 0.92)
    blue = make_mat("ShieldBlue", "#1D4ED8", 0.48, 0.15)
    grip = make_mat("LeatherG", "#3F2314", 0.8, 0.04)

    # Greatsword standing upright
    add_box("SwordBlade", (0.11, 0.028, 1.25), (-0.32, 0, 0.92), mat=steel, bevel=0.006)
    add_box("Crossguard", (0.44, 0.06, 0.07), (-0.32, 0, 0.30), mat=gold, bevel=0.012)
    add_cyl("SwordGrip", 0.028, 0.26, (-0.32, 0, 0.16), (0, 0, 0), 10, grip)
    add_sphere("Pommel", 0.055, (-0.32, 0, 0.04), (1, 1, 1), 10, 8, gold)
    # Heater Shield standing beside it
    add_box("ShieldBody", (0.68, 0.07, 0.88), (0.34, 0, 0.48), rot=(-0.12, 0, 0), mat=blue, bevel=0.03)
    add_box("ShieldCrossV", (0.12, 0.09, 0.78), (0.34, 0.01, 0.48), rot=(-0.12, 0, 0), mat=gold, bevel=0.015)
    add_box("ShieldCrossH", (0.58, 0.09, 0.12), (0.34, 0.01, 0.56), rot=(-0.12, 0, 0), mat=gold, bevel=0.015)
    add_sphere("ShieldBoss", 0.10, (0.34, 0.06, 0.56), (1, 0.5, 1), 12, 8, steel)


def build_tactical_assault_rifle():
    dark = make_mat("TacBlack", "#181C24", 0.42, 0.65)
    tan = make_mat("TacTan", "#786954", 0.68, 0.12)
    optic = make_mat("HoloRed", "#EF4444", 0.1, 0.0, "#EF4444", 3.5)

    add_box("Receiver", (0.07, 0.38, 0.13), (0, 0, 0.32), mat=dark, bevel=0.012)
    add_box("Handguard", (0.065, 0.36, 0.085), (0, 0.36, 0.33), mat=tan, bevel=0.01)
    add_box("Stock", (0.06, 0.28, 0.14), (0, -0.34, 0.30), mat=tan, bevel=0.012)
    add_box("Mag", (0.05, 0.10, 0.24), (0, 0.08, 0.15), rot=(-0.22, 0, 0), mat=dark, bevel=0.008)
    add_box("Grip", (0.048, 0.08, 0.18), (0, -0.14, 0.18), rot=(0.28, 0, 0), mat=dark, bevel=0.008)
    add_cyl("Suppressor", 0.028, 0.26, (0, 0.66, 0.34), (math.pi / 2, 0, 0), 12, dark)
    add_box("HoloBody", (0.055, 0.11, 0.08), (0, 0.04, 0.43), mat=dark, bevel=0.008)
    add_box("HoloDot", (0.03, 0.02, 0.03), (0, 0.04, 0.43), mat=optic, bevel=0.002)
    add_box("Base", (0.24, 0.56, 0.03), (0, 0.06, 0.015), mat=dark, bevel=0.005)


def build_arcane_magic_staff():
    wood = make_mat("StaffOak", "#3F2617", 0.78, 0.05)
    gold = make_mat("RuneGold", "#F59E0B", 0.22, 0.90)
    crystal = make_mat("ArcaneViolet", "#C084FC", 0.10, 0.1, "#A855F7", 4.2)

    add_cyl("Shaft", 0.038, 1.85, (0, 0, 0.95), (0, 0, 0), 10, wood)
    add_torus("Ring1", 0.14, 0.022, (0, 0, 1.98), (math.pi / 2, 0, 0), 18, 8, gold)
    add_torus("Ring2", 0.19, 0.018, (0, 0, 1.98), (math.pi / 2, 0.5, 0.7), 18, 8, gold)
    add_ico("Crystal", 0.12, (0, 0, 1.98), (0.75, 0.75, 1.55), 1, crystal)
    for a in (0, 2.09, 4.18):
        add_box(f"Claw_{a:.1f}", (0.03, 0.03, 0.24), (math.cos(a) * 0.10, math.sin(a) * 0.10, 1.90),
                (math.sin(a) * 0.3, -math.cos(a) * 0.3, 0), mat=gold, bevel=0.005)


def build_cyber_plasma_blade():
    carbon = make_mat("CyberCarb", "#181C24", 0.35, 0.8)
    cyan = make_mat("PlasmaCyan", "#67E8F9", 0.08, 0.0, "#06B6D4", 5.0)
    chrome = make_mat("CyberChrome", "#94A3B8", 0.18, 0.92)

    add_cyl("Hilt", 0.034, 0.34, (0, 0, 0.20), (0, 0, 0), 12, carbon)
    add_cyl("Emitter", 0.052, 0.08, (0, 0, 0.40), (0, 0, 0), 12, chrome)
    add_box("GuardL", (0.14, 0.03, 0.05), (-0.09, 0, 0.43), rot=(0, 0.25, 0), mat=carbon, bevel=0.006)
    add_box("GuardR", (0.14, 0.03, 0.05), (0.09, 0, 0.43), rot=(0, -0.25, 0), mat=carbon, bevel=0.006)
    add_box("PlasmaCore", (0.055, 0.022, 1.15), (0, 0, 1.02), mat=cyan, bevel=0.008)
    add_cyl("BasePad", 0.16, 0.04, (0, 0, 0.02), (0, 0, 0), 14, carbon)


def build_golden_crown_scepter():
    gold = make_mat("RoyGold", "#F59E0B", 0.18, 0.95)
    velvet = make_mat("RoyRed", "#7F1D1D", 0.90, 0.02)
    ruby = make_mat("Ruby", "#EF4444", 0.08, 0.1, "#DC2626", 1.8)
    sapph = make_mat("Sapphire", "#3B82F6", 0.08, 0.1, "#2563EB", 1.8)

    add_box("Cushion", (0.72, 0.72, 0.16), (0, 0, 0.08), mat=velvet, bevel=0.06)
    add_torus("CrownBand", 0.22, 0.04, (0, 0, 0.20), (0, 0, 0), 22, 10, gold)
    for i in range(8):
        a = i * (math.pi / 4)
        add_cone(f"Spire_{i}", 0.042, 0.008, 0.16, (math.cos(a) * 0.22, math.sin(a) * 0.22, 0.30), (0, 0, 0), 6, gold)
        gem_m = ruby if i % 2 == 0 else sapph
        add_ico(f"Gem_{i}", 0.026, (math.cos(a) * 0.25, math.sin(a) * 0.25, 0.20), (1, 1, 1), 1, gem_m)
    # Scepter resting diagonally
    add_cyl("ScepterRod", 0.024, 0.85, (0.48, 0, 0.26), (0, 0.45, 0), 10, gold)
    add_ico("ScepterOrb", 0.08, (0.65, 0, 0.62), (1, 1, 1), 1, ruby)


def build_tactical_backpack_radio():
    canvas = make_mat("PackOlive", "#4D5D3B", 0.86, 0.04)
    strap = make_mat("StrapDark", "#27272A", 0.78, 0.1)
    metal = make_mat("Buckle", "#94A3B8", 0.3, 0.85)
    led = make_mat("RadioLed", "#22C55E", 0.1, 0.0, "#22C55E", 3.5)

    add_box("MainPack", (0.48, 0.28, 0.64), (0, 0, 0.34), mat=canvas, bevel=0.05)
    add_box("FrontPouch", (0.38, 0.14, 0.30), (0, 0.18, 0.24), mat=canvas, bevel=0.03)
    add_cyl("Bedroll", 0.10, 0.52, (0, 0.02, 0.72), (0, math.pi / 2, 0), 12, strap)
    for sx in (-0.16, 0.16):
        add_box(f"Strap_{sx}", (0.06, 0.04, 0.56), (sx, -0.15, 0.36), mat=strap, bevel=0.01)
        add_box(f"Buckle_{sx}", (0.07, 0.05, 0.06), (sx, 0.24, 0.32), mat=metal, bevel=0.008)
    # Walkie-talkie clipped on side
    add_box("Radio", (0.09, 0.07, 0.22), (0.29, 0.04, 0.44), mat=strap, bevel=0.012)
    add_cyl("Antenna", 0.008, 0.42, (0.31, 0.04, 0.72), (0, 0, 0), 6, strap)
    add_sphere("RadioLed", 0.015, (0.29, 0.08, 0.52), (1, 1, 1), 8, 6, led)


# ---------------------------------------------------------------------------
# 5. STREET & URBAN (8 assets)
# ---------------------------------------------------------------------------

def build_vintage_street_lamp():
    iron = make_mat("LampIron", "#1E222B", 0.44, 0.78)
    glow = make_mat("LampAmber", "#FEF3C7", 0.12, 0.0, "#F59E0B", 3.6)

    add_cyl("Plinth", 0.24, 0.45, (0, 0, 0.225), (0, 0, 0), 8, iron)
    add_cyl("Pole", 0.075, 3.4, (0, 0, 2.05), (0, 0, 0), 10, iron)
    add_box("CrossBar", (0.72, 0.06, 0.06), (0.28, 0, 3.68), mat=iron, bevel=0.01)
    add_cyl("LanternGlass", 0.17, 0.38, (0.56, 0, 3.42), (0, 0, 0), 6, glow, False)
    add_cone("LanternCap", 0.26, 0.05, 0.18, (0.56, 0, 3.68), (0, 0, 0), 6, iron, False)


def build_traffic_light_pole():
    steel = make_mat("TrafSteel", "#475569", 0.42, 0.76)
    housing = make_mat("TrafYellow", "#EAB308", 0.48, 0.15)
    red = make_mat("SigR", "#EF4444", 0.1, 0.0, "#EF4444", 4.2)
    yel = make_mat("SigY", "#F59E0B", 0.1, 0.0, "#F59E0B", 0.4)
    grn = make_mat("SigG", "#22C55E", 0.1, 0.0, "#22C55E", 0.4)

    add_cyl("Base", 0.24, 0.28, (0, 0, 0.14), (0, 0, 0), 10, steel)
    add_cyl("Mast", 0.10, 4.4, (0, 0, 2.3), (0, 0, 0), 12, steel)
    add_cyl("Arm", 0.07, 2.4, (1.15, 0, 4.25), (0, math.pi / 2, 0), 10, steel)
    add_box("SignalBox", (0.36, 0.32, 0.96), (1.95, 0, 3.92), mat=housing, bevel=0.03)
    for z, m in ((4.22, red), (3.92, yel), (3.62, grn)):
        add_cyl(f"Lens_{z}", 0.10, 0.06, (1.95, 0.16, z), (math.pi / 2, 0, 0), 12, m)


def build_park_bench_trashbin():
    wood = make_mat("BenchWood", "#7C4A26", 0.76, 0.04)
    iron = make_mat("BenchIron", "#1F2937", 0.45, 0.75)

    for i in range(3):
        add_box(f"SeatSlat_{i}", (1.65, 0.14, 0.045), (-0.25, -0.16 + i * 0.16, 0.46), mat=wood, bevel=0.008)
        add_box(f"BackSlat_{i}", (1.65, 0.045, 0.12), (-0.25, -0.26, 0.62 + i * 0.14), rot=(-0.16, 0, 0), mat=wood, bevel=0.008)
    for sx in (-0.92, 0.42):
        add_box(f"Leg_{sx}", (0.08, 0.56, 0.46), (sx, 0, 0.23), mat=iron, bevel=0.01)
        add_box(f"BackSup_{sx}", (0.07, 0.08, 0.54), (sx, -0.26, 0.72), rot=(-0.16, 0, 0), mat=iron, bevel=0.01)
    # Trash bin next to bench
    add_cyl("BinBody", 0.24, 0.76, (1.02, 0, 0.38), (0, 0, 0), 12, iron)
    add_torus("BinRim", 0.24, 0.03, (1.02, 0, 0.76), (0, 0, 0), 16, 8, wood)


def build_city_bus_stop():
    steel = make_mat("StopSteel", "#334155", 0.36, 0.78)
    glass = make_mat("StopGlass", "#BAE6FD", 0.1, 0.2, alpha=0.45)
    ad = make_mat("StopAd", "#FEF3C7", 0.15, 0.0, "#F59E0B", 1.8)
    wood = make_mat("StopBench", "#8B5A2B", 0.72, 0.04)

    add_box("Pad", (3.4, 1.6, 0.12), (0, 0, 0.06), mat=steel, bevel=0.02)
    add_box("Roof", (3.5, 1.75, 0.14), (0, 0.05, 2.52), rot=(-0.06, 0, 0), mat=steel, bevel=0.03)
    for sx in (-1.55, 0, 1.55):
        add_cyl(f"Post_{sx}", 0.055, 2.42, (sx, -0.68, 1.32), (0, 0, 0), 10, steel)
    add_box("BackGlass", (3.0, 0.05, 2.1), (0, -0.68, 1.32), mat=glass, bevel=0.005)
    add_box("AdPanel", (0.14, 1.35, 2.15), (1.55, 0, 1.32), mat=steel, bevel=0.02)
    add_box("AdGlow", (0.16, 1.05, 1.65), (1.55, 0, 1.38), mat=ad, bevel=0.01)
    add_box("Bench", (1.95, 0.42, 0.08), (-0.35, -0.34, 0.52), mat=wood, bevel=0.015)


def build_vending_machine_neon():
    red = make_mat("VendRed", "#DC2626", 0.34, 0.25)
    dark = make_mat("VendDark", "#181C24", 0.42, 0.5)
    glow = make_mat("VendGlow", "#F0F9FF", 0.1, 0.0, "#E0F2FE", 2.6)
    can_b = make_mat("CanBlue", "#3B82F6", 0.25, 0.65)
    can_g = make_mat("CanGreen", "#22C55E", 0.25, 0.65)
    can_y = make_mat("CanYellow", "#EAB308", 0.25, 0.65)

    add_box("Cabinet", (1.12, 0.78, 1.98), (0, 0, 0.99), mat=red, bevel=0.04)
    add_box("DisplayBack", (0.86, 0.08, 0.96), (-0.06, 0.36, 1.32), mat=glow, bevel=0.01)
    mats = [can_b, can_g, can_y]
    for row in range(3):
        for col in range(5):
            add_cyl(f"Can_{row}_{col}", 0.042, 0.14, (-0.36 + col * 0.15, 0.39, 1.04 + row * 0.28),
                    (0, 0, 0), 10, mats[(row + col) % 3])
    add_box("PickupBin", (0.76, 0.12, 0.34), (-0.06, 0.38, 0.36), mat=dark, bevel=0.02)
    add_box("CoinPanel", (0.18, 0.06, 0.42), (0.45, 0.39, 1.06), mat=dark, bevel=0.01)


def build_fire_hydrant_barrier():
    red = make_mat("HydRed", "#DC2626", 0.35, 0.45)
    orange = make_mat("ConeOrg", "#F97316", 0.45, 0.05)
    white = make_mat("StripeW", "#F8FAFC", 0.5, 0.05)
    dark = make_mat("BarDark", "#1E293B", 0.6, 0.3)

    # Fire hydrant
    add_cyl("HydBody", 0.16, 0.62, (-0.85, 0, 0.36), (0, 0, 0), 12, red)
    add_sphere("HydDom", 0.16, (-0.85, 0, 0.68), (1, 1, 0.7), 12, 8, red)
    add_cyl("HydNoz", 0.065, 0.42, (-0.85, 0, 0.52), (0, math.pi / 2, 0), 10, red)
    # Road barricade
    add_box("BarBoard", (1.45, 0.09, 0.36), (0.35, 0, 0.78), mat=orange, bevel=0.015)
    add_box("BarStripe", (0.45, 0.10, 0.36), (0.35, 0, 0.78), mat=white, bevel=0.01)
    for sx in (-0.22, 0.92):
        add_box(f"BarLegF_{sx}", (0.08, 0.08, 0.96), (sx, 0.16, 0.46), rot=(0.24, 0, 0), mat=dark, bevel=0.01)
        add_box(f"BarLegB_{sx}", (0.08, 0.08, 0.96), (sx, -0.16, 0.46), rot=(-0.24, 0, 0), mat=dark, bevel=0.01)
    # Traffic cone
    add_box("ConeBase", (0.34, 0.34, 0.04), (1.35, 0.25, 0.02), mat=orange, bevel=0.008)
    add_cone("ConeBody", 0.14, 0.03, 0.52, (1.35, 0.25, 0.28), (0, 0, 0), 12, orange, True)


def build_wooden_market_stall():
    wood = make_mat("StallWood", "#6E472B", 0.80, 0.04)
    red = make_mat("AwnRed", "#DC2626", 0.82, 0.02)
    cream = make_mat("AwnCream", "#FEF3C7", 0.82, 0.02)
    apple = make_mat("FruitR", "#EF4444", 0.42, 0.02)
    melon = make_mat("FruitG", "#16A34A", 0.48, 0.02)

    add_box("Counter", (2.4, 0.96, 0.88), (0, 0, 0.44), mat=wood, bevel=0.03)
    for sx in (-1.12, 1.12):
        for sy in (-0.42, 0.42):
            add_box(f"SPost_{sx}_{sy}", (0.10, 0.10, 2.35), (sx, sy, 1.18), mat=wood, bevel=0.015)
    # Striped sloped awning
    for i in range(6):
        add_box(f"Awn_{i}", (0.43, 1.45, 0.08), (-1.07 + i * 0.43, 0.06, 2.42),
                rot=(0.24, 0, 0), mat=(red if i % 2 == 0 else cream), bevel=0.015)
    # Goods crates on counter
    for idx, (cx, fm) in enumerate(((-0.62, apple), (0.62, melon))):
        add_box(f"Crate_{idx}", (0.68, 0.54, 0.22), (cx, 0.05, 0.99), mat=wood, bevel=0.015)
        for j in range(4):
            add_sphere(f"Fr_{idx}_{j}", 0.095, (cx - 0.18 + (j % 2) * 0.34, -0.08 + (j // 2) * 0.24, 1.12),
                       (1, 1, 1), 10, 8, fm)


def build_chainlink_security_gate():
    steel = make_mat("GateSteel", "#475569", 0.40, 0.82)
    mesh = make_mat("GateMesh", "#94A3B8", 0.35, 0.85)
    red = make_mat("GateBeacon", "#EF4444", 0.1, 0.0, "#EF4444", 3.8)

    for sx in (-1.8, 1.8):
        add_cyl(f"GPost_{sx}", 0.09, 2.85, (sx, 0, 1.425), (0, 0, 0), 10, steel)
    add_box("TopRail", (3.7, 0.08, 0.08), (0, 0, 2.68), mat=steel, bevel=0.01)
    add_box("MidRail", (3.7, 0.08, 0.08), (0, 0, 1.32), mat=steel, bevel=0.01)
    add_box("BotRail", (3.7, 0.08, 0.08), (0, 0, 0.22), mat=steel, bevel=0.01)
    for i in range(13):
        add_cyl(f"Picket_{i}", 0.022, 2.46, (-1.5 + i * 0.25, 0, 1.45), (0, 0, 0), 6, mesh)
    for i in range(6):
        add_torus(f"Coil_{i}", 0.18, 0.015, (-1.5 + i * 0.6, 0, 2.92), (0, 0.3, 0), 14, 6, mesh)
    add_sphere("Beacon", 0.10, (1.8, 0, 2.95), (1, 1, 1), 10, 8, red)


# ---------------------------------------------------------------------------
# 6. NATURE & LANDSCAPE (8 assets)
# ---------------------------------------------------------------------------

def build_snowy_arctic_pine():
    bark = make_mat("PineBark", "#4A3122", 0.92, 0.02)
    needles = make_mat("PineDark", "#1B3B2B", 0.82, 0.02)
    snow = make_mat("PineSnow", "#F1F5F9", 0.72, 0.02)

    add_cyl("Trunk", 0.22, 2.2, (0, 0, 1.1), (0, 0, 0), 8, bark)
    tiers = [(1.75, 1.6, 1.95), (1.42, 1.45, 2.85), (1.05, 1.3, 3.65), (0.65, 1.05, 4.35)]
    for i, (r, h, z) in enumerate(tiers):
        add_cone(f"PineT_{i}", r, 0.06, h, (0, 0, z), (0, 0, i * 0.5), 7, needles, False)
        add_cone(f"SnowT_{i}", r * 0.88, 0.08, h * 0.58, (0, 0, z + h * 0.22), (0, 0, i * 0.5), 7, snow, False)


def build_cherry_blossom_sakura():
    bark = make_mat("SakuraBark", "#3E2A28", 0.88, 0.02)
    pink1 = make_mat("SakuraP1", "#F9A8D4", 0.74, 0.02)
    pink2 = make_mat("SakuraP2", "#F472B6", 0.70, 0.02)

    add_cyl("Trunk", 0.28, 2.3, (0, 0, 1.15), (0.08, -0.06, 0), 10, bark)
    add_cyl("BranchL", 0.14, 1.6, (-0.75, 0.1, 2.35), (0, -0.78, 0), 8, bark)
    add_cyl("BranchR", 0.14, 1.6, (0.75, -0.1, 2.45), (0, 0.72, 0), 8, bark)
    clusters = [
        (0, 0, 3.55, 1.35, pink1), (-1.25, 0.2, 2.95, 1.05, pink2), (1.25, -0.2, 3.05, 1.1, pink1),
        (0.15, 1.05, 3.1, 0.95, pink2), (-0.25, -1.05, 3.15, 0.95, pink1)
    ]
    for i, (x, y, z, r, m) in enumerate(clusters):
        add_ico(f"Blossom_{i}", r, (x, y, z), (1.15, 1.15, 0.72), 2, m, False)


def build_oak_tree_lush():
    bark = make_mat("OakBark", "#5A3D28", 0.90, 0.02)
    leaf1 = make_mat("OakL1", "#2E7D32", 0.78, 0.02)
    leaf2 = make_mat("OakL2", "#43A047", 0.74, 0.02)

    add_cyl("Trunk", 0.34, 2.4, (0, 0, 1.2), (0, 0, 0), 9, bark)
    add_cone("Roots", 0.62, 0.34, 0.55, (0, 0, 0.275), (0, 0, 0), 7, bark, False)
    blobs = [(0, 0, 3.6, 1.45, leaf1), (-1.15, 0.4, 2.9, 1.05, leaf2), (1.15, -0.35, 3.0, 1.1, leaf1),
             (0.2, 1.05, 3.1, 0.95, leaf2), (-0.2, -1.0, 2.95, 0.95, leaf2)]
    for i, (x, y, z, r, m) in enumerate(blobs):
        add_ico(f"Leaf_{i}", r, (x, y, z), (1.1, 1.1, 0.85), 2, m, False)


def build_cinematic_boulder_cluster():
    rock1 = make_mat("RockBase", "#57534E", 0.90, 0.04)
    rock2 = make_mat("RockDark", "#44403C", 0.92, 0.05)
    moss = make_mat("Moss", "#3F6212", 0.88, 0.02)

    add_ico("MainRock", 1.15, (0, 0, 0.75), (1.35, 1.05, 0.82), 2, rock1, False)
    add_ico("SideRock1", 0.78, (-1.18, 0.45, 0.46), (1.1, 0.95, 0.72), 2, rock2, False)
    add_ico("SideRock2", 0.62, (1.08, -0.52, 0.36), (1.2, 0.88, 0.68), 1, rock1, False)
    add_ico("MossCap", 0.82, (0, 0.05, 1.32), (1.15, 0.9, 0.25), 2, moss, False)


def build_campfire_ring():
    stone = make_mat("FireStone", "#57534E", 0.90, 0.04)
    char = make_mat("CharLog", "#29201B", 0.92, 0.02)
    ember = make_mat("EmberBed", "#EA580C", 0.3, 0.0, "#F97316", 3.6)
    flame = make_mat("CampFlame", "#FEF08A", 0.1, 0.0, "#F59E0B", 4.8)

    for i in range(10):
        a = i * (math.pi * 2 / 10)
        add_ico(f"RingS_{i}", 0.17, (math.cos(a) * 0.72, math.sin(a) * 0.72, 0.12), (1.1, 0.9, 0.72), 1, stone, False)
    add_cyl("Embers", 0.56, 0.10, (0, 0, 0.05), (0, 0, 0), 12, ember)
    for a in (0.2, 1.25, 2.35):
        add_cyl(f"Log_{a:.1f}", 0.085, 0.92, (0, 0, 0.18), (0.35, math.pi / 2, a), 8, char)
    add_cone("FlameMain", 0.28, 0.02, 0.82, (0, 0, 0.54), (0, 0, 0), 7, flame, False)
    add_cone("FlameSub", 0.18, 0.02, 0.56, (0.14, 0.10, 0.42), (0.15, -0.15, 0), 6, ember, False)
    # Sitting log nearby
    add_cyl("SitLog", 0.22, 1.45, (0, -1.35, 0.22), (0, math.pi / 2, 0), 10, char)


def build_wooden_footbridge():
    wood = make_mat("BrWood", "#784C2C", 0.80, 0.04)
    dark = make_mat("BrDark", "#4A2E1A", 0.84, 0.05)

    for i in range(11):
        t = (i - 5) / 5.0
        y = t * 2.4
        z = 0.25 + (1 - t * t) * 0.52
        pitch = -t * 0.34
        add_box(f"Plank_{i}", (1.65, 0.42, 0.09), (0, y, z), rot=(pitch, 0, 0), mat=wood, bevel=0.015)
    for sx in (-0.80, 0.80):
        for t in (-1.0, -0.5, 0.0, 0.5, 1.0):
            y = t * 2.35
            z = 0.25 + (1 - t * t) * 0.52
            add_box(f"BPost_{sx}_{t}", (0.10, 0.10, 1.05), (sx, y, z + 0.48), mat=dark, bevel=0.015)
        add_box(f"Rail_{sx}", (0.08, 4.9, 0.08), (sx, 0, 1.48), mat=wood, bevel=0.015)


def build_crystal_cave_cluster():
    rock = make_mat("Basalt", "#1E293B", 0.86, 0.08)
    crys1 = make_mat("CrysCyan", "#67E8F9", 0.10, 0.1, "#06B6D4", 3.6)
    crys2 = make_mat("CrysPurp", "#D8B4FE", 0.10, 0.1, "#9333EA", 3.2)

    add_ico("BaseRock", 1.1, (0, 0, 0.32), (1.3, 1.2, 0.42), 2, rock, False)
    spires = [
        (0, 0, 1.15, 0.28, 1.8, (0.08, 0.05, 0), crys1),
        (-0.48, 0.22, 0.92, 0.22, 1.35, (0.28, -0.32, 0), crys2),
        (0.52, -0.18, 0.88, 0.20, 1.25, (-0.22, 0.35, 0), crys1),
        (0.18, 0.46, 0.72, 0.16, 0.95, (0.42, 0.15, 0), crys2),
        (-0.26, -0.45, 0.70, 0.16, 0.90, (-0.38, -0.22, 0), crys1),
    ]
    for i, (x, y, z, r, h, rot, m) in enumerate(spires):
        add_cone(f"Spire_{i}", r, 0.02, h, (x, y, z), rot, 6, m, False)


def build_graveyard_tombstone_iron():
    stone = make_mat("GravStone", "#64748B", 0.90, 0.05)
    iron = make_mat("GravIron", "#181B22", 0.45, 0.78)
    glow = make_mat("SpookGlow", "#A7F3D0", 0.1, 0.0, "#10B981", 3.4)

    add_box("Plinth", (1.05, 0.56, 0.22), (0, 0, 0.11), mat=stone, bevel=0.03)
    add_box("Slab", (0.78, 0.22, 1.18), (0, 0, 0.78), rot=(0.06, 0, 0), mat=stone, bevel=0.04)
    add_cyl("ArchTop", 0.39, 0.22, (0, 0.04, 1.35), (math.pi / 2, 0, 0), 14, stone)
    # Iron fence section behind
    for sx in (-1.05, 1.05):
        add_cyl(f"FPost_{sx}", 0.05, 1.55, (sx, -0.62, 0.78), (0, 0, 0), 8, iron)
    add_box("FRail", (2.2, 0.05, 0.06), (0, -0.62, 1.28), mat=iron, bevel=0.008)
    for i in range(7):
        add_cyl(f"FPick_{i}", 0.02, 1.42, (-0.75 + i * 0.25, -0.62, 0.72), (0, 0, 0), 6, iron)
    # Eerie ground lantern
    add_cyl("LanBase", 0.11, 0.26, (0.68, 0.26, 0.13), (0, 0, 0), 6, glow, False)
    add_cone("LanCap", 0.15, 0.02, 0.10, (0.68, 0.26, 0.30), (0, 0, 0), 6, iron, False)


# ---------------------------------------------------------------------------
# 7. STORY PROPS (8 assets)
# ---------------------------------------------------------------------------

def build_treasure_chest_gold():
    wood = make_mat("ChWood", "#5E3A22", 0.76, 0.06)
    iron = make_mat("ChIron", "#272C36", 0.34, 0.86)
    gold = make_mat("ChGold", "#F59E0B", 0.18, 0.95, "#FBBF24", 0.4)
    gem = make_mat("ChGem", "#38BDF8", 0.08, 0.1, "#0EA5E9", 2.2)

    add_box("ChestBase", (1.12, 0.72, 0.56), (0, 0, 0.28), mat=wood, bevel=0.03)
    add_box("ChestLid", (1.14, 0.72, 0.22), (0, -0.34, 0.82), rot=(-1.15, 0, 0), mat=wood, bevel=0.05)
    for sx in (-0.48, 0.48):
        add_box(f"Band_{sx}", (0.08, 0.76, 0.58), (sx, 0, 0.29), mat=iron, bevel=0.01)
    add_box("GoldMound", (0.98, 0.58, 0.22), (0, 0, 0.54), mat=gold, bevel=0.06)
    for i in range(6):
        add_cyl(f"Coin_{i}", 0.08, 0.03, (-0.32 + (i % 3) * 0.32, -0.1 + (i // 3) * 0.2, 0.66), (0.2, 0.1, 0), 10, gold)
    add_ico("Gem1", 0.09, (0.12, 0.08, 0.72), (1, 1, 1), 1, gem)


def build_stack_of_cash_briefcase():
    case_m = make_mat("CaseAlum", "#1F2937", 0.28, 0.82)
    cash = make_mat("CashGreen", "#15803D", 0.78, 0.02)
    band = make_mat("CashBand", "#FEF08A", 0.72, 0.02)
    chrome = make_mat("Latch", "#CBD5E1", 0.18, 0.92)

    add_box("CaseBot", (0.76, 0.52, 0.12), (0, 0, 0.06), mat=case_m, bevel=0.02)
    add_box("CaseTop", (0.76, 0.52, 0.08), (0, -0.28, 0.34), rot=(-1.35, 0, 0), mat=case_m, bevel=0.02)
    add_box("Handle", (0.24, 0.08, 0.04), (0, 0.29, 0.06), mat=chrome, bevel=0.008)
    for r in range(2):
        for c in range(3):
            x = -0.22 + c * 0.22
            y = -0.10 + r * 0.20
            add_box(f"Stack_{r}_{c}", (0.18, 0.12, 0.10), (x, y, 0.14), mat=cash, bevel=0.006)
            add_box(f"Band_{r}_{c}", (0.04, 0.124, 0.104), (x, y, 0.14), mat=band, bevel=0.002)


def build_security_camera_pole():
    steel = make_mat("CctvSteel", "#64748B", 0.36, 0.8)
    white = make_mat("CctvBody", "#E2E8F0", 0.42, 0.15)
    lens = make_mat("CctvLens", "#0F172A", 0.06, 0.5)
    rec = make_mat("RecRed", "#EF4444", 0.1, 0.0, "#EF4444", 4.5)

    add_cyl("Pole", 0.07, 3.2, (0, 0, 1.6), (0, 0, 0), 10, steel)
    add_box("MountArm", (0.10, 0.42, 0.08), (0, 0.22, 3.05), mat=steel, bevel=0.01)
    add_box("CamBox", (0.20, 0.42, 0.18), (0, 0.46, 3.02), rot=(-0.28, 0, 0), mat=white, bevel=0.025)
    add_cyl("Lens", 0.065, 0.08, (0, 0.68, 2.96), (math.pi / 2 - 0.28, 0, 0), 12, lens)
    add_sphere("RecLed", 0.022, (0.06, 0.67, 3.02), (1, 1, 1), 8, 6, rec)


def build_trophy_pedestal_gold():
    marble = make_mat("PedMarble", "#E7E5E4", 0.52, 0.05)
    gold = make_mat("TrophGold", "#F59E0B", 0.16, 0.96)
    dark = make_mat("TrophBase", "#1C1917", 0.38, 0.2)

    add_box("PedBase", (0.78, 0.78, 0.16), (0, 0, 0.08), mat=marble, bevel=0.02)
    add_box("PedCol", (0.58, 0.58, 0.92), (0, 0, 0.62), mat=marble, bevel=0.025)
    add_box("PedTop", (0.74, 0.74, 0.12), (0, 0, 1.14), mat=marble, bevel=0.02)
    add_box("CupStand", (0.28, 0.28, 0.14), (0, 0, 1.27), mat=dark, bevel=0.015)
    add_cyl("CupStem", 0.055, 0.22, (0, 0, 1.44), (0, 0, 0), 12, gold)
    add_cone("CupBowl", 0.11, 0.24, 0.36, (0, 0, 1.72), (0, 0, 0), 16, gold, True)
    for sx in (-0.24, 0.24):
        add_torus(f"Handle_{sx}", 0.10, 0.022, (sx, 0, 1.74), (math.pi / 2, 0, 0), 14, 8, gold)


def build_wooden_signpost_arrows():
    post = make_mat("SignPost", "#5C3D28", 0.84, 0.04)
    board = make_mat("SignBoard", "#8B5A2B", 0.76, 0.04)
    nail = make_mat("SignNail", "#334155", 0.38, 0.8)

    add_cyl("Post", 0.09, 2.45, (0, 0, 1.225), (0, 0, 0), 8, post)
    add_box("Arrow1", (0.98, 0.06, 0.26), (0.22, 0.08, 2.08), rot=(0, 0, 0.08), mat=board, bevel=0.015)
    add_box("Arrow2", (0.92, 0.06, 0.26), (-0.22, -0.08, 1.72), rot=(0, 0, -0.18), mat=board, bevel=0.015)
    add_box("Arrow3", (0.86, 0.06, 0.24), (0.14, 0.08, 1.36), rot=(0, 0, -0.12), mat=board, bevel=0.015)
    add_cyl("TopCap", 0.11, 0.06, (0, 0, 2.48), (0, 0, 0), 8, nail)


def build_science_lab_beakers():
    desk = make_mat("LabDesk", "#1E293B", 0.42, 0.35)
    glass = make_mat("LabGlass", "#E0F2FE", 0.08, 0.1, alpha=0.55)
    green = make_mat("AcidGreen", "#22C55E", 0.12, 0.0, "#22C55E", 3.4)
    blue = make_mat("SerumBlue", "#38BDF8", 0.12, 0.0, "#0EA5E9", 3.4)
    steel = make_mat("LabSteel", "#CBD5E1", 0.2, 0.88)

    add_box("Bench", (1.65, 0.82, 0.88), (0, 0, 0.44), mat=desk, bevel=0.025)
    # Glowing Erlenmeyer flasks
    add_cone("Flask1", 0.16, 0.045, 0.34, (-0.42, 0, 1.05), (0, 0, 0), 14, green, True)
    add_cone("Flask2", 0.14, 0.04, 0.30, (-0.05, 0.12, 1.03), (0, 0, 0), 14, blue, True)
    add_cyl("Beaker3", 0.10, 0.24, (0.28, -0.06, 1.00), (0, 0, 0), 14, glass)
    # Microscope
    add_box("MicBase", (0.24, 0.28, 0.05), (0.58, 0.04, 0.905), mat=steel, bevel=0.008)
    add_cyl("MicTube", 0.036, 0.32, (0.58, 0.0, 1.15), (0.32, 0, 0), 10, steel)


def build_magic_spellbook_pedestal():
    stone = make_mat("LectStone", "#4B5563", 0.84, 0.06)
    leather = make_mat("BookCover", "#581C87", 0.72, 0.08)
    page = make_mat("GlowPage", "#FEF3C7", 0.2, 0.0, "#FBBF24", 2.8)
    gold = make_mat("BookGold", "#EAB308", 0.22, 0.90)

    add_box("Base", (0.72, 0.68, 0.16), (0, 0, 0.08), mat=stone, bevel=0.02)
    add_cyl("Pillar", 0.18, 0.92, (0, 0, 0.62), (0, 0, 0), 8, stone)
    add_box("Slope", (0.76, 0.56, 0.08), (0, 0, 1.14), rot=(0.38, 0, 0), mat=stone, bevel=0.02)
    # Open spellbook
    add_box("CoverL", (0.32, 0.44, 0.04), (-0.16, 0.02, 1.22), rot=(0.38, -0.18, 0), mat=leather, bevel=0.008)
    add_box("CoverR", (0.32, 0.44, 0.04), (0.16, 0.02, 1.22), rot=(0.38, 0.18, 0), mat=leather, bevel=0.008)
    add_box("PageL", (0.28, 0.40, 0.045), (-0.15, 0.02, 1.25), rot=(0.38, -0.18, 0), mat=page, bevel=0.005)
    add_box("PageR", (0.28, 0.40, 0.045), (0.15, 0.02, 1.25), rot=(0.38, 0.18, 0), mat=page, bevel=0.005)
    add_cyl("Spine", 0.03, 0.44, (0, 0.02, 1.21), (math.pi / 2 + 0.38, 0, 0), 8, gold)


def build_red_explosive_barrel_tnt():
    red = make_mat("HazRed", "#DC2626", 0.38, 0.55)
    yellow = make_mat("HazYel", "#FACC15", 0.42, 0.2)
    wood = make_mat("TntWood", "#8B5A2B", 0.78, 0.04)
    dark = make_mat("DetDark", "#1F2937", 0.45, 0.65)

    # Red hazard drum
    add_cyl("Barrel", 0.32, 0.96, (-0.52, 0, 0.48), (0, 0, 0), 16, red)
    for z in (0.24, 0.72):
        add_torus(f"Rib_{z}", 0.33, 0.025, (-0.52, 0, z), (0, 0, 0), 16, 6, yellow)
    # TNT crate
    add_box("TntBox", (0.68, 0.68, 0.68), (0.42, 0, 0.34), mat=red, bevel=0.025)
    add_box("TntBand", (0.70, 0.70, 0.22), (0.42, 0, 0.34), mat=yellow, bevel=0.01)
    add_box("TntFrame", (0.71, 0.12, 0.71), (0.42, 0, 0.34), mat=wood, bevel=0.01)
    # Detonator plunger
    add_box("DetBox", (0.26, 0.22, 0.32), (0.04, 0.58, 0.16), mat=dark, bevel=0.015)
    add_cyl("PlungerStem", 0.02, 0.24, (0.04, 0.58, 0.42), (0, 0, 0), 8, dark)
    add_box("PlungerHandle", (0.22, 0.05, 0.05), (0.04, 0.58, 0.54), mat=red, bevel=0.01)


# ---------------------------------------------------------------------------
# 8. CINEMATIC FX & STAGE (8 assets)
# ---------------------------------------------------------------------------

def build_spotlight_truss_rig():
    alum = make_mat("TrussAlum", "#94A3B8", 0.28, 0.88)
    dark = make_mat("SpotDark", "#181B22", 0.42, 0.72)
    lens = make_mat("SpotLens", "#FEF9C3", 0.08, 0.0, "#FEF08A", 5.0)

    for sx in (-2.2, 2.2):
        add_box(f"Leg_{sx}", (0.28, 0.28, 3.8), (sx, 0, 1.9), mat=alum, bevel=0.02)
        add_box(f"Foot_{sx}", (0.68, 0.68, 0.12), (sx, 0, 0.06), mat=dark, bevel=0.02)
    add_box("TopTruss", (4.7, 0.28, 0.28), (0, 0, 3.85), mat=alum, bevel=0.02)
    for sx in (-1.2, 0, 1.2):
        add_cyl(f"Spot_{sx}", 0.16, 0.38, (sx, 0.18, 3.52), (0.85, 0, 0), 12, dark)
        add_cyl(f"Lens_{sx}", 0.14, 0.05, (sx, 0.34, 3.40), (0.85, 0, 0), 12, lens)


def build_hologram_projector_pad():
    metal = make_mat("HoloMetal", "#1E293B", 0.32, 0.85)
    cyan = make_mat("HoloCyan", "#67E8F9", 0.08, 0.0, "#06B6D4", 4.5, alpha=0.72)

    add_cyl("Pad", 0.95, 0.14, (0, 0, 0.07), (0, 0, 0), 18, metal)
    add_torus("BaseRing", 0.86, 0.04, (0, 0, 0.15), (0, 0, 0), 24, 8, cyan)
    for i, (r, z) in enumerate(((0.72, 0.65), (0.54, 1.25), (0.36, 1.85))):
        add_torus(f"HRing_{i}", r, 0.025, (0, 0, z), (0.12 * i, -0.1 * i, 0), 24, 8, cyan)
    add_ico("HoloCore", 0.26, (0, 0, 1.25), (1, 1, 1), 1, cyan)


def build_glowing_magic_circle():
    gold = make_mat("RuneG", "#FDE047", 0.1, 0.0, "#F59E0B", 4.5)
    violet = make_mat("RuneV", "#D8B4FE", 0.1, 0.0, "#A855F7", 4.0)

    add_torus("OuterRing", 1.85, 0.04, (0, 0, 0.04), (0, 0, 0), 36, 8, gold)
    add_torus("MidRing", 1.42, 0.03, (0, 0, 0.04), (0, 0, 0), 32, 8, violet)
    add_torus("InnerRing", 0.72, 0.028, (0, 0, 0.04), (0, 0, 0), 24, 8, gold)
    for i in range(6):
        a = i * (math.pi / 3)
        add_box(f"StarBar_{i}", (2.75, 0.045, 0.03), (0, 0, 0.04), (0, 0, a), mat=violet, bevel=0.005)


def build_shattered_ground_crater():
    stone = make_mat("CratRock", "#44403C", 0.90, 0.05)
    glow = make_mat("CratLava", "#F97316", 0.2, 0.0, "#EA580C", 4.0)

    add_cyl("CoreFissure", 1.15, 0.08, (0, 0, 0.04), (0, 0, 0), 14, glow)
    for i in range(10):
        a = i * (math.pi * 2 / 10)
        dist = 1.18 + (i % 2) * 0.18
        add_box(f"Slab_{i}", (0.72, 0.56, 0.22),
                (math.cos(a) * dist, math.sin(a) * dist, 0.26),
                rot=(math.sin(a) * 0.55, -math.cos(a) * 0.55, a), mat=stone, bevel=0.04)


def build_cinema_cloud_cluster():
    cloud = make_mat("CloudWhite", "#F8FAFC", 0.94, 0.0)
    puffs = [
        (0, 0, 0.75, 0.95), (-0.95, 0.12, 0.62, 0.72), (0.98, -0.1, 0.64, 0.76),
        (-0.42, 0.52, 0.85, 0.65), (0.48, 0.45, 0.82, 0.62), (0.08, -0.55, 0.68, 0.68)
    ]
    for i, (x, y, z, r) in enumerate(puffs):
        add_ico(f"Puff_{i}", r, (x, y, z), (1.15, 1.0, 0.72), 2, cloud, True)


def build_laser_security_grid():
    steel = make_mat("LasSteel", "#1E293B", 0.36, 0.85)
    laser = make_mat("LasRed", "#FF2222", 0.08, 0.0, "#FF1111", 5.5)

    for sx in (-1.6, 1.6):
        add_box(f"Pillar_{sx}", (0.24, 0.24, 2.45), (sx, 0, 1.225), mat=steel, bevel=0.02)
    for z in (0.45, 0.95, 1.45, 1.95):
        add_cyl(f"BeamH_{z}", 0.018, 3.1, (0, 0, z), (0, math.pi / 2, 0), 8, laser)
    add_cyl("BeamDiag1", 0.018, 3.5, (0, 0, 1.2), (0, 1.08, 0), 8, laser)
    add_cyl("BeamDiag2", 0.018, 3.5, (0, 0, 1.2), (0, -1.08, 0), 8, laser)


def build_portal_archway_stone():
    stone = make_mat("PortStone", "#374151", 0.88, 0.06)
    vortex = make_mat("PortVort", "#C084FC", 0.08, 0.0, "#9333EA", 4.2, alpha=0.78)
    rune = make_mat("PortRune", "#67E8F9", 0.1, 0.0, "#06B6D4", 3.8)

    add_box("StepBase", (3.2, 1.1, 0.28), (0, 0, 0.14), mat=stone, bevel=0.04)
    for sx in (-1.28, 1.28):
        add_box(f"Pillar_{sx}", (0.56, 0.56, 2.9), (sx, 0, 1.72), mat=stone, bevel=0.05)
        add_box(f"Rune_{sx}", (0.14, 0.60, 1.8), (sx, 0, 1.72), mat=rune, bevel=0.01)
    add_box("Lintel", (3.25, 0.66, 0.54), (0, 0, 3.42), mat=stone, bevel=0.06)
    add_cyl("VortexDisc", 1.08, 0.08, (0, 0, 1.82), (math.pi / 2, 0, 0), 24, vortex)
    add_torus("VortexRing", 1.05, 0.06, (0, 0, 1.82), (math.pi / 2, 0, 0), 24, 8, rune)


def build_meteor_fireball_rock():
    obsidian = make_mat("MetRock", "#1C1917", 0.88, 0.12)
    magma = make_mat("MetLava", "#F97316", 0.15, 0.0, "#FF4500", 5.0)
    core = make_mat("MetGlow", "#FEF08A", 0.1, 0.0, "#FACC15", 4.5)

    add_ico("CoreRock", 0.95, (0, 0, 0.95), (1.08, 0.95, 1.02), 2, obsidian, False)
    add_ico("MagmaInner", 0.97, (0, 0, 0.95), (0.82, 1.04, 0.86), 1, magma, False)
    for i in range(5):
        a = i * (math.pi * 2 / 5)
        add_cone(f"Tail_{i}", 0.24, 0.02, 1.15,
                 (math.cos(a) * 0.45, -0.78, 0.95 + math.sin(a) * 0.42),
                 (-math.pi / 2, 0, 0), 6, core if i % 2 == 0 else magma, False)


# ---------------------------------------------------------------------------
# Master Registry & Batch Export
# ---------------------------------------------------------------------------

BUILDERS = [
    # Vehicles
    ("vehicles", "police_cruiser", "Police Cruiser", ["vehicle", "car", "police", "chase", "city"]),
    ("vehicles", "sports_supercar", "Sports Supercar", ["vehicle", "car", "luxury", "race", "rich"]),
    ("vehicles", "city_pickup_truck", "City Pickup Truck", ["vehicle", "truck", "town", "offroad"]),
    ("vehicles", "armored_swat_van", "Armored SWAT Van", ["vehicle", "police", "tactical", "action"]),
    ("vehicles", "school_bus", "School Bus", ["vehicle", "school", "bus", "town"]),
    ("vehicles", "rescue_helicopter", "Rescue Helicopter", ["vehicle", "air", "rescue", "action"]),
    ("vehicles", "military_tank", "Military Tank", ["vehicle", "war", "military", "winter", "action"]),
    ("vehicles", "speed_motorcycle", "Speed Motorcycle", ["vehicle", "bike", "chase", "cyber"]),
    # Buildings & Sets
    ("buildings_sets", "roblox_school_building", "Roblox School Building", ["building", "school", "town"]),
    ("buildings_sets", "police_station", "Police Station", ["building", "police", "city", "crime"]),
    ("buildings_sets", "bank_building_vault", "Classical Bank Building", ["building", "bank", "heist", "city"]),
    ("buildings_sets", "hospital_clinic", "Hospital Clinic", ["building", "hospital", "medical", "story"]),
    ("buildings_sets", "prison_cell_block", "Prison Cell Block", ["interior", "prison", "jail", "crime"]),
    ("buildings_sets", "medieval_castle_tower", "Medieval Castle Tower", ["building", "medieval", "fantasy", "knight"]),
    ("buildings_sets", "finnish_snow_cabin", "Finnish Snow Cabin", ["building", "winter", "snow", "cabin"]),
    ("buildings_sets", "city_skyscraper_block", "City Skyscraper Tower", ["building", "city", "urban", "night"]),
    # Interiors & Furniture
    ("interiors_furniture", "classroom_desk_chair", "Classroom Desk & Chair", ["interior", "school", "furniture"]),
    ("interiors_furniture", "courtroom_judge_bench", "Courtroom Judge Bench", ["interior", "court", "law", "story"]),
    ("interiors_furniture", "hospital_bed_monitor", "Hospital Bed & Monitor", ["interior", "hospital", "medical"]),
    ("interiors_furniture", "office_boss_desk", "Executive Boss Desk", ["interior", "office", "ceo", "furniture"]),
    ("interiors_furniture", "cozy_bedroom_set", "Cozy Bedroom Set", ["interior", "bedroom", "home", "furniture"]),
    ("interiors_furniture", "bank_vault_door", "Armored Bank Vault Door", ["interior", "bank", "heist", "vault"]),
    ("interiors_furniture", "dining_feast_table", "Medieval Feast Table", ["interior", "dining", "medieval", "furniture"]),
    ("interiors_furniture", "cinema_couch_tv_set", "Living Room Sofa & TV", ["interior", "home", "living", "furniture"]),
    # Weapons & Gear
    ("weapons_gear", "mosin_sniper_rifle", "Winter Sniper Rifle", ["weapon", "rifle", "winter", "military"]),
    ("weapons_gear", "katana_glowing_blade", "Spirit Katana & Stand", ["weapon", "katana", "anime", "sword"]),
    ("weapons_gear", "medieval_greatsword_shield", "Knight Greatsword & Shield", ["weapon", "medieval", "knight", "sword"]),
    ("weapons_gear", "tactical_assault_rifle", "Tactical Assault Rifle", ["weapon", "tactical", "military", "action"]),
    ("weapons_gear", "arcane_magic_staff", "Arcane Crystal Staff", ["weapon", "magic", "wizard", "fantasy"]),
    ("weapons_gear", "cyber_plasma_blade", "Cyber Plasma Blade", ["weapon", "scifi", "cyber", "neon"]),
    ("weapons_gear", "golden_crown_scepter", "Royal Crown & Scepter", ["prop", "royal", "king", "gold"]),
    ("weapons_gear", "tactical_backpack_radio", "Tactical Backpack & Radio", ["gear", "military", "adventure"]),
    # Street & Urban
    ("street_urban", "vintage_street_lamp", "Vintage Street Lamp", ["street", "light", "town", "night"]),
    ("street_urban", "traffic_light_pole", "Traffic Light Pole", ["street", "city", "road"]),
    ("street_urban", "park_bench_trashbin", "Park Bench & Bin", ["street", "park", "town"]),
    ("street_urban", "city_bus_stop", "City Bus Stop Shelter", ["street", "city", "night"]),
    ("street_urban", "vending_machine_neon", "Neon Vending Machine", ["street", "anime", "city", "neon"]),
    ("street_urban", "fire_hydrant_barrier", "Fire Hydrant & Barricade", ["street", "police", "city"]),
    ("street_urban", "wooden_market_stall", "Town Market Stall", ["street", "medieval", "town", "shop"]),
    ("street_urban", "chainlink_security_gate", "Security Fence & Gate", ["street", "prison", "military"]),
    # Nature & Landscape
    ("nature_landscape", "snowy_arctic_pine", "Snowy Arctic Pine Tree", ["nature", "winter", "snow", "tree"]),
    ("nature_landscape", "cherry_blossom_sakura", "Cherry Blossom Sakura Tree", ["nature", "anime", "tree", "pink"]),
    ("nature_landscape", "oak_tree_lush", "Lush Roblox Oak Tree", ["nature", "town", "tree", "forest"]),
    ("nature_landscape", "cinematic_boulder_cluster", "Cinematic Boulder Cluster", ["nature", "rock", "landscape"]),
    ("nature_landscape", "campfire_ring", "Campfire Stone Ring", ["nature", "fire", "camping", "survival"]),
    ("nature_landscape", "wooden_footbridge", "Arched Wooden Footbridge", ["nature", "park", "medieval", "bridge"]),
    ("nature_landscape", "crystal_cave_cluster", "Glowing Crystal Cluster", ["nature", "fantasy", "cave", "glow"]),
    ("nature_landscape", "graveyard_tombstone_iron", "Graveyard Tombstone & Fence", ["horror", "mystery", "night"]),
    # Story Props
    ("story_props", "treasure_chest_gold", "Open Gold Treasure Chest", ["prop", "gold", "fantasy", "rich"]),
    ("story_props", "stack_of_cash_briefcase", "Cash Briefcase", ["prop", "heist", "money", "rich"]),
    ("story_props", "security_camera_pole", "CCTV Security Camera", ["prop", "crime", "heist", "city"]),
    ("story_props", "trophy_pedestal_gold", "Golden Trophy Pedestal", ["prop", "victory", "school", "gold"]),
    ("story_props", "wooden_signpost_arrows", "Town Wooden Signpost", ["prop", "town", "medieval", "direction"]),
    ("story_props", "science_lab_beakers", "Science Lab Workbench", ["prop", "science", "school", "glow"]),
    ("story_props", "magic_spellbook_pedestal", "Glowing Spellbook Lectern", ["prop", "magic", "fantasy", "glow"]),
    ("story_props", "red_explosive_barrel_tnt", "Explosive Barrel & TNT", ["prop", "action", "explosion", "danger"]),
    # Cinematic FX & Stage
    ("cinematic_fx_stage", "spotlight_truss_rig", "Stage Spotlight Truss", ["fx", "stage", "lighting", "concert"]),
    ("cinematic_fx_stage", "hologram_projector_pad", "Hologram Projector Pad", ["fx", "scifi", "cyber", "glow"]),
    ("cinematic_fx_stage", "glowing_magic_circle", "Glowing Magic Rune Circle", ["fx", "anime", "magic", "powerup"]),
    ("cinematic_fx_stage", "shattered_ground_crater", "Shattered Impact Crater", ["fx", "fight", "anime", "destruction"]),
    ("cinematic_fx_stage", "cinema_cloud_cluster", "Stylized Sky Cloud Cluster", ["fx", "sky", "environment"]),
    ("cinematic_fx_stage", "laser_security_grid", "Crimson Laser Security Grid", ["fx", "heist", "scifi", "laser"]),
    ("cinematic_fx_stage", "portal_archway_stone", "Dimensional Portal Archway", ["fx", "portal", "fantasy", "glow"]),
    ("cinematic_fx_stage", "meteor_fireball_rock", "Blazing Meteor Fireball", ["fx", "fire", "destruction", "climax"]),
]


def main():
    fn_map = globals()
    exported = []
    for cat, slug, label, tags in BUILDERS:
        reset_scene()
        builder_fn = fn_map[f"build_{slug}"]
        builder_fn()
        meta = finalize_and_export(cat, slug, label, tags)
        exported.append(meta)

    print(f"\nSUCCESS: Exported {len(exported)} brand-new Blender v5 .glb assets to {OUT_ROOT}")


if __name__ == "__main__":
    main()
