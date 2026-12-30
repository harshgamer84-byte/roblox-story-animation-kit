# Brixy Animation Production Checklist & `[Emotion]` Tag Mapping

Combines **Brixy Animation's (`@Brixyanimation`)** workflow (`https://www.youtube.com/watch?v=zgp9UaMPBL0`) with **VoiceStudio** (Stage 2) and **HyperFrames + FFmpeg + Whisper + WhisperSpeech** (Stage 7).

## 1. Inline `[Emotion]` & `[Pause]` Script Tags -> VoiceStudio & Face Mapping

| Inline Script Tag | VoiceStudio (`debpalash/VoiceStudio`) Control | Blender / Bloodshot Face Decal | Camera & Lighting Cue |
| :--- | :--- | :--- | :--- |
| `[calm]` / `[peaceful]` | `[slow]…[/slow]`, even warm preset, `[pause 400ms]` | `warm_smile` / `calm` | Warm golden key (`3200K–4200K`), smooth dolly |
| `[whispering]` / `[eerie]` | `style: "whisper"`, `[pause 500ms]` before twist | `quiet_resolve` / `sniper_focus` | Cool arctic key (`7500K`), shallow DOF `f/1.8` |
| `[arrogant]` / `[smug]` | `[emphasis]…[/emphasis]`, clipped cadence | `smug_sneer` | Low-angle snap punch-in (`easeOutExpo`) |
| `[angry]` / `[shouting]` | `[fast]…[/fast]` + `[emphasis]…[/emphasis]` | `angry_shout` | Tight CU + subtle concussion shake + warm rim |
| `[nervous]` / `[scared]` | `[breath]` (CosyVoice 3) + `[fast]` + micro `[pause 200ms]` | `nervous_scan` / `shiver_cold` | Handheld sway + comic sweat drop + frost breath |
| `[shocked]` / `[gasping]` | `[pause 250ms]` + `[emphasis]` | `O_shock` | Whip-zoom (`44° -> 27°`) + string freeze |
| `[determined]` / `[epic]` | `[slow]` grounded low voice + `[pause 600ms]` | `determined` / `sniper_focus` | Backlit halo rim + Hitchcock dolly-zoom (`32° -> 62°`) |

## 2. Quality Gates Across All 7 Stages
1. **Audio-First Lock (Stage 2):** Finalize VoiceStudio narration & run Whisper word-timestamp check BEFORE blocking Stage 6 animation.
2. **Multi-Variant Casting (Stage 5):** Keep 2–3 outfit/appearance variants per hero character & test multiple Poly Haven 2K HDRIs before locking the scene.
3. **Multi-Take Shot Comparison (Stage 6):** For the opening hook (`0–3s`), twist beat, and climax reveal, generate 2+ framing/animation takes and compare side-by-side (`contact sheet` in Blender or `strip` / `Take<F>` + `--lint --json` in Bloodshot).
4. **HyperFrames Pre-Render Check (Stage 7):** Run `npx hyperframes check` and `npx hyperframes snapshot` to verify pop-word caption safe zones (`70%` Y), zero text clipping, and sync before final FFmpeg `-14.0 LUFS` mastering.
