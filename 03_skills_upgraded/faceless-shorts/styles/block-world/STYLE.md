# Block World 3D (`block-world`): Viral Roblox / "In This Town" Story Animations (9:16 Shorts & 16:9 Longform)

Engineered directly from our **96-video benchmark dataset (370M+ views)** across `@Gneef`, `@ItsBaseplate`, `@ZeroRobloxTV`, `@Wuiby`, `@butterbloxe`, `@SmurfyBlox`, `@GreenBroRants`, `@TskyeTheRock`, `@Doodlestorian`, `@Xenost`, and `@AzureBlox`.

## 1. Benchmark-Calibrated Format Rules
| Format | Aspect & Res | FPS | Target Length | Speaking Pace | Shot Pacing |
|---|---|---|---|---|---|
| **Viral Story Short** | `9:16` (`1080×1920`, optional `--4k` `2160×3840`) | **60 FPS** (90% of top viral Shorts; `FPS=30` CPU fallback) | **145–178 s** full 3-act mini-movie (or 35–55 s punchy) | **175–192 WPM** (`narrator_fast`) | **1.8–2.5 s** avg (`1.0–1.5 s` hook) |
| **Longform Story Movie** | `16:9` (`1920×1080`, optional `--4k` `3840×2160`) | **60 FPS** (or 30 FPS) | **10–20 min** (median 108 s per chapter act) | **150–165 WPM** (`narrator_epic`) | **2.8–4.2 s** avg (`0.8–1.4 s` combat) |

- **4K Upload Trick**: 40%+ of top Shorts upload at `2160×3840` to trigger YouTube's high-bitrate AV1/VP9 codec tier. Pass `--4k` to `tools/capture.mjs video` to upscale cleanly via Lanczos!
- **Retention Arc (from 43 real YouTube heatmaps & 243 chapters)**:
  - **0–10% Hook (0–15 s)**: Aerial town/landmark reveal or rule hook in the first **1.5 seconds**.
  - **50% Midpoint Twist**: Reversal/escalation that creates the midpoint rewatch hump.
  - **85–100% Climax & Loop**: Twist payoff + visual/verbal loop or comment debate prompt (2.1× rewatch jump).
  - **Longform**: Reset premise/escalation every **~108 seconds** (median chapter length across 243 chapters).

## 2. Multi-Character Voices & Audio Mastering
- Use per-line `"speaker"` keys in `script.json` mapped to `voice_profiles.json` (9 legal Kokoro-82M blended + DSP profiles):
  `narrator_fast`, `narrator_epic`, `hero_young`, `female_lead`, `villain_boss`, `sidekick_comic`, `authority_elder`, `inner_whisper`, `crowd_announcer`.
- `tools/mix.py` synthesizes **40+ SFX** (`sword_slash`, `lightning_crack`, `vine_boom`, `giant_footstep`, `clock_chime`, `coin_flip`, `gavel_slam`, `aura_hum`, `power_up`, `crowd_gasp`, `rain_ambience`, etc.) + **6 BGM beds** (`town_lofi_bounce`, `anime_combat_electro`, `mystery_fog_drone`, `epic_boss_synth`), ducks BGM `-7.5 dB` under speech, and masters to **-14.0 LUFS / -1.0 dBTP @ 48 kHz**.

## 3. Built-In Procedural Asset Library (`src/assets/`)
- `materials.js` — 16 procedural PBR materials (`studPlastic`, `smoothPlastic`, `woodPlank`, `brick`, `stone`, `cobble`, `asphalt`, `grass`, `roofShingle`, `windowGlass`, `neon`, `metal`, `ice`, `lava`, `water`, `marble`, `outline`).
- `skies_and_lighting.js` — GLSL `SkyDome` + 10 calibrated moods (`sunnyTown`, `goldenSunset`, `stormRain`, `foggyMystery`, `worldOnFire`, `nightNeon`, `bloodMoon`, `snowyAlpine`, `marsSciFi`, `voidArena`).
- `characters.js` — `new BlockCharacter(preset)` with 10 presets (`hero`, `civilian`, `rival`, `villainBoss`, `sheriff`, `lawyer`, `knight`, `dragonKin`, `giantTitan`, `insectMantis`), 16 Canvas facial expressions (`.setEmotion()`), and 14 procedural animations (`.animate(name, t)`).
- `environments.js` — `buildClassicTown`, `buildHouse`, `buildClockTower` (with `.userData.setTime(h, m)`), `buildStreetSegment`, `buildTree`, `buildGroundAndMountains`, `buildChessArena`, `buildStoneWell`.
- `weapons_and_props.js` — 16 modular weapons & props (`spiritSword`, `katana`, `lightningSpear`, `warHammer`, `knightShield`, `magicStaff`, `laserRifle`, `stoneGuardianStatue`, `sheriffStar`, `gavel`, `fateCoin`, `pillBottle`, `potatoProp`, `chessKing`, `f1Car`, `auraCrystal`).
- `vfx_and_camera.js` — 7 VFX (`auraRings`, `slashArc`, `lightningBolt`, `fireColumn`, `rainStorm`, `shockwave`, `frostBreath`) + 6 viral camera rigs (`dollyIn`, `orbitHero`, `giantReveal`, `combatShake`, `townFlyover`, `fovPunch`).

## 4. Visual & QA Rules
- **Continuous Camera Motion**: Keep `>= 75%` of frames moving (dolly, orbit, drift, or combat shake). Never lock static cameras.
- **Value Contrast**: Always verify subject pops against background in grayscale; use directional sun + sky/ground hemisphere + rim light.
- **Safe-Zone Captions**: Shorts captions sit at `y = 68–74%` (`1300–1420 px`), clear of YouTube right icons (`x > 84%`) and bottom title bar (`y > 82%`).
- **Dual-Aspect Rendering**:
  - Vertical Short (default): `FPS=60 node tools/capture.mjs video renders/short.mp4 --4k`
  - Horizontal Longform: `ASPECT=16:9 QS='&aspect=16:9' FPS=60 node tools/capture.mjs video renders/movie.mp4`
