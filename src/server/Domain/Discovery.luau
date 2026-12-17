--!strict
-- First-visit location rewards. Pure and idempotent: marks the location as
-- discovered and returns the XP to grant, or 0 if already discovered or unknown.
local Locations = require(game:GetService("ReplicatedStorage").Shared.Config.Locations)

local Discovery = {}

function Discovery.claim(data: any, locationId: string): number
	local location = Locations.ById[locationId]
	if not location then
		return 0
	end
	if type(data.DiscoveredLocations) ~= "table" then
		data.DiscoveredLocations = {}
	end
	if data.DiscoveredLocations[locationId] then
		return 0
	end
	data.DiscoveredLocations[locationId] = true
	return location.DiscoverXP
end

return table.freeze(Discovery)
