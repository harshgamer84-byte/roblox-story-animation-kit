# Stage 6 — Bloodshot (`anomalyco/bloodshot`) Code-First 3D Film Guide

**Repository:** `https://github.com/anomalyco/bloodshot` (MIT License • Written in [Blood](https://github.com/anomalyco/blood) • Targets Blood `0.0.23` • Pre-built for **macOS arm64** and **Linux x86_64**).

> [!NOTE]
> Bloodshot is early (`0.1.0`) and evolving fast. Always query your installed binary's live API with `./scripts/bloodshot catalog "<symbol>" --json` before writing `.blood` code so field names and defaults match your exact build.

---

## 1. Install & Verify Bloodshot

```bash
# Standalone CLI installer (macOS arm64 & Linux x86_64 — verifies signature, installs to ~/.local/bin)
curl -fsSL https://anoma.ly/release/bloodshot/cli/stable/install | sh

# Or via Homebrew (macOS arm64 / Linux x86_64)
brew install anomalyco/tap/bloodshot

# Or from source (for custom films & full repo scripts/bloodshot workflow)
git clone https://github.com/anomalyco/bloodshot.git
./scripts/bloodshot setup
./scripts/bloodshot build celadon
./target/celadon --still target/cup.png --at f57
```

- **Linux headless requirements:** `wgpu-native`, `ffmpeg`, and system media/font libraries (no GPU required for headless CPU/WGSL rendering & millisecond `--lint` checks; Apple Silicon Macs automatically accelerate path tracing via **MetalRT** + optional OIDN).

---

## 2. Why Bloodshot Fits AI-Agent Roblox Story Workflows
1. **Direct `.glb` / `.gltf` + HDRI + PBR Support:** Every Roblox R6/R15 character `.glb`, every Poly Haven CC0 `.glb` prop/texture/2K HDRI, and every Sketchfab `.glb` downloaded by `scripts/blender_resource_hub.py` drops straight into Bloodshot!
2. **Deterministic Per-Frame Execution:** Frame `f120` never depends on `f119`, so you can render or verify any single beat frame in milliseconds or split long renders cleanly across workers.
3. **Built-In Simulation & Visual Effects:** Fluids, splashes, fire & smoke plumes, cloth, rigid/soft bodies, fracture, hair grooming & dynamics, procedural trees/foliage, snow/dust particle systems, and rigged characters with lip-sync visemes.
4. **Picture & Sound on One `BeatGrid`:** Sync camera moves, lighting shifts, character beats, and foley/music ducking to exact Stage 2 VoiceStudio audio timestamps.
5. **Zero-Recompile Live Parameter Sweeps:** Expose typed controls (exposure, key light width, FOV, hero variant, snow intensity) and sweep values instantly via `--set key=val`.

---

## 3. Core `.blood` Authoring Patterns

### OpenPBR Shading & Instancing (`bloodshot.Material3D`)
```blood
let snow_smock = bloodshot.Material3D {
    albedo: v(0.94, 0.96, 0.99),
    roughness: 0.52,
    base_ior: 1.46,
    clearcoat: 0.10,
    coat_roughness: 0.35,
    coat_ior: 1.49
}
s.instance(hero_mesh, bloodshot.Transform3D {}, snow_smock)
```

### Beat-Synced Motion (`bloodshot.BeatGrid`)
```blood
fn light_pulse(t_ns: u64) -> f32 {
    let grid = bloodshot.BeatGrid.new(120.0)
    // Drive camera push, lantern flicker, or muzzle flash deterministically at t_ns
}
```

---

## 4. Agent CLI Iteration & Multi-Take QA Cheat Sheet

| Goal | Exact Bloodshot Command |
| :--- | :--- |
| Search exact APIs & struct defaults | `./scripts/bloodshot catalog "Scene3D" --limit 5 --json` |
| CPU check all frames for clipping/overlaps/pops | `./target/<film> --lint --json --fail-fast` |
| Inspect layout / bounding rects at frame | `./scripts/bloodshot inspect <film> f90` |
| Diff two frame layout dumps | `./scripts/bloodshot state-diff a.json b.json` |
| Find peak action frames automatically | `./scripts/bloodshot scout <film>` |
| Render single still (zero recompile `--set`) | `./target/<film> --still target/shot.png --at f57 --set exposure=0.15 --set key_width=4.8` |
| List live tunable `--set` parameters | `./target/<film> --params --json` |
| Inspect exact mesh/light hit at pixel `(x,y)` | `./target/<film> --pick 540,960 --at f57 --json` |
| Generate shot contact strip & beat sheet | `./scripts/bloodshot strip <film>` & `./scripts/bloodshot beats <film>` |
| Render full deterministic H.264/EXR plate | `./scripts/bloodshot render <film>` |

After rendering clean `9:16` plates from Bloodshot, pass them directly into **Stage 7 (`HyperFrames + FFmpeg + Whisper + WhisperSpeech`)** (`references/stage2_7_voicestudio_hyperframes.md`) for animated pop-word captions, SFX layering, hard silence drops, and `-14.0 LUFS` mastering.
