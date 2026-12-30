#!/usr/bin/env python3
"""
Blender Never-Ending Resource Hub (Poly Haven CC0 + Sketchfab v3)
-----------------------------------------------------------------
Implements Stages 3 & 4 of the Brixy Animation Roblox-to-Blender Workflow:
  - Live unlimited search & install of Poly Haven CC0 PBR textures, 360° HDRIs,
    and 3D models (zero API key required).
  - Live Sketchfab v3 downloadable 3D model search, curated catalog generation,
    and authenticated GLB/GLTF download via SKETCHFAB_API_TOKEN.
  - Automatic GLB packing, unified blender_asset_manifest.json sync, and
    Blender 4.x Asset Browser registration.
"""
import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

KIT_ROOT = Path("/home/antigravity/roblox-story-animation-kit")
V4_BASE = KIT_ROOT / "02_asset_library/v4_cinema_assets"
MODELS_DIR = V4_BASE / "realistic_models"
GLB_DIR = V4_BASE / "realistic_glb"
TEX_DIR = V4_BASE / "pbr_textures"
HDRI_DIR = V4_BASE / "hdris"
SF_DIR = V4_BASE / "sketchfab_models"
ASSET_LIB_DIR = V4_BASE / "blender_asset_library"
MANIFEST_PATH = KIT_ROOT / "blender_asset_manifest.json"
PH_MANIFEST_PATH = V4_BASE / "polyhaven_cc0_manifest.json"
SKILL_REF_DIR = Path(__file__).resolve().parent.parent / "references"
SF_CATALOG_PATH = SKILL_REF_DIR / "sketchfab_curated_catalog.json"

HEADERS = {"User-Agent": "BrixyRobloxBlenderHub/1.0"}

# Script-driven & environment-driven Poly Haven CC0 expansion packs
PACKS = {
    "winter_never_ends": {
        "textures": [
            "snow_01",
            "snow_02",
            "snow_03",
            "snow_04",
            "snow_field_aerial",
            "snow_floor",
            "rough_pine_door",
            "stained_pine",
            "rough_wood",
            "wood_floor_worn",
            "wood_table",
            "wool_boucle",
            "rock_face",
            "mossy_rock",
            "plaster_grey_04",
            "weathered_brown_planks",
        ],
        "hdris": [
            ("snowy_forest", "kollaa_snowy_forest"),
            ("snowy_forest_path_01", "kollaa_pine_corridor"),
            ("snowy_forest_path_02", "kollaa_deep_woods"),
            ("snowy_hillside", "army_ridge_snow"),
            ("snow_field_puresky", "arctic_clear_sky"),
            ("birchwood", "nordic_birch_snow"),
            ("horn-koppe_snow", "low_winter_sun_snow"),
            ("stierberg_sunrise", "march13_snow_sunrise"),
            ("misty_dawn", "march13_golden_dawn"),
            ("night_bridge", "arctic_snow_night"),
            ("winter_evening", "farmhouse_winter_dusk"),
            ("blaubeuren_church_square", "snowy_story_town_square"),
        ],
        "models": [
            # Script Hero Props (Winter Never Ends)
            "bolt_action_rifle_7_62",
            "vintage_binocular",
            "vintage_oil_lamp",
            "wooden_lantern_01",
            # 1940 Finnish Farmhouse Props
            "scandinavian_masonry_heater",
            "WoodenTable_03",
            "WoodenChair_01",
            "wooden_axe_02",
            "stone_fire_pit",
            "wooden_barrels_01",
            # 1940 Finnish Field Hospital Props (Shots 22-23)
            "old_bed_frame",
            "vintage_day_bed",
            "medical_box",
            "medical_tape",
            "vintage_crutches_01",
            # Army Ridge & Military Command Props (Shots 08-10, 16)
            "wooden_military_crate",
            "old_military_crate",
            "ammo_box",
            "barrel_stove",
            "vintage_radio_transceiver",
            "seadogs_compass",
            # Kollaa Pine Forest & Rocky Terrain Props
            "pine_tree_01",
            "pine_sapling_medium",
            "pine_sapling_small",
            "tree_stump_01",
            "rock_face_01",
            "boulder_01",
        ],
    },
    "story_universal": {
        "textures": [
            "cobblestone_floor_01",
            "roof_slates_02",
            "stone_wall",
            "dirty_concrete",
        ],
        "hdris": [
            ("farm_sunset", "farm_golden_sunset"),
            ("qwantani_dawn_puresky", "dramatic_dawn_sky"),
        ],
        "models": [
            "marble_bust_01",
            "bronze_ray_statue",
            "street_lamp_02",
            "pocket_watch",
            "wooden_crate_02",
            "vintage_grandfather_clock_01",
        ],
    },
}

SKETCHFAB_CURATED_QUERIES = [
    ("snow_pine_tree", "snow pine tree", 60000, "Kollaa snow-laden spruce/pine forest"),
    ("finnish_log_cabin", "winter log cabin", 120000, "Simo farmhouse snow cabin"),
    ("mosin_nagant_rifle", "mosin nagant rifle", 60000, "Vintage Finnish iron-sight bolt rifle"),
    ("vintage_binoculars", "vintage military binoculars", 40000, "Invading scout glinting binoculars"),
    ("winter_trench_sandbags", "sandbags military bunker", 60000, "Winter front trench fortification"),
    ("hospital_iron_bed", "vintage hospital bed", 50000, "1940 Finnish field hospital bed"),
    ("military_helmet_ww2", "ww2 military helmet", 30000, "Invading army helmet prop"),
    ("epic_god_statue", "stone god statue monument", 150000, "Brixy-style dramatic story centerpiece statue"),
    ("oil_lantern_vintage", "vintage oil lantern", 35000, "Farmhouse glowing lantern"),
    ("roblox_town_street", "low poly winter village", 120000, "In This Town winter village environment"),
]


def fetch_json(url: str, headers: dict | None = None) -> dict:
    h = dict(HEADERS)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def download_file(url: str, dest: Path, headers: dict | None = None) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 128:
        return dest.stat().st_size
    h = dict(HEADERS)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=90) as r:
        data = r.read()
    dest.write_bytes(data)
    return len(data)


def polyhaven_search(asset_type: str, query: str, limit: int = 25) -> list[dict]:
    catalog = fetch_json(f"https://api.polyhaven.com/assets?t={asset_type}")
    terms = [t.lower() for t in re.split(r"\s+", query.strip()) if t]
    matches = []
    for slug, meta in sorted(catalog.items()):
        hay = " ".join([
            slug,
            meta.get("name", ""),
            " ".join(meta.get("tags", [])),
            " ".join(meta.get("categories", [])),
        ]).lower()
        if all(t in hay for t in terms):
            matches.append({
                "slug": slug,
                "name": meta.get("name", slug),
                "categories": meta.get("categories", []),
                "tags": meta.get("tags", [])[:6],
                "download_count": meta.get("download_count", 0),
            })
    matches.sort(key=lambda x: -x["download_count"])
    return matches[:limit]


def _resolve_polyhaven_slug(asset_type: str, slug: str, catalog: dict | None = None) -> str | None:
    if catalog is None:
        catalog = fetch_json(f"https://api.polyhaven.com/assets?t={asset_type}")
    if slug in catalog:
        return slug
    # Prefix / fuzzy fallback (e.g., rock_face -> rock_face_03)
    low = slug.lower()
    for k in sorted(catalog.keys()):
        if k.lower().startswith(low):
            return k
    for k in sorted(catalog.keys()):
        if low in k.lower():
            return k
    return None


def install_polyhaven_texture(slug: str, res: str = "1k", catalog: dict | None = None) -> dict:
    resolved = _resolve_polyhaven_slug("textures", slug, catalog)
    if not resolved:
        return {"slug": slug, "ok": False, "error": "not found in Poly Haven textures"}
    try:
        files = fetch_json(f"https://api.polyhaven.com/files/{resolved}")
        out_dir = TEX_DIR / resolved
        out_dir.mkdir(parents=True, exist_ok=True)
        saved = []
        total_bytes = 0
        # Grab Diffuse, Normal (GL), Roughness (and Displacement if available)
        map_keys = [("Diffuse", "diffuse"), ("nor_gl", "normal"), ("Rough", "roughness"), ("Displacement", "disp")]
        for api_key, suffix in map_keys:
            node = files.get(api_key, {})
            if not node:
                continue
            rkey = res if res in node else ("1k" if "1k" in node else sorted(node.keys())[0])
            fmt_node = node[rkey]
            fmt = "jpg" if "jpg" in fmt_node else ("png" if "png" in fmt_node else sorted(fmt_node.keys())[0])
            url = fmt_node[fmt]["url"]
            ext = Path(urllib.parse.urlparse(url).path).suffix or f".{fmt}"
            dest = out_dir / f"{resolved}_{suffix}_{rkey}{ext}"
            sz = download_file(url, dest)
            total_bytes += sz
            saved.append(dest.name)
        return {"slug": resolved, "type": "texture", "ok": bool(saved), "files": saved, "kb": total_bytes // 1024}
    except Exception as e:
        return {"slug": resolved, "type": "texture", "ok": False, "error": str(e)}


def install_polyhaven_hdri(slug: str, label: str | None = None, res: str = "2k", catalog: dict | None = None) -> dict:
    resolved = _resolve_polyhaven_slug("hdris", slug, catalog)
    if not resolved:
        return {"slug": slug, "ok": False, "error": "not found in Poly Haven hdris"}
    try:
        files = fetch_json(f"https://api.polyhaven.com/files/{resolved}")
        hdri_node = files.get("hdri", {})
        rkey = res if res in hdri_node else ("1k" if "1k" in hdri_node else sorted(hdri_node.keys())[0])
        fmt_node = hdri_node[rkey]
        fmt = "hdr" if "hdr" in fmt_node else sorted(fmt_node.keys())[0]
        url = fmt_node[fmt]["url"]
        prefix = f"{label}__" if label else ""
        dest = HDRI_DIR / f"{prefix}{resolved}_{rkey}.{fmt}"
        sz = download_file(url, dest)
        return {"slug": resolved, "type": "hdri", "ok": True, "file": dest.name, "kb": sz // 1024}
    except Exception as e:
        return {"slug": resolved, "type": "hdri", "ok": False, "error": str(e)}


def install_polyhaven_model(slug: str, res: str = "1k", catalog: dict | None = None) -> dict:
    resolved = _resolve_polyhaven_slug("models", slug, catalog)
    if not resolved:
        return {"slug": slug, "ok": False, "error": "not found in Poly Haven models"}
    try:
        files = fetch_json(f"https://api.polyhaven.com/files/{resolved}")
        gltf_node = files.get("gltf", {})
        if not gltf_node:
            return {"slug": resolved, "type": "model", "ok": False, "error": "no gltf bundle available"}
        rkey = res if res in gltf_node else ("1k" if "1k" in gltf_node else sorted(gltf_node.keys())[0])
        entry = gltf_node[rkey].get("gltf", {})
        main_url = entry.get("url")
        if not main_url:
            return {"slug": resolved, "type": "model", "ok": False, "error": "missing gltf url"}

        out_dir = MODELS_DIR / resolved
        out_dir.mkdir(parents=True, exist_ok=True)
        main_name = Path(urllib.parse.urlparse(main_url).path).name
        total_bytes = download_file(main_url, out_dir / main_name)
        for rel_path, inc in entry.get("include", {}).items():
            inc_url = inc.get("url")
            if inc_url:
                total_bytes += download_file(inc_url, out_dir / rel_path)
        return {
            "slug": resolved,
            "type": "model",
            "ok": True,
            "gltf": str(out_dir / main_name),
            "kb": total_bytes // 1024,
        }
    except Exception as e:
        return {"slug": resolved, "type": "model", "ok": False, "error": str(e)}


def convert_gltfs_to_glb(slugs: list[str] | None = None, max_bin_mb: int = 25) -> int:
    """Packs downloaded Poly Haven .gltf + textures into single-file .glb assets via Blender 4.x."""
    GLB_DIR.mkdir(parents=True, exist_ok=True)
    todo = []
    search_dirs = [MODELS_DIR / s for s in slugs] if slugs else sorted(MODELS_DIR.iterdir())
    for d in search_dirs:
        if not d.is_dir():
            continue
        gltfs = list(d.glob("*.gltf"))
        if not gltfs:
            continue
        bin_mb = sum(f.stat().st_size for f in d.glob("*.bin")) / (1024 * 1024)
        if bin_mb > max_bin_mb:
            print(f"[GLB SKIP] {d.name} ({bin_mb:.1f} MB binary — import directly as .gltf in Blender)", flush=True)
            continue
        out_glb = GLB_DIR / f"{d.name}.glb"
        if not out_glb.exists() or out_glb.stat().st_size < 1024:
            todo.append((str(gltfs[0]), str(out_glb)))
    if not todo:
        print("[GLB] All downloaded Poly Haven models already packed as .glb", flush=True)
        return 0

    py_sp = subprocess.check_output(
        [sys.executable, "-c", "import numpy, os; print(os.path.dirname(os.path.dirname(numpy.__file__)))"],
        text=True,
    ).strip()
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": os.environ.get("HOME", "/home/antigravity")}
    todo_json = json.dumps(todo)
    bscript = f"""
import sys, ctypes
if {py_sp!r} not in sys.path:
    sys.path.append({py_sp!r})
import bpy, json
pairs = json.loads({todo_json!r})
ok = 0
for src, dst in pairs:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.import_scene.gltf(filepath=src)
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='JPEG')
        ok += 1
        print('[GLB OK]', dst, flush=True)
    except Exception as e:
        print('[GLB ERR]', src, e, flush=True)
print(f'[GLB SUMMARY] Converted {{ok}}/{{len(pairs)}}', flush=True)
"""
    subprocess.run(
        ["blender", "--background", "--python-expr", bscript],
        env=env,
        check=False,
    )
    return len(todo)


def sketchfab_search(query: str, count: int = 8, max_faces: int = 120000) -> list[dict]:
    params = urllib.parse.urlencode({
        "type": "models",
        "downloadable": "true",
        "q": query,
        "count": str(count),
        "sort_by": "-likeCount",
    })
    data = fetch_json(f"https://api.sketchfab.com/v3/search?{params}")
    out = []
    for m in data.get("results", []):
        fc = m.get("faceCount") or 0
        if max_faces and fc > max_faces:
            continue
        lic = (m.get("license") or {}).get("label") or (m.get("license") or {}).get("slug") or "Standard/CC"
        out.append({
            "uid": m["uid"],
            "name": m["name"],
            "author": (m.get("user") or {}).get("username", ""),
            "face_count": fc,
            "like_count": m.get("likeCount", 0),
            "license": lic,
            "viewer_url": m.get("viewerUrl", f"https://sketchfab.com/3d-models/{m['uid']}"),
        })
    return out


def sketchfab_build_catalog() -> dict:
    SKILL_REF_DIR.mkdir(parents=True, exist_ok=True)
    catalog = {"source": "sketchfab_v3_live_search", "note": "Set SKETCHFAB_API_TOKEN and run sketchfab-sync-catalog to auto-download GLB archives.", "categories": {}}
    for key, q, max_f, purpose in SKETCHFAB_CURATED_QUERIES:
        try:
            hits = sketchfab_search(q, count=6, max_faces=max_f)[:3]
        except Exception as e:
            hits = [{"error": str(e)}]
        catalog["categories"][key] = {
            "query": q,
            "purpose": purpose,
            "models": hits,
        }
        print(f"[SKETCHFAB] {key:24s} -> {len(hits)} downloadable models indexed", flush=True)
    SF_CATALOG_PATH.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    print(f"[SKETCHFAB] Saved curated catalog to {SF_CATALOG_PATH}", flush=True)
    return catalog


def sketchfab_download(uid: str, name: str | None = None) -> dict:
    token = os.environ.get("SKETCHFAB_API_TOKEN", "").strip()
    if not token:
        return {
            "uid": uid,
            "ok": False,
            "error": "SKETCHFAB_API_TOKEN is not set. Save your free Sketchfab Personal API Token (from sketchfab.com/settings/password) into SKETCHFAB_API_TOKEN and re-run.",
        }
    auth_hdr = {"Authorization": f"Token {token}"}
    try:
        info = fetch_json(f"https://api.sketchfab.com/v3/models/{uid}/download", headers=auth_hdr)
        dl_node = info.get("glb") or info.get("gltf")
        if not dl_node or not dl_node.get("url"):
            return {"uid": uid, "ok": False, "error": "No GLB/GLTF download URL returned"}
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", (name or uid)).strip("_").lower()
        out_dir = SF_DIR / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        url = dl_node["url"]
        if "glb" in info and info["glb"].get("url") == url:
            glb_dest = out_dir / f"{slug}.glb"
            sz = download_file(url, glb_dest)
            GLB_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(glb_dest, GLB_DIR / f"sf_{slug}.glb")
            return {"uid": uid, "slug": slug, "ok": True, "glb": str(GLB_DIR / f"sf_{slug}.glb"), "kb": sz // 1024}
        else:
            zip_dest = out_dir / f"{slug}.zip"
            sz = download_file(url, zip_dest)
            with zipfile.ZipFile(zip_dest, "r") as zf:
                zf.extractall(out_dir)
            gltfs = list(out_dir.rglob("*.gltf")) + list(out_dir.rglob("*.glb"))
            return {"uid": uid, "slug": slug, "ok": True, "extracted": [str(g) for g in gltfs], "kb": sz // 1024}
    except urllib.error.HTTPError as e:
        return {"uid": uid, "ok": False, "error": f"HTTP {e.code}: {e.read(200).decode('utf-8', 'ignore')}"}
    except Exception as e:
        return {"uid": uid, "ok": False, "error": str(e)}


def sync_manifests():
    """Updates polyhaven_cc0_manifest.json and blender_asset_manifest.json with all installed assets."""
    tex_list = sorted([p.name for p in TEX_DIR.iterdir() if p.is_dir()]) if TEX_DIR.exists() else []
    hdri_list = sorted([p.name for p in HDRI_DIR.iterdir() if p.suffix.lower() in (".hdr", ".exr")]) if HDRI_DIR.exists() else []
    mod_list = sorted([p.name for p in MODELS_DIR.iterdir() if p.is_dir()]) if MODELS_DIR.exists() else []
    glb_list = sorted([p.name for p in GLB_DIR.iterdir() if p.suffix.lower() == ".glb"]) if GLB_DIR.exists() else []
    sf_list = sorted([p.name for p in SF_DIR.iterdir() if p.is_dir()]) if SF_DIR.exists() else []

    ph_manifest = {
        "license": "CC0 1.0 Universal (Poly Haven) + Sketchfab curated catalog",
        "counts": {
            "pbr_textures": len(tex_list),
            "hdris": len(hdri_list),
            "polyhaven_models_gltf": len(mod_list),
            "packed_glb_models": len(glb_list),
            "sketchfab_downloaded": len(sf_list),
        },
        "pbr_textures": tex_list,
        "hdris": hdri_list,
        "models_gltf": mod_list,
        "packed_glb": glb_list,
        "sketchfab_downloaded": sf_list,
    }
    PH_MANIFEST_PATH.write_text(json.dumps(ph_manifest, indent=2), encoding="utf-8")

    # Refresh top-level blender_asset_manifest.json while preserving existing schema
    all_glbs = sorted(KIT_ROOT.glob("**/*.glb"))
    assets_entries = []
    for g in all_glbs:
        rel = str(g.relative_to(KIT_ROOT))
        cat = "prop"
        low = rel.lower()
        if "character" in low or "simo_" in low or "invading_" in low or "infantry_" in low:
            cat = "character"
        elif "vfx" in low:
            cat = "vfx"
        elif "environment" in low or "town" in low or "cabin" in low:
            cat = "environment"
        assets_entries.append({
            "id": g.stem,
            "category": cat,
            "path": rel,
            "kb": g.stat().st_size // 1024,
        })
    manifest = {
        "version": "v11_polyhaven_sketchfab_hub",
        "total_glb_assets": len(assets_entries),
        "pbr_textures_count": len(tex_list),
        "hdris_count": len(hdri_list),
        "sketchfab_catalog": str(SF_CATALOG_PATH.relative_to(KIT_ROOT)) if SF_CATALOG_PATH.exists() else "",
        "assets": assets_entries,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        f"[MANIFEST] Synced: {len(assets_entries)} GLBs | {len(tex_list)} PBR textures | {len(hdri_list)} HDRIs | {len(sf_list)} Sketchfab models",
        flush=True,
    )


def register_blender_asset_library():
    """
    Creates a native Blender 4.x Asset Browser library containing all installed Poly Haven PBR
    materials & HDRIs + registers the library directory in Blender 4.0 user preferences.
    """
    ASSET_LIB_DIR.mkdir(parents=True, exist_ok=True)
    cats_file = ASSET_LIB_DIR / "blender_assets.cats.txt"
    cats_file.write_text(
        "VERSION 1\n"
        "a1000001-0000-4000-8000-000000000001:PolyHaven PBR Materials:PolyHaven PBR Materials\n"
        "a1000002-0000-4000-8000-000000000002:PolyHaven 3D Props:PolyHaven 3D Props\n"
        "a1000003-0000-4000-8000-000000000003:Roblox Cast & Props:Roblox Cast & Props\n",
        encoding="utf-8",
    )

    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": os.environ.get("HOME", "/home/antigravity")}
    bscript = f"""
import bpy
from pathlib import Path

TEX_DIR = Path({str(TEX_DIR)!r})
ASSET_LIB_DIR = Path({str(ASSET_LIB_DIR)!r})
LIB_BLEND = ASSET_LIB_DIR / "polyhaven_pbr_materials_library.blend"

bpy.ops.wm.read_factory_settings(use_empty=True)
count = 0
for tdir in sorted(TEX_DIR.iterdir()):
    if not tdir.is_dir():
        continue
    diff = list(tdir.glob("*_diffuse_*"))
    norm = list(tdir.glob("*_normal_*"))
    rough = list(tdir.glob("*_roughness_*"))
    if not diff:
        continue
    mat = bpy.data.materials.new(f"PH_{{tdir.name}}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    im_d = nt.nodes.new("ShaderNodeTexImage")
    im_d.image = bpy.data.images.load(str(diff[0]), check_existing=True)
    nt.links.new(mp.outputs["Vector"], im_d.inputs["Vector"])
    nt.links.new(im_d.outputs["Color"], bsdf.inputs["Base Color"])

    if rough:
        im_r = nt.nodes.new("ShaderNodeTexImage")
        im_r.image = bpy.data.images.load(str(rough[0]), check_existing=True)
        im_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], im_r.inputs["Vector"])
        nt.links.new(im_r.outputs["Color"], bsdf.inputs["Roughness"])

    if norm:
        im_n = nt.nodes.new("ShaderNodeTexImage")
        im_n.image = bpy.data.images.load(str(norm[0]), check_existing=True)
        im_n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], im_n.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(im_n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    mat.asset_mark()
    mat.asset_data.catalog_id = "a1000001-0000-4000-8000-000000000001"
    mat.asset_data.description = f"Poly Haven CC0 PBR Material: {{tdir.name}}"
    count += 1

bpy.ops.wm.save_as_mainfile(filepath=str(LIB_BLEND))
print(f"[ASSET BROWSER] Marked {{count}} Poly Haven PBR materials in {{LIB_BLEND}}", flush=True)

# Register Asset Library in Blender 4.0 user preferences
prefs = bpy.context.preferences
libs = prefs.filepaths.asset_libraries
existing = [l for l in libs if l.name == "RobloxStory_PolyHaven_Sketchfab"]
if not existing:
    bpy.ops.preferences.asset_library_add(directory=str(ASSET_LIB_DIR))
    libs[-1].name = "RobloxStory_PolyHaven_Sketchfab"
else:
    existing[0].path = str(ASSET_LIB_DIR)
bpy.ops.wm.save_userpref()
print("[ASSET BROWSER] Registered library 'RobloxStory_PolyHaven_Sketchfab' in Blender preferences", flush=True)
"""
    subprocess.run(
        ["blender", "--background", "--python-expr", bscript],
        env=env,
        check=False,
    )


def install_pack(pack_name: str, tex_res: str = "1k", hdri_res: str = "2k", mod_res: str = "1k"):
    names = list(PACKS.keys()) if pack_name == "all" else [pack_name]
    tex_slugs, hdri_pairs, mod_slugs = [], [], []
    for n in names:
        if n not in PACKS:
            raise SystemExit(f"Unknown pack: {n}. Choose from: {', '.join(PACKS.keys())}, all")
        tex_slugs.extend(PACKS[n]["textures"])
        hdri_pairs.extend(PACKS[n]["hdris"])
        mod_slugs.extend(PACKS[n]["models"])

    print(f"[HUB] Fetching live Poly Haven catalogs for pack '{pack_name}'...", flush=True)
    cat_tex = fetch_json("https://api.polyhaven.com/assets?t=textures")
    cat_hdri = fetch_json("https://api.polyhaven.com/assets?t=hdris")
    cat_mod = fetch_json("https://api.polyhaven.com/assets?t=models")

    results = {"textures": [], "hdris": [], "models": []}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        f_tex = [ex.submit(install_polyhaven_texture, s, tex_res, cat_tex) for s in tex_slugs]
        f_hdri = [ex.submit(install_polyhaven_hdri, s, lbl, hdri_res, cat_hdri) for s, lbl in hdri_pairs]
        f_mod = [ex.submit(install_polyhaven_model, s, mod_res, cat_mod) for s in mod_slugs]

        for fut in concurrent.futures.as_completed(f_tex):
            r = fut.result()
            results["textures"].append(r)
            print("  TEX:", r["slug"], "OK" if r.get("ok") else f"FAIL ({r.get('error')})", f"{r.get('kb',0)}KB", flush=True)
        for fut in concurrent.futures.as_completed(f_hdri):
            r = fut.result()
            results["hdris"].append(r)
            print("  HDRI:", r["slug"], "OK" if r.get("ok") else f"FAIL ({r.get('error')})", f"{r.get('kb',0)}KB", flush=True)
        for fut in concurrent.futures.as_completed(f_mod):
            r = fut.result()
            results["models"].append(r)
            print("  MOD:", r["slug"], "OK" if r.get("ok") else f"FAIL ({r.get('error')})", f"{r.get('kb',0)}KB", flush=True)

    ok_mods = [r["slug"] for r in results["models"] if r.get("ok")]
    convert_gltfs_to_glb(ok_mods)
    register_blender_asset_library()
    sync_manifests()
    print(
        f"[PACK DONE] Textures OK: {sum(r['ok'] for r in results['textures'])}/{len(tex_slugs)} | "
        f"HDRIs OK: {sum(r['ok'] for r in results['hdris'])}/{len(hdri_pairs)} | "
        f"Models OK: {sum(r['ok'] for r in results['models'])}/{len(mod_slugs)}",
        flush=True,
    )


def main():
    ap = argparse.ArgumentParser(description="Poly Haven + Sketchfab Never-Ending Blender Resource Hub")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ps = sub.add_parser("polyhaven-search")
    p_ps.add_argument("type", choices=["textures", "hdris", "models"])
    p_ps.add_argument("query")
    p_ps.add_argument("--limit", type=int, default=20)

    p_pi = sub.add_parser("polyhaven-install")
    p_pi.add_argument("type", choices=["textures", "hdris", "models"])
    p_pi.add_argument("slug")
    p_pi.add_argument("--res", default="1k")
    p_pi.add_argument("--label", default=None)

    p_pp = sub.add_parser("polyhaven-install-pack")
    p_pp.add_argument("pack", choices=["winter_never_ends", "story_universal", "all"])
    p_pp.add_argument("--tex-res", default="1k")
    p_pp.add_argument("--hdri-res", default="2k")
    p_pp.add_argument("--mod-res", default="1k")

    p_ss = sub.add_parser("sketchfab-search")
    p_ss.add_argument("query")
    p_ss.add_argument("--count", type=int, default=8)
    p_ss.add_argument("--max-faces", type=int, default=120000)

    sub.add_parser("sketchfab-build-catalog")

    p_sd = sub.add_parser("sketchfab-download")
    p_sd.add_argument("uid")
    p_sd.add_argument("--name", default=None)

    sub.add_parser("sketchfab-sync-catalog")
    sub.add_parser("register-blender-library")
    sub.add_parser("sync-manifests")

    args = ap.parse_args()
    if args.cmd == "polyhaven-search":
        print(json.dumps(polyhaven_search(args.type, args.query, args.limit), indent=2))
    elif args.cmd == "polyhaven-install":
        if args.type == "textures":
            res = install_polyhaven_texture(args.slug, args.res)
        elif args.type == "hdris":
            res = install_polyhaven_hdri(args.slug, args.label, args.res)
        else:
            res = install_polyhaven_model(args.slug, args.res)
            if res.get("ok"):
                convert_gltfs_to_glb([res["slug"]])
        register_blender_asset_library()
        sync_manifests()
        print(json.dumps(res, indent=2))
    elif args.cmd == "polyhaven-install-pack":
        install_pack(args.pack, args.tex_res, args.hdri_res, args.mod_res)
    elif args.cmd == "sketchfab-search":
        print(json.dumps(sketchfab_search(args.query, args.count, args.max_faces), indent=2))
    elif args.cmd == "sketchfab-build-catalog":
        sketchfab_build_catalog()
    elif args.cmd == "sketchfab-download":
        res = sketchfab_download(args.uid, args.name)
        sync_manifests()
        print(json.dumps(res, indent=2))
    elif args.cmd == "sketchfab-sync-catalog":
        if not SF_CATALOG_PATH.exists():
            sketchfab_build_catalog()
        cat = json.loads(SF_CATALOG_PATH.read_text(encoding="utf-8"))
        out = []
        for ckey, cinfo in cat.get("categories", {}).items():
            models = cinfo.get("models", [])
            if models and "uid" in models[0]:
                out.append(sketchfab_download(models[0]["uid"], name=ckey))
        sync_manifests()
        print(json.dumps(out, indent=2))
    elif args.cmd == "register-blender-library":
        register_blender_asset_library()
    elif args.cmd == "sync-manifests":
        sync_manifests()


if __name__ == "__main__":
    main()
