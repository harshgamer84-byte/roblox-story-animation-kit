# Character Acting, Facial Expressions, Hair Flow & Body Motion Bible (v4.0)

This playbook documents **when, how, and why** characters change facial expressions, when hair flows, and how hands, heads, torsos, and legs move across top viral Roblox story animations (Baseplate, Gneef, Ragoon, Kinto, 00fer, ZerO, Jake's World, Crownster, butter blox).

Every rule here is directly encoded into:
- `06_deep_playlist_analysis/expression_and_acting_rules.json` (machine-readable rule table)
- `02_asset_library/v4_cinema_assets/character_roster/build_character_factory.py` (`ACTING_PRESETS` + 18-bone Armature with `HairFlow_Back/L/R` secondary bones)
- `07_roblox_studio_and_cinema_pipeline/roblox_studio/luau/CharacterActingController.lua`

---

## 1. Facial Expression Swaps — WHEN, WHY & Exact Frame Timing

In top Roblox animations, faces are **never frozen** during dialogue or reactions. Expressions swap **2–4 frames (`0.03–0.07s` at 60fps)** *before* the audio peak so the brain reads the emotion before hearing the line (classic Disney/Pixar anticipation!).

| Expression State | Trigger Occasion (WHEN & WHY) | Eye / Lid / Brow / Mouth Mechanics | Hold & Transition Timing |
|---|---|---|---|
| **Neutral Alert + Natural Blinks** | Exposition, walking, normal listening | Normal iris, relaxed brows; **blink every `2.6–4.2s`** (2 frames closed, 2 frames open @ 24fps; 4+4 @ 60fps) | Continuous baseline |
| **Wide-Eyed Shock (`O_shock`)** | Plot twist, betrayal line, monster reveal, rank = `0`, sudden noise | Pupils shrink `0.70×`, sclera expands `1.25×`, brows jump `+0.035m` & tilt up-inner, mouth snaps to tall `O` | **1-frame snap** `0.05s` BEFORE SFX boom; hold `0.45–0.90s` |
| **Deadpan / Unimpressed (`half_lid`)** | Absurd town rule, stupid friend quote, awkward comedy beat | Upper eyelids drop `55%` over iris, brows dead-flat horizontal, mouth tight flat line | Hard snap on silence drop; pair with slow 5° head tilt |
| **Angry / Focused Combat (`glare_frown`)** | Confronting bully/villain, activating Domain/Power, accusation | Brows slam down-inward (`±22°`), lower lid squints upward `20%`, mouth grit-teeth or shouting `D` | Ease-in `0.10s` with torso lean-in (`+10°`) |
| **Smug / Evil Grin (`smirk`)** | Villain reveals trap, protagonist reveals hidden S-rank skill | One brow raised `+15°`, other lowered `-8°`, asymmetric upturned mouth, slight side-eye pupil shift | Hold `0.8–1.4s` during slow push-in zoom |
| **Fear / Trembling (`panic_sweat`)** | Chased by SCP/giant, cornered, timer hitting `00:01` | Shrunk trembling pupils (`±1.5px` micro-jitter every 2 frames), high inverted brows, wavy open mouth | Continuous micro-jitter until escape/cut |
| **Sad / Betrayed (`downcast`)** | Rejected by crush/town, losing soup/power, childhood flashback | Brows tilted up-inner (`±18°`), glossy tear-drop mesh under eyes, eyelids lowered `35%`, head pitched down `+20°` | Slow `0.40s` ease-in; hold `1.5–2.5s` |
| **Talking Lip-Sync (3-Shape Cycle)** | Active character dialogue | Alternate closed → half-open → wide-open driven by RMS audio envelope (`> -28 dB` half, `> -16 dB` wide) at 12 Hz | Synced frame-accurately to VO WAV amplitude |

---

## 2. Hair Flow Secondary Motion — WHEN Hair Flows & Exact Physics

Our upgraded v4 rigs include dedicated **`HairFlow_Back`**, **`HairFlow_L`**, and **`HairFlow_R`** secondary bones parented to `Head`. Hair MUST lag behind head/body movement by **3–5 frames (`0.06–0.12s`)** with spring overshoot!

| Physical Trigger (WHEN) | HairFlow_Back Pitch (`X`) | HairFlow_L / R Splay (`Z`) | Wave Frequency | Story Occasion |
|---|---|---|---|---|
| **Idle Outdoor Breeze** | `+4°` to `+10°` gentle sway | `±3°` out-of-phase | `0.7 Hz` sine | Calm town street, rooftop standing |
| **Walking** | `+8°` bounce lagging footstep by 3 frames | `±4°` opposite shoulder twist | `2.0 Hz` (step cadence) | Morning commute, hallway walk |
| **Sprinting / Running Away** | **`+32°` to `+45°`** streaming backward | `±12°` swept back | `4.2 Hz` flutter | Chase scenes, fleeing monster |
| **Jumping Up / Falling Down** | Up: **`-18°`** tucked down; Falling: **`+52°`** streaming upward! | Up: `±5°`; Fall: `±28°` flared out | Follow velocity `v_z` | Jumping rooftops, gravity-off floating |
| **Fast Head Whip-Turn (Reaction)** | Lag `4 frames` behind `Head.rot_z`, overshoot `±18°`, damp over `0.25s` | Swing opposite turn direction | Critically damped spring | Hearing monster behind you, sudden shout |
| **Power-Up / Aura Updraft / Wind Blast** | **`+45°` to `+68°`** lifted upward & fluttering rapidly | **`±28°` to `±40°`** flared wide | `8–12 Hz` high-energy flutter | Domain expansion, awakening S-rank power, explosion shockwave |
| **Impact Recoil / Knockback** | Snaps forward `-25°` then whips back `+40°` | Flings outward `±22°` | `0.18s` whip impulse | Punch hit, car slam, shock recoil |

---

## 3. Hands, Head, Torso & Legs Choreography — BY SITUATION

Never animate limbs with linear interpolation — always use **Bezier Ease-In-Out** for natural motion and **Back/Overshoot (`1.12×`)** on snappy gestures!

| Situation | Head Motion | Torso / Spine | Arms & Hands | Legs & Feet |
|---|---|---|---|---|
| **Idle Breathing** | Tiny micro-nod `±1.5°` + occasional look-around `±12°` | Vertical chest rise `0.015m` @ `0.35 Hz` | Slight sway `±4°` out of phase with torso | Planted shoulder-width, slight weight shift |
| **Casual Dialogue / Explaining** | Punctuate stressed syllables with `6°–10°` nods & slight `±8°` tilts | Open `8°` toward listener | Alternating rhythmic hand gestures: elbows bent `60°–85°`, forearms lifting on key words, never symmetrical! | Soft stance, occasional half-step forward on emphasis |
| **Accusing / Pointing ("IT WAS HIM!")** | Snap turn toward target (`0.12s`), chin slightly tucked `-5°` | Twist `+16°` toward pointing side, lean forward `+8°` | Right arm rockets straight out (`-82°` pitch) with 12% overshoot; left hand pulled back to hip | Front foot steps & plants hard (`0.15s`) for impact |
| **Shock / Jump-Scare Recoil** | Snaps back `-14°` chin-up | Lean backward `-16°`, sudden `0.12m` hop-back | Both arms fly up defensively (`-68°` pitch, forearms bent `-38°`, palms open) | Quick staggered hop backward (2 steps) |
| **Walking (Normal)** | Stabilized level; subtle `±3°` side bob | Counter-rotates `±8°` opposite hips; `0.06m` vertical arc | Swings `±26°` opposite legs, elbow bent `15°–25°` | Stride `±32°` thigh, knee bends `42°` on pass-through, heel-strike contact |
| **Sprinting / Panic Run** | Pitched forward `-12°` locked on escape path | Heavy forward lean `+22°–28°`, vigorous `±16°` twist | Pumping hard `±58°` with elbows locked near `90°` | High knee drive `+45°`, full rear kick `-48°`, airborne flight phase every stride |
| **Power-Up / Awakening Stance** | Tilts upward `-20°` (screaming) or snaps down `+15°` (cold glare) | Slight backward arch `-12°`, chest puffed | Fists clenched tight at waist/sides (`+22°` out, elbows bent `-52°`), vibrating `±1.5°` | Wide power stance (`1.4×` shoulder width), knees bent `18°` grounded into cracked floor |
| **Defeat / Betrayal / Sadness** | Drops forward `+28°–36°`, slow shake `-10° -> +10°` | Slouched forward `+20°`, shoulders dropped | Hanging dead-heavy at sides (or one hand gripping chest/head) | Slow dragging shuffle, toes pointed inward |
| **Sneaking / Horror Creep** | Swiveling nervously `±30°` scanning corners | Crouched forward `+18°` | Elbows tucked close, hands hovering forward ready to block | Slow tiptoe knees-bent steps (`0.65×` speed), pauses completely on distant sound |
| **Melee Strike / Sword / Axe Swing** | Eyes locked on target, follows through with shoulders | Wind-up twist `-40°` (4 frames hold!) -> whip `+50°` in 3 frames! | Two-handed overhead or cross-body arc with 2-frame smear/blur + VFX slash | Deep lunge forward on front knee, back leg extended |
| **Floating / Zero-Gravity / Levitation** | Calm slow look down at ground (`+12°`) | Gentle sinusoidal bob `±0.14m` @ `0.5 Hz`, slight tilt `±6°` | Drifting weightless out to sides (`±35°`) | One knee bent higher (`+28°`), other leg trailing relaxed (`-14°`), toes pointed down |
| **Laughing / Mocking** | Rapid bobbing back `-14°` in `5 Hz` bursts | Leans back laughing, shoulders shaking | One hand pointing at victim, other holding stomach | Shifts weight back onto heels |
