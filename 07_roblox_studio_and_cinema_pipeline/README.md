# 07_roblox_studio_and_cinema_pipeline — Roblox Studio `.rbxlx` Kit & Blender 4.x Cinema Pipeline

## Honest Technical Note on Roblox Studio
- **Can Roblox Studio run inside this Linux VM?** No — Roblox Studio is officially **Windows & macOS only** (no native Linux build, and this cloud VM is CPU-only Linux with no `/dev/dri` GPU).
- **How we solve this cleanly for you:**
  1. **Native Roblox Studio Cinema Place & Models (for your Windows/Mac PC):** Ready-to-open [`roblox_studio/InThisTown_Cinema_Template.rbxlx`](roblox_studio/InThisTown_Cinema_Template.rbxlx) pre-configured with **`Lighting.Technology = Future`**, `Atmosphere`, `BloomEffect`, `ColorCorrectionEffect`, `DepthOfFieldEffect`, `SunRaysEffect`, RimLight rig, PBR-ready street/sidewalk base, and **4 embedded Luau cinema directors** (`CinemaCameraDirector.lua`, `LightingShiftController.lua`, `CharacterActingController.lua`, `VFXManager.lua`), plus **28 drag-and-drop `.rbxmx` characters** and **12 drag-and-drop `.rbxmx` VFX kits** in `02_asset_library/v4_cinema_assets/`.
  2. **Upgraded Blender 4.x Cinema Pipeline (runs anywhere, including Linux/GPU/Render Farms):** [`blender_cinema/cinema_roblox_renderer.py`](blender_cinema/cinema_roblox_renderer.py) combining real **Poly Haven CC0 realistic 3D models**, **1K PBR textures**, **HDRI sky domes**, **GTAO + Bloom + Depth of Field + AgX Punchy**, **beveled armature-rigged characters**, and **dynamic lighting shifts + 3D VFX**.

---

## Using the Roblox Studio Kit (Windows / Mac)
1. Download and open `roblox_studio/InThisTown_Cinema_Template.rbxlx` in **Roblox Studio**.
2. Drag any character `.rbxmx` from `02_asset_library/v4_cinema_assets/character_roster/rbxmx/` and any VFX `.rbxmx` from `02_asset_library/v4_cinema_assets/vfx_library/rbxmx/` straight into `Workspace`.
3. Import any realistic `.gltf`/`.glb` model from `02_asset_library/v4_cinema_assets/realistic_models/` via **Avatar / Asset Manager → Bulk Import 3D**.
4. Drive shots, dynamic lighting shifts, acting poses, and VFX bursts from your scene script using `ReplicatedStorage.CinemaKit`:
   ```lua
   local Kit = game.ReplicatedStorage.CinemaKit
   local Cam = require(Kit.CinemaCameraDirector)
   local Light = require(Kit.LightingShiftController)
   local Act = require(Kit.CharacterActingController)
   local VFX = require(Kit.VFXManager)

   Light.ShiftTo("golden_hour_emotional", 1.2)
   Cam.DollyTo(workspace.CurrentCamera, Vector3.new(0, 5, 14), Vector3.new(0, 3, 0), 54, 1.8)
   Act.Pose(workspace.hero_hoodie_blue, "power_up_aura", 0.25)
   Light.FlashAndShift("dark_betrayal_horror", 0.08, 0.35)
   VFX.Burst("lightning_bolt", Vector3.new(0, 4, 0), 1.4)
   ```

## Using the Upgraded Blender 4.x Cinema Pipeline
1. First download the Poly Haven CC0 pack (if not already present locally):
   ```bash
   python3 02_asset_library/v4_cinema_assets/download_polyhaven_pack.py
   ```
2. Run the Blender Cinema showcase & master `.blend` builder:
   ```bash
   blender --background --python 07_roblox_studio_and_cinema_pipeline/blender_cinema/cinema_roblox_renderer.py
   ```
3. Inspect the visual upgrade proof:
   - [`blender_cinema/before_vs_after_ep1_vs_v4.jpg`](blender_cinema/before_vs_after_ep1_vs_v4.jpg)
   - [`blender_cinema/qa_v4_cinema_day_golden.jpg`](blender_cinema/qa_v4_cinema_day_golden.jpg)
   - [`blender_cinema/qa_v4_cinema_night_shift.jpg`](blender_cinema/qa_v4_cinema_night_shift.jpg)
