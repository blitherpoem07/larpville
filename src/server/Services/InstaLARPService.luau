--!strict
-- All posts and rewards come from saved server records, not the client.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Validate = require(ReplicatedStorage.Shared.Util.Validate)
local Social = require(script.Parent.Parent.Domain.InstaLARP)
local PlayerDataService = require(script.Parent.PlayerDataService)
local SecurityService = require(script.Parent.SecurityService)

local Service = {}
local stateRemote: RemoteEvent

local function sendState(player: Player, message: string?)
	local data = PlayerDataService.get(player)
	if not data then
		stateRemote:FireClient(player, { Ready = false, Message = "Loading profile. Tap refresh shortly." })
		return
	end
	local feed: { any } = {}
	for _, author in Players:GetPlayers() do
		local profile = PlayerDataService.get(author)
		if profile then
			for _, post in Social.records(profile.Posts, true, 3) do
				post.Author = author.Name
				table.insert(feed, post)
			end
		end
	end
	table.sort(feed, function(a, b)
		if a.PublishedAt == b.PublishedAt then
			if a.Author == b.Author then
				return a.At > b.At
			end
			return a.Author < b.Author
		end
		return a.PublishedAt > b.PublishedAt
	end)
	while #feed > 20 do
		table.remove(feed)
	end
	stateRemote:FireClient(player, {
		Ready = true,
		Message = message,
		Followers = data.Followers,
		TotalPosts = data.Stats.PostsPublished,
		Drafts = Social.records(data.Photos, false, 30),
		Posts = Social.records(data.Posts, true, Social.MAX_POSTS),
		Feed = feed,
	})
end

local function publish(player: Player, id: string, at: number)
	if not PlayerDataService.isReady(player) then
		sendState(player)
		return
	end
	local ok, gained = PlayerDataService.update(player, function(data)
		return Social.publish(data, id, at, os.time())
	end)
	if ok then
		sendState(player, `Published! +{gained} followers`)
	else
		sendState(player, "That draft is no longer available.")
	end
end

function Service.init() end
function Service.start()
	stateRemote = Remotes.get("InstaLARPState") :: RemoteEvent
	SecurityService.connect("RequestInstaLARP", {
		capacity = 4, refillPerSecond = 2,
		validate = function(...) return select("#", ...) == 0 end,
		handler = function(player) sendState(player) end,
	})
	SecurityService.connect("PublishPhoto", {
		capacity = 2, refillPerSecond = 1,
		validate = function(id, at, ...)
			return select("#", ...) == 0 and Validate.isBoundedString(id, 64)
				and #id > 0 and Validate.isPositiveInteger(at, 4102444800)
		end,
		handler = publish,
	})
end
return Service
