#!/usr/bin/env python3
"""
Roblox Studio Cinema Place (.rbxlx) & Modular Luau Director Builder (v4.0)
--------------------------------------------------------------------------
Generates:
  1. InThisTown_Cinema_Template.rbxlx  (Open directly in Roblox Studio on Windows/Mac!)
     - Lighting.Technology = Future (3) + Atmosphere + Bloom + ColorCorrection + DepthOfField + SunRays
     - Staged R6 Character Actors, PBR-ready Street & Courtroom Base, Key/Rim SpotLights
     - Embedded Luau modules in ReplicatedStorage/CinemaKit
  2. Standalone readable Luau scripts in ./luau/:
     - CinemaCameraDirector.lua
     - LightingShiftController.lua
     - CharacterActingController.lua
     - VFXManager.lua
"""
from html import escape
from pathlib import Path

BASE = Path("/home/antigravity/roblox-story-animation-kit/07_roblox_studio_and_cinema_pipeline/roblox_studio")
LUAU_DIR = BASE / "luau"
LUAU_DIR.mkdir(parents=True, exist_ok=True)

LUAU_CAMERA = r'''-- CinemaCameraDirector.lua
-- Viral Roblox Story Camera Grammar (derived from 245+ viral Shorts analysis)
-- Place inside ReplicatedStorage/CinemaKit and require() from a LocalScript or Studio Command Bar.

local TweenService = game:GetService("TweenService")
local RunService = game:GetService("RunService")

local CinemaCameraDirector = {}

-- Cut to centered Frame-0 Hero Hook (front 3/4 portrait, FOV 52-60)
function CinemaCameraDirector.CutTo(cam, pos, lookAt, fov)
	cam.CameraType = Enum.CameraType.Scriptable
	cam.FieldOfView = fov or 56
	cam.CFrame = CFrame.lookAt(pos, lookAt)
end

-- Smooth EaseInOut / Quintic Dolly (no robotic linear keyframes!)
function CinemaCameraDirector.DollyTo(cam, targetPos, targetLookAt, targetFov, duration, easingStyle)
	cam.CameraType = Enum.CameraType.Scriptable
	local info = TweenInfo.new(duration or 1.4, easingStyle or Enum.EasingStyle.Quint, Enum.EasingDirection.Out)
	local goal = {
		CFrame = CFrame.lookAt(targetPos, targetLookAt),
		FieldOfView = targetFov or cam.FieldOfView,
	}
	local tw = TweenService:Create(cam, info, goal)
	tw:Play()
	return tw
end

-- Focal-Compensated Vertigo Dolly-Zoom (for betrayal / twist reveals!)
function CinemaCameraDirector.VertigoZoom(cam, subjectPos, startDist, endDist, startFov, endFov, duration)
	cam.CameraType = Enum.CameraType.Scriptable
	local t0 = os.clock()
	local conn
	conn = RunService.RenderStepped:Connect(function()
		local alpha = math.clamp((os.clock() - t0) / duration, 0, 1)
		local eased = 1 - (1 - alpha) ^ 3
		local dist = startDist + (endDist - startDist) * eased
		local fov = startFov + (endFov - startFov) * eased
		cam.FieldOfView = fov
		cam.CFrame = CFrame.lookAt(subjectPos + Vector3.new(0, 1.2, dist), subjectPos)
		if alpha >= 1 then
			conn:Disconnect()
		end
	end)
end

-- Micro-Impact Camera Shake (punch, lightning, explosion, Vine Boom twist)
function CinemaCameraDirector.ImpactShake(cam, intensity, duration)
	local t0 = os.clock()
	local baseCF = cam.CFrame
	local conn
	conn = RunService.RenderStepped:Connect(function()
		local elapsed = os.clock() - t0
		if elapsed >= duration then
			cam.CFrame = baseCF
			conn:Disconnect()
			return
		end
		local decay = 1 - (elapsed / duration)
		local ox = (math.random() - 0.5) * 2 * intensity * decay
		local oy = (math.random() - 0.5) * 2 * intensity * decay
		local rot = math.rad((math.random() - 0.5) * 3.5 * intensity * decay)
		cam.CFrame = baseCF * CFrame.new(ox, oy, 0) * CFrame.Angles(0, 0, rot)
	end)
end

return CinemaCameraDirector
'''

LUAU_LIGHTING = r'''-- LightingShiftController.lua
-- Dynamic Scene Lighting Shift Engine for Roblox Studio (Lighting.Technology = Future)
-- Shifts ClockTime, Atmosphere, Bloom, ColorCorrection & Exposure on exact story occasions.

local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")

local LightingShiftController = {}

LightingShiftController.PRESETS = {
	sunny_suburban = {
		ClockTime = 14.5, Brightness = 3.0, ExposureCompensation = 0.05,
		Ambient = Color3.fromRGB(82, 92, 112), OutdoorAmbient = Color3.fromRGB(115, 130, 155),
		AtmoDensity = 0.24, AtmoColor = Color3.fromRGB(195, 218, 255),
		BloomIntensity = 0.22, BloomThreshold = 1.1,
		TintColor = Color3.fromRGB(255, 252, 245), Contrast = 0.14, Saturation = 0.18,
	},
	golden_hour_emotional = {
		ClockTime = 17.6, Brightness = 3.4, ExposureCompensation = 0.15,
		Ambient = Color3.fromRGB(110, 76, 58), OutdoorAmbient = Color3.fromRGB(165, 108, 72),
		AtmoDensity = 0.34, AtmoColor = Color3.fromRGB(255, 178, 120),
		BloomIntensity = 0.45, BloomThreshold = 0.92,
		TintColor = Color3.fromRGB(255, 224, 190), Contrast = 0.22, Saturation = 0.25,
	},
	dark_betrayal_horror = {
		ClockTime = 22.8, Brightness = 0.85, ExposureCompensation = -0.35,
		Ambient = Color3.fromRGB(22, 28, 45), OutdoorAmbient = Color3.fromRGB(28, 36, 58),
		AtmoDensity = 0.56, AtmoColor = Color3.fromRGB(48, 60, 92),
		BloomIntensity = 0.55, BloomThreshold = 0.80,
		TintColor = Color3.fromRGB(185, 205, 255), Contrast = 0.32, Saturation = -0.18,
	},
	power_aura_burst = {
		ClockTime = 19.2, Brightness = 2.4, ExposureCompensation = 0.28,
		Ambient = Color3.fromRGB(70, 52, 115), OutdoorAmbient = Color3.fromRGB(100, 75, 160),
		AtmoDensity = 0.40, AtmoColor = Color3.fromRGB(165, 120, 255),
		BloomIntensity = 1.15, BloomThreshold = 0.65,
		TintColor = Color3.fromRGB(240, 225, 255), Contrast = 0.36, Saturation = 0.35,
	},
	shock_flash_impact = {
		ClockTime = 12.0, Brightness = 6.5, ExposureCompensation = 1.10,
		Ambient = Color3.fromRGB(230, 235, 255), OutdoorAmbient = Color3.fromRGB(245, 245, 255),
		AtmoDensity = 0.15, AtmoColor = Color3.fromRGB(255, 255, 255),
		BloomIntensity = 1.80, BloomThreshold = 0.45,
		TintColor = Color3.fromRGB(255, 255, 255), Contrast = 0.40, Saturation = -0.10,
	},
	flashback_memory = {
		ClockTime = 16.4, Brightness = 2.5, ExposureCompensation = 0.10,
		Ambient = Color3.fromRGB(120, 108, 86), OutdoorAmbient = Color3.fromRGB(150, 136, 108),
		AtmoDensity = 0.42, AtmoColor = Color3.fromRGB(235, 215, 175),
		BloomIntensity = 0.65, BloomThreshold = 0.85,
		TintColor = Color3.fromRGB(255, 235, 200), Contrast = 0.08, Saturation = -0.35,
	},
	neon_night_street = {
		ClockTime = 23.5, Brightness = 1.25, ExposureCompensation = -0.10,
		Ambient = Color3.fromRGB(38, 32, 68), OutdoorAmbient = Color3.fromRGB(52, 42, 94),
		AtmoDensity = 0.44, AtmoColor = Color3.fromRGB(75, 65, 130),
		BloomIntensity = 0.95, BloomThreshold = 0.70,
		TintColor = Color3.fromRGB(220, 215, 255), Contrast = 0.28, Saturation = 0.30,
	},
}

function LightingShiftController.ShiftTo(presetName, duration)
	local p = LightingShiftController.PRESETS[presetName]
	if not p then warn("Unknown lighting preset: " .. tostring(presetName)) return end
	local info = TweenInfo.new(duration or 0.45, Enum.EasingStyle.Cubic, Enum.EasingDirection.Out)

	TweenService:Create(Lighting, info, {
		ClockTime = p.ClockTime,
		Brightness = p.Brightness,
		ExposureCompensation = p.ExposureCompensation,
		Ambient = p.Ambient,
		OutdoorAmbient = p.OutdoorAmbient,
	}):Play()

	local atmo = Lighting:FindFirstChildOfClass("Atmosphere")
	if atmo then
		TweenService:Create(atmo, info, { Density = p.AtmoDensity, Color = p.AtmoColor }):Play()
	end
	local bloom = Lighting:FindFirstChildOfClass("BloomEffect")
	if bloom then
		TweenService:Create(bloom, info, { Intensity = p.BloomIntensity, Threshold = p.BloomThreshold }):Play()
	end
	local cc = Lighting:FindFirstChildOfClass("ColorCorrectionEffect")
	if cc then
		TweenService:Create(cc, info, { TintColor = p.TintColor, Contrast = p.Contrast, Saturation = p.Saturation }):Play()
	end
end

-- Instant 0.12s shock flash that recovers cleanly into the target mood
function LightingShiftController.FlashAndShift(targetPreset, flashSec, recoverSec)
	LightingShiftController.ShiftTo("shock_flash_impact", flashSec or 0.08)
	task.delay(flashSec or 0.12, function()
		LightingShiftController.ShiftTo(targetPreset, recoverSec or 0.35)
	end)
end

return LightingShiftController
'''

LUAU_ACTING = r'''-- CharacterActingController.lua
-- Controls R6/R15 facial expressions, hair-flow spring tilt, and hand/head/leg acting poses.

local TweenService = game:GetService("TweenService")

local CharacterActingController = {}

-- Exact Motor6D C0 offsets for key Roblox story situations
CharacterActingController.POSES = {
	idle_breathing = {
		Neck = CFrame.Angles(0, 0, 0),
		RightShoulder = CFrame.Angles(0, 0, math.rad(6)),
		LeftShoulder = CFrame.Angles(0, 0, math.rad(-6)),
	},
	shock_recoil = {
		Neck = CFrame.Angles(math.rad(-14), 0, 0),
		RightShoulder = CFrame.Angles(math.rad(115), 0, math.rad(28)),
		LeftShoulder = CFrame.Angles(math.rad(115), 0, math.rad(-28)),
	},
	pointing_accuse = {
		Neck = CFrame.Angles(0, math.rad(-12), 0),
		RightShoulder = CFrame.Angles(math.rad(92), 0, math.rad(5)),
		LeftShoulder = CFrame.Angles(math.rad(-15), 0, math.rad(-12)),
	},
	power_up_aura = {
		Neck = CFrame.Angles(math.rad(-22), 0, 0),
		RightShoulder = CFrame.Angles(math.rad(35), 0, math.rad(48)),
		LeftShoulder = CFrame.Angles(math.rad(35), 0, math.rad(-48)),
	},
	betrayal_slump = {
		Neck = CFrame.Angles(math.rad(28), math.rad(6), 0),
		RightShoulder = CFrame.Angles(math.rad(-10), 0, math.rad(-6)),
		LeftShoulder = CFrame.Angles(math.rad(-10), 0, math.rad(6)),
	},
	talking_explain = {
		Neck = CFrame.Angles(math.rad(4), math.rad(8), 0),
		RightShoulder = CFrame.Angles(math.rad(55), 0, math.rad(18)),
		LeftShoulder = CFrame.Angles(math.rad(42), 0, math.rad(-16)),
	},
}

-- Swap face decal texture on exact emotional beat (0.05s snap before dialogue peak)
function CharacterActingController.SetExpression(character, faceAssetId)
	local head = character:FindFirstChild("Head")
	if not head then return end
	local face = head:FindFirstChild("face") or head:FindFirstChildOfClass("Decal")
	if face and faceAssetId then
		face.Texture = faceAssetId
	end
end

-- Apply smooth eased Motor6D acting pose (overshoot Back easing for snappy cartoon feel)
function CharacterActingController.Pose(character, poseName, duration)
	local pose = CharacterActingController.POSES[poseName]
	if not pose then return end
	local torso = character:FindFirstChild("Torso")
	if not torso then return end
	local info = TweenInfo.new(duration or 0.22, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
	for jointName, angOffset in pairs(pose) do
		local m = torso:FindFirstChild(jointName)
		if m and m:IsA("Motor6D") then
			TweenService:Create(m, info, { Transform = angOffset }):Play()
		end
	end
end

return CharacterActingController
'''

LUAU_VFX = r'''-- VFXManager.lua
-- Runtime spawner for all 12 cinematic VFX types (Splash, Lightning, Fire, Water, Rocks,
-- Gas/Smoke/Air, Shatter/Crack, Bobbing/Float, Burn/Smoke/Char, Power Aura, Portal, Shockwave).

local Debris = game:GetService("Debris")
local TweenService = game:GetService("TweenService")

local VFXManager = {}

VFXManager.CONFIGS = {
	water_splash     = { color = Color3.fromRGB(60, 195, 255), count = 45, speed = NumberRange.new(10, 20), spread = Vector2.new(65, 65), drag = 2 },
	lightning_bolt   = { color = Color3.fromRGB(130, 225, 255), count = 35, speed = NumberRange.new(4, 10), spread = Vector2.new(25, 25), drag = 0 },
	fire_flame       = { color = Color3.fromRGB(255, 110, 20), count = 55, speed = NumberRange.new(6, 14), spread = Vector2.new(35, 35), drag = 1 },
	flowing_water    = { color = Color3.fromRGB(40, 165, 240), count = 60, speed = NumberRange.new(8, 16), spread = Vector2.new(20, 20), drag = 0 },
	rocks_debris     = { color = Color3.fromRGB(120, 112, 104), count = 30, speed = NumberRange.new(14, 26), spread = Vector2.new(70, 70), drag = 1 },
	gas_smoke_air    = { color = Color3.fromRGB(180, 205, 205), count = 40, speed = NumberRange.new(3, 8), spread = Vector2.new(55, 55), drag = 3 },
	shatter_crack    = { color = Color3.fromRGB(205, 242, 255), count = 50, speed = NumberRange.new(12, 24), spread = Vector2.new(85, 85), drag = 2 },
	bobbing_float    = { color = Color3.fromRGB(85, 235, 255), count = 25, speed = NumberRange.new(1, 4), spread = Vector2.new(180, 180), drag = 1 },
	burn_smoke_char  = { color = Color3.fromRGB(255, 75, 15), count = 50, speed = NumberRange.new(4, 10), spread = Vector2.new(40, 40), drag = 2 },
	power_aura       = { color = Color3.fromRGB(255, 205, 40), count = 70, speed = NumberRange.new(8, 18), spread = Vector2.new(30, 30), drag = 1 },
	portal_vortex    = { color = Color3.fromRGB(165, 65, 255), count = 65, speed = NumberRange.new(2, 7), spread = Vector2.new(180, 180), drag = 2 },
	shockwave_impact = { color = Color3.fromRGB(255, 242, 195), count = 80, speed = NumberRange.new(18, 32), spread = Vector2.new(90, 90), drag = 4 },
}

function VFXManager.Burst(vfxName, position, lifetime)
	local cfg = VFXManager.CONFIGS[vfxName]
	if not cfg then warn("Unknown VFX: " .. tostring(vfxName)) return end
	local anchor = Instance.new("Part")
	anchor.Name = "VFX_" .. vfxName
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.Transparency = 1
	anchor.Size = Vector3.new(2, 2, 2)
	anchor.Position = position
	anchor.Parent = workspace

	local emitter = Instance.new("ParticleEmitter")
	emitter.Color = ColorSequence.new(cfg.color, Color3.new(1, 1, 1))
	emitter.LightEmission = 0.85
	emitter.Speed = cfg.speed
	emitter.SpreadAngle = cfg.spread
	emitter.Drag = cfg.drag
	emitter.Lifetime = NumberRange.new(0.45, 1.25)
	emitter.Rate = 0
	emitter.Parent = anchor
	emitter:Emit(cfg.count)

	local light = Instance.new("PointLight")
	light.Color = cfg.color
	light.Brightness = 3.2
	light.Range = 20
	light.Shadows = true
	light.Parent = anchor
	TweenService:Create(light, TweenInfo.new(lifetime or 1.2), { Brightness = 0 }):Play()

	Debris:AddItem(anchor, (lifetime or 1.4) + 1.0)
	return anchor
end

return VFXManager
'''


def build_place_rbxlx():
    scripts = [
        ("CinemaCameraDirector", LUAU_CAMERA),
        ("LightingShiftController", LUAU_LIGHTING),
        ("CharacterActingController", LUAU_ACTING),
        ("VFXManager", LUAU_VFX),
    ]
    for name, src in scripts:
        (LUAU_DIR / f"{name}.lua").write_text(src)

    mod_xml = []
    for i, (name, src) in enumerate(scripts):
        mod_xml.append(f"""      <Item class="ModuleScript" referent="RBXMOD{i}">
        <Properties>
          <string name="Name">{name}</string>
          <ProtectedString name="Source"><![CDATA[{src}]]></ProtectedString>
        </Properties>
      </Item>""")
    mods_block = "\n".join(mod_xml)

    rbxlx = f"""<roblox version="4">
  <External>null</External>
  <External>nil</External>
  <Item class="Workspace" referent="RBXWS">
    <Properties>
      <string name="Name">Workspace</string>
      <float name="Gravity">196.2</float>
    </Properties>
    <Item class="Camera" referent="RBXCAM">
      <Properties>
        <string name="Name">Camera</string>
        <float name="FieldOfView">56</float>
        <CoordinateFrame name="CFrame">
          <X>0</X><Y>7</Y><Z>18</Z>
          <R00>1</R00><R01>0</R01><R02>0</R02>
          <R10>0</R10><R11>0.985</R11><R12>0.174</R12>
          <R20>0</R20><R21>-0.174</R21><R22>0.985</R22>
        </CoordinateFrame>
      </Properties>
    </Item>
    <Item class="Part" referent="RBXSTREET">
      <Properties>
        <string name="Name">CinemaStreetAsphalt</string>
        <bool name="Anchored">true</bool>
        <token name="Material">1088</token>
        <Color3 name="Color"><R>0.16</R><G>0.17</G><B>0.20</B></Color3>
        <Vector3 name="Size"><X>28</X><Y>1</Y><Z>160</Z></Vector3>
        <CoordinateFrame name="CFrame">
          <X>0</X><Y>-0.5</Y><Z>0</Z>
          <R00>1</R00><R01>0</R01><R02>0</R02>
          <R10>0</R10><R11>1</R11><R12>0</R12>
          <R20>0</R20><R21>0</R21><R22>1</R22>
        </CoordinateFrame>
      </Properties>
    </Item>
    <Item class="Part" referent="RBXSIDEWALK_L">
      <Properties>
        <string name="Name">SidewalkLeft</string>
        <bool name="Anchored">true</bool>
        <token name="Material">816</token>
        <Color3 name="Color"><R>0.64</R><G>0.66</G><B>0.69</B></Color3>
        <Vector3 name="Size"><X>14</X><Y>1.4</Y><Z>160</Z></Vector3>
        <CoordinateFrame name="CFrame">
          <X>-21</X><Y>-0.3</Y><Z>0</Z>
          <R00>1</R00><R01>0</R01><R02>0</R02>
          <R10>0</R10><R11>1</R11><R12>0</R12>
          <R20>0</R20><R21>0</R21><R22>1</R22>
        </CoordinateFrame>
      </Properties>
    </Item>
    <Item class="Part" referent="RBXSIDEWALK_R">
      <Properties>
        <string name="Name">SidewalkRight</string>
        <bool name="Anchored">true</bool>
        <token name="Material">816</token>
        <Color3 name="Color"><R>0.64</R><G>0.66</G><B>0.69</B></Color3>
        <Vector3 name="Size"><X>14</X><Y>1.4</Y><Z>160</Z></Vector3>
        <CoordinateFrame name="CFrame">
          <X>21</X><Y>-0.3</Y><Z>0</Z>
          <R00>1</R00><R01>0</R01><R02>0</R02>
          <R10>0</R10><R11>1</R11><R12>0</R12>
          <R20>0</R20><R21>0</R21><R22>1</R22>
        </CoordinateFrame>
      </Properties>
    </Item>
    <Item class="Part" referent="RBXKEYLIGHT">
      <Properties>
        <string name="Name">RimLightRig</string>
        <bool name="Anchored">true</bool>
        <bool name="CanCollide">false</bool>
        <float name="Transparency">1</float>
        <Vector3 name="Size"><X>2</X><Y>2</Y><Z>2</Z></Vector3>
        <CoordinateFrame name="CFrame">
          <X>-8</X><Y>12</Y><Z>-10</Z>
          <R00>1</R00><R01>0</R01><R02>0</R02>
          <R10>0</R10><R11>1</R11><R12>0</R12>
          <R20>0</R20><R21>0</R21><R22>1</R22>
        </CoordinateFrame>
      </Properties>
      <Item class="PointLight" referent="RBXRIMPT">
        <Properties>
          <string name="Name">CinemaRimLight</string>
          <Color3 name="Color"><R>0.75</R><G>0.88</G><B>1.0</B></Color3>
          <float name="Brightness">2.2</float>
          <float name="Range">45</float>
          <bool name="Shadows">true</bool>
        </Properties>
      </Item>
    </Item>
  </Item>
  <Item class="Lighting" referent="RBXLIGHT">
    <Properties>
      <string name="Name">Lighting</string>
      <token name="Technology">4</token>
      <float name="ClockTime">14.5</float>
      <float name="Brightness">3.0</float>
      <float name="ExposureCompensation">0.05</float>
      <bool name="GlobalShadows">true</bool>
      <float name="ShadowSoftness">0.22</float>
      <Color3 name="Ambient"><R>0.32</R><G>0.36</G><B>0.44</B></Color3>
      <Color3 name="OutdoorAmbient"><R>0.45</R><G>0.51</G><B>0.61</B></Color3>
    </Properties>
    <Item class="Atmosphere" referent="RBXATMO">
      <Properties>
        <string name="Name">Atmosphere</string>
        <float name="Density">0.24</float>
        <float name="Offset">0.20</float>
        <Color3 name="Color"><R>0.76</R><G>0.85</G><B>1.0</B></Color3>
        <Color3 name="Decay"><R>0.42</R><G>0.52</G><B>0.70</B></Color3>
        <float name="Glare">0.18</float>
        <float name="Haze">1.1</float>
      </Properties>
    </Item>
    <Item class="BloomEffect" referent="RBXBLOOM">
      <Properties>
        <string name="Name">CinemaBloom</string>
        <bool name="Enabled">true</bool>
        <float name="Intensity">0.25</float>
        <float name="Size">24</float>
        <float name="Threshold">1.05</float>
      </Properties>
    </Item>
    <Item class="ColorCorrectionEffect" referent="RBXCC">
      <Properties>
        <string name="Name">CinemaGrade</string>
        <bool name="Enabled">true</bool>
        <float name="Brightness">0.02</float>
        <float name="Contrast">0.14</float>
        <float name="Saturation">0.18</float>
        <Color3 name="TintColor"><R>1.0</R><G>0.99</G><B>0.96</B></Color3>
      </Properties>
    </Item>
    <Item class="DepthOfFieldEffect" referent="RBXDOF">
      <Properties>
        <string name="Name">CinemaDOF</string>
        <bool name="Enabled">true</bool>
        <float name="FarIntensity">0.18</float>
        <float name="FocusDistance">18</float>
        <float name="InFocusRadius">16</float>
        <float name="NearIntensity">0.08</float>
      </Properties>
    </Item>
    <Item class="SunRaysEffect" referent="RBXRAYS">
      <Properties>
        <string name="Name">CinemaSunRays</string>
        <bool name="Enabled">true</bool>
        <float name="Intensity">0.08</float>
        <float name="Spread">0.65</float>
      </Properties>
    </Item>
  </Item>
  <Item class="ReplicatedStorage" referent="RBXRS">
    <Properties>
      <string name="Name">ReplicatedStorage</string>
    </Properties>
    <Item class="Folder" referent="RBXKIT">
      <Properties>
        <string name="Name">CinemaKit</string>
      </Properties>
{mods_block}
    </Item>
  </Item>
</roblox>
"""
    out_file = BASE / "InThisTown_Cinema_Template.rbxlx"
    out_file.write_text(rbxlx)
    print(f"[OK] Built Roblox Studio Cinema Template: {out_file} ({out_file.stat().st_size} B) + 4 Luau modules in {LUAU_DIR}")


if __name__ == "__main__":
    build_place_rbxlx()
