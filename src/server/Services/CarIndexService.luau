--!strict
-- CarIndexService: decides which Car Index vehicle stands at each street spot, and which
-- one a player is photographing. Spots are the map's parked-car models (ParkedCar*, LotCar*,
-- DisplaySupercar, MansionCar); each gets a CarId attribute. If ServerStorage.MB_CarModels has
-- that car's model, it stands on the spot (the box parts stay as invisible collision); otherwise
-- the box body is repainted in the car's colour.
-- The server judges "in shot" from the character's position and facing, never from the client.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local CarIndex = require(script.Parent.Parent.Domain.CarIndex)
local Cars = require(ReplicatedStorage.Shared.Config.Cars)

local CarIndexService = {}

local spots: { Model } = {}
local rng = Random.new()

local function isSpot(m: Instance): boolean
	return m:IsA("Model")
		and (m.Name:match("^ParkedCar%d+$") ~= nil or m.Name:match("^LotCar%d+$") ~= nil or Cars.Fixed[m.Name] ~= nil)
end

local VISUAL = "CarVisual"

-- Box parts stay for collision and the spot's bounding box; only their look is switched.
local function setBoxVisible(spot: Model, visible: boolean)
	for _, part in spot:GetChildren() do
		if part:IsA("BasePart") then
			if part:GetAttribute("BoxTransparency") == nil then
				part:SetAttribute("BoxTransparency", part.Transparency)
			end
			part.Transparency = if visible then part:GetAttribute("BoxTransparency") :: number else 1
		end
	end
end

-- The model is scaled to the box's length, sat on the box's floor, front to the box's -Z.
local function place(spot: Model, template: Model)
	local old = spot:FindFirstChild(VISUAL)
	if old then
		old:Destroy()
	end
	local boxCf, boxSize = spot:GetBoundingBox()
	local car = template:Clone()
	car.Name = VISUAL
	for _, d in car:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored, d.CanCollide, d.CanTouch, d.CanQuery = true, false, false, false
		end
	end
	local _, size = car:GetBoundingBox()
	car:ScaleTo(car:GetScale() * boxSize.Z / size.Z)
	local cf, scaled = car:GetBoundingBox()
	local floor = boxCf * CFrame.new(0, -boxSize.Y / 2 + scaled.Y / 2, 0)
	car:PivotTo(floor * cf:ToObjectSpace(car:GetPivot()))
	car.Parent = spot
end

local function assign(spot: Model)
	local id = Cars.Fixed[spot.Name] or CarIndex.pick(Cars.List, rng:NextNumber())
	spot:SetAttribute("CarId", id)
	local models = ServerStorage:FindFirstChild("MB_CarModels")
	local template = models and models:FindFirstChild(id)
	if template and template:IsA("Model") then
		setBoxVisible(spot, false)
		place(spot, template)
		return
	end
	local old = spot:FindFirstChild(VISUAL)
	if old then
		old:Destroy()
	end
	setBoxVisible(spot, true)
	local body = spot:FindFirstChild("Body")
	if body and body:IsA("BasePart") then
		body.Color = Cars.ById[id].Body
	end
end

-- Car id the player is photographing, or nil: nearest spot within range and in front.
function CarIndexService.inView(player: Player): string?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return nil
	end
	local best, bestDist = nil, Cars.PhotoRange
	for _, spot in spots do
		local offset = spot:GetPivot().Position - root.Position
		local dist = offset.Magnitude
		if dist < bestDist and dist > 0 and root.CFrame.LookVector:Dot(offset.Unit) >= Cars.PhotoMinDot then
			best, bestDist = spot:GetAttribute("CarId"), dist
		end
	end
	return if type(best) == "string" then best else nil
end

function CarIndexService.init() end

function CarIndexService.start()
	local map = workspace:FindFirstChild("BeverlyHills")
	if not map then
		warn("[CarIndex] no BeverlyHills map; no street cars")
		return
	end
	for _, d in map:GetDescendants() do
		if isSpot(d) then
			table.insert(spots, d :: Model)
			assign(d :: Model)
		end
	end
	task.spawn(function()
		while true do
			task.wait(Cars.RespawnSeconds)
			for _, spot in spots do
				if not Cars.Fixed[spot.Name] then
					assign(spot)
				end
			end
		end
	end)
end

CarIndexService._spots = spots

return CarIndexService
