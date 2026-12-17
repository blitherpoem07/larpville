--!strict
-- Map generator for the Beverly Hills starting world. Edit-mode tool, not runtime code.
-- Run from the Studio command bar (or MCP execute_luau, Edit):
--   require(game.ServerStorage.MB_Tools.BuildBeverlyHills)({ rebuild = true })
-- Builds Workspace.BeverlyHills district by district (small subtrees, yielding between),
-- archives the default Baseplate/SpawnLocation into ServerStorage.MB_Archive, and sets Lighting.
-- After it runs, Studio owns the map: hand edits are fine; rerunning with rebuild = true replaces it.
--
-- Layout (Y up, north = -Z). Walk speed 16 studs/s.
--   Rodeo Drive: road x -18..18, z 220..-215   Wilshire Blvd: road z -18..18, x -260..260
--   SW: The Palms Residences (spawn)  SE: Apex Motors   NW: Kazu + valet, Velvet   NE: Horologe, Maison Noir
--   North end: Fountain Plaza (hero)  Beyond: ramp to Mansion Hill (terrace top y = 24) + The Overlook
local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local ServerStorage = game:GetService("ServerStorage")

local C = {
	Grass = Color3.fromRGB(96, 138, 70),
	Asphalt = Color3.fromRGB(38, 38, 42),
	Sidewalk = Color3.fromRGB(196, 192, 184),
	Curb = Color3.fromRGB(150, 148, 142),
	Stucco = Color3.fromRGB(236, 226, 206),
	StuccoWarm = Color3.fromRGB(226, 205, 178),
	White = Color3.fromRGB(244, 243, 240),
	Charcoal = Color3.fromRGB(28, 28, 32),
	Black = Color3.fromRGB(12, 12, 14),
	Gold = Color3.fromRGB(212, 175, 95),
	Silver = Color3.fromRGB(190, 192, 198),
	Glass = Color3.fromRGB(120, 150, 168),
	GlassDark = Color3.fromRGB(40, 48, 56),
	Wood = Color3.fromRGB(92, 64, 44),
	Trunk = Color3.fromRGB(124, 98, 70),
	Frond = Color3.fromRGB(64, 120, 58),
	Hedge = Color3.fromRGB(52, 92, 48),
	Water = Color3.fromRGB(86, 170, 210),
	Marking = Color3.fromRGB(235, 235, 230),
	Yellow = Color3.fromRGB(230, 190, 70),
	Neon = Color3.fromRGB(170, 90, 255),
	Red = Color3.fromRGB(150, 20, 30),
	Warm = Color3.fromRGB(255, 214, 150),
}

local SIGN_FONT = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.ExtraBold)

type Props = { [string]: any }

local function part(
	parent: Instance,
	name: string,
	size: Vector3,
	cf: CFrame,
	color: Color3,
	material: Enum.Material?,
	extra: Props?
): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for k, v in extra or {} do
		(p :: any)[k] = v
	end
	p.Parent = parent
	return p
end

local function wedge(
	parent: Instance,
	name: string,
	size: Vector3,
	cf: CFrame,
	color: Color3,
	material: Enum.Material?
): WedgePart
	local w = Instance.new("WedgePart")
	w.Name = name
	w.Anchored = true
	w.Size = size
	w.CFrame = cf
	w.Color = color
	w.Material = material or Enum.Material.SmoothPlastic
	w.Parent = parent
	return w
end

local function cylinder(
	parent: Instance,
	name: string,
	length: number,
	diameter: number,
	cf: CFrame,
	color: Color3,
	material: Enum.Material?
): Part
	local p = part(parent, name, Vector3.new(length, diameter, diameter), cf, color, material)
	p.Shape = Enum.PartType.Cylinder
	return p
end

local function folder(parent: Instance, name: string): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function model(parent: Instance?, name: string): Model
	local m = Instance.new("Model")
	m.Name = name
	if parent then
		m.Parent = parent
	end
	return m
end

-- Sign text on one face of a part. Fixed game text: no filtering needed.
local function sign(
	target: BasePart,
	face: Enum.NormalId,
	text: string,
	textColor: Color3,
	bg: Color3?,
	pixelsPerStud: number?
)
	local gui = Instance.new("SurfaceGui")
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = pixelsPerStud or 40
	gui.LightInfluence = 0.2
	gui.Parent = target
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundColor3 = bg or Color3.new()
	label.BackgroundTransparency = if bg then 0 else 1
	label.Text = text
	label.TextColor3 = textColor
	label.FontFace = SIGN_FONT
	label.TextScaled = true
	label.Parent = gui
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0.06, 0)
	pad.PaddingRight = UDim.new(0.06, 0)
	pad.PaddingTop = UDim.new(0.12, 0)
	pad.PaddingBottom = UDim.new(0.12, 0)
	pad.Parent = label
end

local function light(target: BasePart, color: Color3, range: number, brightness: number)
	local l = Instance.new("PointLight")
	l.Color = color
	l.Range = range
	l.Brightness = brightness
	l.Shadows = false
	l.Parent = target
end

-- Zone for LocationService: invisible, non-colliding, tagged, LocationId attribute.
local function zone(parent: Instance, locationId: string, size: Vector3, cf: CFrame)
	local z = part(parent, "Zone_" .. locationId, size, cf, Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, {
		Transparency = 1,
		CanCollide = false,
		CanQuery = false,
		CanTouch = false,
		CastShadow = false,
	})
	z:SetAttribute("LocationId", locationId)
	CollectionService:AddTag(z, "MB_Zone")
end

-- Props ---------------------------------------------------------------------

local function palm(parent: Instance, base: Vector3, height: number, lean: number)
	local m = model(parent, "Palm")
	local segments = 5
	local top = base
	for i = 1, segments do
		local y0 = (i - 1) / segments * height
		local y1 = i / segments * height
		local x0 = lean * (y0 / height) ^ 2
		local x1 = lean * (y1 / height) ^ 2
		local a = base + Vector3.new(x0, y0, 0)
		local b = base + Vector3.new(x1, y1, 0)
		local mid = (a + b) / 2
		local len = (b - a).Magnitude
		local diameter = 1.6 - i * 0.12
		cylinder(
			m,
			"Trunk",
			len + 0.2,
			diameter,
			CFrame.lookAt(mid, b) * CFrame.Angles(0, math.rad(90), 0),
			C.Trunk,
			Enum.Material.Wood
		)
		top = b
	end
	for f = 0, 6 do
		local yaw = math.rad(f * (360 / 7) + 10)
		local frond = part(
			m,
			"Frond",
			Vector3.new(0.4, 0.3, 9),
			CFrame.new(top) * CFrame.Angles(0, yaw, 0) * CFrame.Angles(math.rad(-22), 0, 0) * CFrame.new(0, 0, -4.2),
			C.Frond,
			Enum.Material.Grass
		)
		frond.Size = Vector3.new(2.2, 0.25, 9)
	end
	return m
end

local function lamp(parent: Instance, base: Vector3, facing: number)
	local m = model(parent, "StreetLamp")
	cylinder(
		m,
		"Pole",
		14,
		0.5,
		CFrame.new(base + Vector3.new(0, 7, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		C.Black,
		Enum.Material.Metal
	)
	local arm = part(
		m,
		"Arm",
		Vector3.new(0.4, 0.4, 3),
		CFrame.new(base + Vector3.new(0, 14, 0)) * CFrame.Angles(0, facing, 0) * CFrame.new(0, 0, -1.4),
		C.Black,
		Enum.Material.Metal
	)
	local head =
		part(m, "Head", Vector3.new(1.2, 0.5, 1.6), arm.CFrame * CFrame.new(0, -0.3, -1.4), C.Warm, Enum.Material.Neon)
	light(head, C.Warm, 22, 1.4)
end

local function hedge(parent: Instance, size: Vector3, cf: CFrame)
	part(parent, "Hedge", size, cf, C.Hedge, Enum.Material.Grass)
end

local function planter(parent: Instance, pos: Vector3)
	local m = model(parent, "Planter")
	part(m, "Box", Vector3.new(4, 2, 4), CFrame.new(pos + Vector3.new(0, 1, 0)), C.Charcoal, Enum.Material.Concrete)
	part(
		m,
		"Shrub",
		Vector3.new(3.4, 2, 3.4),
		CFrame.new(pos + Vector3.new(0, 2.6, 0)),
		C.Hedge,
		Enum.Material.Grass,
		{ Shape = Enum.PartType.Ball }
	)
end

-- Low-poly luxury car (decor). style: "Sedan" (two-tone, chrome grille), "Supercar", "SUV".
local function car(parent: Instance, name: string, cf: CFrame, bodyColor: Color3, style: string, topColor: Color3?)
	local m = model(parent, name)
	local length = if style == "Supercar" then 13 elseif style == "SUV" then 14 else 15
	local width = if style == "SUV" then 6.6 else 6.2
	local bodyH = if style == "Supercar" then 1.6 elseif style == "SUV" then 2.8 else 2.2
	local lift = if style == "SUV" then 1.6 else 1.1
	local body = part(
		m,
		"Body",
		Vector3.new(width, bodyH, length),
		cf * CFrame.new(0, lift + bodyH / 2, 0),
		bodyColor,
		Enum.Material.SmoothPlastic,
		{ Reflectance = 0.08 }
	)
	local cabinH = if style == "Supercar" then 1.3 elseif style == "SUV" then 2.4 else 1.9
	local cabinL = if style == "Supercar" then 5.5 elseif style == "SUV" then 8.5 else 7.5
	local cabinZ = if style == "Supercar" then 0.8 else 0.6
	part(
		m,
		"Cabin",
		Vector3.new(width - 0.8, cabinH, cabinL),
		cf * CFrame.new(0, lift + bodyH + cabinH / 2, cabinZ),
		topColor or C.GlassDark,
		Enum.Material.Glass,
		{ Transparency = 0.1, Reflectance = 0.2 }
	)
	if style == "Sedan" then
		part(
			m,
			"Grille",
			Vector3.new(2.4, 1.3, 0.2),
			cf * CFrame.new(0, lift + bodyH / 2, -length / 2 - 0.05),
			C.Silver,
			Enum.Material.Metal,
			{ Reflectance = 0.4 }
		)
		part(
			m,
			"Hood Ornament",
			Vector3.new(0.2, 0.5, 0.2),
			cf * CFrame.new(0, lift + bodyH + 0.25, -length / 2 + 0.8),
			C.Silver,
			Enum.Material.Metal
		)
	end
	for _, side in { -1, 1 } do
		part(
			m,
			"Headlight",
			Vector3.new(1.2, 0.4, 0.2),
			cf * CFrame.new(side * (width / 2 - 1), lift + bodyH * 0.65, -length / 2 - 0.05),
			C.White,
			Enum.Material.Neon
		)
		part(
			m,
			"Taillight",
			Vector3.new(1.4, 0.35, 0.2),
			cf * CFrame.new(side * (width / 2 - 1), lift + bodyH * 0.65, length / 2 + 0.05),
			C.Red,
			Enum.Material.Neon
		)
		for _, axle in { -1, 1 } do
			local wheelZ = axle * (length / 2 - 2.6)
			cylinder(
				m,
				"Wheel",
				0.9,
				2.4,
				cf * CFrame.new(side * (width / 2 - 0.3), 1.2, wheelZ),
				C.Black,
				Enum.Material.Rubber
			)
			cylinder(
				m,
				"Rim",
				0.95,
				1.4,
				cf * CFrame.new(side * (width / 2 - 0.3), 1.2, wheelZ),
				C.Silver,
				Enum.Material.Metal
			)
		end
	end
	m.PrimaryPart = body
	return m
end

-- Storefront: solid mass with a glass front facing `front` (unit vector on X), awning, sign band.
-- origin = centre of the ground footprint. width along Z, depth along X.
local function storefront(
	parent: Instance,
	name: string,
	signText: string,
	origin: Vector3,
	width: number,
	depth: number,
	height: number,
	facing: number,
	wallColor: Color3,
	trimColor: Color3,
	signColor: Color3,
	wallMaterial: Enum.Material?
)
	local m = model(parent, name)
	-- facing: +1 front faces +X, -1 front faces -X
	local frontX = origin.X + facing * depth / 2
	part(
		m,
		"Mass",
		Vector3.new(depth, height, width),
		CFrame.new(origin + Vector3.new(0, height / 2, 0)),
		wallColor,
		wallMaterial or Enum.Material.Concrete
	)
	part(
		m,
		"Storefront",
		Vector3.new(0.4, height * 0.45, width * 0.72),
		CFrame.new(frontX + facing * 0.15, height * 0.25, origin.Z),
		C.Glass,
		Enum.Material.Glass,
		{ Transparency = 0.25, Reflectance = 0.15 }
	)
	part(
		m,
		"Door",
		Vector3.new(0.5, 8, 6),
		CFrame.new(frontX + facing * 0.2, 4, origin.Z),
		C.GlassDark,
		Enum.Material.Glass,
		{ Transparency = 0.15 }
	)
	local signBand = part(
		m,
		"SignBand",
		Vector3.new(0.6, 3.2, width * 0.8),
		CFrame.new(frontX + facing * 0.35, height * 0.62, origin.Z),
		trimColor,
		Enum.Material.SmoothPlastic
	)
	sign(signBand, if facing > 0 then Enum.NormalId.Right else Enum.NormalId.Left, signText, signColor)
	part(
		m,
		"Awning",
		Vector3.new(4, 0.4, width * 0.78),
		CFrame.new(frontX + facing * 2, height * 0.5, origin.Z),
		trimColor,
		Enum.Material.Fabric
	)
	part(
		m,
		"Cornice",
		Vector3.new(depth + 1, 0.8, width + 1),
		CFrame.new(origin + Vector3.new(0, height + 0.4, 0)),
		trimColor,
		Enum.Material.SmoothPlastic
	)
	local inside = part(
		m,
		"WindowGlow",
		Vector3.new(0.2, height * 0.4, width * 0.7),
		CFrame.new(frontX - facing * 0.3, height * 0.25, origin.Z),
		C.Warm,
		Enum.Material.Neon,
		{ Transparency = 0.55 }
	)
	light(inside, C.Warm, 18, 0.8)
	return m
end

-- Districts -------------------------------------------------------------------

local function buildGround(root: Instance)
	local m = model(nil, "Ground")
	part(m, "Grass", Vector3.new(620, 2, 760), CFrame.new(0, -1, -120), C.Grass, Enum.Material.Grass)
	-- Roads
	part(m, "RodeoDrive", Vector3.new(36, 0.2, 440), CFrame.new(0, 0.1, 2), C.Asphalt, Enum.Material.Asphalt)
	part(m, "WilshireBlvd", Vector3.new(520, 0.2, 36), CFrame.new(0, 0.11, 0), C.Asphalt, Enum.Material.Asphalt)
	-- Lane markings
	for z = 210, -205, -16 do
		if math.abs(z) > 24 then
			part(
				m,
				"LaneDash",
				Vector3.new(0.5, 0.05, 7),
				CFrame.new(0, 0.22, z),
				C.Yellow,
				Enum.Material.SmoothPlastic
			)
		end
	end
	for x = -250, 250, 16 do
		if math.abs(x) > 24 then
			part(
				m,
				"LaneDash",
				Vector3.new(7, 0.05, 0.5),
				CFrame.new(x, 0.23, 0),
				C.Yellow,
				Enum.Material.SmoothPlastic
			)
		end
	end
	for i = -3, 3 do -- crosswalks
		part(m, "Crosswalk", Vector3.new(2.2, 0.05, 6), CFrame.new(i * 4.5, 0.24, 22), C.Marking)
		part(m, "Crosswalk", Vector3.new(2.2, 0.05, 6), CFrame.new(i * 4.5, 0.24, -22), C.Marking)
		part(m, "Crosswalk", Vector3.new(6, 0.05, 2.2), CFrame.new(22, 0.24, i * 4.5), C.Marking)
		part(m, "Crosswalk", Vector3.new(6, 0.05, 2.2), CFrame.new(-22, 0.24, i * 4.5), C.Marking)
	end
	-- Sidewalks (curb height 0.6) on the four blocks along both streets
	for _, sx in { -1, 1 } do
		part(
			m,
			"SidewalkRodeoN",
			Vector3.new(12, 0.6, 197),
			CFrame.new(sx * 24, 0.3, -116.5),
			C.Sidewalk,
			Enum.Material.Concrete
		)
		part(
			m,
			"SidewalkRodeoS",
			Vector3.new(12, 0.6, 202),
			CFrame.new(sx * 24, 0.3, 119),
			C.Sidewalk,
			Enum.Material.Concrete
		)
		part(
			m,
			"SidewalkWilshireW",
			Vector3.new(230, 0.6, 12),
			CFrame.new(-145, 0.3, sx * 24),
			C.Sidewalk,
			Enum.Material.Concrete
		)
		part(
			m,
			"SidewalkWilshireE",
			Vector3.new(230, 0.6, 12),
			CFrame.new(145, 0.3, sx * 24),
			C.Sidewalk,
			Enum.Material.Concrete
		)
	end
	m.Parent = root
end

local function buildRodeoDressing(root: Instance)
	local m = model(nil, "RodeoDressing")
	for z = 200, -200, -30 do
		if math.abs(z) > 34 then
			for _, sx in { -1, 1 } do
				palm(m, Vector3.new(sx * 27, 0.6, z), 26 + (z % 7), sx * -1.5)
			end
		end
	end
	for z = 185, -190, -45 do
		if math.abs(z) > 34 then
			lamp(m, Vector3.new(-19.5, 0.6, z), math.rad(-90))
			lamp(m, Vector3.new(19.5, 0.6, z + 22), math.rad(90))
		end
	end
	-- Rodeo Drive street sign at the crossing
	local post =
		part(m, "RodeoSignPost", Vector3.new(0.4, 10, 0.4), CFrame.new(-21, 5.6, 21), C.Black, Enum.Material.Metal)
	local blade =
		part(m, "RodeoSign", Vector3.new(0.3, 1.4, 7), CFrame.new(-21, 10.2, 21 - 3.2), Color3.fromRGB(28, 70, 48))
	sign(blade, Enum.NormalId.Right, "RODEO DR", C.White)
	sign(blade, Enum.NormalId.Left, "RODEO DR", C.White)
	local blade2 =
		part(m, "WilshireSign", Vector3.new(7, 1.4, 0.3), CFrame.new(-21 + 3.2, 11.8, 21), Color3.fromRGB(28, 70, 48))
	sign(blade2, Enum.NormalId.Front, "WILSHIRE BLVD", C.White)
	sign(blade2, Enum.NormalId.Back, "WILSHIRE BLVD", C.White)
	post.Name = "StreetSignPost"
	m.Parent = root
end

local function buildApartments(root: Instance, zones: Instance, spawns: Instance)
	local m = model(nil, "ThePalmsResidences")
	local cx, cz, depth, width, floors = -60, 120, 44, 72, 3
	local floorH = 12
	local h = floors * floorH
	local frontX = cx + depth / 2 -- faces +X (Rodeo)
	-- Walls (hollow ground floor studio at the front centre, rest solid)
	part(
		m,
		"BackMass",
		Vector3.new(depth - 16, h, width),
		CFrame.new(cx - 8, h / 2, cz),
		C.StuccoWarm,
		Enum.Material.Plaster
	)
	part(
		m,
		"UpperFront",
		Vector3.new(16, h - floorH, width),
		CFrame.new(frontX - 8, floorH + (h - floorH) / 2, cz),
		C.StuccoWarm,
		Enum.Material.Plaster
	)
	part(
		m,
		"GroundLeft",
		Vector3.new(16, floorH, (width - 26) / 2),
		CFrame.new(frontX - 8, floorH / 2, cz - 13 - (width - 26) / 4),
		C.StuccoWarm,
		Enum.Material.Plaster
	)
	part(
		m,
		"GroundRight",
		Vector3.new(16, floorH, (width - 26) / 2),
		CFrame.new(frontX - 8, floorH / 2, cz + 13 + (width - 26) / 4),
		C.StuccoWarm,
		Enum.Material.Plaster
	)
	-- Studio unit 1B: room 14 x 11 x 24 open via a doorway on the street side
	local roomFloor = part(
		m,
		"Unit1B_Floor",
		Vector3.new(16, 0.4, 26),
		CFrame.new(frontX - 8, 0.2, cz),
		Color3.fromRGB(150, 120, 92),
		Enum.Material.WoodPlanks
	)
	roomFloor.Name = "Unit1B_Floor"
	part(
		m,
		"Unit1B_FrontWallL",
		Vector3.new(0.6, floorH, 9),
		CFrame.new(frontX - 0.3, floorH / 2, cz - 8.5),
		C.StuccoWarm,
		Enum.Material.Plaster
	)
	part(
		m,
		"Unit1B_FrontWallR",
		Vector3.new(0.6, floorH, 9),
		CFrame.new(frontX - 0.3, floorH / 2, cz + 8.5),
		C.StuccoWarm,
		Enum.Material.Plaster
	)
	part(
		m,
		"Unit1B_Lintel",
		Vector3.new(0.6, floorH - 8, 8),
		CFrame.new(frontX - 0.3, 8 + (floorH - 8) / 2, cz),
		C.StuccoWarm,
		Enum.Material.Plaster
	)
	-- Furniture: the "luxury lifestyle" before the flex
	part(m, "Mattress", Vector3.new(7, 1.2, 4.5), CFrame.new(frontX - 12, 0.9, cz - 9), C.White, Enum.Material.Fabric)
	part(
		m,
		"Couch",
		Vector3.new(3, 2.2, 7),
		CFrame.new(frontX - 13.5, 1.5, cz + 6),
		Color3.fromRGB(110, 90, 80),
		Enum.Material.Fabric
	)
	part(
		m,
		"MilkCrateTable",
		Vector3.new(2.2, 2.2, 2.2),
		CFrame.new(frontX - 9, 1.5, cz + 6),
		Color3.fromRGB(40, 90, 160),
		Enum.Material.Plastic
	)
	local mirror = part(
		m,
		"RingLightMirror",
		Vector3.new(0.3, 6, 3),
		CFrame.new(frontX - 15.6, 4, cz),
		C.Silver,
		Enum.Material.Glass,
		{ Reflectance = 0.6 }
	)
	local ring = part(
		m,
		"RingLight",
		Vector3.new(0.3, 3, 3),
		CFrame.new(frontX - 15.4, 8.5, cz),
		C.White,
		Enum.Material.Neon,
		{ Shape = Enum.PartType.Cylinder }
	)
	light(ring, C.White, 16, 1)
	mirror.Name = "RingLightMirror"
	-- Windows and balconies on upper floors
	for f = 1, floors - 1 do
		for i = -2, 2 do
			part(
				m,
				"Window",
				Vector3.new(0.3, 5, 7),
				CFrame.new(frontX + 0.1, f * floorH + 6, cz + i * 13),
				C.Glass,
				Enum.Material.Glass,
				{ Transparency = 0.3 }
			)
			part(m, "Balcony", Vector3.new(3, 0.5, 8), CFrame.new(frontX + 1.5, f * floorH + 3, cz + i * 13), C.White)
			part(
				m,
				"Rail",
				Vector3.new(0.3, 2.4, 8),
				CFrame.new(frontX + 2.9, f * floorH + 4.4, cz + i * 13),
				C.Black,
				Enum.Material.Metal
			)
		end
	end
	part(
		m,
		"Roof",
		Vector3.new(depth + 2, 1, width + 2),
		CFrame.new(cx, h + 0.5, cz),
		Color3.fromRGB(170, 90, 60),
		Enum.Material.Slate
	)
	local signBlock = part(m, "Sign", Vector3.new(0.8, 3, 26), CFrame.new(frontX + 0.5, h - 4, cz), C.White)
	sign(signBlock, Enum.NormalId.Right, "THE PALMS RESIDENCES", Color3.fromRGB(170, 90, 60))
	local unitSign = part(m, "UnitSign", Vector3.new(0.4, 1.2, 4), CFrame.new(frontX + 0.1, 9.5, cz - 8.5), C.Black)
	sign(unitSign, Enum.NormalId.Right, "UNIT 1B", C.Gold)
	-- Front walk + lawn
	part(m, "Walk", Vector3.new(12, 0.6, 10), CFrame.new(frontX + 6, 0.3, cz), C.Sidewalk, Enum.Material.Concrete)
	hedge(m, Vector3.new(4, 3, 26), CFrame.new(frontX + 4, 1.5, cz - 23))
	hedge(m, Vector3.new(4, 3, 26), CFrame.new(frontX + 4, 1.5, cz + 23))
	m.Parent = root

	zone(zones, "bh_starter_apartments", Vector3.new(depth + 14, 30, width + 6), CFrame.new(cx + 6, 15, cz))

	-- Spawn on the sidewalk in front, facing north up Rodeo toward the plaza.
	local spawnPos = Vector3.new(-25, 1.1, 150)
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "Spawn_Apartments"
	spawn.Anchored = true
	spawn.Size = Vector3.new(10, 1, 10)
	spawn.CFrame = CFrame.lookAt(spawnPos, spawnPos + Vector3.new(0, 0, -1))
	spawn.Transparency = 1
	spawn.CanCollide = false
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Parent = spawns
	CollectionService:AddTag(spawn, "MB_Spawn")
end

local function buildDealership(root: Instance, zones: Instance)
	local m = model(nil, "ApexMotors")
	local cx, cz, depth, width, h = 72, 110, 60, 84, 20
	local frontX = cx - depth / 2 -- faces -X (Rodeo)
	part(m, "Floor", Vector3.new(depth, 0.6, width), CFrame.new(cx, 0.3, cz), C.White, Enum.Material.Marble)
	part(
		m,
		"BackWall",
		Vector3.new(1, h, width),
		CFrame.new(cx + depth / 2 - 0.5, h / 2, cz),
		C.Charcoal,
		Enum.Material.Concrete
	)
	part(
		m,
		"SideWallN",
		Vector3.new(depth, h, 1),
		CFrame.new(cx, h / 2, cz - width / 2 + 0.5),
		C.Charcoal,
		Enum.Material.Concrete
	)
	part(
		m,
		"SideWallS",
		Vector3.new(depth, h, 1),
		CFrame.new(cx, h / 2, cz + width / 2 - 0.5),
		C.Charcoal,
		Enum.Material.Concrete
	)
	part(m, "Roof", Vector3.new(depth + 4, 1.2, width + 4), CFrame.new(cx - 2, h + 0.6, cz), C.Black)
	-- Glass front with a wide opening
	part(
		m,
		"GlassN",
		Vector3.new(0.4, h, width / 2 - 8),
		CFrame.new(frontX, h / 2, cz - (width / 4 + 4)),
		C.Glass,
		Enum.Material.Glass,
		{ Transparency = 0.6, Reflectance = 0.2 }
	)
	part(
		m,
		"GlassS",
		Vector3.new(0.4, h, width / 2 - 8),
		CFrame.new(frontX, h / 2, cz + (width / 4 + 4)),
		C.Glass,
		Enum.Material.Glass,
		{ Transparency = 0.6, Reflectance = 0.2 }
	)
	part(
		m,
		"GlassTop",
		Vector3.new(0.4, h - 10, 16),
		CFrame.new(frontX, 10 + (h - 10) / 2, cz),
		C.Glass,
		Enum.Material.Glass,
		{ Transparency = 0.6 }
	)
	local signBand = part(m, "Sign", Vector3.new(0.8, 3.5, 40), CFrame.new(frontX - 0.6, h - 1, cz), C.Black)
	sign(signBand, Enum.NormalId.Left, "APEX MOTORS", C.Gold)
	-- Display podiums with cars
	local displays = {
		{ "DisplaySupercar", Vector3.new(cx - 8, 0.6, cz - 24), Color3.fromRGB(230, 120, 20), "Supercar" },
		{ "DisplaySedan", Vector3.new(cx + 6, 0.6, cz), Color3.fromRGB(190, 192, 198), "Sedan" },
		{ "DisplaySUV", Vector3.new(cx - 8, 0.6, cz + 24), C.Black, "SUV" },
	}
	for _, d in displays do
		local podium = cylinder(
			m,
			"Podium",
			0.8,
			20,
			CFrame.new(d[2] + Vector3.new(0, 0.4, 0)) * CFrame.Angles(0, 0, math.rad(90)),
			C.White,
			Enum.Material.Marble
		)
		light(podium, C.White, 14, 0.8)
		car(
			m,
			d[1],
			CFrame.new(d[2] + Vector3.new(0, 0.8, 0)) * CFrame.Angles(0, math.rad(35), 0),
			d[3],
			d[4],
			if d[4] == "Sedan" then C.Black else nil
		)
	end
	-- Outdoor lot facing Wilshire
	part(
		m,
		"Lot",
		Vector3.new(60, 0.3, 40),
		CFrame.new(cx, 0.15, cz - width / 2 - 20),
		C.Asphalt,
		Enum.Material.Asphalt
	)
	for i = 0, 3 do
		car(
			m,
			"LotCar" .. i,
			CFrame.new(cx - 22 + i * 14, 0.3, cz - width / 2 - 20),
			({ C.White, C.Red, Color3.fromRGB(30, 60, 140), C.Silver })[i + 1],
			if i % 2 == 0 then "Supercar" else "Sedan"
		)
	end
	m.Parent = root
	zone(zones, "bh_car_dealership", Vector3.new(depth + 8, 30, width + 60), CFrame.new(cx, 15, cz - 26))
end

local function buildNorthEast(root: Instance, zones: Instance)
	local m = model(nil, "NorthEastShops")
	-- Horologe watch boutique: black marble + gold
	storefront(
		m,
		"Horologe",
		"HOROLOGE",
		Vector3.new(56, 0.6, -62),
		40,
		40,
		22,
		-1,
		C.Black,
		C.Gold,
		C.Black,
		Enum.Material.Marble
	)
	zone(zones, "bh_watch_boutique", Vector3.new(48, 30, 42), CFrame.new(52, 15, -62))
	-- Maison Noir: white minimal
	storefront(
		m,
		"MaisonNoir",
		"MAISON NOIR",
		Vector3.new(58, 0.6, -132),
		50,
		44,
		26,
		-1,
		C.White,
		C.Black,
		C.White,
		Enum.Material.Concrete
	)
	zone(zones, "bh_clothing_store", Vector3.new(52, 30, 52), CFrame.new(54, 15, -132))
	-- Filler: gallery + corner building
	storefront(
		m,
		"Gallery",
		"GALERIE",
		Vector3.new(54, 0.6, -186),
		36,
		36,
		18,
		-1,
		C.Stucco,
		C.Charcoal,
		C.Charcoal,
		Enum.Material.Plaster
	)
	for _, z in { -36, -98, -164 } do
		planter(m, Vector3.new(26, 0.6, z))
	end
	m.Parent = root
end

local function buildNorthWest(root: Instance, zones: Instance)
	local m = model(nil, "NorthWestNightlife")
	-- Kazu restaurant: dark wood, warm light
	storefront(
		m,
		"Kazu",
		"KAZU",
		Vector3.new(-58, 0.6, -70),
		56,
		48,
		18,
		1,
		C.Wood,
		C.Black,
		C.Warm,
		Enum.Material.Wood
	)
	zone(zones, "bh_restaurant", Vector3.new(54, 30, 58), CFrame.new(-54, 15, -70))
	-- Valet stand on the curb in front of Kazu
	local valet = model(m, "ValetStand")
	part(valet, "Podium", Vector3.new(2, 3.6, 3), CFrame.new(-23, 2.4, -60), C.Black)
	local valetSign = part(valet, "Sign", Vector3.new(0.3, 1.6, 4), CFrame.new(-21.9, 3.6, -60), C.Black)
	sign(valetSign, Enum.NormalId.Right, "VALET", C.Gold)
	part(valet, "Umbrella", Vector3.new(8, 0.4, 8), CFrame.new(-23, 9, -60), C.Black, Enum.Material.Fabric)
	cylinder(
		valet,
		"UmbrellaPole",
		8.4,
		0.3,
		CFrame.new(-23, 4.8, -60) * CFrame.Angles(0, 0, math.rad(90)),
		C.Silver,
		Enum.Material.Metal
	)
	part(valet, "KeyBox", Vector3.new(1.4, 2, 0.6), CFrame.new(-23.5, 3, -61.7), C.Gold, Enum.Material.Metal)
	zone(zones, "bh_valet", Vector3.new(14, 14, 16), CFrame.new(-22, 7, -60))
	-- Job anchors read by JobService (code adds the prompts; the map only marks places).
	local jobAnchor = Instance.new("Attachment")
	jobAnchor.Name = "JobAnchor"
	jobAnchor.Position = Vector3.new(0, 1.2, 0)
	jobAnchor:SetAttribute("JobId", "valet")
	jobAnchor.Parent = valet:FindFirstChild("Podium")
	CollectionService:AddTag(jobAnchor, "MB_JobStart")
	for i, z in { -46, -86, -102 } do
		local slot = part(m, "ValetPickup" .. i, Vector3.new(6, 1, 14), CFrame.new(-12, 0.7, z), C.White, nil, {
			Transparency = 1,
			CanCollide = false,
			CanQuery = false,
			CanTouch = false,
		})
		CollectionService:AddTag(slot, "MB_ValetPickup")
	end
	-- Arrival lane car (the Maybach-inspired two-tone sedan, waiting for its "owner")
	car(m, "ValetSedan", CFrame.new(-12, 0.2, -66), C.Silver, "Sedan", C.Black)
	-- Valet lot behind Kazu
	part(m, "ValetLot", Vector3.new(90, 0.3, 60), CFrame.new(-140, 0.15, -70), C.Asphalt, Enum.Material.Asphalt)
	for i = 0, 4 do
		part(m, "Bay", Vector3.new(0.4, 0.05, 14), CFrame.new(-176 + i * 16, 0.32, -86), C.Marking)
		car(
			m,
			"ParkedCar" .. i,
			CFrame.new(-168 + i * 16, 0.3, -86),
			({ C.Black, C.White, C.Silver, Color3.fromRGB(80, 20, 30), C.Black })[i + 1],
			({ "Sedan", "SUV", "Supercar", "Sedan", "SUV" })[i + 1]
		)
	end
	-- Empty row: bays the valet job parks client cars in.
	for i = 0, 5 do
		part(m, "Bay", Vector3.new(0.4, 0.05, 14), CFrame.new(-176 + i * 16, 0.32, -56), C.Marking)
		if i < 5 then
			local bay = part(
				m,
				"ValetBay" .. (i + 1),
				Vector3.new(6, 1, 14),
				CFrame.new(-168 + i * 16, 0.8, -56),
				C.White,
				nil,
				{
					Transparency = 1,
					CanCollide = false,
					CanQuery = false,
					CanTouch = false,
				}
			)
			bay:SetAttribute("BayNumber", i + 1)
			CollectionService:AddTag(bay, "MB_ValetBay")
		end
	end
	-- Velvet nightclub: black box, violet neon, rope line
	local club = storefront(
		m,
		"Velvet",
		"VELVET",
		Vector3.new(-64, 0.6, -160),
		60,
		60,
		24,
		1,
		C.Black,
		C.Black,
		C.Neon,
		Enum.Material.SmoothPlastic
	)
	local strip =
		part(club, "NeonStrip", Vector3.new(0.4, 0.5, 58), CFrame.new(-33.6, 22, -160), C.Neon, Enum.Material.Neon)
	light(strip, C.Neon, 26, 2)
	for i = 0, 5 do
		local postPos = Vector3.new(-26, 0.6, -150 - i * 4)
		cylinder(
			club,
			"RopePost",
			3.4,
			0.5,
			CFrame.new(postPos + Vector3.new(0, 1.7, 0)) * CFrame.Angles(0, 0, math.rad(90)),
			C.Gold,
			Enum.Material.Metal
		)
		if i < 5 then
			cylinder(
				club,
				"Rope",
				4,
				0.3,
				CFrame.new(postPos + Vector3.new(0, 2.8, -2)) * CFrame.Angles(0, math.rad(90), 0),
				C.Red,
				Enum.Material.Fabric
			)
		end
	end
	part(club, "RedCarpet", Vector3.new(10, 0.1, 8), CFrame.new(-29, 0.65, -160), C.Red, Enum.Material.Fabric)
	zone(zones, "bh_nightclub", Vector3.new(66, 30, 62), CFrame.new(-60, 15, -160))
	m.Parent = root
end

local function buildPlaza(root: Instance, zones: Instance)
	local m = model(nil, "FountainPlaza")
	local center = Vector3.new(0, 0, -232)
	part(
		m,
		"Paving",
		Vector3.new(120, 0.6, 40),
		CFrame.new(center + Vector3.new(0, 0.3, 0)),
		C.Sidewalk,
		Enum.Material.Pavement
	)
	cylinder(
		m,
		"PlazaCircle",
		0.65,
		34,
		CFrame.new(center + Vector3.new(0, 0.33, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		C.White,
		Enum.Material.Marble
	)
	-- Fountain (hero): three tiers + water
	cylinder(
		m,
		"Basin",
		2.4,
		22,
		CFrame.new(center + Vector3.new(0, 1.8, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		C.White,
		Enum.Material.Marble
	)
	cylinder(
		m,
		"BasinWater",
		0.4,
		20.5,
		CFrame.new(center + Vector3.new(0, 2.85, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		C.Water,
		Enum.Material.Glass
	)
	cylinder(
		m,
		"Column",
		6,
		2.4,
		CFrame.new(center + Vector3.new(0, 5, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		C.White,
		Enum.Material.Marble
	)
	cylinder(
		m,
		"Tier2",
		1.2,
		10,
		CFrame.new(center + Vector3.new(0, 8.4, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		C.White,
		Enum.Material.Marble
	)
	cylinder(
		m,
		"Tier2Water",
		0.3,
		9,
		CFrame.new(center + Vector3.new(0, 9.05, 0)) * CFrame.Angles(0, 0, math.rad(90)),
		C.Water,
		Enum.Material.Glass
	)
	local topper = part(
		m,
		"GoldTopper",
		Vector3.new(2, 2, 2),
		CFrame.new(center + Vector3.new(0, 10.4, 0)),
		C.Gold,
		Enum.Material.Metal,
		{ Shape = Enum.PartType.Ball, Reflectance = 0.3 }
	)
	local spray = Instance.new("ParticleEmitter")
	spray.Texture = "rbxasset://textures/particles/smoke_main.dds"
	spray.Color = ColorSequence.new(Color3.fromRGB(220, 240, 255))
	spray.Transparency = NumberSequence.new(0.5, 1)
	spray.Size = NumberSequence.new(0.6, 1.6)
	spray.Lifetime = NumberRange.new(0.8, 1.2)
	spray.Rate = 18
	spray.Speed = NumberRange.new(6, 8)
	spray.SpreadAngle = Vector2.new(25, 25)
	spray.Acceleration = Vector3.new(0, -20, 0)
	spray.Parent = topper
	light(topper, C.Warm, 24, 1)
	-- City sign wall behind the fountain
	local wall = part(
		m,
		"SignWall",
		Vector3.new(56, 6, 2),
		CFrame.new(center + Vector3.new(0, 3.6, -14)),
		C.White,
		Enum.Material.Marble
	)
	sign(wall, Enum.NormalId.Back, "BEVERLY HILLS", C.Gold, nil, 30)
	sign(wall, Enum.NormalId.Front, "BEVERLY HILLS", C.Gold, nil, 30)
	for _, sx in { -1, 1 } do
		palm(m, center + Vector3.new(sx * 34, 0.6, -6), 32, sx * 2)
		palm(m, center + Vector3.new(sx * 48, 0.6, 8), 28, sx * -1)
		for i = 0, 2 do
			part(
				m,
				"Bench",
				Vector3.new(6, 1.2, 2),
				CFrame.new(center + Vector3.new(sx * (22 + i * 9), 1.2, 14)),
				C.Wood,
				Enum.Material.Wood
			)
		end
	end
	m.Parent = root
	zone(zones, "bh_fountain_plaza", Vector3.new(120, 30, 40), CFrame.new(center + Vector3.new(0, 15, 0)))
	zone(zones, "bh_rodeo_drive", Vector3.new(60, 30, 440), CFrame.new(0, 15, 2))
end

local function mansion(parent: Instance, name: string, center: Vector3, wallColor: Color3, roofColor: Color3)
	local m = model(parent, name)
	part(
		m,
		"MainMass",
		Vector3.new(56, 22, 34),
		CFrame.new(center + Vector3.new(0, 11, 0)),
		wallColor,
		Enum.Material.Plaster
	)
	part(
		m,
		"WingL",
		Vector3.new(22, 14, 30),
		CFrame.new(center + Vector3.new(-36, 7, 4)),
		wallColor,
		Enum.Material.Plaster
	)
	part(
		m,
		"WingR",
		Vector3.new(22, 14, 30),
		CFrame.new(center + Vector3.new(36, 7, 4)),
		wallColor,
		Enum.Material.Plaster
	)
	part(
		m,
		"Roof",
		Vector3.new(60, 1.5, 38),
		CFrame.new(center + Vector3.new(0, 22.7, 0)),
		roofColor,
		Enum.Material.Slate
	)
	part(
		m,
		"RoofWingL",
		Vector3.new(24, 1.2, 32),
		CFrame.new(center + Vector3.new(-36, 14.6, 4)),
		roofColor,
		Enum.Material.Slate
	)
	part(
		m,
		"RoofWingR",
		Vector3.new(24, 1.2, 32),
		CFrame.new(center + Vector3.new(36, 14.6, 4)),
		roofColor,
		Enum.Material.Slate
	)
	-- Portico with columns facing south (+Z)
	part(m, "Portico", Vector3.new(24, 1.2, 8), CFrame.new(center + Vector3.new(0, 16, 21)), C.White)
	for i = -2, 2 do
		cylinder(
			m,
			"Column",
			15.4,
			1.6,
			CFrame.new(center + Vector3.new(i * 5.5, 8.2, 24)) * CFrame.Angles(0, 0, math.rad(90)),
			C.White,
			Enum.Material.Marble
		)
	end
	part(
		m,
		"FrontDoor",
		Vector3.new(6, 10, 0.4),
		CFrame.new(center + Vector3.new(0, 5.4, 17.2)),
		C.Wood,
		Enum.Material.Wood
	)
	for i = -1, 1, 2 do
		for f = 0, 1 do
			part(
				m,
				"Window",
				Vector3.new(6, 5, 0.3),
				CFrame.new(center + Vector3.new(i * 16, 5 + f * 9, 17.1)),
				C.Glass,
				Enum.Material.Glass,
				{ Transparency = 0.3 }
			)
		end
	end
	-- Pool + driveway
	part(
		m,
		"PoolDeck",
		Vector3.new(40, 0.4, 18),
		CFrame.new(center + Vector3.new(0, 0.2, -30)),
		C.White,
		Enum.Material.Limestone
	)
	part(
		m,
		"Pool",
		Vector3.new(30, 0.3, 10),
		CFrame.new(center + Vector3.new(0, 0.45, -30)),
		C.Water,
		Enum.Material.Glass,
		{ Transparency = 0.15 }
	)
	part(
		m,
		"Driveway",
		Vector3.new(16, 0.3, 40),
		CFrame.new(center + Vector3.new(0, 0.15, 44)),
		C.Sidewalk,
		Enum.Material.Pavement
	)
	hedge(m, Vector3.new(34, 4, 3), CFrame.new(center + Vector3.new(-25, 2, 64)))
	hedge(m, Vector3.new(34, 4, 3), CFrame.new(center + Vector3.new(25, 2, 64)))
	local gateL = part(
		m,
		"GateL",
		Vector3.new(7.8, 7, 0.4),
		CFrame.new(center + Vector3.new(-4, 3.5, 64)),
		C.Black,
		Enum.Material.Metal
	)
	part(
		m,
		"GateR",
		Vector3.new(7.8, 7, 0.4),
		CFrame.new(center + Vector3.new(4, 3.5, 64)),
		C.Black,
		Enum.Material.Metal
	)
	part(
		m,
		"GateCrest",
		Vector3.new(1.4, 1.4, 0.5),
		gateL.CFrame * CFrame.new(3.9, 2.5, 0),
		C.Gold,
		Enum.Material.Metal
	)
	return m
end

local function buildMansionHill(root: Instance, zones: Instance)
	local m = model(nil, "MansionHill")
	local top = 24
	-- Terrace (raised hill) and ramp road up from the plaza
	part(m, "Terrace", Vector3.new(520, top, 190), CFrame.new(0, top / 2, -385), C.Grass, Enum.Material.Grass)
	part(m, "RetainingWall", Vector3.new(520, top, 2), CFrame.new(0, top / 2, -289), C.Stucco, Enum.Material.Limestone)
	-- Landmark: giant city lettering on the wall, visible from the spawn down Rodeo.
	for _, sx in { -1, 1 } do
		local panel = part(
			m,
			"HillLettering",
			Vector3.new(44, 14, 0.4),
			CFrame.new(sx * 42, 12, -287.8),
			C.Charcoal,
			Enum.Material.Limestone
		)
		sign(panel, Enum.NormalId.Back, if sx < 0 then "BEVERLY" else "HILLS", C.Gold, nil, 12)
	end
	wedge(
		m,
		"Ramp",
		Vector3.new(36, top, 40),
		CFrame.new(0, top / 2, -268) * CFrame.Angles(0, math.rad(180), 0),
		C.Asphalt,
		Enum.Material.Asphalt
	)
	part(m, "HillRoad", Vector3.new(400, 0.2, 30), CFrame.new(0, top + 0.1, -320), C.Asphalt, Enum.Material.Asphalt)
	part(m, "HillRoadSpur", Vector3.new(36, 0.2, 20), CFrame.new(0, top + 0.12, -297), C.Asphalt, Enum.Material.Asphalt)
	mansion(m, "MansionWest", Vector3.new(-140, top, -400), C.White, Color3.fromRGB(70, 70, 78))
	mansion(m, "MansionCentre", Vector3.new(0, top, -400), C.Stucco, Color3.fromRGB(160, 80, 55))
	mansion(m, "MansionEast", Vector3.new(140, top, -400), C.StuccoWarm, Color3.fromRGB(50, 50, 56))
	car(m, "MansionCar", CFrame.new(-140, top + 0.3, -352), C.Black, "Supercar")
	car(m, "MansionSedan", CFrame.new(140, top + 0.3, -352), C.Silver, "Sedan", C.Black)
	for x = -230, 230, 46 do
		if math.abs(x) > 30 and math.abs(x - 80) > 25 then
			palm(m, Vector3.new(x, top, -293), 24 + (math.abs(x) % 9), 1)
		end
	end
	-- The Overlook: railing deck on the hill edge looking south over Rodeo
	local deck = part(
		m,
		"OverlookDeck",
		Vector3.new(34, 0.6, 14),
		CFrame.new(80, top + 0.3, -296),
		C.Wood,
		Enum.Material.WoodPlanks
	)
	part(m, "OverlookRail", Vector3.new(34, 3, 0.4), CFrame.new(80, top + 2, -289.6), C.Black, Enum.Material.Metal)
	local plaque = part(m, "OverlookPlaque", Vector3.new(6, 2, 0.3), CFrame.new(80, top + 1.6, -302.9), C.Black)
	sign(plaque, Enum.NormalId.Back, "THE OVERLOOK", C.Gold)
	deck.Name = "OverlookDeck"
	m.Parent = root
	zone(zones, "bh_mansion_hill", Vector3.new(520, 60, 190), CFrame.new(0, top + 20, -385))
	zone(zones, "bh_mansion_overlook", Vector3.new(36, 16, 16), CFrame.new(80, top + 8, -296))
end

local function buildSouthBackdrop(root: Instance)
	local m = model(nil, "Backdrop")
	-- Low skyline masses so edges don't read as void
	local masses = {
		{ Vector3.new(-150, 0, 200), Vector3.new(60, 26, 40), C.Stucco },
		{ Vector3.new(-200, 0, 110), Vector3.new(50, 18, 60), C.StuccoWarm },
		{ Vector3.new(170, 0, 190), Vector3.new(70, 34, 40), C.White },
		{ Vector3.new(190, 0, 90), Vector3.new(40, 22, 50), C.Stucco },
		{ Vector3.new(-190, 0, -160), Vector3.new(50, 30, 60), C.StuccoWarm },
		{ Vector3.new(170, 0, -150), Vector3.new(60, 40, 70), C.Stucco },
		{ Vector3.new(130, 0, -60), Vector3.new(50, 28, 50), C.White },
	}
	for i, spec in masses do
		local pos, size = spec[1], spec[2]
		part(m, "Mass" .. i, size, CFrame.new(pos + Vector3.new(0, size.Y / 2, 0)), spec[3], Enum.Material.Plaster)
		part(
			m,
			"Cap" .. i,
			Vector3.new(size.X + 1, 0.8, size.Z + 1),
			CFrame.new(pos + Vector3.new(0, size.Y + 0.4, 0)),
			C.Charcoal
		)
	end
	m.Parent = root
end

local function setLighting()
	Lighting.ClockTime = 16.6
	Lighting.Brightness = 2.6
	Lighting.EnvironmentDiffuseScale = 0.6
	Lighting.EnvironmentSpecularScale = 0.6
	Lighting.OutdoorAmbient = Color3.fromRGB(140, 128, 118)
	Lighting.GlobalShadows = true
	local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	atmosphere.Density = 0.28
	atmosphere.Offset = 0.15
	atmosphere.Color = Color3.fromRGB(230, 205, 175)
	atmosphere.Decay = Color3.fromRGB(150, 120, 110)
	atmosphere.Glare = 0.3
	atmosphere.Haze = 1.4
	atmosphere.Parent = Lighting
	local cc = Lighting:FindFirstChild("MB_ColorCorrection") :: ColorCorrectionEffect?
		or Instance.new("ColorCorrectionEffect")
	cc.Name = "MB_ColorCorrection"
	cc.Saturation = 0.08
	cc.Contrast = 0.06
	cc.TintColor = Color3.fromRGB(255, 248, 238)
	cc.Parent = Lighting
	local bloom = Lighting:FindFirstChild("MB_Bloom") :: BloomEffect? or Instance.new("BloomEffect")
	bloom.Name = "MB_Bloom"
	bloom.Intensity = 0.35
	bloom.Size = 22
	bloom.Threshold = 1.6
	bloom.Parent = Lighting
end

-- Car models JobService clones for valet clients. Built at the origin, nose toward -Z.
local function buildTemplates()
	local old = ServerStorage:FindFirstChild("MB_Templates")
	if old then
		old:Destroy()
	end
	local templates = folder(ServerStorage, "MB_Templates")
	local cars = folder(templates, "ValetCars")
	local specs = {
		{ "ClientSedan", C.Silver, "Sedan", C.Black },
		{ "ClientSedanBlack", C.Black, "Sedan", C.Silver },
		{ "ClientSupercar", C.White, "Supercar", nil },
		{ "ClientSUV", Color3.fromRGB(30, 34, 40), "SUV", nil },
	}
	for _, spec in specs do
		car(cars, spec[1], CFrame.new(), spec[2], spec[3], spec[4])
	end
end

local function archiveDefaults()
	local archive = ServerStorage:FindFirstChild("MB_Archive") or folder(ServerStorage, "MB_Archive")
	for _, name in { "Baseplate", "SpawnLocation" } do
		local inst = workspace:FindFirstChild(name)
		if inst then
			inst.Parent = archive
		end
	end
end

return function(options: { rebuild: boolean? }?)
	local existing = workspace:FindFirstChild("BeverlyHills")
	if existing then
		if not (options and options.rebuild) then
			return "BeverlyHills already exists; pass { rebuild = true } to replace it"
		end
		existing:Destroy()
	end
	archiveDefaults()
	buildTemplates()
	local root = Instance.new("Model")
	root.Name = "BeverlyHills"
	local zones = folder(root, "Zones")
	local spawns = folder(root, "SpawnPoints")
	root.Parent = workspace

	local steps: { () -> () } = {
		function()
			buildGround(root)
		end,
		function()
			buildRodeoDressing(root)
		end,
		function()
			buildApartments(root, zones, spawns)
		end,
		function()
			buildDealership(root, zones)
		end,
		function()
			buildNorthEast(root, zones)
		end,
		function()
			buildNorthWest(root, zones)
		end,
		function()
			buildPlaza(root, zones)
		end,
		function()
			buildMansionHill(root, zones)
		end,
		function()
			buildSouthBackdrop(root)
		end,
		setLighting,
	}
	for _, step in steps do
		step()
		task.wait()
	end
	local count = 0
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") then
			count += 1
		end
	end
	return `Built BeverlyHills: {count} parts, {#zones:GetChildren()} zones`
end
