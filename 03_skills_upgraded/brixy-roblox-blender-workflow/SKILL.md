---
name: brixy-roblox-blender-workflow
description: End-to-end 7-stage Roblox Story Animation workflow (Blender edition) modeled on Brixy Animation's tutorial (https://youtu.be/zgp9UaMPBL0), upgraded with VoiceStudio (Stage 2), an unlimited Poly Haven CC0 + Sketchfab v3 Blender Resource Hub (Stages 3–4), Blender 4.x iterative multi-take animation (Stage 6), and HyperFrames + FFmpeg + Whisper + WhisperSpeech programmatic editing & mastering (Stage 7). Use whenever producing a Roblox story short with Blender.
---

# Brixy Animation Roblox-to-Blender Story Workflow (VoiceStudio + HyperFrames Edition)

This skill operationalizes **Brixy Animation's (`@Brixyanimation`) 7-stage Roblox story animation pipeline** (`https://www.youtube.com/watch?v=zgp9UaMPBL0`), upgraded with a `$0` fully-local AI stack:
- **Stage 2:** **VoiceStudio** (`debpalash/VoiceStudio`) with native inline expressive tags & local ElevenLabs-compatible API (plus WhisperSpeech/Kokoro-82M headless fallback)
- **Stages 3–4:** **Poly Haven CC0 + Sketchfab v3 Never-Ending Resource Hub** (`scripts/blender_resource_hub.py`)
- **Stage 6:** **Blender 4.x** iterative scene assembly, animation, multi-take comparison & clean plate rendering *(for the code-first Bloodshot Stage 6 counterpart, use sibling skill `brixy-roblox-bloodshot-workflow`)*
- **Stage 7:** **HyperFrames + FFmpeg + Whisper + WhisperSpeech** programmatic editing, word-synced pop captions, SFX/BGM ducking, hard silence drops & `-14.0 LUFS` MP4 mastering

---

## The 7-Stage Production Pipeline

### Stage 1 — Scriptwriting with Intentional Pacing & Inline `[Emotion]` / `[Pause]` Brackets
- Write every dialogue beat, plot twist, rule escalation, and punchline by hand (`60–75s` vertical Shorts, `2.5–3.5s` avg shot length).
- Insert inline delivery & timing cues directly inside the script: `[pause 500ms]`, `[slow]…[/slow]`, `[fast]…[/fast]`, `[emphasis]…[/emphasis]`, `[laughter]`, `[sigh]`, `[breath]`, plus emotion direction brackets (`[calm]`, `[whispering]`, `[arrogant]`, `[panicked]`, `[shocked]`, `[determined]`).
- Consult `references/brixy_workflow_checklist.md` for inline tag → VoiceStudio / 2D face decal / camera lighting mappings.

### Stage 2 — Voiceover Generation & Delivery Lock (`VoiceStudio` + `WhisperSpeech` Fallback)
- **Always lock voiceover timing BEFORE blocking Blender animation** so every cut, blink, and body gesture hits exact spoken syllables.
- **Primary (`VoiceStudio` — `https://github.com/debpalash/VoiceStudio`):**
  - Install: `curl -fsSL https://voicestudio.sh/install | sh`
  - Uses native inline tags (`[pause]`, `[slow]`, `[emphasis]`, `[laughter]`, `[sigh]`, `style: "whisper"`) and exposes a local ElevenLabs-compatible API at `http://127.0.0.1:3900/elevenlabs/v1/text-to-speech/{voice_id}` (and `/with-timestamps`) plus MCP (`generate_speech`).
  - Iterate voice profiles, cloning/design presets, and pacing until the performance matches the story, then export locked `.wav`/`.mp3` stems.
- **Headless Fallback:** Use **WhisperSpeech** (`WhisperSpeech/WhisperSpeech`) or **Kokoro-82M** / Edge-TTS with per-character voice profiles.
- Full commands & SDK snippets: `references/stage2_7_voicestudio_hyperframes.md`.

### Stage 3 — Bespoke 3D Hero Models from Sketchfab (Centerpieces & Props)
- Search Sketchfab's live downloadable catalog via the bundled hub whenever a scene needs an iconic centerpiece (statues, cabins, historical weapons, vehicles, monuments):
  ```bash
  python3 /home/antigravity/roblox-story-animation-kit/03_skills_upgraded/brixy-roblox-blender-workflow/scripts/blender_resource_hub.py sketchfab-search "snow pine tree" --max-faces 60000
  ```
- Inspect `references/sketchfab_curated_catalog.json` for pre-verified downloadable UIDs across 10 story/winter categories.
- With `SKETCHFAB_API_TOKEN` configured, download any model directly as `.glb` (or batch-sync the entire catalog):
  ```bash
  python3 .../scripts/blender_resource_hub.py sketchfab-download <UID> --name <slug>
  python3 .../scripts/blender_resource_hub.py sketchfab-sync-catalog
  ```

### Stage 4 — Never-Ending CC0 Textures, HDRI Lighting & 3D Detail Props from Poly Haven
- Pull unlimited CC0 PBR textures (`diffuse`/`normal`/`roughness`/`disp`), 2K 360° HDRIs, and realistic 3D models from **Poly Haven** (zero API key needed):
  ```bash
  python3 .../scripts/blender_resource_hub.py polyhaven-search textures "snow"
  python3 .../scripts/blender_resource_hub.py polyhaven-search hdris "winter forest"
  python3 .../scripts/blender_resource_hub.py polyhaven-search models "lantern"

  python3 .../scripts/blender_resource_hub.py polyhaven-install textures snow_02 --res 1k
  python3 .../scripts/blender_resource_hub.py polyhaven-install hdris snowy_forest --label kollaa_snowy_forest --res 2k
  python3 .../scripts/blender_resource_hub.py polyhaven-install models bolt_action_rifle_7_62 --res 1k
  python3 .../scripts/blender_resource_hub.py polyhaven-install-pack all
  ```
- Assets automatically install to `02_asset_library/v4_cinema_assets/`, pack to single-file `.glb` (`realistic_glb/`), sync `blender_asset_manifest.json`, and register natively inside Blender 4.x's Asset Browser as **`RobloxStory_PolyHaven_Sketchfab`**.

### Stage 5 — Multi-Variant Roblox Character & Environment Casting
- Follow Brixy's multi-variant rule: **never settle on the first character or environment import.**
- Export or generate **multiple outfit/appearance variants** per character (Roblox Studio export, BloxForge Studio, or authentic single-piece `@gneef` R6 builders) and test multiple HDRI lighting environments until character silhouettes, outfits, and worlds harmonize.

### Stage 6 — Iterative Blender 4.x Scene Assembly, Multi-Take Comparison & Plate Rendering
1. **Import & Dress:** Load chosen Roblox R6/R15 `.glb` characters, Poly Haven PBR materials + 2K HDRI world lighting, and Sketchfab/Poly Haven hero `.glb` props into Blender (`4.x`, EEVEE/Cycles, `AgX - Medium High Contrast`).
2. **Audio-Synced Blocking:** Block character transforms, poses, 2D face decal swaps, eye blinks, camera focal lengths (`26mm–50mm`), and shallow DOF (`f/1.8–f/2.8`) strictly to the locked Stage 2 VoiceStudio audio timings.
3. **Multi-Take Shot Comparison:** For the opening hook (`0–3s`), rule twist, and climax reveal, animate & render **2+ takes** (e.g., wide slow dolly vs snap whip-zoom / Hitchcock dolly-zoom), inspect side-by-side contact sheets, and keep only the winning take.
4. **Clean Shot Plate Export:** Export crisp vertical `9:16` plates (`1080×1920` or `1440×2560`, lossless/high-bitrate MP4 or PNG sequence) ready for Stage 7. *(Headless Linux note: pre-import system `ctypes` before appending pyenv `site-packages` when calling Blender `io_scene_gltf2`.)*

### Stage 7 — Final Assembly, Animated Captions & Mastering (`HyperFrames + FFmpeg + Whisper + WhisperSpeech`)
- Replace manual timeline editing with a deterministic, agent-editable `$0` post-production pipeline (full recipes in `references/stage2_7_voicestudio_hyperframes.md`):
  1. **Whisper (`faster-whisper` / `whisper.cpp` / `parakeet` via `npx hyperframes transcribe`):** Extract word-level timestamps from the locked Stage 2 VoiceStudio track to verify dialogue timing and drive exact pop-word captions.
  2. **WhisperSpeech / VoiceStudio Pickups:** Regenerate any mis-timed or clipped pickup line cleanly on demand without re-recording the full track.
  3. **HyperFrames (`npx hyperframes`):** Compose rendered Blender shot plates in HTML/CSS/JS with kinetic pop-word subtitles (`70%` vertical safe zone), transitions, `timeline trim`, `audio-duck`, and automated pre-render QA (`npx hyperframes check` & `npx hyperframes snapshot`), then export via `npx hyperframes render --output out/hyperframes_edit.mp4`.
  4. **FFmpeg Cinema Master:** Mix layered tactile SFX, duck BGM `-20 dB` under narration, apply **hard `0 dB` dead-silence drops (`1.0–1.8s`)** before shock reveals, apply AMD FidelityFX sharpening (`cas=0.34`), and master to H.264 High `CRF 15` BT.709 at **`-14.0 LUFS` (`-1.0 dBTP`)**.

---

## Bundled Resources
- **`scripts/blender_resource_hub.py`** — Permanent Poly Haven CC0 + Sketchfab v3 search, install, `.glb` packing, manifest sync & Blender Asset Browser CLI.
- **`references/stage2_7_voicestudio_hyperframes.md`** — Exact VoiceStudio local API/tag recipes and HyperFrames + FFmpeg + Whisper + WhisperSpeech Stage 7 mastering commands.
- **`references/brixy_workflow_checklist.md`** — Inline `[emotion]` tag mapping and multi-take QA gates.
- **`references/sketchfab_curated_catalog.json`** — Live-verified downloadable Sketchfab UIDs across 10 winter & story categories.
