# Block World Reusable 3D, 2D & Audio Asset Library

All assets in this folder are **100% original procedural models, shaders, vector art, and synthesized audio** — free to reuse across unlimited future YouTube Shorts (9:16), Longform movies (16:9), Blender/Roblox Studio scenes, and interactive HTML/WebGL experiences.

## 1. Standalone 3D Models (`glb_models/` — 20 Binary `.glb` Files)
Import directly into **Blender**, **Roblox Studio**, **Three.js**, **Unity**, or **Unreal Engine**:
- **Characters (8):** `char_hero.glb`, `char_civilian.glb`, `char_villain_boss.glb`, `char_sheriff.glb`, `char_knight.glb`, `char_dragon_kin.glb`, `char_insect_mantis.glb`, `char_giant_titan.glb`
- **Architecture & World (9):** `classic_town_full.glb` (822 KB full town square!), `clock_tower.glb` (218 KB working 4-face tower), `house_suburban.glb`, `house_medieval.glb`, `street_segment.glb`, `trees_pack.glb`, `ground_and_mountains.glb`, `chess_arena.glb`, `stone_well.glb`
- **Weapons & Story Props (3):** `weapons_pack.glb` (7 weapons), `stone_guardian_statue.glb`, `story_props_pack.glb` (8 iconic props incl. Sheriff Star, Gavel, Fate Coin, Chess King, F1 Mini-Car, Aura Crystal)

## 2. Procedural Three.js Modules (`3d/` — 6 ES Modules)
Drop straight into any Three.js / WebGL / `faceless-shorts` project:
- `materials.js` — 16 PBR procedural materials (`studPlastic`, `smoothPlastic`, `woodPlank`, `brick`, `stone`, `cobble`, `asphalt`, `grass`, `roofShingle`, `windowGlass`, `neon`, `metal`, `ice`, `lava`, `water`, `marble`, `outline`)
- `skies_and_lighting.js` — Custom GLSL `SkyDome` shader + 10 atmosphere presets (`sunnyTown`, `goldenSunset`, `stormRain`, `foggyMystery`, `worldOnFire`, `nightNeon`, `bloodMoon`, `snowyAlpine`, `marsSciFi`, `voidArena`)
- `characters.js` — `BlockCharacter` rig with 16 Canvas expressions + 14 procedural animations + `.equipRight()` / `.equipLeft()`
- `environments.js` — Procedural houses, animated clock tower (`.userData.setTime(h, m)`), streets, trees, ground/mountains, chess arena, stone well
- `weapons_and_props.js` — 16 weapons & props
- `vfx_and_camera.js` — 7 procedural VFX + 6 cinematic camera rigs

## 3. 2D Canvas + 10 Standalone SVGs (`2d/` & `2d/svg_pack/`)
- `block_world_2d.js`: Parallax towns, blocky characters, speed lines, and mobile safe-zone viral captions (`y = 70%`).
- `svg_pack/`: 10 standalone vector `.svg` files ready for HTML, Figma, Canva, or thumbnails.

## 4. Multi-Character Voice Profiles, 40+ SFX & 6 BGM Beds (`audio/`)
- `voice_profiles.json`: 9 legal Kokoro-82M voice-blend + FFmpeg DSP presets (narrators, hero, female lead, villain boss, sidekick, elder, whisper, PA announcer).
- `synth_sfx_bgm.py`: Pure numpy/scipy 48 kHz synthesizer + 12 rendered reference `.wav` previews in `audio/samples/`.
