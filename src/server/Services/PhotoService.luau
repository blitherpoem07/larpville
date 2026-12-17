--!strict
-- PhotoService: the phone camera's shutter. The client sends only "I took a photo";
-- the server works out what was in the shot from its own state (current location,
-- job step), applies cooldowns and the risk of getting caught, and pays Clout + XP.
-- Photos are game records (which opportunity, when), not images: Roblox scripts
-- cannot capture or store the player's screen.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CarIndex = require(script.Parent.Parent.Domain.CarIndex)
local CarIndexService = require(script.Parent.CarIndexService)
local Cars = require(ReplicatedStorage.Shared.Config.Cars)
local JobService = require(script.Parent.JobService)
local Ledger = require(script.Parent.Parent.Domain.Ledger)
local LocationService = require(script.Parent.LocationService)
local Opportunities = require(ReplicatedStorage.Shared.Config.Opportunities)
local Opportunity = require(script.Parent.Parent.Domain.Opportunity)
local PlayerDataService = require(script.Parent.PlayerDataService)
local ProgressionService = require(script.Parent.ProgressionService)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local SecurityService = require(script.Parent.SecurityService)

local PhotoService = {}

local notify: RemoteEvent
local rng = Random.new()

local function alive(player: Player): boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0
end

local function onShutter(player: Player)
	if not PlayerDataService.isReady(player) or not alive(player) then
		return
	end
	local job = JobService.context(player)
	local ctx = { LocationId = LocationService.getCurrent(player), JobId = job.JobId, JobStep = job.JobStep }
	local now = os.time()
	local opp, result, reason, wait = PlayerDataService.update(player, function(data)
		local picked, why, seconds = Opportunity.pick(data, Opportunities.List, now, ctx)
		if not picked then
			return nil, nil, why, seconds
		end
		return picked, Opportunity.resolve(data, picked, now, rng:NextNumber()), nil, nil
	end)
	local carId = CarIndexService.inView(player)
	if carId then
		local car = Cars.ById[carId]
		local found = PlayerDataService.update(player, function(data)
			local d = CarIndex.discover(data, carId, now)
			if d.Clout > 0 then
				Ledger.addClout(data, d.Clout)
			end
			local queued = false -- one unposted photo per car, so re-shooting a parked car is no farm
			for _, photo in data.Photos do
				queued = queued or (photo.Id == "car_" .. carId and not photo.Posted)
			end
			if not opp and not queued then -- the car is the subject: it goes in the camera roll for posting
				table.insert(
					data.Photos,
					{ Id = "car_" .. carId, At = now, Followers = Cars.Rarity[car.Rarity].Followers }
				)
				while #data.Photos > Opportunity.MAX_PHOTOS do
					table.remove(data.Photos, 1)
				end
			end
			return d
		end)
		if found.XP > 0 then
			ProgressionService.grantXP(player, found.XP, `car:{carId}`)
		end
		notify:FireClient(player, {
			Kind = "Car",
			New = found.New,
			Name = car.Name,
			Rarity = car.Rarity,
			XP = found.XP,
			Achievements = found.Achievements,
		})
		if not opp then
			return
		end
	end
	if not opp then
		notify:FireClient(player, { Kind = "Photo", Result = reason or "nothing", Wait = wait })
		return
	end
	if result.Caught then
		notify:FireClient(player, {
			Kind = "Photo",
			Result = "caught",
			Name = opp.Name,
			Text = opp.CaughtText,
			Penalty = result.Penalty,
		})
		if result.Penalty == "fired" then
			JobService.fire(player, opp.CaughtText)
		end
		return
	end
	if result.XP > 0 then
		ProgressionService.grantXP(player, result.XP, `photo:{opp.Id}`)
	end
	notify:FireClient(player, {
		Kind = "Photo",
		Result = "saved",
		Name = opp.Name,
		Caption = opp.Caption,
		Clout = result.Clout,
		XP = result.XP,
	})
end

-- Studio test hook (called only by DevService): same path as the remote, minus the rate limit.
PhotoService._devShutter = onShutter

function PhotoService.init() end

function PhotoService.start()
	notify = Remotes.get("Notify") :: RemoteEvent
	SecurityService.connect("TakePhoto", {
		capacity = 2,
		refillPerSecond = 0.5,
		validate = function(...)
			return select("#", ...) == 0
		end,
		handler = onShutter,
	})
end

return PhotoService
