-- VFXManager.lua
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
