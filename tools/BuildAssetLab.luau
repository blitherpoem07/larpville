--!strict
-- BuildAssetLab: builds the LARPVILLE Asset Lab, a separate place for designing and reviewing ONE vehicle
-- at a time before it may enter the main game. Never run it in the main LARPVILLE place.
-- Run in Edit mode with clone-before-require; pass the lab script sources (lab/*.luau) as a table:
--   require(clone)({ LabLighting = src, LabViews = src, LabCamera = src })
-- It archives the template's Baseplate/SpawnLocation into ServerStorage.Lab_Archive and rebuilds
-- workspace.AssetLab from scratch on every run.
--
-- Layout (front of every vehicle = -Z):
--   Studio   closed grey room at the origin, ceiling softboxes, 36-stud photo platform
--   Outdoor  concrete pad at z = 200 under the Beverly Hills sun
--   Cameras  seven fixed review cameras per pad (LabViews)
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local StarterPlayer = game:GetService("StarterPlayer")

local function part(parent: Instance, name: string, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material?)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local function folder(parent: Instance, name: string): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function model(parent: Instance, name: string): Model
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = parent
	return m
end

local function script(className: string, parent: Instance, name: string, source: string)
	local old = parent:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local s = Instance.new(className) :: any
	s.Name = name
	s.Source = source
	s.Parent = parent
	return s
end

local WALL = Color3.fromRGB(118, 118, 122)
local FLOOR = Color3.fromRGB(92, 92, 96)

local function buildStudio(root: Instance)
	local studio = model(root, "Studio")
	local W, H, T = 110, 40, 2 -- inner width/depth, height, wall thickness
	part(studio, "Floor", Vector3.new(W + 2 * T, 1, W + 2 * T), CFrame.new(0, -0.45, 0), FLOOR)
	part(
		studio,
		"Ceiling",
		Vector3.new(W + 2 * T, T, W + 2 * T),
		CFrame.new(0, H + T / 2, 0),
		Color3.fromRGB(38, 38, 42)
	)
	part(studio, "WallNorth", Vector3.new(W + 2 * T, H, T), CFrame.new(0, H / 2, -(W + T) / 2), WALL)
	part(studio, "WallWest", Vector3.new(T, H, W), CFrame.new(-(W + T) / 2, H / 2, 0), WALL)
	part(studio, "WallEast", Vector3.new(T, H, W), CFrame.new((W + T) / 2, H / 2, 0), WALL)
	-- south wall with a 24 x 18 doorway toward the outdoor pad
	local door, doorH, z = 24, 18, (W + T) / 2
	local side = (W + 2 * T - door) / 2
	part(studio, "WallSouthL", Vector3.new(side, H, T), CFrame.new(-(door + side) / 2, H / 2, z), WALL)
	part(studio, "WallSouthR", Vector3.new(side, H, T), CFrame.new((door + side) / 2, H / 2, z), WALL)
	part(studio, "WallSouthTop", Vector3.new(door, H - doorH, T), CFrame.new(0, doorH + (H - doorH) / 2, z), WALL)

	-- photo platform: low dark disc with a champagne edge
	local disc = CFrame.Angles(0, 0, math.rad(90))
	part(
		studio,
		"PlatformEdge",
		Vector3.new(0.5, 36.6, 36.6),
		CFrame.new(0, 0.3, 0) * disc,
		Color3.fromRGB(176, 160, 128),
		Enum.Material.Metal
	).Shape =
		Enum.PartType.Cylinder
	part(studio, "Platform", Vector3.new(1.2, 36, 36), CFrame.new(0, 0.65, 0) * disc, Color3.fromRGB(52, 52, 56)).Shape =
		Enum.PartType.Cylinder

	-- softboxes: 3 x 3 on the ceiling, plus a tall strip on each side wall for paint highlights
	local lights = folder(studio, "Lights")
	for i = -1, 1 do
		for j = -1, 1 do
			local box = part(
				lights,
				"Softbox",
				Vector3.new(16, 0.4, 16),
				CFrame.new(i * 30, H - 0.4, j * 30),
				Color3.new(1, 1, 1)
			)
			box.Material = Enum.Material.Neon
			local l = Instance.new("SurfaceLight")
			l.Face, l.Brightness, l.Range, l.Angle = Enum.NormalId.Bottom, 0.45, 48, 120
			l.Color = Color3.fromRGB(255, 252, 246)
			l.Parent = box
		end
	end
	for _, x in { -1, 1 } do
		local strip = part(
			lights,
			"StripLight",
			Vector3.new(0.4, 26, 6),
			CFrame.new(x * (W / 2 - 0.3), 15, 0),
			Color3.new(1, 1, 1),
			Enum.Material.Neon
		)
		local l = Instance.new("SurfaceLight")
		l.Face, l.Brightness, l.Range, l.Angle =
			if x < 0 then Enum.NormalId.Right else Enum.NormalId.Left, 0.35, 60, 110
		l.Parent = strip
	end

	-- scale pole beside the platform: five 1-stud bands
	local pole = model(studio, "ScalePole")
	for k = 0, 4 do
		part(
			pole,
			"Band" .. (k + 1),
			Vector3.new(0.3, 1, 0.3),
			CFrame.new(21, k + 0.5, -10),
			if k % 2 == 0 then Color3.fromRGB(20, 20, 22) else Color3.fromRGB(235, 235, 235)
		)
	end
	return studio
end

local function buildOutdoor(root: Instance)
	local outdoor = model(root, "Outdoor")
	part(
		outdoor,
		"Pad",
		Vector3.new(60, 0.3, 60),
		CFrame.new(0, 0, 200),
		Color3.fromRGB(176, 170, 160),
		Enum.Material.Concrete
	)
	part(
		outdoor,
		"StuccoWall",
		Vector3.new(2, 9, 60),
		CFrame.new(31, 4.5, 200),
		Color3.fromRGB(222, 204, 178),
		Enum.Material.Plaster
	)
	part(
		outdoor,
		"Hedge",
		Vector3.new(4, 4, 60),
		CFrame.new(28, 2, 200),
		Color3.fromRGB(62, 86, 44),
		Enum.Material.Grass
	)
	return outdoor
end

-- Where a vehicle under review goes, plus a grey stand-in so lighting and cameras can be judged empty.
local function subjectSlot(pad: Instance, floorY: number, at: Vector3)
	local slot = folder(pad, "Subject")
	local proxy = model(slot, "ScaleProxy_DeleteWhenCarPlaced")
	part(
		proxy,
		"Body",
		Vector3.new(6.6, 4.2, 15),
		CFrame.new(at + Vector3.new(0, floorY + 2.1, 0)),
		Color3.fromRGB(128, 128, 132)
	)
	-- orange nose block marks the front (-Z)
	part(
		proxy,
		"FrontMarker",
		Vector3.new(6.6, 1, 0.6),
		CFrame.new(at + Vector3.new(0, floorY + 1.2, -7.8)),
		Color3.fromRGB(232, 120, 40)
	)
	return proxy
end

local function buildCameras(root: Instance, LabViews: any, pads: { [string]: Model })
	local cams = folder(root, "Cameras")
	for padName, proxy in pads do
		local cf, size = proxy:GetBoundingBox()
		for _, view in LabViews.Order do
			local c = part(
				cams,
				padName .. "_" .. view,
				Vector3.new(1, 1, 1.4),
				LabViews.cframe(view, cf, size, 70),
				Color3.new(1, 0, 0)
			)
			c.Transparency, c.CanCollide, c.CanQuery, c.CanTouch, c.CastShadow = 1, false, false, false, false
			c.Locked = true
		end
	end
end

return function(sources: { [string]: string })
	assert(game.PlaceId ~= 134364109757759, "BuildAssetLab must never run in the main LARPVILLE place")
	for _, name in { "LabLighting", "LabViews", "LabCamera" } do
		assert(type(sources[name]) == "string", "missing source: " .. name)
	end

	local archive = ServerStorage:FindFirstChild("Lab_Archive") or folder(ServerStorage, "Lab_Archive")
	for _, name in { "Baseplate", "SpawnLocation" } do
		local stock = workspace:FindFirstChild(name)
		if stock and not stock:GetAttribute("Lab") then
			stock.Parent = archive
		end
	end
	local old = workspace:FindFirstChild("AssetLab")
	if old then
		old:Destroy()
	end
	local oldSpawn = workspace:FindFirstChild("LabSpawn")
	if oldSpawn then
		oldSpawn:Destroy()
	end

	local root = folder(workspace, "AssetLab")
	part(
		root,
		"Ground",
		Vector3.new(1200, 2, 1200),
		CFrame.new(0, -1.05, 0),
		Color3.fromRGB(128, 130, 84),
		Enum.Material.Grass
	)
	local studio = buildStudio(root)
	local outdoor = buildOutdoor(root)
	local pads = {
		Studio = subjectSlot(studio, 1.25, Vector3.zero),
		Outdoor = subjectSlot(outdoor, 0.15, Vector3.new(0, 0, 200)),
	}

	local spawn = Instance.new("SpawnLocation")
	spawn.Name, spawn.Anchored, spawn.Size = "LabSpawn", true, Vector3.new(6, 0.4, 6)
	spawn.CFrame = CFrame.new(0, 0.2, 110)
	spawn.Color, spawn.Material = Color3.fromRGB(176, 170, 160), Enum.Material.Concrete
	spawn:SetAttribute("Lab", true)
	local decal = spawn:FindFirstChildOfClass("Decal")
	if decal then
		decal:Destroy()
	end
	spawn.Parent = workspace

	local lighting = script("ModuleScript", ReplicatedStorage, "LabLighting", sources.LabLighting)
	local views = script("ModuleScript", ReplicatedStorage, "LabViews", sources.LabViews)
	script("LocalScript", StarterPlayer:WaitForChild("StarterPlayerScripts"), "LabCamera", sources.LabCamera)

	-- clone-before-require: a freshly edited module's require cache would be stale on a rerun
	buildCameras(root, require(views:Clone()) :: any, pads);
	(require(lighting:Clone()) :: any).apply("Studio")
	return "AssetLab built"
end
