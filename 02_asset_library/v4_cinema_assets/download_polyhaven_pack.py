#!/usr/bin/env python3
"""Download curated CC0 realistic 3D models, PBR texture maps, and HDRI skies from Poly Haven."""
import concurrent.futures
import json
import os
import urllib.request
from pathlib import Path

BASE = Path("/home/antigravity/roblox-story-animation-kit/02_asset_library/v4_cinema_assets")
MODELS_DIR = BASE / "realistic_models"
TEX_DIR = BASE / "pbr_textures"
HDRI_DIR = BASE / "hdris"
HEADERS = {"User-Agent": "RobloxStoryStudio/4.0"}

MODELS = [
    "street_lamp_01",
    "tree_small_02",
    "jacaranda_tree",
    "fir_tree_01",
    "rock_moss_set_01",
    "rock_moss_set_02",
    "grass_medium_01",
    "fern_02",
    "potted_plant_02",
    "Lantern_01",
    "treasure_chest",
    "Barrel_01",
    "cardboard_box_01",
    "power_box_01",
    "WetFloorSign_01",
    "wooden_picnic_table",
    "outdoor_table_chair_set_01",
    "wooden_table_02",
    "modern_arm_chair_01",
    "sofa_02",
    "GothicCabinet_01",
    "CashRegister_01",
    "Chandelier_01",
    "boombox",
    "Television_01",
    "alarm_clock_01",
    "CoffeeCart_01",
    "covered_car",
]

TEXTURES = [
    "asphalt_02",
    "concrete_floor_worn_001",
    "red_brick_03",
    "beige_wall_001",
    "painted_plaster_wall",
    "wood_planks",
    "laminate_floor_02",
    "aerial_grass_rock",
    "forrest_ground_01",
    "stone_tiles_02",
    "medieval_blocks_03",
    "metal_plate",
    "rusty_metal_02",
    "marble_01",
    "denmin_fabric_02",
    "fabric_pattern_07",
    "brown_leather",
    "bark_brown_02",
]

HDRIS = [
    ("kloofendal_48d_partly_cloudy_puresky", "sunny_suburban_day"),
    ("wide_street_01", "urban_midday_street"),
    ("belfast_sunset_puresky", "golden_hour_sunset"),
    ("the_sky_is_on_fire", "dramatic_climax_sunset"),
    ("overcast_soil_puresky", "moody_overcast_drama"),
    ("shanghai_bund", "neon_night_street"),
    ("moonless_golf", "dark_horror_night"),
    ("brown_photostudio_02", "indoor_studio_soft"),
]


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def download_file(url: str, dest: Path) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 100:
        return dest.stat().st_size
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    dest.write_bytes(data)
    return len(data)


def download_model(slug: str) -> dict:
    try:
        files = fetch_json(f"https://api.polyhaven.com/files/{slug}")
        gltf_node = files.get("gltf", {})
        res = "1k" if "1k" in gltf_node else (sorted(gltf_node.keys())[0] if gltf_node else None)
        if not res:
            return {"slug": slug, "ok": False, "error": "no gltf"}
        entry = gltf_node[res]["gltf"]
        out_dir = MODELS_DIR / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        total_bytes = 0
        main_file = out_dir / f"{slug}_{res}.gltf"
        total_bytes += download_file(entry["url"], main_file)
        for rel, info in (entry.get("include") or {}).items():
            total_bytes += download_file(info["url"], out_dir / rel)
        return {
            "slug": slug,
            "ok": True,
            "res": res,
            "gltf": str(main_file.relative_to(BASE)),
            "bytes": total_bytes,
            "license": "CC0",
            "source": f"https://polyhaven.com/a/{slug}",
        }
    except Exception as e:
        return {"slug": slug, "ok": False, "error": str(e)}


def download_texture(slug: str) -> dict:
    try:
        files = fetch_json(f"https://api.polyhaven.com/files/{slug}")
        out_dir = TEX_DIR / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        maps = {}
        total_bytes = 0
        for key, alias in [("Diffuse", "diffuse"), ("nor_gl", "normal"), ("Rough", "roughness"), ("AO", "ao")]:
            node = files.get(key, {})
            res = "1k" if "1k" in node else (sorted(node.keys())[0] if node else None)
            if not res:
                continue
            fmts = node[res]
            fmt = "jpg" if "jpg" in fmts else ("png" if "png" in fmts else list(fmts.keys())[0])
            dest = out_dir / f"{slug}_{alias}_{res}.{fmt}"
            total_bytes += download_file(fmts[fmt]["url"], dest)
            maps[alias] = str(dest.relative_to(BASE))
        return {
            "slug": slug,
            "ok": bool(maps),
            "maps": maps,
            "bytes": total_bytes,
            "license": "CC0",
            "source": f"https://polyhaven.com/a/{slug}",
        }
    except Exception as e:
        return {"slug": slug, "ok": False, "error": str(e)}


def download_hdri(item) -> dict:
    slug, mood = item
    try:
        files = fetch_json(f"https://api.polyhaven.com/files/{slug}")
        hnode = files.get("hdri", {})
        res = "1k" if "1k" in hnode else sorted(hnode.keys())[0]
        fmt = "hdr" if "hdr" in hnode[res] else list(hnode[res].keys())[0]
        dest = HDRI_DIR / f"{mood}__{slug}_{res}.{fmt}"
        sz = download_file(hnode[res][fmt]["url"], dest)
        return {
            "slug": slug,
            "mood": mood,
            "ok": True,
            "file": str(dest.relative_to(BASE)),
            "bytes": sz,
            "license": "CC0",
            "source": f"https://polyhaven.com/a/{slug}",
        }
    except Exception as e:
        return {"slug": slug, "mood": mood, "ok": False, "error": str(e)}


def main():
    for d in (MODELS_DIR, TEX_DIR, HDRI_DIR):
        d.mkdir(parents=True, exist_ok=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        m_res = list(ex.map(download_model, MODELS))
        t_res = list(ex.map(download_texture, TEXTURES))
        h_res = list(ex.map(download_hdri, HDRIS))

    manifest = {
        "source": "Poly Haven (https://polyhaven.com)",
        "license": "CC0 1.0 Universal (Public Domain)",
        "models": m_res,
        "textures": t_res,
        "hdris": h_res,
        "summary": {
            "models_ok": sum(1 for x in m_res if x.get("ok")),
            "textures_ok": sum(1 for x in t_res if x.get("ok")),
            "hdris_ok": sum(1 for x in h_res if x.get("ok")),
            "total_mb": round(
                (sum(x.get("bytes", 0) for x in m_res + t_res + h_res)) / (1024 * 1024), 2
            ),
        },
    }
    (BASE / "polyhaven_cc0_manifest.json").write_text(json.dumps(manifest, indent=2))

    # Write LICENSES_CC0.md
    lines = [
        "# Poly Haven CC0 Realistic 3D Assets, PBR Textures & HDRIs",
        "",
        "All assets listed below were downloaded directly from [Poly Haven](https://polyhaven.com) under the **CC0 1.0 Universal (Public Domain)** license — free for commercial YouTube monetization, modification, and redistribution without attribution requirements.",
        "",
        f"- **Realistic 3D Models (glTF 1K):** {manifest['summary']['models_ok']} / {len(MODELS)}",
        f"- **PBR Material Sets (Diffuse + Normal GL + Roughness + AO, 1K):** {manifest['summary']['textures_ok']} / {len(TEXTURES)}",
        f"- **HDRI Environment Skies (1K `.hdr`):** {manifest['summary']['hdris_ok']} / {len(HDRIS)}",
        f"- **Total Disk Size:** {manifest['summary']['total_mb']} MB",
        "",
        "## Realistic 3D Models",
    ]
    for m in m_res:
        if m.get("ok"):
            lines.append(f"- `{m['slug']}` ({m['bytes']//1024} KB) — {m['source']}")
    lines.append("\n## PBR Material Sets")
    for t in t_res:
        if t.get("ok"):
            lines.append(f"- `{t['slug']}` ({t['bytes']//1024} KB, maps: {', '.join(t['maps'].keys())}) — {t['source']}")
    lines.append("\n## HDRI Skies")
    for h in h_res:
        if h.get("ok"):
            lines.append(f"- `{h['mood']}` (`{h['slug']}`, {h['bytes']//1024} KB) — {h['source']}")
    (BASE / "LICENSES_CC0.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(manifest["summary"], indent=2))


if __name__ == "__main__":
    main()
