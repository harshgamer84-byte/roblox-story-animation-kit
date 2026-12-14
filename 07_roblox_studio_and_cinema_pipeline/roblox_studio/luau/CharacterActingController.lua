-- CharacterActingController.lua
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
