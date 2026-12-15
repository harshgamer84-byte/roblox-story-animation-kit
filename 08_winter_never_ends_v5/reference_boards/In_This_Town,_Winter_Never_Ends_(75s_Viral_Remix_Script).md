# "In This Town, Winter Never Ends" — 75-Second "In This Town" Style Remix

**Inspiration:** Blends the viral **"In This Town, ..."** rule-escalation storytelling formula with the true 1939–1940 Winter War legend of Simo Häyhä (*"The White Death"*)  
**Pipeline:** `roblox-ultra-studio-v5` (Compatible with both **Storyboard-to-Video AI Cinema** and **`blender_cinema_hybrid_engine_v5_winter.py`**)  
**Format:** `1440×2560` (2K Vertical 9:16) • `60 FPS` • **`75.0 Seconds`** • **`25 Shots`** (Avg `3.0s/shot`)  
**Tone:** Deadpan-to-mythic escalation (starts like a quiet snowy town with strange winter rules, builds into spine-chilling cinematic awe, ends in a peaceful full-circle loop)  
**Audio Spec:** `-14 LUFS` (`-1.0 dBTP`) • Music ducked `-20 dB` under narration • **Hard `0 dB` dead silence** on Shot 20 (`59.0–60.8s`)

---

## 1. Cast & Neural Voice Profiles (Kokoro-82M / Edge-TTS / ElevenLabs)

| Character | Kokoro ID | Edge-TTS Fallback | Delivery & Pacing | Caption Hex | Visual Design (Zero-Clip R15) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Narrator** | `bm_george` or `am_adam` | `en-US-ChristopherNeural` | `0.99x` / Calm, eerie, reverent | `#BAE6FD` | Unseen storyteller; steady pauses before rule twists. |
| **Invading Scout** | `am_fenrir` | `en-US-GuyNeural` | `1.04x` / Nervous, breathless | `#FB7185` | Heavy slate winter greatcoat, fur hat, binoculars, thick visible frost breath. |
| **Commander** | `bm_lewis` | `en-GB-ThomasNeural` | `0.93x` / Cold, arrogant → shaken | `#FB923C` | Dark officer cloak, brass buttons, standing by map ridge. |
| **The Farmer (Simo)** | `am_michael` | `en-US-AndrewNeural` | `0.95x` / Quiet, calm, unshaken | `#FFE033` | Matte-white snow smock & hood, white face mask, vintage wood **iron-sight rifle (NO scope)**. |

---

## 2. Clean Copy-Paste Voiceover Script (`75.0 Seconds`)

> **[0:00.1]** *(Narrator)* In this town, winter drops to minus forty—and breaking three snow rules will get you erased from the map.  
> **[0:05.8]** *(Narrator)* Rule one: never carry glass into the pines. Even a tiny lens reflects the pale sun.  
> **[0:11.6]** *(Narrator)* Rule two: never let your breath turn to steam. In this forest, white mist means someone is watching.  
> **[0:17.5]** *(Narrator)* Rule three: if you see a quiet farmer step into the snowdrifts... turn your whole army around.  
> **[0:23.4]** *(Commander)* "It's one farmer with an old wooden rifle. March through the treeline."  
> **[0:28.0]** *(Narrator)* Five hundred thousand soldiers ignored all three rules.  
> **[0:31.5]** *(Narrator)* Out in the frozen woods of Kollaa, the farmer put on a plain white coat and vanished.  
> **[0:36.8]** *(Narrator)* He threw away every scope—using only cold iron sights so the sun never betrayed him.  
> **[0:42.2]** *(Narrator)* He packed fresh snow inside his mouth... so not even a single puff of breath gave him away.  
> **[0:47.5]** *(Invading Scout)* "Wait—stop! Did that snowbank just blink?"  
> **[0:50.4]** *(Narrator)* They called in artillery barrages. Counter-snipers. Entire companies.  
> **[0:54.4]** *(Narrator)* The smoke cleared. Nothing moved. They gave the ghost a name: The White Death.  
> **[0:59.0–60.8]** *(HARD DEAD SILENCE — 1.8s as a bright flash and falling rifle fade into snow)*  
> **[1:01.0]** *(Narrator)* On day ninety-eight, an explosive round finally brought him down. Everyone thought the winter rules were over.  
> **[1:06.8]** *(Narrator)* Seven days later, he opened his eyes—on the exact morning the war ended.  
> **[1:11.2]** *(The Farmer)* "Quiet morning. Good day to go home."  
> **[1:13.4]** *(Narrator)* He walked back to his farm... and lived to ninety-six.

---

## 3. Master 25-Shot Frame-by-Frame Directing Table (`75.0s`)

### ACT 1: THE THREE WINTER RULES (`0:00 – 0:23.4`)

| Shot & Time | Shot Size & Lens (VFOV) | Camera Move & DOF | Visual Staging, Lighting & VFX | Dialogue & Speaker | Pop-Word Captions (`70%` Y) | Audio / SFX Cue |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **01**<br>`0:00–0:03.0` | **Front-3/4 Wide**<br>`44°` (`f/2.4`) | Smooth dolly-in (`easeInOut`) | Cozy Finnish timber farmhouse glowing warm amber against `-40°C` blue snow; bokeh snowflakes drift across lens. | **Narrator:** "In this town, winter drops to minus forty—" | `IN THIS TOWN,` / `WINTER DROPS TO` / `MINUS FORTY—` | Crisp crunching snow + lone piano chord |
| **02**<br>`0:03.0–0:05.8` | **Low Forest Wide**<br>`48°` (`f/2.6`) | Gliding glide into frosted pine corridor | Towering snow-laden Kollaa spruces slice pale arctic sun into diagonal volumetric god rays. | **Narrator:** "—and breaking three snow rules will get you erased from the map." | `BREAK THREE RULES,` / `GET ERASED` / `FROM THE MAP.` | Deep `44Hz` sub-bass pulse + howling wind |
| **03**<br>`0:05.8–0:08.6` | **Macro Glint Insert**<br>`28°` (`f/1.8`) | Snappy `easeOutExpo` push-in on binoculars | Scout's glass binoculars catch a blinding white starburst glint off the low winter sun. | **Narrator:** "Rule one: never carry glass into the pines." | `RULE ONE:` / `NEVER CARRY GLASS` / `INTO THE PINES.` | High crystalline metallic *zing!* |
| **04**<br>`0:08.6–0:11.6` | **Telephoto OTS**<br>`36°` (`f/2.0`) | Subtle handheld sway behind pine boughs | Looking across the bright sunlit snow glare toward the distant glinting lens. | **Narrator:** "Even a tiny lens reflects the pale sun." | `EVEN A TINY LENS` / `REFLECTS THE` / `PALE SUN.` | Wind whistle + low cello hum |
| **05**<br>`0:11.6–0:14.6` | **Side Profile CU**<br>`34°` (`f/1.8`) | Slow tracking push beside shivering scout | Thick bright white clouds of frozen breath curl upward from the scout's scarf into backlit mist. | **Narrator:** "Rule two: never let your breath turn to steam." | `RULE TWO:` / `NEVER LET BREATH` / `TURN TO STEAM.` | Loud frosty exhale in cold air |
| **06**<br>`0:14.6–0:17.5` | **Rack-Focus Wide**<br>`40°` (`f/2.0`) | Rack focus from breath cloud → distant white snowbank | Far away on the ridge, a seemingly empty snowbank sits dead still in silver frost. | **Narrator:** "In this forest, white mist means someone is watching." | `WHITE MIST MEANS` / `SOMEONE IS` / `WATCHING.` | Eerie muted string harmonic |
| **07**<br>`0:17.5–0:20.4` | **Hero Medium Shot**<br>`38°` (`f/2.2`) | Smooth parallax truck outside farmhouse | Peaceful Farmer Simo sets down his warm lantern and lifts a plain matte-white winter cloak. | **Narrator:** "Rule three: if you see a quiet farmer step into the snowdrifts..." | `RULE THREE:` / `IF A QUIET FARMER` / `STEPS INTO SNOW...` | Lantern latch *click* + cloth rustle |
| **08**<br>`0:20.4–0:23.4` | **Epic Ridge Wide**<br>`50°` (`f/3.2`) | Slow crane pull-back revealing endless army | Hundreds of dark winter-coated Roblox infantry columns stretch across the frozen horizon. | **Narrator:** "...turn your whole army around." | `...TURN YOUR` / `WHOLE ARMY` / `AROUND.` | Heavy ominous marching cadence |

---

### ACT 2: THE RULES IN ACTION (`0:23.4 – 0:47.5`)

| Shot & Time | Shot Size & Lens (VFOV) | Camera Move & DOF | Visual Staging, Lighting & VFX | Dialogue & Speaker | Pop-Word Captions (`70%` Y) | Audio / SFX Cue |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **09**<br>`0:23.4–0:28.0` | **Commander Snap CU**<br>`42° → 30°` (`f/2.0`) | `easeOutExpo` punch-in onto arrogant Commander | Commander waves gloved hand dismissively over frozen valley map as breath clouds pour out. | **Commander:** "It's one farmer with an old wooden rifle. March through the treeline." | `ONE FARMER WITH` / `AN OLD RIFLE.` / `MARCH IN.` | Heavy boot stomp + icy scoff |
| **10**<br>`0:28.0–0:31.5` | **Low Tracking Wide**<br>`46°` (`f/2.4`) | Low snow-level dolly backward ahead of marching boots | Dark boots crunch deep into fresh white Kollaa snow under heavy slate clouds. | **Narrator:** "Five hundred thousand soldiers ignored all three rules." | `500,000 SOLDIERS` / `IGNORED ALL` / `THREE RULES.` | Deep `42Hz` trailer boom |
| **11**<br>`0:31.5–0:36.8` | **Camouflage Push**<br>`38° → 32°` (`f/2.0`) | Slow steady push-in as snowdrifts blanket him | Simo pulls his white hood up and settles calmly into the sculpted snow blind, vanishing into pure white. | **Narrator:** "Out in the frozen woods of Kollaa, the farmer put on a plain white coat and vanished." | `HE PUT ON WHITE,` / `AND VANISHED` / `INTO KOLLAA.` | Soft snow rustle + tense cello ostinato |
| **12**<br>`0:36.8–0:42.2` | **Iron-Sight Rack CU**<br>`26°` (`f/1.8`) | **Cinema Rack Focus**: frost-crusted front iron sight → Simo's calm eye | Extreme close-up along bare vintage wood-and-steel rifle (**strictly NO telescopic scope**); zero lens reflection. | **Narrator:** "He threw away every scope—using only cold iron sights so the sun never betrayed him." | `ZERO SCOPES.` / `ONLY COLD` / `IRON SIGHTS.` | Crisp metallic bolt *click-clack* |
| **13**<br>`0:42.2–0:45.0` | **Snow-in-Mouth CU**<br>`30°` (`f/1.8`) | Tight portrait push onto Simo's steady eyes | Wool-mittened hand lifts a pinch of sparkling white snow to his white mask; foreground snowflakes bloom into bokeh. | **Narrator:** "He packed fresh snow inside his mouth..." | `PACKED FRESH SNOW` / `INSIDE HIS` / `MOUTH...` | Delicate frost crunch + steady heartbeat |
| **14**<br>`0:45.0–0:47.5` | **Split-Depth Contrast**<br>`36°` (`f/2.0`) | Tripod-locked foreground vs. moving blurred patrol | Blurred background scouts exhale huge visible white clouds; razor-sharp foreground Simo emits **ZERO steam**. | **Narrator:** "...so not even a single puff of breath gave him away." | `NOT A SINGLE` / `PUFF OF BREATH` / `GAVE HIM AWAY.` | Distant breath vs. foreground stillness |

---

### ACT 3: THE GHOST OF KOLLAA (`0:47.5 – 1:01.0`)

| Shot & Time | Shot Size & Lens (VFOV) | Camera Move & DOF | Visual Staging, Lighting & VFX | Dialogue & Speaker | Pop-Word Captions (`70%` Y) | Audio / SFX Cue |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **15**<br>`0:47.5–0:50.4` | **Scout Whip-Zoom**<br>`44° → 27°` (`f/1.8`) | `easeOutExpo` snap zoom + `0.2s` nervous shake | Invading Scout freezes mid-step staring wide-eyed at a seemingly ordinary white snowbank 60 meters ahead. | **Invading Scout:** "Wait—stop! Did that snowbank just blink?" | `WAIT—STOP!` / `DID THAT SNOWBANK` / `JUST BLINK?` | Sharp whoosh + sudden string freeze |
| **16**<br>`0:50.4–0:54.4` | **Artillery Wide**<br>`48°` (`f/2.8`) | Heavy concussion camera shake | Towering orange-amber bursts and massive snow fountains erupt skyward behind frozen pine silhouettes (PG-13 stylized). | **Narrator:** "They called in artillery barrages. Counter-snipers. Entire companies." | `ARTILLERY BARRAGES.` / `COUNTER-SNIPERS.` / `ENTIRE COMPANIES.` | Double thunderous sub-bass booms |
| **17**<br>`0:54.4–0:56.8` | **Calm Snow Shadow**<br>`36°` (`f/2.0`) | Smooth push-in through falling branch snow | Dislodged snow cascades softly like silver rain; Simo brushes snow calmly off his shoulder, unmoved. | **Narrator:** "The smoke cleared. Nothing moved." | `THE SMOKE CLEARED.` / `NOTHING` / `MOVED.` | Echoes fade into haunting solo violin |
| **18**<br>`0:56.8–0:59.0` | **Optical Vertigo Reveal**<br>`32° → 62°` (`f/1.8`) | **Exact Hitchcock Dolly-Zoom** locking Simo's eyes | Ethereal pale arctic backlight forms a white halo around Simo's hood as the entire pine forest warps behind him! | **Narrator:** "They gave the ghost a name: The White Death." | `THE GHOST'S NAME:` / `THE WHITE` / `DEATH.` | Iconic deep brass *BRAAAM!* + ice shimmer |
| **19**<br>`0:59.0–0:59.8` | **March 6 Flash (Dutch)**<br>`42°` (`-6°` roll) | Sudden sharp shockwave shake | Blinding stylized starburst of white-amber snow spray erupts across the trench (PG-13 non-graphic light flash). | *(Silent concussion flash)* | *(No text — pure visual shock)* | Concussion thump → quick ear-ringing |
| **20**<br>`0:59.8–1:01.0` | **Rifle in Snow Macro**<br>`28°` (`f/1.8`) | Ultra-slow upward glide off resting wooden rifle | Frosted iron-sight rifle rests half-buried in fresh untouched snow as gentle flakes land on the dark barrel. | *(Pure silence)* | *(No text)* | **HARD CUT TO 0 dB DEAD SILENCE (`59.0–60.8s`)** |

---

### ACT 4: MARCH 13 DAWN & SEAMLESS LOOP (`1:01.0 – 1:15.0`)

| Shot & Time | Shot Size & Lens (VFOV) | Camera Move & DOF | Visual Staging, Lighting & VFX | Dialogue & Speaker | Pop-Word Captions (`70%` Y) | Audio / SFX Cue |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **21**<br>`1:01.0–1:04.2` | **Ridge Silhouette**<br>`46°` (`f/2.8`) | Slow somber crane drift over silent Kollaa valley | Pale twilight hangs quietly over the silent pine ridge; snow covers all tracks. | **Narrator:** "On day ninety-eight, an explosive round finally brought him down." | `ON DAY 98,` / `AN EXPLOSIVE ROUND` / `BROUGHT HIM DOWN.` | Soft clock tick + lone fragile piano note |
| **22**<br>`1:04.2–1:06.8` | **Field Hospital Medium**<br>`36°` (`f/2.0`) | Respectful slow dolly-in toward sunlit bedside | Quiet 1940 wooden Finnish field hospital; pale frosted window panes cast crisp rays over a peaceful silhouette. | **Narrator:** "Everyone thought the winter rules were over." | `EVERYONE THOUGHT` / `THE WINTER RULES` / `WERE OVER.` | Soft warm pad fades gently in |
| **23**<br>`1:06.8–1:11.2` | **Golden Dawn CU**<br>`30°` (`f/1.8`) | Warm push-in as light transforms steel-blue → gold | Radiant golden morning sunlight washes across frosted glass; calm eyes open steadily into March 13 dawn. | **Narrator:** "Seven days later, he opened his eyes—on the exact morning the war ended." | `HE OPENED HIS EYES—` / `THE EXACT MORNING` / `THE WAR ENDED.` | Warm peace bell (`523Hz`) + uplifting strings bloom |
| **24**<br>`1:11.2–1:13.4` | **Farmhouse Portrait CU**<br>`34°` (`f/2.0`) | Warm handheld glide outside cozy timber porch | Peaceful Farmer Simo picks up his glowing amber lantern at golden sunset, looking calmly over the quiet snow. | **The Farmer:** "Quiet morning. Good day to go home." | `QUIET MORNING.` / `GOOD DAY TO` / `GO HOME.` | Warm major-key cello resolution |
| **25**<br>`1:13.4–1:15.0` | **Mirror Wide + Seamless Loop**<br>`44°` (`f/2.4`) | Pull-back matching **Shot 01** framing (`0:00.0`) | Snowflakes drift cleanly across the glowing farmhouse porch (`SIMO HÄYHÄ • 1905–2002`) looping right into `0:00.0`! | **Narrator:** "He walked back to his farm... and lived to ninety-six." | `WALKED BACK HOME,` / `AND LIVED` / `TO NINETY-SIX.` | Soft winter breeze bridges seamlessly into Shot 01 |

---

## 4. Drop-In Python `LINES` Array (For `blender_cinema_hybrid_engine_v5_winter.py`)

Set `DURATION_SEC = 75.0` and drop this block in if you want to render the **75-second "In This Town" remix** directly in Blender v5:

```python
REMIX_75S_LINES = [
    {"key": "rx_01", "at": 0.10,  "end": 5.65,  "speaker": "narrator",  "text": "In this town, winter drops to minus forty, and breaking three snow rules will get you erased from the map."},
    {"key": "rx_02", "at": 5.80,  "end": 11.45, "speaker": "narrator",  "text": "Rule one: never carry glass into the pines. Even a tiny lens reflects the pale sun."},
    {"key": "rx_03", "at": 11.60, "end": 17.35, "speaker": "narrator",  "text": "Rule two: never let your breath turn to steam. In this forest, white mist means someone is watching."},
    {"key": "rx_04", "at": 17.50, "end": 23.20, "speaker": "narrator",  "text": "Rule three: if you see a quiet farmer step into the snowdrifts, turn your whole army around."},
    {"key": "rx_05", "at": 23.40, "end": 27.85, "speaker": "commander", "text": "It's one farmer with an old wooden rifle. March through the treeline."},
    {"key": "rx_06", "at": 28.00, "end": 31.35, "speaker": "narrator",  "text": "Five hundred thousand soldiers ignored all three rules."},
    {"key": "rx_07", "at": 31.50, "end": 36.65, "speaker": "narrator",  "text": "Out in the frozen woods of Kollaa, the farmer put on a plain white coat and vanished."},
    {"key": "rx_08", "at": 36.80, "end": 42.05, "speaker": "narrator",  "text": "He threw away every scope, using only cold iron sights so the sun never betrayed him."},
    {"key": "rx_09", "at": 42.20, "end": 47.35, "speaker": "narrator",  "text": "He packed fresh snow inside his mouth, so not even a single puff of breath gave him away."},
    {"key": "rx_10", "at": 47.50, "end": 50.25, "speaker": "scout",     "text": "Wait, stop! Did that snowbank just blink?"},
    {"key": "rx_11", "at": 50.40, "end": 54.25, "speaker": "narrator",  "text": "They called in artillery barrages. Counter-snipers. Entire companies."},
    {"key": "rx_12", "at": 54.40, "end": 58.90, "speaker": "narrator",  "text": "The smoke cleared. Nothing moved. They gave the ghost a name: The White Death."},
    {"key": "rx_13", "at": 61.00, "end": 66.60, "speaker": "narrator",  "text": "On day ninety-eight, an explosive round finally brought him down. Everyone thought the winter rules were over."},
    {"key": "rx_14", "at": 66.80, "end": 71.05, "speaker": "narrator",  "text": "Seven days later, he opened his eyes on the exact morning the war ended."},
    {"key": "rx_15", "at": 71.20, "end": 73.25, "speaker": "farmer",    "text": "Quiet morning. Good day to go home."},
    {"key": "rx_16", "at": 73.40, "end": 74.90, "speaker": "narrator",  "text": "He walked back to his farm, and lived to ninety-six."},
]
```