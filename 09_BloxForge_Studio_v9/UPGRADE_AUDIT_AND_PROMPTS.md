# BloxForge Studio → Full Roblox Studio Replacement: Audit & Google AI Studio Prompt Pack

> [!NOTE]
> This audit is based on reading every source file inside your uploaded `bloxforge-studio.zip` (`src/App.tsx`, `src/components/RobloxStage3D.tsx`, `src/three/robloxBuilders.ts`, `src/three/proceduralTextures.ts`, `src/utils/studioLogic.ts`, `src/components/AssetVaultView.tsx`, `src/components/AiLabView.tsx`, `server.ts`, and `bloxcinema_originals_rig.lua.txt`).

---

## 1. What BloxForge Studio Already Does Well (Preserve These!)
- **Clean Stack:** React 19 + Three.js `0.187` + Vite + Express + Gemini 4 backend (`server.ts`).
- **Good Roblox Base Visuals:** Beveled `ExtrudeGeometry` limbs, `LatheGeometry` rounded Roblox head, `polygonOffset` curved face decal, `RoomEnvironment` PBR reflections, and damped 3-point lighting transitions across 6 presets.
- **Zero-GC Particle Loop:** Pooled 110-instance `InstancedMesh` VFX system (`RobloxStage3D.tsx`) with software-WebGL protection (`afterDraw`).
- **Studio Ecosystem:** Channel benchmark folders, Asset Vault, AI Lab (`gemini-4-neon`), Google Drive sync, and Luau rig export.

---

## 2. The 8 Critical Gaps Blocking It from Replacing Roblox Studio

| Priority | Gap Found in Code | Exact File(s) Affected | Why It Hurts Control / Video Quality |
|---|---|---|---|
| **1. Multi-Actor Stage + Gizmos + `.glb` Import** | `stageState.characterId` spawns **only 1 character** locked at `(0,0,0)`. No `TransformControls` gizmos, no `GLTFLoader` to import our Blender `.glb` characters/props. | `src/types/studio.ts`, `src/components/RobloxStage3D.tsx` | You can't stage conversations, fights, armies, or load custom `.glb` assets (`simo_white_death.glb`, cabins, rifles, trees). |
| **2. Multi-Track Animation Timeline & Shot Sequencer** | Viewport only loops 1 static pose (`dramatic_turn`, etc.) forever. Zero keyframes, zero shot cuts, zero easing curves. | `src/components/RobloxStage3D.tsx`, `src/types/studio.ts` | You cannot direct a multi-shot 60–75s video with timed camera moves, lighting shifts, expression swaps, and pose changes. |
| **3. Aspect Ratio Framing (`9:16` / `16:9`) + Real Video Export** | Only exports a single still PNG (`exportShotRef`). No `9:16` Shorts / `16:9` crop mask, no YouTube UI safe-zone overlay, no WebM/MP4 or frame-sequence renderer. | `src/components/RobloxStage3D.tsx` | You can't compose vertical Shorts accurately or export an actual video file out of the app. |
| **4. Expressive Faces, Elbows/Knees & Manual Bone Posing** | Limbs have **no elbow or knee joints** (single stiff block per arm/leg). `drawRobloxFaceCanvas()` lacks colored irises, double catchlights, natural auto-blinking, eye-look, lip-sync mouth shapes, and custom bone sliders. | `src/three/robloxBuilders.ts`, `src/three/proceduralTextures.ts` | Characters look stiff and can't aim rifles, hold props naturally, blink, lip-sync, or convey Pixar-like warmth/shock. |
| **5. Audio Timeline, Auto Lip-Sync & Pop-Word Captions** | No WAV/MP3 audio tracks on the 3D stage, no RMS mouth lip-sync, no `0 dB` dead-silence markers, no live caption preview over the viewport. | `src/components/RobloxStage3D.tsx` | You can't time cuts, reactions, or expressions to narration & SFX inside the editor. |
| **6. Manual Lighting, Post-Processing & Modular Sets** | Only 4 fixed dioramas (`wet_alley`, `magma_arena`, `storm_pier`, `stone_courtyard`) and preset-only lighting. No real Bloom, no Sun angle/Kelvin/Fog sliders, no Winter/Town sets. | `src/components/RobloxStage3D.tsx`, `src/three/robloxBuilders.ts` | Videos feel preset-locked instead of cinema-graded; can't fine-tune shots like in Roblox Studio `Lighting` or Blender EEVEE. |
| **7. Ergonomics, Shortcuts, Outliner & Project Save/Load** | Only 1 hotkey (`H`). No **Explorer/Outliner tree** (Roblox Studio's #1 panel), no `W/E/R` gizmo keys, no `Space`/`←`/`→` playback, no **Undo/Redo (`Ctrl+Z/Y`)**, no `.bloxforge.json` project export/import. | `src/App.tsx`, `src/components/RobloxStage3D.tsx` | Slow to control, easy to lose work, and inaccessible to keyboard-first or screen-reader users. |
| **8. Script-to-3D-Animatic AI Director** | `AiLabView.tsx` extracts scripts & beats, but doesn't auto-build a playable multi-shot 3D timeline from a script. | `src/components/AiLabView.tsx`, `server.ts`, `src/App.tsx` | Forces tedious manual shot setup instead of generating a complete editable 3D storyboard in 1 click. |

---

## 3. Ready-to-Paste Google AI Studio Prompts (Run in Exact Order!)

> [!TIP]
> Paste **one prompt at a time** into Google AI Studio, test the preview after each prompt, and then paste the next one. Every prompt explicitly protects your existing tabs, Firebase/Drive auth, and `server.ts` routes so AI Studio won't break working code.

---

### Prompt 1 — Multi-Character Stage, Roblox Studio Outliner, `W/E/R` Transform Gizmos & `.glb` Importer
*(Highest impact — turns the single-character viewer into a true 3D scene editor.)*

```text
Upgrade BloxForge Studio's 3D Stage (`src/components/RobloxStage3D.tsx`, `src/types/studio.ts`, `src/App.tsx`) from a single-character viewer into a true multi-object Roblox Studio-style 3D Scene Editor without breaking any existing tabs, Drive Sync, AI Lab, or Luau export:

1. Multi-Actor & Prop Scene Graph (`SceneObject` list in state):
   - Replace the single `characterId` lock with a `sceneObjects` array so users can add multiple Roblox characters (from the Asset Vault), multiple modular props (lantern, rifle, binoculars, wooden crate, pine tree, cabin, table), and custom imported `.glb`/`.gltf` 3D models onto the same stage.
   - Each `SceneObject` stores: `id`, `name`, `kind` ('character' | 'prop' | 'glb'), `assetId`, `position [x,y,z]`, `rotation [x,y,z]`, `scale [x,y,z]`, `visible`, `locked`, plus character-specific fields (`expression`, `pose`, `hairWind`, `customBoneOffsets`).
   - Keep a default starter scene with 2 contrasting characters facing each other so multi-character framing works immediately.

2. Roblox Studio-Style Explorer / Outliner Panel (Collapsible Left Rail, 240px wide):
   - Show a clean hierarchy tree (`Scene → Characters / Props / Imported GLBs / Lights / Camera`) with click-to-select, visibility eye toggle, lock toggle, duplicate button, delete button, and "+ Add Character / + Import .GLB" quick actions.
   - Clicking any object directly in the 3D viewport via Three.js `Raycaster` selects it and highlights it in the Outliner.

3. Interactive 3D Transform Gizmos (`TransformControls` from `three/addons/controls/TransformControls.js`):
   - Attach `TransformControls` to the currently selected `SceneObject` (and disable `OrbitControls` automatically while dragging the gizmo).
   - Add toolbar buttons + keyboard shortcuts: `W` (Move), `E` (Rotate), `R` (Scale), `Q` (Select / Hide Gizmo), `X` (Toggle Snap-to-Grid 0.25m / 15°), `Delete` (Remove selected), and `F` (Focus camera on selected object).

4. Custom `.glb` / `.gltf` Drag-and-Drop & File Importer (`GLTFLoader` from `three/addons/loaders/GLTFLoader.js`):
   - Allow dropping or uploading `.glb` files (like custom Blender Roblox characters or Poly Haven props) directly into the 3D viewport or Outliner, auto-grounding their bounding box onto `y = 0`, enabling cast/receive shadows, and letting them be moved/rotated/scaled with the gizmo.

5. Undo / Redo History (`Ctrl+Z` / `Ctrl+Shift+Z` / `Ctrl+Y`) + `.bloxforge.json` Project Save/Load:
   - Maintain a 30-step undo/redo stack for scene edits and add Save Project (`.json`) / Load Project (`.json`) buttons in the top bar.
```

---

### Prompt 1B — Live 130+ Blender 3D Cloud Vault (Auto-Updating GitHub `.glb` Library)
*(Connects BloxForge Studio directly to all 130 Blender `.glb` assets in your `harshgamer84-byte/roblox-story-animation-kit` repo — 1-click spawn on desktop & mobile, and auto-updates every time we push new Blender assets!)*

```text
Connect BloxForge Studio directly to my live Blender 3D .glb asset repository (`harshgamer84-byte/roblox-story-animation-kit`, branch `main`) so users can search and 1-click spawn all 130+ real Blender .glb models (characters, vehicles, buildings, interiors, weapons, street props, nature, story props, VFX meshes, and full towns) without manual file uploads, while preserving every existing tab, Drive Sync, AI Lab, Undo/Redo, TransformControls gizmos, and Luau export:

1. Express Proxy Endpoints in `server.ts` (zero CORS issues, no new npm packages — use built-in `fetch`):
   - Add `GET /api/blender-library/manifest`: fetches `https://raw.githubusercontent.com/harshgamer84-byte/roblox-story-animation-kit/main/blender_asset_manifest.json` (with a 5-minute in-memory cache; bypass cache when `?refresh=1` is passed) and returns `{ schemaVersion, totalAssets, categories, assets }`.
   - Add `GET /api/blender-library/model`: accepts `?path=<repoPath>`, strictly validates that `path` ends with `.glb`, contains no `..`, does not start with `/`, and matches `/^[a-zA-Z0-9._\/-]+$/`, fetches `https://raw.githubusercontent.com/harshgamer84-byte/roblox-story-animation-kit/main/${path}`, caches up to 40 fetched buffers in memory, and returns the binary `.glb` with `Content-Type: model/gltf-binary` and `Cache-Control: public, max-age=3600`.

2. Cloud GLB Support in Scene State & Three.js Stage (`src/types/studio.ts`, `src/three/modularProps.ts`, `src/components/RobloxStage3D.tsx`):
   - Add optional `remoteRepoPath?: string` to `SceneObject` (and preserve it in `serializeProjectFile` / `parseProjectFile` so saved `.bloxforge.json` projects automatically re-fetch cloud Blender models when reopened!).
   - In `RobloxStage3D.tsx`, when mounting a `kind: 'glb'` node whose `assetId` is not yet in `glbBufferStore`, if `obj.remoteRepoPath` is present, fetch `/api/blender-library/model?path=${encodeURIComponent(obj.remoteRepoPath)}`, store the `ArrayBuffer` via `storeGlbBuffer(obj.assetId, buffer)`, and build it with `buildGlbSceneObject()` (auto-grounded to `y = 0`, shadows enabled, raycast-selectable, and movable/rotatable/scalable with `W/E/R` gizmos). Note: keep realistic scaling for large buildings/towns (don't shrink buildings below 4m—only normalize models larger than 28m or smaller than 0.2m).

3. Searchable "Blender 3D Vault (130+)" Browser in `SceneOutliner.tsx` and `AssetVaultView.tsx`:
   - In `SceneOutliner.tsx`, add a prominent amber-accented **"+ Blender 3D Library"** button in the Quick Add section that opens a clean, mobile-friendly modal/drawer displaying the live manifest from `/api/blender-library/manifest`:
     - Instant search input (matches asset `name`, `categoryLabel`, and `tags` like `police`, `tank`, `school`, `snow`, `katana`, `portal`, `vfx`).
     - Scrollable category filter pills (`All` + all manifest `categories` with counts).
     - Compact asset cards showing name, category badge, pack tag, file size (`KB`), and a 1-click **"Spawn"** button (with loading spinner while fetching, then closes modal on mobile and selects the spawned object on stage).
     - Include a **"Sync GitHub"** refresh button (`?refresh=1`) so newly pushed Blender `.glb` assets appear immediately without redeploying the app.
   - In `AssetVaultView.tsx`, add a **"Blender 3D Vault"** sub-tab reusing the same live catalog with a **"Spawn in 3D Stage"** button that adds the selected `.glb` to `sceneObjects` and switches to the `3D Stage` tab.
```

---

### Prompt 2 — R15 Elbows/Knees, Expressive Pixar/Roblox Faces, Auto-Blinking & Manual Bone Posing
*(Fixes stiff limbs & flat faces — makes characters genuinely likeable and deeply expressive.)*

```text
Upgrade the 3D Roblox character rig and facial expression engine in `src/three/robloxBuilders.ts`, `src/three/proceduralTextures.ts`, and `src/components/RobloxStage3D.tsx` to match top viral Roblox cinema channels (expressive, warm, differentiated, and manually posable):

1. True R15 Articulated Elbows, Knees, Waist & Neck (`robloxBuilders.ts`):
   - Split arms into `leftUpperArmPivot` → `leftForearmPivot` (elbow bend) and `rightUpperArmPivot` → `rightForearmPivot`.
   - Split legs into `leftThighPivot` → `leftShinPivot` (knee bend) and `rightThighPivot` → `rightShinPivot`.
   - Add `neckPivot` and `waistPivot` so characters can lean, crouch, aim props, point, kneel, and recoil naturally instead of pivoting like stiff blocks.

2. Pixar/Viral-Roblox Appealing Facial Expression Engine (`proceduralTextures.ts` + `RobloxStage3D.tsx`):
   - Upgrade `drawRobloxFaceCanvas()` to accept `{ expression, irisColor, browColor, blushIntensity, blinkAmount (0..1), lookX (-1..1), lookY (-1..1), mouthOpen (0..1), facialHair ('none' | 'mustache' | 'stubble'), maskStyle ('none' | 'snow_mask' | 'visor') }`.
   - Draw rich vertical-oval glossy eyes with colored irises, dark pupil core (shrinks to 0.55x on `shocked`/`terrified`), **double white specular catchlights**, crisp upper eyelash rims, warm rosy cheek blush, and animated eyelids that close cleanly with a dark lash crease.
   - Add 10 expressions: `warm_smile` (genuine curved upward Roblox smile + soft Duchenne lower-lid rise), `neutral`, `determined` (fierce V-angled brows + lower-lid squint), `smirk` (one brow arched + asymmetric grin), `furious` (open shouting D-mouth with white upper teeth & pink tongue), `shocked` (wide sclera + tiny pupils + tall O mouth + optional cyan comic sweat-drop), `terrified` (trembling pupils + wavy clenched chattering teeth), `sad_crying` (glossy tears), `deadpan` (half-lids), and `shiver_cold` (chattering white teeth + frost blush).
   - Add automatic natural blinking every 2.8–4.2 seconds (2-frame close, 2-frame open) per character with a toggle to disable during intense stares.

3. Manual Pose Editor & Custom Pose Presets in the Face & Motion Dock:
   - Add clean collapsible sliders for the selected character's Head (Pitch/Yaw/Roll), Torso (Lean/Twist), Left & Right Shoulders/Elbows, Left & Right Hips/Knees, Eye Look X/Y, and Mouth Open — plus a "Save Custom Pose" button and "Reset Pose" button.
   - Add an "Eye Color / Skin / Facial Hair / Headgear" quick customizer in `AssetVaultView.tsx` (adding Snow Hood, Ushanka, Officer Cap, Steel Helmet, and Parted Hair styles) so every character in a scene has an unmistakable silhouette and personality.
```

---

### Prompt 3 — Multi-Track Shot & Keyframe Timeline Sequencer (Moon Animator Replacement)
*(Turns BloxForge into an actual animation studio capable of directing full 60–90s stories.)*

```text
Add a collapsible Multi-Track Cinema Timeline & Shot Sequencer to the bottom of `src/components/RobloxStage3D.tsx` (replacing the static-only loop when Timeline Mode is active) so users can animate complete multi-shot Roblox stories directly inside BloxForge Studio:

1. Timeline Data Model (`src/types/studio.ts`):
   - Add `TimelineProject`: `fps` (24 | 30 | 60), `durationSec` (default 30s, editable up to 180s), `currentTimeSec`, and `shots: ShotClip[]`.
   - Add 5 visual tracks on the timeline:
     - **Camera Track:** Shot clips with `startSec`, `endSec`, `startPos/Target/FOV`, `endPos/Target/FOV`, `easing` ('linear' | 'easeInOut' | 'easeOutExpo' | 'step'), `cameraEffect` ('none' | 'handheld_shake' | 'whip_zoom' | 'hitchcock_dolly_zoom'), and a 1-click **"Set Keyframe from Current Viewport"** button.
     - **Character Acting Track (per character):** Keyframes for `position`, `rotationY`, `pose`, `expression`, `lookX/Y`, `blink`, and `customBoneOffsets` with smooth interpolation between keyframes (and 1-frame snap option for expressions!).
     - **Lighting Shift Track:** Keyframes for `lightingPreset`, `kelvin`, `exposure`, and `fogDensity` with configurable transition time (e.g., 450ms storm shift or 3s golden dawn shift).
     - **VFX Trigger Track:** Timed VFX clips (`startSec`, `endSec`, `vfxType`, `intensity`, `origin [x,y,z]`).
     - **Captions & Chapter Badge Track:** Timed subtitle cues (`startSec`, `endSec`, `speaker`, `text`, `accentColor`, `chapterBadge`).

2. Interactive Timeline UI & Keyboard Controls:
   - Draggable playhead scrubber with timecode (`00:12.04 / 01:15.00 · F289`), zoom in/out slider, clickable/draggable keyframe diamonds, and "+ Add Keyframe at Playhead" buttons on each track.
   - Add standard NLE/Blender keyboard shortcuts (ignoring inputs/textareas): `Space` (Play/Pause), `ArrowLeft`/`ArrowRight` (Step ±1 frame, `Shift+Arrow` ±10 frames), `Home` (Jump to 0s), `K` (Insert Camera + Selected Character keyframe at playhead), `1`/`2`/`3`/`4` (Camera presets).
   - Keep the timeline cleanly collapsible (`T` shortcut) so the 3D viewport stays uncluttered while posing.
```

---

### Prompt 4 — `9:16` Shorts & `16:9` Cinema Framing Guides + Direct Video Recorder (WebM / Frame Sequence)
*(So you can actually produce and export finished videos straight out of BloxForge Studio.)*

```text
Upgrade the Camera & Export pipeline in `src/components/RobloxStage3D.tsx` so users can compose viral vertical Shorts and export real animated videos directly from the browser:

1. Aspect Ratio Viewport Lock & Safe-Zone Overlays (Toggleable via toolbar + `G` shortcut):
   - Add aspect ratio selector: `Free Viewport`, `9:16 Vertical Shorts (1080×1920)`, `16:9 Cinema (1920×1080)`, and `1:1 Square`.
   - When locked to `9:16` or `16:9`, display clean dark letterbox/pillarbox framing masks around the active render frame, optional Rule-of-Thirds grid, and a toggleable **YouTube Shorts / TikTok Safe-Zone Overlay** (showing where right-side like/comment icons, bottom description, and the optimal `70% Y` caption band sit).

2. Live Pop-Word Caption & Chapter Badge Preview Overlay:
   - Render the active cue from the Timeline's Captions track directly inside the `9:16`/`16:9` frame (bold high-contrast white uppercase text with thick black outline, highlighted active word in speaker accent color, subtle top chapter pill) AND composite it onto the exported video canvas when "Burn-In Captions" is toggled on!

3. Direct Video Export Engine (Two Modes in "Export Video" Modal):
   - **Fast Real-Time Video Recording (`.webm` VP9/H.264):** Uses an offscreen composite canvas (3D WebGL frame + optional burned-in captions) + `canvas.captureStream(fps)` + `MediaRecorder` (8–16 Mbps) + optional timeline WebAudio mix, auto-playing from `0.0s` to `durationSec` with a live progress bar and instant download.
   - **Deterministic Frame-by-Frame High-Quality Export (ZIP of PNGs or WebM):** Steps `currentTimeSec` deterministically by `1 / fps` per rendered frame (never drops frames even on slow GPUs!) at exact target resolution (`1080×1920` or `1440×2560`), outputting either a crisp `.webm` via `MediaRecorder.requestFrame()` or downloadable PNG sequence + `ffmpeg_mux_command.txt` so users can encode lossless 60fps MP4s.
```

---

### Prompt 5 — Audio Track Import, Waveform Scrubber, RMS Auto Lip-Sync & Hard `0 dB` Dead-Silence Cutouts
*(Matches the viral audio/lip-sync precision of top Roblox story channels.)*

```text
Add an Audio & Lip-Sync Engine to `src/components/RobloxStage3D.tsx` (integrated with the Timeline and Web Audio API) so users can animate characters directly to voiceovers and sound effects:

1. Multi-Track Audio Importer (Voiceover + BGM + SFX):
   - Allow uploading `.wav`/`.mp3`/`.ogg` files onto 3 timeline audio lanes (`Voiceover`, `Music / BGM`, `SFX`) with per-track volume sliders, mute/solo buttons, and a rendered Canvas audio waveform directly inside the timeline lane.
   - Sync Web Audio playback cleanly to the Timeline playhead (`Space` play/pause, scrubbing seeks audio accurately).

2. Real-Time RMS Auto Lip-Sync to Any Character:
   - Add a **"Lip-Sync Target Character"** dropdown on the Voiceover lane.
   - Pre-compute a per-frame RMS amplitude envelope from the decoded `AudioBuffer` (smooth attack/release). During playback and video export, automatically drive that character's `mouthOpen` (`0.0` closed below `-28 dB`, `0.45` half-open, `1.0` wide-open above `-14 dB`) with subtle speaking head nods on stressed peaks.

3. Hard `0 dB` Dead-Silence Cutout Regions (Viral Plot-Twist Drop):
   - Let users mark `[startSec, endSec]` "Dead Silence Drop" zones on the timeline (e.g., `59.0s–60.8s`) that instantly hard-mute BGM + SFX + ambient wind to true digital `0` and automatically hide captions during that beat, then snap audio back in after the drop.
```

---

### Prompt 6 — Cinema Lighting Sliders, Post-Processing Bloom, Modular Environments & Snow/Town Sets
*(Eliminates the "cheap WebGL" look and gives full manual creative control.)*

```text
Upgrade the 3D visuals, lighting controls, and environment library in `src/components/RobloxStage3D.tsx` and `src/three/robloxBuilders.ts` to match modern Roblox Future Lighting + Blender EEVEE quality:

1. Live Manual Lighting & Atmosphere Inspector (Inside the Lighting Dock Tab):
   - Keep the 6 quick mood presets, AND expose live fine-tune sliders right below them:
     - `Color Temperature (1800K–10000K)` wired to `kelvinToRgb()` in `studioLogic.ts`
     - `Sun Elevation (5°–85°)` & `Sun Azimuth (0°–360°)` moving `keyLight` in real time
     - `Key / Fill / Rim Light Intensity`, `Exposure (0.4–2.0)`, `Fog Density`, and `Shadow Softness`
   - Add a **Volumetric God-Ray / Light-Shaft** toggle (soft feathered additive translucent light cones aligned to the sun angle).

2. Selective Post-Processing (`EffectComposer`, `RenderPass`, `UnrealBloomPass`, `OutputPass` from `three/addons/postprocessing/`):
   - Add subtle cinema Bloom (toggleable, with `Bloom Strength` and `Threshold` sliders; auto-disabled on software WebGL so performance never tanks) so lanterns, lava fissures, binocular glints, muzzle/explosion flashes, and neon visors glow cinematically.

3. Expand Dioramas & Modular Set Library (`robloxBuilders.ts`):
   - Add 3 high-demand story environments alongside the existing 4:
     - `arctic_pine_forest` (snow-covered terrain, frosted layered pine trees, sculpted snow-blind mound, falling snow particles, warm Finnish log cabin option)
     - `suburban_town_street` (paved Roblox town road, stylized timber/brick houses, streetlamps, picket fences — ideal for "In This Town" stories!)
     - `wooden_interior_room` (warm timber walls, frosted sunlight window with sunbeams, table/bed props for dramatic indoor dialogue & epilogues).
```

---

### Prompt 7 — Accessibility, Quick Command Palette, Guided UX & Mobile/Keyboard Polish
*(Makes the entire studio fast, intuitive, and accessible for daily video creation.)*

```text
Improve accessibility, ergonomics, and ease of navigation across `src/App.tsx`, `src/components/RobloxStage3D.tsx`, and all studio views:

1. Quick Command Palette (`Ctrl+K` / `Cmd+K`) + Interactive Shortcut Cheat Sheet (`?`):
   - Pressing `Ctrl+K` opens a searchable command palette to jump to any action in 1 second (e.g., "Switch to 9:16 Shorts", "Add Character", "Import GLB", "Apply Storm Betrayal Lighting", "Insert Camera Keyframe", "Export Video", "Open AI Lab").
   - Pressing `?` opens a clean keyboard shortcuts overlay grouped by Viewport, Gizmos, Timeline, and Camera.

2. Clean Guided Workflow & Non-Intrusive Tooltips:
   - Add clear `title` + custom accessible tooltips on every icon button, gizmo mode, and slider explaining what it does and its keyboard shortcut.
   - Add a compact 4-step workflow pill indicator (`1. Stage & Cast → 2. Timeline & Acting → 3. Audio & Captions → 4. Export Video`) with quick jump buttons so beginners never feel lost.

3. Full Accessibility (WCAG AA) & Layout Ergonomics:
   - Ensure every interactive control, slider, and tab has explicit `aria-label`, visible amber focus rings (`focus-visible:ring-2 focus-visible:ring-amber-400`), proper `role="tablist"` / `aria-selected` semantics, and readable contrast (`>= 4.5:1`) on all muted labels (upgrade `#6B7280` helper text to `#9CA3AF`).
   - Add a **Workspace Layout Preset** switcher (`Director Mode` = Outliner + Viewport + Timeline; `Posing Focus` = Viewport + Bone Inspector; `Zen Preview` = Fullscreen `9:16` playback).
   - Remove the blocking splash gate after first visit (remember `bloxforge_entered_v1` in `localStorage`) so returning users land directly inside the 3D Stage in <1 second.
```

---

### Bonus Prompt 8 — 1-Click "Script-to-3D-Animatic" AI Director (`AiLabView` → `RobloxStage3D`)
*(The killer feature Roblox Studio doesn't even have!)*

```text
Connect BloxForge Studio's Gemini 4 backend (`server.ts`, `src/components/AiLabView.tsx`, `src/App.tsx`) directly to the 3D Stage Timeline with a **"1-Click Auto-Stage Script into 3D Timeline"** feature:

1. New Backend Endpoint (`POST /api/ai/script-to-timeline` in `server.ts` using `gemini-4-neon` with strict JSON schema):
   - Accepts a pasted story script (or any saved script from Asset Vault) plus the list of available characters, dioramas, lighting presets, expressions, poses, and VFX in the user's vault.
   - Returns a structured `TimelineProject` JSON containing timed shots (2.5s–4.5s each), matching camera positions/FOV moves (hero, close-up, low-angle, hitchcock dolly-zoom), character placements, expression swaps, pose changes, lighting shifts, VFX bursts, dead-silence twist windows, and synced caption cues.

2. One-Click "Send to 3D Stage" Button in `AiLabView.tsx` & `AssetVaultView.tsx`:
   - Clicking **"Auto-Stage in 3D"** loads the generated multi-shot timeline directly into `RobloxStage3D`, jumps to the 3D Stage tab, switches to `9:16` Shorts framing, and starts playing the full 3D animatic immediately so the user can fine-tune poses, import custom `.glb` characters, attach voiceover audio, and click Export Video!
```
