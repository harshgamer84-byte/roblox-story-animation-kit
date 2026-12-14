-- CinemaCameraDirector.lua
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
