---
name: block-world-assets
description: Reusable modular 3D (Three.js + 20 standalone GLBs), 2D (Canvas + 10 SVGs), and Audio (9 multi-character Kokoro/DSP voice profiles, 40+ procedural SFX, 6 BGM beds) asset library for Roblox / "In This Town" style animations, YouTube Shorts (9:16), Longform movies (16:9), and interactive HTML/WebGL experiences. Use whenever building 3D/2D blocky scenes, towns, houses, clock towers, streets, mountains, skies, rigged characters, weapons, VFX, or multi-voice story soundtracks.
---
# Block World Assets — Reusable 3D, 2D & Audio Library

All reusable assets live permanently at `/home/antigravity/roblox-story-animation-kit/02_asset_library/` (also bundled inside `faceless-shorts/styles/block-world/example/src/assets/`).

## 1. 3D Procedural Modules (`02_asset_library/3d/`)
- **`materials.js`** (`MATERIALS`): 16 procedural PBR materials (`studPlastic`, `smoothPlastic`, `woodPlank`, `brick`, `stone`, `cobble`, `asphalt`, `grass`, `roofShingle`, `windowGlass`, `neon`, `metal`, `ice`, `lava`, `water`, `marble`, `outline`).
- **`skies_and_lighting.js`** (`buildSkyAndLighting`, `SKY_PRESETS`): Custom GLSL atmospheric SkyDome (animated clouds, sun/moon disc, twinkling stars) + calibrated directional/rim/hemisphere lights + `FogExp2` across 10 moods: `sunnyTown`, `goldenSunset`, `stormRain`, `foggyMystery`, `worldOnFire`, `nightNeon`, `bloodMoon`, `snowyAlpine`, `marsSciFi`, `voidArena`.
- **`characters.js`** (`BlockCharacter`, `CHARACTER_PRESETS`, `makeFaceTexture`): Riggable R6/R15 blocky humanoids (10 presets: `hero`, `civilian`, `rival`, `villainBoss`, `sheriff`, `lawyer`, `knight`, `dragonKin`, `giantTitan`, `insectMantis`), 16 Canvas facial expressions (`.setEmotion()`), 14 deterministic animations (`.animate(name, t)`), and `.equipRight()` / `.equipLeft()` hand anchors.
- **`environments.js`**: `buildHouse` (suburban/brick/medieval/cottage/modern), `buildClockTower` (4 animated working faces + `.userData.setTime(h, m)`), `buildStreetSegment`, `buildTree` (oak/pine/autumn/cherry/dead), `buildGroundAndMountains` (grass/stud/snow/mars/cobble/void + 18-peak mountain ring), `buildClassicTown`, `buildChessArena`, `buildStoneWell`.
- **`weapons_and_props.js`** (`WEAPONS_AND_PROPS`): 16 procedural models (`spiritSword`, `katana`, `lightningSpear`, `warHammer`, `knightShield`, `magicStaff`, `laserRifle`, `stoneGuardianStatue`, `sheriffStar`, `gavel`, `fateCoin`, `pillBottle`, `potatoProp`, `chessKing`, `f1Car`, `auraCrystal`).
- **`vfx_and_camera.js`** (`VFX`, `CAMERA_RIGS`): 7 procedural VFX (`auraRings`, `slashArc`, `lightningBolt`, `fireColumn`, `rainStorm`, `shockwave`, `frostBreath`) + 6 viral camera rigs (`dollyIn`, `orbitHero`, `giantReveal`, `combatShake`, `townFlyover`, `fovPunch`).

## 2. Standalone Exported 3D Models (`02_asset_library/glb_models/`)
20 ready-to-import binary `.glb` files for Blender, Roblox Studio, Three.js, Unity, and Unreal:
`char_hero.glb`, `char_civilian.glb`, `char_villain_boss.glb`, `char_sheriff.glb`, `char_knight.glb`, `char_dragon_kin.glb`, `char_insect_mantis.glb`, `char_giant_titan.glb`, `house_suburban.glb`, `house_medieval.glb`, `clock_tower.glb`, `street_segment.glb`, `trees_pack.glb`, `ground_and_mountains.glb`, `classic_town_full.glb`, `chess_arena.glb`, `stone_well.glb`, `weapons_pack.glb`, `stone_guardian_statue.glb`, `story_props_pack.glb`.
Regenerate or add custom GLBs anytime via `node 02_asset_library/3d/export_glb.mjs`.

## 3. 2D Canvas & SVG Pack (`02_asset_library/2d/`)
- `block_world_2d.js`: `drawTownBackground2D`, `drawBlockCharacter2D`, `drawSpeedLines2D`, `drawViralCaption2D` (calibrated safe-zone `y = 70%`).
- `svg_pack/`: 10 standalone vector `.svg` files (`char_hero`, `char_villain_boss`, `char_sheriff`, `clock_tower`, `suburban_house`, `town_street_skyline`, `spirit_sword`, `lightning_spear`, `stone_guardian`, `mountains_sunset`).

## 4. Multi-Character Audio & SFX (`02_asset_library/audio/`)
- `voice_profiles.json`: 9 legal Kokoro-82M voice-blend + FFmpeg DSP character profiles (`narrator_fast`, `narrator_epic`, `hero_young`, `female_lead`, `villain_boss`, `sidekick_comic`, `authority_elder`, `inner_whisper`, `crowd_announcer`).
- `synth_sfx_bgm.py`: 40+ procedural 48 kHz SFX + 6 dynamic BGM genres (`town_lofi_bounce`, `anime_combat_electro`, `mystery_fog_drone`, `epic_boss_synth`), mastered to `-14.0 LUFS / -1.0 dBTP`.

## 5. Benchmark Calibration Rules (From 96-Video Analysis)
- Shorts: `9:16`, **60 FPS**, optional **4K `2160×3840`** upscale, 145–178 s full 3-act arc (or 35–55 s punchy), 175–192 WPM, hook within `0–1.5 s`, midpoint twist at ~50%, loop/twist ending at 85–100%.
- Longform: `16:9`, **60 FPS**, 10–20 min with fresh chapter-act resets every **~108 s** (median across 243 measured chapters), 150–165 WPM.