"""
Scans all .glb models in harshgamer84-byte/roblox-story-animation-kit and builds
blender_asset_manifest.json at the repo root so BloxForge Studio can auto-load
every Blender 3D asset with 1 click (and auto-discover future assets automatically).
"""

import json
import os
from datetime import datetime, timezone

REPO_ROOT = "/home/antigravity/roblox-story-animation-kit"
RAW_BASE = "https://raw.githubusercontent.com/harshgamer84-byte/roblox-story-animation-kit/main"

# Curated display metadata for v5 mega pack + v4/classic assets
V5_LABELS = {
    "police_cruiser": ("Police Cruiser", ["vehicle", "car", "police", "chase", "city"]),
    "sports_supercar": ("Sports Supercar", ["vehicle", "car", "luxury", "race", "rich"]),
    "city_pickup_truck": ("City Pickup Truck", ["vehicle", "truck", "town", "offroad"]),
    "armored_swat_van": ("Armored SWAT Van", ["vehicle", "police", "tactical", "action"]),
    "school_bus": ("School Bus", ["vehicle", "school", "bus", "town"]),
    "rescue_helicopter": ("Rescue Helicopter", ["vehicle", "air", "rescue", "action"]),
    "military_tank": ("Military Tank", ["vehicle", "war", "military", "winter", "action"]),
    "speed_motorcycle": ("Speed Motorcycle", ["vehicle", "bike", "chase", "cyber"]),
    "roblox_school_building": ("Roblox School Building", ["building", "school", "town"]),
    "police_station": ("Police Station", ["building", "police", "city", "crime"]),
    "bank_building_vault": ("Classical Bank Building", ["building", "bank", "heist", "city"]),
    "hospital_clinic": ("Hospital Clinic", ["building", "hospital", "medical", "story"]),
    "prison_cell_block": ("Prison Cell Block", ["interior", "prison", "jail", "crime"]),
    "medieval_castle_tower": ("Medieval Castle Tower", ["building", "medieval", "fantasy", "knight"]),
    "finnish_snow_cabin": ("Finnish Snow Cabin", ["building", "winter", "snow", "cabin"]),
    "city_skyscraper_block": ("City Skyscraper Tower", ["building", "city", "urban", "night"]),
    "classroom_desk_chair": ("Classroom Desk & Chair", ["interior", "school", "furniture"]),
    "courtroom_judge_bench": ("Courtroom Judge Bench", ["interior", "court", "law", "story"]),
    "hospital_bed_monitor": ("Hospital Bed & Monitor", ["interior", "hospital", "medical"]),
    "office_boss_desk": ("Executive Boss Desk", ["interior", "office", "ceo", "furniture"]),
    "cozy_bedroom_set": ("Cozy Bedroom Set", ["interior", "bedroom", "home", "furniture"]),
    "bank_vault_door": ("Armored Bank Vault Door", ["interior", "bank", "heist", "vault"]),
    "dining_feast_table": ("Medieval Feast Table", ["interior", "dining", "medieval", "furniture"]),
    "cinema_couch_tv_set": ("Living Room Sofa & TV", ["interior", "home", "living", "furniture"]),
    "mosin_sniper_rifle": ("Winter Sniper Rifle", ["weapon", "rifle", "winter", "military"]),
    "katana_glowing_blade": ("Spirit Katana & Stand", ["weapon", "katana", "anime", "sword"]),
    "medieval_greatsword_shield": ("Knight Greatsword & Shield", ["weapon", "medieval", "knight", "sword"]),
    "tactical_assault_rifle": ("Tactical Assault Rifle", ["weapon", "tactical", "military", "action"]),
    "arcane_magic_staff": ("Arcane Crystal Staff", ["weapon", "magic", "wizard", "fantasy"]),
    "cyber_plasma_blade": ("Cyber Plasma Blade", ["weapon", "scifi", "cyber", "neon"]),
    "golden_crown_scepter": ("Royal Crown & Scepter", ["prop", "royal", "king", "gold"]),
    "tactical_backpack_radio": ("Tactical Backpack & Radio", ["gear", "military", "adventure"]),
    "vintage_street_lamp": ("Vintage Street Lamp", ["street", "light", "town", "night"]),
    "traffic_light_pole": ("Traffic Light Pole", ["street", "city", "road"]),
    "park_bench_trashbin": ("Park Bench & Bin", ["street", "park", "town"]),
    "city_bus_stop": ("City Bus Stop Shelter", ["street", "city", "night"]),
    "vending_machine_neon": ("Neon Vending Machine", ["street", "anime", "city", "neon"]),
    "fire_hydrant_barrier": ("Fire Hydrant & Barricade", ["street", "police", "city"]),
    "wooden_market_stall": ("Town Market Stall", ["street", "medieval", "town", "shop"]),
    "chainlink_security_gate": ("Security Fence & Gate", ["street", "prison", "military"]),
    "snowy_arctic_pine": ("Snowy Arctic Pine Tree", ["nature", "winter", "snow", "tree"]),
    "cherry_blossom_sakura": ("Cherry Blossom Sakura Tree", ["nature", "anime", "tree", "pink"]),
    "oak_tree_lush": ("Lush Roblox Oak Tree", ["nature", "town", "tree", "forest"]),
    "cinematic_boulder_cluster": ("Cinematic Boulder Cluster", ["nature", "rock", "landscape"]),
    "campfire_ring": ("Campfire Stone Ring", ["nature", "fire", "camping", "survival"]),
    "wooden_footbridge": ("Arched Wooden Footbridge", ["nature", "park", "medieval", "bridge"]),
    "crystal_cave_cluster": ("Glowing Crystal Cluster", ["nature", "fantasy", "cave", "glow"]),
    "graveyard_tombstone_iron": ("Graveyard Tombstone & Fence", ["horror", "mystery", "night"]),
    "treasure_chest_gold": ("Open Gold Treasure Chest", ["prop", "gold", "fantasy", "rich"]),
    "stack_of_cash_briefcase": ("Cash Briefcase", ["prop", "heist", "money", "rich"]),
    "security_camera_pole": ("CCTV Security Camera", ["prop", "crime", "heist", "city"]),
    "trophy_pedestal_gold": ("Golden Trophy Pedestal", ["prop", "victory", "school", "gold"]),
    "wooden_signpost_arrows": ("Town Wooden Signpost", ["prop", "town", "medieval", "direction"]),
    "science_lab_beakers": ("Science Lab Workbench", ["prop", "science", "school", "glow"]),
    "magic_spellbook_pedestal": ("Glowing Spellbook Lectern", ["prop", "magic", "fantasy", "glow"]),
    "red_explosive_barrel_tnt": ("Explosive Barrel & TNT", ["prop", "action", "explosion", "danger"]),
    "spotlight_truss_rig": ("Stage Spotlight Truss", ["fx", "stage", "lighting", "concert"]),
    "hologram_projector_pad": ("Hologram Projector Pad", ["fx", "scifi", "cyber", "glow"]),
    "glowing_magic_circle": ("Glowing Magic Rune Circle", ["fx", "anime", "magic", "powerup"]),
    "shattered_ground_crater": ("Shattered Impact Crater", ["fx", "fight", "anime", "destruction"]),
    "cinema_cloud_cluster": ("Stylized Sky Cloud Cluster", ["fx", "sky", "environment"]),
    "laser_security_grid": ("Crimson Laser Security Grid", ["fx", "heist", "scifi", "laser"]),
    "portal_archway_stone": ("Dimensional Portal Archway", ["fx", "portal", "fantasy", "glow"]),
    "meteor_fireball_rock": ("Blazing Meteor Fireball", ["fx", "fire", "destruction", "climax"]),
}

CATEGORY_LABELS = {
    "characters_v5": "Characters (Expressive v5)",
    "characters_v4": "Characters (Cinema Roster)",
    "characters_classic": "Characters (Classic)",
    "vehicles": "Vehicles",
    "buildings_sets": "Buildings & Sets",
    "interiors_furniture": "Interiors & Furniture",
    "weapons_gear": "Weapons & Gear",
    "street_urban": "Street & Urban",
    "nature_landscape": "Nature & Landscape",
    "story_props": "Story Props",
    "cinematic_fx_stage": "Cinematic FX & Stage",
    "realistic_cc0": "Realistic Cinema Props (CC0)",
    "vfx_meshes": "3D VFX Meshes",
    "environments": "Full Town Environments",
}


def humanize(stem: str) -> str:
    clean = stem.replace("char_", "").replace("vfx_", "").replace("_", " ").strip()
    return " ".join(w.capitalize() for w in clean.split())


def classify(rel_path: str, stem: str):
    parts = rel_path.split("/")
    if "v5_blender_mega_pack" in parts:
        cat = parts[2]
        label, tags = V5_LABELS.get(stem, (humanize(stem), [cat]))
        return cat, label, tags, "v5-mega"
    if "realistic_glb" in parts:
        return "realistic_cc0", f"{humanize(stem)} (Realistic PBR)", ["realistic", "pbr", "cc0", "polyhaven", "cinema"], "v4-cc0-realistic"
    if "08_winter_never_ends_v5" in parts:
        return "characters_v5", f"{humanize(stem)} (Winter v5)", ["character", "winter", "expressive", "roblox"], "v5.2-winter"
    if "character_roster" in parts:
        return "characters_v4", humanize(stem), ["character", "roblox", "cinema", "avatar"], "v4-cinema"
    if "vfx_library" in parts:
        return "vfx_meshes", f"VFX: {humanize(stem)}", ["vfx", "fx", "effect", "3d"], "v4-vfx"
    if "roblox_environments" in parts:
        return "environments", humanize(stem), ["environment", "town", "street", "set"], "v4-env"
    if stem.startswith("char_"):
        return "characters_classic", f"{humanize(stem)} (Classic)", ["character", "classic", "roblox"], "v3-classic"
    if stem in ("classic_town_full", "chess_arena", "ground_and_mountains", "street_segment"):
        return "environments", humanize(stem), ["environment", "town", "arena", "set"], "v3-classic"
    if stem in ("clock_tower", "house_medieval", "house_suburban", "stone_guardian_statue", "stone_well"):
        return "buildings_sets", humanize(stem), ["building", "town", "medieval", "classic"], "v3-classic"
    if stem == "trees_pack":
        return "nature_landscape", "Classic Trees Pack", ["nature", "trees", "pack"], "v3-classic"
    if stem == "weapons_pack":
        return "weapons_gear", "Classic Weapons Pack", ["weapon", "pack", "sword"], "v3-classic"
    return "story_props", humanize(stem), ["prop", "pack", "classic"], "v3-classic"


def main():
    assets = []
    for root, _, files in os.walk(REPO_ROOT):
        if ".git" in root:
            continue
        for fn in sorted(files):
            if not fn.lower().endswith(".glb"):
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, REPO_ROOT).replace("\\", "/")
            stem = os.path.splitext(fn)[0]
            size = os.path.getsize(full)
            cat, label, tags, pack = classify(rel, stem)
            asset_id = f"blender-{cat}-{stem}".lower().replace("_", "-")
            assets.append({
                "id": asset_id,
                "name": label,
                "category": cat,
                "categoryLabel": CATEGORY_LABELS.get(cat, humanize(cat)),
                "pack": pack,
                "tags": tags,
                "repoPath": rel,
                "rawUrl": f"{RAW_BASE}/{rel}",
                "sizeBytes": size,
                "sizeKb": round(size / 1024, 1),
            })

    # Sort neatly by category priority then name
    cat_order = list(CATEGORY_LABELS.keys())
    assets.sort(key=lambda a: (cat_order.index(a["category"]) if a["category"] in cat_order else 99, a["name"]))

    counts = {}
    for a in assets:
        counts[a["category"]] = counts.get(a["category"], 0) + 1

    manifest = {
        "schemaVersion": 1,
        "repo": "harshgamer84-byte/roblox-story-animation-kit",
        "branch": "main",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "totalAssets": len(assets),
        "categories": [
            {"id": cid, "label": CATEGORY_LABELS[cid], "count": counts[cid]}
            for cid in cat_order if cid in counts
        ],
        "assets": assets,
    }

    out_path = os.path.join(REPO_ROOT, "blender_asset_manifest.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"Wrote {out_path} with {len(assets)} total Blender .glb assets across {len(manifest['categories'])} categories:")
    for c in manifest["categories"]:
        print(f"  - {c['label']}: {c['count']}")


if __name__ == "__main__":
    main()
