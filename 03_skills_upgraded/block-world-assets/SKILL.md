---
name: block-world-assets
description: Reusable modular 3D (Three.js + 20 standalone GLBs + Blender 4.x Tier-1A script), 2D (Canvas + Comic Stickers + 10 SVGs), and Audio (10 multi-character Kokoro/DSP voice profiles with vo_tighten, 40+ procedural SFX, 6 BGM beds, hard 0 dB dead-silence drops) asset library for Roblox / "In This Town" style animations, YouTube Shorts (9:16), Longform movies (16:9), and interactive HTML/WebGL experiences. Use whenever building 3D/2D blocky scenes, towns, houses, clock towers, streets, mountains, skies, rigged characters, weapons, VFX, or multi-voice story soundtracks.
---
# Block World Assets v3 — Reusable 3D, 2D, Blender & Audio Library

All reusable assets live permanently at `/home/antigravity/roblox-story-animation-kit/02_asset_library/` (also bundled inside `faceless-shorts/styles/block-world/example/src/assets/`).

## 1. Three-Tier Rendering Ecosystem
- **Tier 1A (Blender 4.x Cinema):** `02_asset_library/blender/render_block_world_blender.py` imports our `.glb` models into Blender Cycles/EEVEE Next with Poly Haven CC0 4K HDRI or Nishita Sun (`Key:Fill=5:1`), 60 FPS 2K/4K, and Vertigo camera rig. Pair with CMU/Mixamo BVH or `squall01337/mixamo-llm-mocap` (`489★`).
- **Tier 1B (Native Roblox Studio MCP):** Reference MIT-licensed `laSenu/roblox-in-this-town` (`131★`) for native Creator Store maps & ~75 solved Studio pitfalls.
- **Tier 2 (Instant Three.js / HTML / `faceless-shorts`):** Zero-install code pipeline in `02_asset_library/3d/` and `02_asset_library/2d/`.

## 2. 3D Procedural Modules (`02_asset_library/3d/`)
- **`materials.js`**: 16 procedural PBR materials (`studPlastic`, `smoothPlastic`, `woodPlank`, `brick`, `stone`, `cobble`, `asphalt`, `grass`, `roofShingle`, `windowGlass`, `neon`, `metal`, `ice`, `lava`, `water`, `marble`, `outline`).
- **`skies_and_lighting.js`**: GLSL SkyDome (clouds, stars, sun/moon) + 10 calibrated moods (`sunnyTown`, `goldenSunset`, `stormRain`, `foggyMystery`, `worldOnFire`, `nightNeon`, `bloodMoon`, `snowyAlpine`, `marsSciFi`, `voidArena`).
- **`characters.js`**: Zero-clip R6/R15 `BlockCharacter` with dedicated neck cylinder, open-front hair shell, `polygonOffset` face decals, 10 archetypes, 16 emotions, and 15 animations (including `tpose` freeze & zero-clip `sit`).
- **`environments.js`**: `buildHouse` (5 styles), `buildClockTower` (4 working faces, bloom-tuned), `buildStreetSegment`, `buildTree` (5 types), `buildGroundAndMountains`, `buildClassicTown`, `buildChessArena`, `buildStoneWell`.
- **`weapons_and_props.js`**: 16 procedural models (`spiritSword`, `katana`, `lightningSpear`, `warHammer`, `knightShield`, `magicStaff`, `laserRifle`, `stoneGuardianStatue`, `sheriffStar`, `gavel`, `fateCoin`, `pillBottle`, `potatoProp`, `chessKing`, `f1Car`, `auraCrystal`).
- **`vfx_and_camera.js`**: 7 procedural VFX + **10 viral camera rigs** including `frame0Hook` (centered front-3/4 hero by 1.5 s), `playerCamera` (FOV 58–68°, 2+ people in frame), `vertigoDollyZoom` (`34°→62°` focal-compensated), and `whipPunchZoom` (`easeOutExpo` + micro shake).

## 3. Standalone Exported 3D Models (`02_asset_library/glb_models/` — 20 `.glb` Files)
Import directly in Blender, Roblox Studio, Three.js, Unity, Unreal: `char_*.glb` (8), `classic_town_full.glb`, `clock_tower.glb`, `house_suburban.glb`, `house_medieval.glb`, `street_segment.glb`, `trees_pack.glb`, `ground_and_mountains.glb`, `chess_arena.glb`, `stone_well.glb`, `weapons_pack.glb`, `stone_guardian_statue.glb`, `story_props_pack.glb`.

## 4. 2D Canvas, Comic Stickers & 10 SVGs (`02_asset_library/2d/`)
- `block_world_2d.js`: `drawTownBackground2D`, `drawBlockCharacter2D`, `drawSpeedLines2D`, `drawViralCaption2D` (auto-fit safe-zone `y=70%`), and `drawComicSticker2D` (`???`, `!!!`, `ZZZ`, `1 HOUR LATER`, `AURA: 97%`).
- `svg_pack/`: 10 standalone vector `.svg` files.

## 5. Multi-Character Audio, `vo_tighten` & Hard `0 dB` Silence (`02_asset_library/audio/`)
- `voice_profiles.json`: 10 calibrated legal Kokoro-82M voice-blend + FFmpeg DSP profiles including `narrator_viral_lively` (210–255 WPM, F0 ~190 Hz, `vo_tighten` >140 ms pause trim), `narrator_fast`, `narrator_epic`, `hero_young`, `female_lead`, `villain_boss`, `sidekick_comic`, `authority_elder`, `inner_whisper`, `crowd_announcer`.
- `synth_sfx_bgm.py` + `mix.py`: 40+ SFX, 6 BGM genres, hard `0 dB` `dead_silence` twist cutouts, `-14.0 LUFS / -1.0 dBTP` mastering.