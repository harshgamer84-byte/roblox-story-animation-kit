-- LightingShiftController.lua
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
