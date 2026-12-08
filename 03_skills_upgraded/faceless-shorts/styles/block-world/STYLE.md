# Block World 3D v3 (`block-world`): Viral Roblox / "In This Town" Story Animations (9:16 Shorts & 16:9 Longform)

Engineered from our **100-video benchmark dataset (389.5M views)** + verified empirical frame-by-frame measurements from MIT-licensed **`laSenu/roblox-in-this-town`** (`131★`) + **3-Tier Rendering Architecture**.

## 1. Three-Tier Rendering Router (Pick Quality vs. Speed)
- **Tier 1A — Blender 4.x Cinema Master (Cycles / EEVEE Next):** Run `02_asset_library/blender/render_block_world_blender.py` importing our exported `.glb` models, lit with Poly Haven CC0 4K HDRI or Nishita Sky (`Key:Fill = 5:1`) + CMU/Mixamo BVH or `squall01337/mixamo-llm-mocap` (`489★`).
- **Tier 1B — Native Roblox Studio MCP:** Use MIT-licensed [`laSenu/roblox-in-this-town`](https://github.com/laSenu/roblox-in-this-town) for Creator Store maps & native Future Lighting (75+ solved Studio pitfalls).
- **Tier 2 — Instant Code / Browser / HTML (`faceless-shorts` `block-world`):** Zero-install Three.js + 2D Canvas + headless Chrome rendering (`60 FPS`, `--4k` Lanczos upscale, both `9:16` Shorts and `16:9` Longform).

## 2. Benchmark-Calibrated Format & Directing Rules
| Metric | Viral Hit Spec (Shorts 9:16) | Viral Hit Spec (Longform 16:9) | Source |
|---|---|---|---|
| **Resolution & FPS** | `1080×1920` or `--4k` `2160×3840` · **60 FPS** (90% of Top 30) | `1920×1080` or `3840×2160` · **60 FPS** | 100-Video Dataset |
| **Duration & Acts** | **145–178 s** full 3-act mini-movie (or 42 s punchy 16-shot) | **10–20 min**, fresh chapter reset every **108.0 s** (n=243) | 100-Video + 243 Chapters |
| **Frame-0 Character Hook** | Centered front-3/4 hero readable by **1.5 s** (head 10–15% H, rule visible muted) | Cold-open climax tease 0–12 s + premise | MIT `viral_patterns.md` (11/12 hits vs 0/5 flops) |
| **Player Camera Base** | **FOV 55°–70°**, height **2.2–3.6 m** pitched down 15°–30°, **2+ people in 25–60% of shots** | Mix of Player Camera + OTS dialogue + wide town | MIT `camera_and_shots.md` |
| **Place Continuity & Cuts** | **49–83% cuts stay in SAME lived-in place**; camera moves **82–96%** of time; med **1.35–2.6 s/shot** | **2.8–4.2 s/shot**; 0.8–1.4 s combat bursts | MIT `camera_and_shots.md` |
| **Shot-Size Mix** | 45–55% Wide/Full · 30–40% Medium · **7–15% MCU/CU** (never 2 CUs in a row) · 5–10% Inserts | Same mix + aerial establishing transitions | MIT `camera_and_shots.md` |
| **Color & Lighting** | Sat **0.45–0.75**, Luma **0.27–0.55**, one color world/place + warm practical lamps | Dynamic act lighting across 10 sky moods | MIT `viral_patterns.md` |
| **Voice Pace & Tightening** | `narrator_viral_lively` **210–255 WPM** (3.5–4.3 wps, F0 ~190 Hz) OR `narrator_fast` (175–192 WPM); `vo_tighten` trims pauses >140 ms | `narrator_epic` **150–165 WPM** + full multi-character cast | MIT + `voice_profiles.json` |
| **Audio Mix & Dead Silence** | `-14.0 LUFS / -1.0 dBTP`, BGM ducked `-8 to -12 dB`, **hard `0 dB` dead silence** (0.8–2.2 s) on twists / T-pose freezes | Same + ambient beds | `mix.py` (`dead_silence` cue) |
| **Captions & Stickers** | Mobile safe-zone `y = 70%`, auto-fit `<= 84% W`, active yellow `#FFE03D` pop + small comic stickers (`???`, `!!!`, `AURA: 100%`) | Clean lower-third or emphasis badges | Verified Visual QA |

## 3. Built-In Procedural 3D & 2D Library (`src/assets/`)
- **`characters.js`** — Zero-clip R6/R15 `BlockCharacter` with **dedicated neck cylinder**, **open-front hair shell**, **`polygonOffset` face decals**, 10 archetypes, 16 emotions, and **15 procedural animations** (`idle`, `walk`, `run`, `sprint`, `talk`, `point`, `shock`, `punch`, `slash`, `dualSlash`, `jump`, `climb`, `sit`, `tpose`, `victory`).
- **`vfx_and_camera.js`** — 7 VFX + **10 cinematic camera rigs**: `frame0Hook`, `playerCamera`, `vertigoDollyZoom` (focal-distance-compensated `34°→62°`), `whipPunchZoom` (`easeOutExpo` + shake), `dollyIn`, `orbitHero`, `giantReveal`, `combatShake`, `townFlyover`, `fovPunch`.
- **`environments.js`**, **`materials.js`**, **`skies_and_lighting.js`**, **`weapons_and_props.js`** — Modular Classic Town, working 4-face Clock Tower, 5 house styles, streets, trees, mountains, Chess Arena, Stone Well, 16 PBR materials, 10 GLSL skies, 16 weapons/props.

## 4. CLI Quick Reference
- Multi-voice TTS with `vo_tighten`: `SKILL/scripts/py SKILL/scripts/voice.py <proj> --tighten`
- Mix with hard `0 dB` dead-silence drops & `-14 LUFS`: `python3 tools/mix.py .`
- Vertical Short 60 FPS + 4K: `FPS=60 node tools/capture.mjs video renders/short.mp4 --4k`
- Horizontal Longform 16:9: `ASPECT=16:9 FPS=60 node tools/capture.mjs video renders/movie.mp4`
