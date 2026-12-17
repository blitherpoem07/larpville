--!strict
-- Player profile shape, defaults and migrations.
-- Rules: bump VERSION for every shape change, add a step to MIGRATIONS,
-- never edit a released step, never load data from a newer VERSION.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Economy = require(ReplicatedStorage.Shared.Config.Economy)

local Schema = {}
Schema.VERSION = 3

local TEMPLATE = {
	Schema = 3,
	-- Four independent progression stats.
	Cash = Economy.StartingCash,
	Clout = 0,
	LarpXP = 0,
	ClaimedNetWorth = 0,
	Followers = 0,
	-- Highest rank whose one-time reward has been paid (rank 1 has none).
	RankRewardsClaimed = 1,
	-- Sets keyed by stable item / content ids: { [id] = true }.
	Inventory = { starter_phone = true, starter_outfit = true },
	OwnedProperties = { starter_apartment = true },
	UnlockedLocations = { beverly_hills = true },
	-- Named places visited at least once: { [locationId] = true }.
	DiscoveredLocations = {},
	-- { [opportunityId] = { Count = n, LastAt = unixTime } }
	CompletedOpportunities = {},
	-- Unix time each job / opportunity is available again.
	JobCooldowns = {},
	OpportunityCooldowns = {},
	-- Camera roll (capped by Domain.Opportunity.MAX_PHOTOS): { Id, At, Followers }.
	Photos = {},
	-- Unix time of the last InstaLARP post (post cooldown).
	LastPostAt = 0,
	-- Car Index: { [carId] = unixTime first photographed }; achievements { [id] = unixTime }.
	CarIndex = {},
	Achievements = {},
	Stats = { JobsCompleted = 0, PostsPublished = 0, CashEarned = 0, PlaytimeSeconds = 0 },
}

local function deepCopy(value: any): any
	if type(value) ~= "table" then
		return value
	end
	local out = {}
	for k, v in value do
		out[k] = deepCopy(v)
	end
	return out
end

function Schema.newProfile(): { [string]: any }
	return deepCopy(TEMPLATE)
end

-- Ordered steps: MIGRATIONS[n] upgrades data at version n to n + 1.
local MIGRATIONS: { (data: { [string]: any }) -> () } = {
	-- 1 -> 2: InstaLARP posting. Existing photos stay unposted; LastPostAt comes from defaults.
	function(_data) end,
	-- 2 -> 3: Car Index and achievements (empty sets come from defaults).
	function(_data) end,
}

local function fillDefaults(data: { [string]: any }, template: { [string]: any })
	for key, default in template do
		if data[key] == nil then
			data[key] = deepCopy(default)
		elseif type(default) == "table" and type(data[key]) == "table" and key == "Stats" then
			fillDefaults(data[key], default)
		end
	end
end

function Schema.migrate(data: any): { [string]: any }
	if type(data) ~= "table" then
		error("profile data is not a table")
	end
	local version = tonumber(data.Schema) or 1
	if version > Schema.VERSION then
		error(`profile schema {version} is newer than this server ({Schema.VERSION})`)
	end
	while version < Schema.VERSION do
		local step = MIGRATIONS[version]
		assert(step, `missing migration from schema {version}`)
		step(data)
		version += 1
	end
	fillDefaults(data, TEMPLATE)
	data.Schema = Schema.VERSION
	return data
end

return table.freeze(Schema)
