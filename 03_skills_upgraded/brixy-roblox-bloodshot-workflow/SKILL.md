---
name: brixy-roblox-bloodshot-workflow
description: Parallel code-first 7-stage Roblox Story Animation workflow using Bloodshot (anomalyco/bloodshot) in Stage 6 instead of Blender, paired with VoiceStudio (Stage 2), an unlimited Poly Haven CC0 + Sketchfab v3 GLB/HDRI/PBR Resource Hub (Stages 3–4), multi-variant Roblox character GLBs (Stage 5), and HyperFrames + FFmpeg + Whisper + WhisperSpeech editing & mastering (Stage 7). Use whenever producing a code-first, deterministic Roblox story short with Bloodshot.
---

# Brixy Animation Roblox-to-Bloodshot Story Workflow (Code-First Parallel Pipeline)

This skill is the **code-first parallel twin** of `brixy-roblox-blender-workflow`, implementing the exact same 7-stage Roblox story animation pipeline modeled on **Brixy Animation's tutorial** (`https://www.youtube.com/watch?v=zgp9UaMPBL0`), with **Bloodshot (`anomalyco/bloodshot`)** replacing Blender in Stage 6 so the entire 3D film is deterministic, version-controlled code built specifically for AI coding agents:

- **Stage 1:** Handcrafted scriptwriting with inline `[emotion]` & `[pause]` brackets
- **Stage 2:** **VoiceStudio** (`debpalash/VoiceStudio`) local voiceover generation & delivery lock (plus WhisperSpeech/Kokoro-82M headless fallback)
- **Stage 3:** **Sketchfab** bespoke 3D hero `.glb`/`.gltf` models via bundled resource hub
- **Stage 4:** **Poly Haven CC0** unlimited PBR textures, 2K HDRI environment maps & packed `.glb` props via bundled resource hub
- **Stage 5:** Multi-variant Roblox character & environment `.glb` casting (Roblox Studio / BloxForge / `@gneef` R6)
- **Stage 6:** **Bloodshot (`anomalyco/bloodshot`)** — MIT-licensed, code-first 3D film studio written in **Blood** (imports `.glb`/`.gltf` + HDRIs, OpenPBR path tracing, `AgX/OCIO` grading, physics/FX sims, millisecond CPU `--lint --json` defect checks, live `--set` parameter tweaks, `Take<F>` multi-take comparison & deterministic plate export)
- **Stage 7:** **HyperFrames + FFmpeg + Whisper + WhisperSpeech** programmatic editing, animated pop-word captions, SFX/BGM ducking, hard silence drops & `-14.0 LUFS` MP4 mastering

---

## The 7-Stage Code-First Production Pipeline

### Stage 1 — Scriptwriting with Intentional Pacing & Inline `[Emotion]` / `[Pause]` Brackets
- Write every dialogue beat, plot twist, rule escalation, and punchline intentionally (`60–75s` vertical Shorts, `2.5–3.5s` avg shot length).
- Insert inline delivery tags directly in dialogue (`[pause 500ms]`, `[slow]…[/slow]`, `[fast]…[/fast]`, `[emphasis]…[/emphasis]`, `[laughter]`, `[sigh]`, `[breath]`) plus emotion direction cues (`[calm]`, `[whispering]`, `[arrogant]`, `[panicked]`, `[shocked]`, `[determined]`).
- Consult `references/brixy_workflow_checklist.md` for inline tag mappings.

### Stage 2 — Voiceover Generation & Delivery Lock (`VoiceStudio` + `WhisperSpeech` Fallback)
- **Lock voiceover timing FIRST** so Bloodshot's `BeatGrid` and frame clocks sync to exact spoken syllables.
- **Primary (`VoiceStudio` — `https://github.com/debpalash/VoiceStudio`):**
  - Install: `curl -fsSL https://voicestudio.sh/install | sh`
  - Call the local ElevenLabs-compatible API at `http://127.0.0.1:3900/elevenlabs/v1/text-to-speech/{voice_id}` (and `/with-timestamps`) or MCP `generate_speech`.
- **Headless Fallback:** **WhisperSpeech** (`WhisperSpeech/WhisperSpeech`) or **Kokoro-82M** / Edge-TTS.
- Full commands & SDK snippets: `references/stage2_7_voicestudio_hyperframes.md`.

### Stage 3 — Bespoke 3D Hero `.glb` Models from Sketchfab
- Search Sketchfab's live downloadable catalog for centerpiece statues, cabins, weapons, vehicles, and props:
  ```bash
  python3 /home/antigravity/roblox-story-animation-kit/03_skills_upgraded/brixy-roblox-bloodshot-workflow/scripts/blender_resource_hub.py sketchfab-search "snow pine tree" --max-faces 60000
  ```
- Inspect `references/sketchfab_curated_catalog.json` for pre-verified UIDs; with `SKETCHFAB_API_TOKEN` saved, run `sketchfab-download <UID>` or `sketchfab-sync-catalog` to land ready-to-import `.glb` files in `02_asset_library/v4_cinema_assets/realistic_glb/`.

### Stage 4 — Never-Ending Poly Haven CC0 Textures, 2K HDRIs & Packed `.glb` Props
- Search and install unlimited CC0 assets on demand (no API key needed) — every model packs to `.glb` and every texture/HDRI lands in `02_asset_library/v4_cinema_assets/` ready for Bloodshot's native `glTF/GLB` & HDR loaders:
  ```bash
  python3 .../scripts/blender_resource_hub.py polyhaven-search models "lantern"
  python3 .../scripts/blender_resource_hub.py polyhaven-install models bolt_action_rifle_7_62 --res 1k
  python3 .../scripts/blender_resource_hub.py polyhaven-install textures snow_02 --res 1k
  python3 .../scripts/blender_resource_hub.py polyhaven-install hdris snowy_forest --label kollaa_snowy_forest --res 2k
  python3 .../scripts/blender_resource_hub.py polyhaven-install-pack all
  ```

### Stage 5 — Multi-Variant Roblox Character & Environment `.glb` Casting
- Export or maintain **multiple outfit/design `.glb` variants** per character (Roblox Studio `.glb`/`.fbx` → `.glb`, BloxForge Studio, or authentic single-piece `@gneef` R6 `.glb`s in `08_winter_never_ends_v5/characters/glb/`) and multiple Poly Haven 2K HDRI lighting setups.
- Because Bloodshot films are plain `.blood` source code, swapping a character variant or HDRI is a 1-line parameter (`--set hero_variant=white_death`) with full Git version history!

### Stage 6 — Code-First 3D Film Assembly, Path Tracing & Agent QA (`Bloodshot`)
> Full Bloodshot install, `.blood` authoring patterns, and CLI cheat sheet: **`references/bloodshot_stage6_guide.md`**.

1. **Install Bloodshot (`anomalyco/bloodshot` — MIT License, macOS arm64 & Linux x86_64):**
   ```bash
   curl -fsSL https://anoma.ly/release/bloodshot/cli/stable/install | sh
   # Or via Homebrew: brew install anomalyco/tap/bloodshot
   ```
2. **Discover Exact APIs Before Writing `.blood` Code:**
   ```bash
   ./scripts/bloodshot catalog "gltf" --limit 5 --json
   ./scripts/bloodshot catalog "Scene3D" --limit 8 --json
   ```
3. **Author Modular `.blood` Scene Code:**
   - Import Roblox R6 `.glb` characters, Poly Haven `.glb` props, 16-bit PBR maps, and 2K HDRI skies.
   - Shade with `bloodshot.Material3D` (OpenPBR, subsurface scattering, coat, wetness) and `AgX/OCIO` film-stock grading.
   - Drive animation, camera rigs (`CameraRig`, `Camera3D`, physical DOF & shutter), lip-sync visemes, and simulations (snow particles, fire/smoke plumes, cloth, hair dynamics, fracture) on a single `bloodshot.BeatGrid` locked to the Stage 2 VoiceStudio track.
4. **Millisecond CPU Pre-Render QA & Zero-Recompile Tuning:**
   ```bash
   # Catch clipping, overlaps, and frame pops on CPU in milliseconds BEFORE full rendering!
   ./target/<film> --lint --json --fail-fast

   # Render a single still & iterate lighting/framing live WITHOUT recompiling!
   ./target/<film> --still target/shot01.png --at f57 --set exposure=0.2 --set key_width=4.8

   # Inspect exact surface/light hit at any pixel + review shot strips & beat midpoints
   ./target/<film> --pick 540,960 --at f57 --json
   ./scripts/bloodshot strip <film>
   ./scripts/bloodshot beats <film>
   ```
5. **Multi-Take Comparison & Deterministic Plate Export:**
   - Author alternative framing/simulation takes (`Take<F>`), compare contact strips, and render deterministic H.264/HEVC/ProRes/EXR shot plates (`./scripts/bloodshot render <film>`).

### Stage 7 — Final Assembly, Animated Captions & Mastering (`HyperFrames + FFmpeg + Whisper + WhisperSpeech`)
- Feed Bloodshot's rendered shot plates + Stage 2 VoiceStudio stems into the exact same `$0` Stage 7 stack (`references/stage2_7_voicestudio_hyperframes.md`):
  1. **Whisper (`faster-whisper` / `whisper.cpp` / `parakeet` via `npx hyperframes transcribe`):** Exact word-level timestamps & sync verification.
  2. **WhisperSpeech / VoiceStudio Pickups:** Clean local retake lines on demand.
  3. **HyperFrames (`npx hyperframes`):** HTML/CSS/JS vertical composition with kinetic pop-word subtitles (`70%` safe zone), transitions, `timeline trim`, `audio-duck`, `check`/`snapshot` QA, and `render --output out/hyperframes_edit.mp4`.
  4. **FFmpeg Cinema Master:** Layered tactile SFX, `-20 dB` ducked BGM, **hard `0 dB` dead-silence drops**, AMD FidelityFX `cas=0.34`, and H.264 High `CRF 15` BT.709 at **`-14.0 LUFS` (`-1.0 dBTP`)**.

---

## Bundled Resources
- **`references/bloodshot_stage6_guide.md`** — Bloodshot (`anomalyco/bloodshot`) install, `.blood` GLB/OpenPBR/BeatGrid authoring patterns, and agent CLI QA cheat sheet.
- **`references/stage2_7_voicestudio_hyperframes.md`** — VoiceStudio local API/inline-tag recipes and HyperFrames + FFmpeg + Whisper + WhisperSpeech Stage 7 commands.
- **`references/brixy_workflow_checklist.md`** — Inline `[emotion]` tag mapping and quality gates.
- **`references/sketchfab_curated_catalog.json`** — Live-verified downloadable Sketchfab UIDs across 10 winter & story categories.
- **`scripts/blender_resource_hub.py`** — Permanent Poly Haven CC0 + Sketchfab v3 `.glb`/HDRI/PBR fetcher & manifest syncer.
