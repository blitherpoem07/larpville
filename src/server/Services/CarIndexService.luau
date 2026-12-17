--!strict
-- CarIndexService: decides which Car Index vehicle stands at each street spot, and which
-- one a player is photographing. Spots are the map's parked-car models (ParkedCar*, LotCar*,
-- DisplaySupercar, MansionCar); each gets a CarId attribute and its body repainted.
-- The server judges "in shot" from the character's position and facing, never from the client.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CarIndex = require(script.Parent.Parent.Domain.CarIndex)
local Cars = require(ReplicatedStorage.Shared.Config.Cars)

local CarIndexService = {}

local spots: { Model } = {}
local rng = Random.new()

local function isSpot(m: Instance): boolean
	return m:IsA("Model")
		and (m.Name:match("^ParkedCar%d+$") ~= nil or m.Name:match("^LotCar%d+$") ~= nil or Cars.Fixed[m.Name] ~= nil)
end

local function assign(spot: Model)
	local id = Cars.Fixed[spot.Name] or CarIndex.pick(Cars.List, rng:NextNumber())
	spot:SetAttribute("CarId", id)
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
