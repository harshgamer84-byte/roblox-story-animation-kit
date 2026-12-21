"""
Converts all 28 downloaded Poly Haven CC0 photorealistic .gltf models into
self-contained, auto-grounded, mobile-friendly .glb files (<= ~2MB each with
packed JPEG textures) for 1-click loading inside BloxForge Studio.
"""
import bpy
import os
import glob
from mathutils import Vector

REPO = "/home/antigravity/roblox-story-animation-kit"
IN_DIR = os.path.join(REPO, "02_asset_library", "v4_cinema_assets", "realistic_models")
OUT_DIR = os.path.join(REPO, "02_asset_library", "v4_cinema_assets", "realistic_glb")
os.makedirs(OUT_DIR, exist_ok=True)

gltf_files = sorted(glob.glob(os.path.join(IN_DIR, "*", "*.gltf")))
print(f"Found {len(gltf_files)} Poly Haven CC0 .gltf models to convert...")

converted = 0
for gpath in gltf_files:
    folder_name = os.path.basename(os.path.dirname(gpath))
    slug = folder_name.lower()
    out_path = os.path.join(OUT_DIR, f"{slug}.glb")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=gpath)

    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        print(f"SKIP (no mesh): {folder_name}")
        continue

    # Downscale oversized 2K/4K textures to max 512px so .glb stays fast on mobile
    for img in bpy.data.images:
        try:
            w, h = img.size[0], img.size[1]
            if w > 512 or h > 512:
                scale = 512.0 / max(w, h)
                img.scale(max(64, int(w * scale)), max(64, int(h * scale)))
        except Exception:
            pass

    bpy.context.view_layer.update()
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
    roots = [o for o in bpy.context.scene.objects if o.parent is None]
    for r in roots:
        r.location += shift

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_image_format='JPEG',
        export_jpeg_quality=80,
    )
    kb = os.path.getsize(out_path) / 1024
    print(f"[CC0 GLB] {slug}.glb ({kb:.1f} KB)")
    converted += 1

print(f"\nDONE: Converted {converted} Poly Haven CC0 models into {OUT_DIR}")
