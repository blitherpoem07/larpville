-- Tests for ServerScriptService.Server.Domain.Discovery (first-visit location rewards).
return function(t)
	local Discovery = require(game:GetService("ServerScriptService").Server.Domain.Discovery)
	local Locations = require(game:GetService("ReplicatedStorage").Shared.Config.Locations)
	local expect = t.expect

	local function anyLocationId()
		for id in Locations.ById do
			return id
		end
		error("no locations configured")
	end

	-- First visit marks the location and returns its XP.
	t.test("first visit returns the configured XP and marks it", function()
		local id = anyLocationId()
		local data = { DiscoveredLocations = {} }
		local xp = Discovery.claim(data, id)
		expect.equal(xp, Locations.ById[id].DiscoverXP)
		expect.truthy(data.DiscoveredLocations[id])
	end)

	-- Second visit pays nothing.
	t.test("repeat visits return 0", function()
		local id = anyLocationId()
		local data = { DiscoveredLocations = {} }
		Discovery.claim(data, id)
		expect.equal(Discovery.claim(data, id), 0)
	end)

	-- Unknown ids (renamed or bogus zones) pay nothing and are not stored.
	t.test("unknown location ids return 0 and are not stored", function()
		local data = { DiscoveredLocations = {} }
		expect.equal(Discovery.claim(data, "not_a_place"), 0)
		expect.equal(data.DiscoveredLocations.not_a_place, nil)
	end)

	-- A profile from before this field existed still works.
	t.test("missing DiscoveredLocations table is created", function()
		local id = anyLocationId()
		local data = {}
		Discovery.claim(data, id)
		expect.truthy(data.DiscoveredLocations[id])
	end)
end
