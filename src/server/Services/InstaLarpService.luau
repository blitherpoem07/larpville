--!strict
-- InstaLarpService: posting camera-roll photos and the passive income they earn.
-- The client only says "post"; the server picks the photo, simulates reach from its
-- own records and pays fictional Cash every minute from follower count. Nothing here
-- is a real social network or real money.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.InstaLarp)
local EconomyService = require(script.Parent.EconomyService)
local InstaLarp = require(script.Parent.Parent.Domain.InstaLarp)
local Opportunities = require(ReplicatedStorage.Shared.Config.Opportunities)
local PlayerDataService = require(script.Parent.PlayerDataService)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local SecurityService = require(script.Parent.SecurityService)

local InstaLarpService = {}

local notify: RemoteEvent
local rng = Random.new()

local Cars = require(ReplicatedStorage.Shared.Config.Cars)

local function nameOf(id: string): string
	local car = Cars.ById[id:sub(5)]
	if id:sub(1, 4) == "car_" and car then
		return car.Name
	end
	for _, opp in Opportunities.List do
		if opp.Id == id then
			return opp.Name
		end
	end
	return id
end

local function onPost(player: Player)
	if not PlayerDataService.isReady(player) then
		return
	end
	local wasVerified = InstaLarp.isVerified((PlayerDataService.get(player) :: any).Followers)
	local post, reason, followers = PlayerDataService.update(player, function(data)
		local p, why = InstaLarp.post(data, os.time(), rng:NextNumber())
		return p, why, data.Followers
	end)
	if not post then
		notify:FireClient(player, { Kind = "Post", Result = reason })
		return
	end
	notify:FireClient(player, {
		Kind = "Post",
		Result = "posted",
		Name = nameOf(post.Id),
		Views = post.Views,
		Likes = post.Likes,
		NewFollowers = post.NewFollowers,
	})
	if not wasVerified and InstaLarp.isVerified(followers) then
		notify:FireClient(player, { Kind = "Verified" })
	end
end

local function payIncome()
	for _, player in Players:GetPlayers() do
		local data = PlayerDataService.get(player)
		if data and PlayerDataService.isReady(player) then
			local amount = InstaLarp.incomePerMinute(data.Followers)
			if amount > 0 then
				EconomyService.grantCash(player, amount, "instalarp_income")
			end
		end
	end
end

-- Studio test hooks (DevService only): same paths as the remote and the timer.
InstaLarpService._devPost = onPost
InstaLarpService._devPayIncome = payIncome

function InstaLarpService.init() end

function InstaLarpService.start()
	notify = Remotes.get("Notify") :: RemoteEvent
	SecurityService.connect("PostPhoto", {
		capacity = 2,
		refillPerSecond = 0.2,
		validate = function(...)
			return select("#", ...) == 0
		end,
		handler = onPost,
	})
	task.spawn(function()
		while true do
			task.wait(Config.IncomeIntervalSeconds)
			payIncome()
		end
	end)
end

return InstaLarpService
