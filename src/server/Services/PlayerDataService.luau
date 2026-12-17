--!strict
-- PlayerDataService: the only writer of player data.
-- Loads a session-locked profile on join, publishes stats as Player attributes,
-- autosaves (staggered, renewing the lease), saves and releases on leave, and
-- saves everyone in parallel on shutdown.
-- Other services change data only through PlayerDataService.update().
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Economy = require(ReplicatedStorage.Shared.Config.Economy)
local CarIndex = require(script.Parent.Parent.Domain.CarIndex)
local InstaLarp = require(script.Parent.Parent.Domain.InstaLarp)
local PlayerStats = require(ReplicatedStorage.Shared.PlayerStats)
local Progression = require(ReplicatedStorage.Shared.Progression)
local ProfileStore = require(script.Parent.Parent.Data.ProfileStore)
local Schema = require(script.Parent.Parent.Data.Schema)

local STORE_NAME = "PlayerData_v1"
local IS_STUDIO = RunService:IsStudio()

type Profile = ProfileStore.Profile & { Offline: boolean? }

local PlayerDataService = {}

local store: any
local profiles: { [Player]: Profile } = {}
local readyCallbacks: { (Player, Profile) -> () } = {}
local inFlightSaves = 0
local shuttingDown = false

-- Key per player: fixed prefix + UserId (required for automated RTBF deletion).
-- Studio only: ServerStorage attribute TestProfileKey = "name" plays on TEST_name_<id>.
function PlayerDataService.keyFor(userId: number): string
	if IS_STUDIO then
		local test = ServerStorage:GetAttribute("TestProfileKey")
		if type(test) == "string" and test ~= "" and #test <= 20 then
			return `TEST_{test}_{userId}`
		end
	end
	return `User_{userId}`
end

local function publish(player: Player, data: { [string]: any })
	local info = Progression.info(data.LarpXP)
	player:SetAttribute(PlayerStats.Cash, data.Cash)
	player:SetAttribute(PlayerStats.Clout, data.Clout)
	player:SetAttribute(PlayerStats.Followers, data.Followers)
	player:SetAttribute(PlayerStats.LarpXP, data.LarpXP)
	player:SetAttribute(PlayerStats.ClaimedNetWorth, data.ClaimedNetWorth)
	player:SetAttribute(PlayerStats.Rank, info.Rank)
	player:SetAttribute(PlayerStats.RankTitle, info.Title)
	player:SetAttribute(PlayerStats.PhotoCount, if type(data.Photos) == "table" then #data.Photos else 0)
	player:SetAttribute(PlayerStats.UnpostedPhotos, InstaLarp.unpostedCount(data))
	player:SetAttribute(PlayerStats.Posts, data.Stats.PostsPublished)
	player:SetAttribute(PlayerStats.IncomePerMinute, InstaLarp.incomePerMinute(data.Followers))
	player:SetAttribute(PlayerStats.Verified, InstaLarp.isVerified(data.Followers))
	player:SetAttribute(PlayerStats.CarIndex, CarIndex.serialize(data))
	player:SetAttribute(PlayerStats.CarsFound, CarIndex.count(data))
end

local function saveWithRetry(profile: Profile, release: boolean, attempts: number): string
	if profile.Offline then
		return "saved"
	end
	local result = "error"
	for attempt = 1, attempts do
		result = store:save(profile, release)
		if result ~= "error" then
			return result
		end
		task.wait(math.min(4, attempt) + math.random())
	end
	return result
end

local function onLost(player: Player)
	profiles[player] = nil
	if player.Parent then
		player:Kick("Your data was opened in another server. Please rejoin.")
	end
end

local function onPlayerAdded(player: Player)
	player:SetAttribute(PlayerStats.DataStatus, "loading")
	local key = PlayerDataService.keyFor(player.UserId)
	local status, loaded = store:load(player.UserId, key, function()
		return player.Parent ~= nil
	end)
	if status == "left" then
		return
	end
	local profile: Profile? = loaded :: Profile?
	if status ~= "ready" or not profile then
		if IS_STUDIO then
			-- Studio without API access (or a locked test key): play on defaults, never save.
			warn(`[PlayerData] {status} for {key}; Studio session continues UNSAVED`)
			profile = {
				UserId = player.UserId,
				Key = key,
				Token = "offline",
				Data = Schema.newProfile(),
				SaveVersion = 0,
				IsNew = true,
				State = "active",
				Saving = false,
				Offline = true,
			}
		else
			local message = if status == "locked"
				then "Your data is still saving from another server. Please rejoin in a minute."
				else "We couldn't load your data. Please rejoin. Nothing was lost."
			player:Kick(message)
			return
		end
	end
	assert(profile, "profile")
	if not player.Parent then
		saveWithRetry(profile, true, 3)
		return
	end
	profiles[player] = profile
	publish(player, profile.Data)
	player:SetAttribute(PlayerStats.DataStatus, if profile.Offline then "unsaved" else "ready")
	for _, callback in readyCallbacks do
		task.spawn(callback, player, profile)
	end
end

local function onPlayerRemoving(player: Player)
	local profile = profiles[player]
	if not profile then
		return
	end
	profiles[player] = nil
	inFlightSaves += 1
	local result = saveWithRetry(profile, true, 3)
	inFlightSaves -= 1
	if result ~= "saved" then
		warn(`[PlayerData] leave save for {profile.Key} ended: {result}`)
	end
end

local function autosaveLoop()
	while not shuttingDown do
		task.wait(Economy.AutosaveInterval)
		local list = {}
		for player, profile in profiles do
			table.insert(list, { player, profile })
		end
		-- Stagger across the interval so every server doesn't write in the same tick.
		local gap = if #list > 0 then (Economy.AutosaveInterval * 0.5) / #list else 0
		for _, pair in list do
			local player, profile = pair[1], pair[2]
			if profiles[player] == profile and not shuttingDown then
				task.spawn(function()
					local result = saveWithRetry(profile, false, 2)
					if result == "lost" then
						onLost(player)
					end
				end)
				task.wait(gap)
			end
		end
	end
end

local function onClose()
	shuttingDown = true
	local pending = 0
	for player, profile in profiles do
		profiles[player] = nil
		pending += 1
		task.spawn(function()
			saveWithRetry(profile, true, 2)
			pending -= 1
		end)
	end
	-- Live: up to 25 s of the 30 s budget. Studio: a short wait so test saves land
	-- without making every Stop slow (Studio leases are reclaimable anyway).
	local deadline = os.clock() + (if IS_STUDIO then 5 else 25)
	while (pending > 0 or inFlightSaves > 0) and os.clock() < deadline do
		task.wait(0.1)
	end
end

-- Public API ---------------------------------------------------------------

-- Runs fn(data) synchronously (must not yield) and republishes stats.
-- Returns fn's results, or nil when the player has no active profile.
function PlayerDataService.update<T...>(player: Player, fn: (data: { [string]: any }) -> T...): T...
	local profile = profiles[player]
	if not profile or profile.State ~= "active" then
		return nil :: any
	end
	local results = table.pack(fn(profile.Data))
	publish(player, profile.Data)
	return table.unpack(results, 1, results.n)
end

-- Forces a save now (lease renewed). Returns "saved" | "lost" | "error" | "not_ready".
function PlayerDataService.saveNow(player: Player): string
	local profile = profiles[player]
	if not profile then
		return "not_ready"
	end
	local result = saveWithRetry(profile, false, 2)
	if result == "lost" then
		onLost(player)
	end
	return result
end

-- Read-only view; do not mutate (use update).
function PlayerDataService.get(player: Player): { [string]: any }?
	local profile = profiles[player]
	return if profile then profile.Data else nil
end

function PlayerDataService.isReady(player: Player): boolean
	return profiles[player] ~= nil
end

function PlayerDataService.onReady(callback: (Player, Profile) -> ())
	table.insert(readyCallbacks, callback)
	for player, profile in profiles do
		task.spawn(callback, player, profile)
	end
end

function PlayerDataService.init()
	store = ProfileStore.new({
		store = DataStoreService:GetDataStore(STORE_NAME),
		schema = Schema,
		leaseSeconds = Economy.SessionLeaseSeconds,
		claimAttempts = Economy.ClaimAttempts,
		isStudio = IS_STUDIO,
	})
	if not IS_STUDIO and ServerStorage:GetAttribute("TestProfileKey") ~= nil then
		warn("[PlayerData] TestProfileKey is set on a live server and is ignored")
	end
end

function PlayerDataService.start()
	Players.PlayerAdded:Connect(onPlayerAdded)
	Players.PlayerRemoving:Connect(onPlayerRemoving)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayerAdded, player)
	end
	game:BindToClose(onClose)
	task.spawn(autosaveLoop)
end

return PlayerDataService
