# BloxForge Studio → Blender 4.x Ultra-Sharp Cinema Pipeline (v6)

Direct production bridge that turns a script planned in **BloxForge Studio v10** into a razor-sharp, crystal-clear **1080×1920 / 2K** Blender 4.x cinema animation.

## What Makes v6 Dramatically Sharper & Clearer Than v5.2
1. **Eliminated Milky Bloom Haze:** Raised `bloom_threshold` from `0.58–0.85` → `1.65` and tightened `bloom_intensity` from `0.22–0.44` → `0.045` (`radius = 3.0–3.2`). Snow, white winter smocks, and faces never smear into white haze; only real bright emissives glow.
2. **Tack-Sharp Subject Focus (Zero Blurry Faces):** Disabled muddy EEVEE shallow bokeh (`f/1.8`) on wide/medium/dialogue shots; DOF is strictly reserved for the 3 intentional depth-contrast shots (`S06`, `S12`, `S14`) at crisp `f/2.8`.
3. **Higher Native Render Resolution + Crisp 1.0px Filter:** Upgraded from `432×768` (`1.5px` soft filter) to exact 2× integer-scaled `540×960` (`sharp540`) / `720×1280` (`sharp720`) / `1080×1920` (`sharp1080`) / `1440×2560` (`gpu2k60`) with `sc.render.filter_size = 1.0`.
4. **Tightened Volumetric Fog & Dedicated S18 Eye Key:** Reduced volumetric beam washout on `S02` (pines), `S16` (artillery), and `S22–S23` (field hospital dawn), and added `WhiteDeath_FaceKey` on `S18` so Simo's icy blue eyes & white mask pop cleanly against the dark warping forest.
5. **BloxForge Studio Auto-Director Bridge:** Exports `winter_never_ends_bloxforge_project.json` straight from BloxForge v10 (`scriptToTimelineLogic.ts`) and loads BloxForge's CC0 Realistic PBR `.glb` props.
6. **AMD FidelityFX CAS + CRF 15 BT.709 Mastering:** Uses `scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int`, cinema micro-contrast `eq`, AMD FidelityFX `cas=strength=0.34` (zero dark halos around lanterns), `-14.0 LUFS` Kokoro-82M cinema audio, and vector `Archivo-800` pop-word captions.

## Reproducing Locally or on a GPU PC (2K 60fps in ~4 Minutes)
```bash
# 1. Render ultra-sharp frames (use --profile sharp1080 or --profile gpu2k60 on a GPU PC)
blender --background --python blender_bloxforge_ultrasharp_v6.py -- \
  --mode render --profile gpu2k60 \
  --bloxforge-json winter_never_ends_bloxforge_project.json \
  --out-dir ./frames_2k60

# 2. Master with Lanczos + AMD FidelityFX CAS + -14 LUFS Audio + Pop Captions
python3 master_v6_ultrasharp.py --frames ./frames_2k60 --fps 60 --out in_this_town_winter_never_ends_v6_2k60.mp4
```
