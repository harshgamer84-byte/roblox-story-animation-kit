# BloxForge Studio v8 (Complete Roblox Studio Replacement)

Synced from `harshgamer84-byte/Blox-GUI` (`f481d0b`) — **47 / 47 unit tests passing, 0 TypeScript errors, clean Vite production build**.

## Included Capabilities (Prompts 1 -> 8B)
1. **Multi-Character 3D Scene Editor:** Roblox Studio-style collapsible Explorer/Outliner, `W/E/R/Q/X/F/Del` `TransformControls` gizmos, Raycaster click-to-select, local `.glb`/`.gltf` drag-and-drop, 30-step Undo/Redo, and `.bloxforge.json` Save/Load.
2. **Live 130+ Blender 3D Cloud Vault:** Auto-updating GitHub proxy (`server.ts`) streaming all 130 Blender `.glb` models from `harshgamer84-byte/roblox-story-animation-kit` (`blender_asset_manifest.json`) with 1-click spawn and `Sync GitHub`.
3. **True R15 Articulation & Pixar/Viral-Roblox Faces:** Split elbows, knees, waist, and neck + 10 expressions (`warm_smile`, `determined`, `shocked`, `terrified`, `furious`, `shiver_cold`, etc.), colored irises with double specular catchlights, auto-blinking, facial hair/masks, 9 headgear styles, and full manual R15 Pose Editor.
4. **9-Track Cinema Timeline Sequencer:** Camera Shots (`handheld_shake`, `whip_zoom`, `hitchcock_dolly_zoom`), per-character acting tracks with 1-frame expression snap, Kelvin lighting ramps, VFX triggers, pop-word captions, 3 WebAudio lanes with Canvas waveforms, RMS auto lip-sync, and hard `0 dB` Dead-Silence Drop zones.
5. **Shorts Framing & Direct Video Export:** `9:16` / `16:9` / `1:1` viewport locks, YouTube Shorts / TikTok safe-zone overlays, live burned-in pop-word captions, Fast Real-Time `.WebM`, Deterministic HQ `.WebM`, and Lossless PNGs `.ZIP` + `ffmpeg_mux_command.txt`.
6. **Cinema Lighting & 7 Story Sets:** 9 live lighting sliders, Volumetric God-Rays, Selective Cinema Bloom (with software-WebGL bypass), and 7 sets including `Arctic Pine Forest` (with Finnish Cabin toggle), `Suburban Town`, and `Timber Interior`.
7. **Ergonomics & Accessibility:** `Ctrl+K` Command Palette (26+ actions), `?` Shortcut Cheat Sheet, 4-step guided workflow bar, `Director Mode` / `Posing Focus` / `Zen Preview` layout presets, WCAG AA contrast/ARIA, and persistent first-visit bypass.
8. **1-Click Script-to-3D-Animatic AI Director:** `POST /api/ai/script-to-timeline` converts any script into a live playing `9:16` multi-shot 3D animatic in 1 click from AI Lab, Asset Vault, or `Ctrl+K`.

## Quick Local Run
```bash
npm install --legacy-peer-deps
npm run dev
```
