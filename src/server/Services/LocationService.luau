--!strict
-- LocationService: works out which named place each player is in, from the
-- server's own view of their character (no client input, nothing to spoof),
-- publishes it as the CurrentLocation attribute, and pays one-time discovery XP.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Discovery = require(script.Parent.Parent.Domain.Discovery)
local Locations = require(ReplicatedStorage.Shared.Config.Locations)
local PlayerDataService = require(script.Parent.PlayerDataService)
local PlayerStats = require(ReplicatedStorage.Shared.PlayerStats)
local ProgressionService = require(script.Parent.ProgressionService)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Zone = require(ReplicatedStorage.Shared.Util.Zone)

local TAG = "MB_Zone"
local POLL_SECONDS = 0.5

local LocationService = {}

local zones: { Zone.ZoneSpec } = {}
local current: { [Player]: string } = {}
local notify: RemoteEvent

local function rebuildZones()
	table.clear(zones)
	for _, inst in CollectionService:GetTagged(TAG) do
		local id = inst:GetAttribute("LocationId")
		local location = if type(id) == "string" then Locations.ById[id] else nil
		if inst:IsA("BasePart") and inst:IsDescendantOf(workspace) and location then
			table.insert(zones, { Id = id, Priority = location.Priority, CFrame = inst.CFrame, Size = inst.Size })
		elseif inst:IsA("BasePart") then
			warn(`[Location] zone {inst:GetFullName()} has unknown LocationId {tostring(id)}`)
		end
	end
end

local function onEnter(player: Player, locationId: string)
	local xp = PlayerDataService.update(player, function(data)
		return Discovery.claim(data, locationId)
	end)
	if type(xp) == "number" and xp > 0 then
		notify:FireClient(player, { Kind = "Discovered", Name = Locations.ById[locationId].Name, XP = xp })
		ProgressionService.grantXP(player, xp, `discover:{locationId}`)
	end
end

local function poll()
	for _, player in Players:GetPlayers() do
		if PlayerDataService.isReady(player) then
			local character = player.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			local id = if root then Zone.pick(zones, root.Position) or "" else ""
			if current[player] ~= id then
				current[player] = id
				player:SetAttribute(PlayerStats.CurrentLocation, id)
				if id ~= "" then
					task.spawn(onEnter, player, id)
				end
			end
		end
	end
end

function LocationService.getCurrent(player: Player): string?
	local id = current[player]
	return if id and id ~= "" then id else nil
end

function LocationService.init() end

function LocationService.start()
	notify = Remotes.get("Notify") :: RemoteEvent
	rebuildZones()
	CollectionService:GetInstanceAddedSignal(TAG):Connect(rebuildZones)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(rebuildZones)
	Players.PlayerRemoving:Connect(function(player)
		current[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(POLL_SECONDS)
			local ok, err = pcall(poll)
			if not ok then
				warn(`[Location] poll error: {err}`)
			end
		end
	end)
end

return LocationService
