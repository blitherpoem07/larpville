--!strict
-- LabCamera: review cameras for the vehicle on the active pad (Asset Lab only).
--   1-7  fixed views (LabViews.Order: front, rear, left, right, top, front 3/4, rear 3/4)
--   O    orbit: hold right mouse to turn, wheel to zoom, Q/E to turn without a mouse
--   0    back to the player camera
--   L    lighting preset (Studio / Outdoor); this client only
--   P    move the subject's view between the Studio platform and the Outdoor pad
-- The subject is the first Model under AssetLab.<Studio|Outdoor>.Subject.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local LabLighting = require(ReplicatedStorage:WaitForChild("LabLighting"))
local LabViews = require(ReplicatedStorage:WaitForChild("LabViews"))

local camera = workspace.CurrentCamera
local lab = workspace:WaitForChild("AssetLab")
local pad = "Studio"
local orbiting = false
local yaw, pitch, zoom = math.rad(-135), math.rad(18), 1

local function subject(): (CFrame, Vector3)
	local slot = lab:FindFirstChild(pad) and lab[pad]:FindFirstChild("Subject")
	local model = slot and slot:FindFirstChildWhichIsA("Model")
	if model then
		return model:GetBoundingBox()
	end
	local marker = slot and slot:FindFirstChildWhichIsA("BasePart")
	if marker then
		return marker.CFrame, Vector3.new(7, 5, 16)
	end
	return CFrame.new(), Vector3.new(7, 5, 16)
end

local function fixed(name: string)
	orbiting = false
	camera.CameraType = Enum.CameraType.Scriptable
	local cf, size = subject()
	camera.CFrame = LabViews.cframe(name, cf, size, camera.FieldOfView)
end

RunService.RenderStepped:Connect(function(dt)
	if not orbiting then
		return
	end
	if UserInputService:IsKeyDown(Enum.KeyCode.Q) then
		yaw -= dt * 1.2
	elseif UserInputService:IsKeyDown(Enum.KeyCode.E) then
		yaw += dt * 1.2
	end
	local cf, size = subject()
	local dist = LabViews.distance(size, camera.FieldOfView) * zoom
	local offset = CFrame.Angles(0, yaw, 0) * CFrame.Angles(-pitch, 0, 0) * Vector3.new(0, 0, dist)
	camera.CFrame = CFrame.lookAt(cf.Position + offset, cf.Position)
end)

UserInputService.InputChanged:Connect(function(input)
	if not orbiting then
		return
	end
	if
		input.UserInputType == Enum.UserInputType.MouseMovement
		and UserInputService:IsMouseButtonPressed(Enum.UserInputType.MouseButton2)
	then
		yaw -= input.Delta.X * 0.008
		pitch = math.clamp(pitch + input.Delta.Y * 0.008, math.rad(-5), math.rad(85))
	elseif input.UserInputType == Enum.UserInputType.MouseWheel then
		zoom = math.clamp(zoom - input.Position.Z * 0.08, 0.35, 2.5)
	end
end)

UserInputService.InputBegan:Connect(function(input, processed)
	if processed then
		return
	end
	local key = input.KeyCode
	local n = key.Value - Enum.KeyCode.Zero.Value
	if n >= 1 and n <= #LabViews.Order then
		fixed(LabViews.Order[n])
	elseif key == Enum.KeyCode.O then
		orbiting = true
		camera.CameraType = Enum.CameraType.Scriptable
	elseif key == Enum.KeyCode.Zero then
		orbiting = false
		camera.CameraType = Enum.CameraType.Custom
	elseif key == Enum.KeyCode.L then
		local now = game:GetService("Lighting"):GetAttribute("LabPreset")
		LabLighting.apply(if now == "Studio" then "Outdoor" else "Studio")
	elseif key == Enum.KeyCode.P then
		pad = if pad == "Studio" then "Outdoor" else "Studio"
		LabLighting.apply(pad)
	end
end)
