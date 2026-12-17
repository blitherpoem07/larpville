-- Tests for ReplicatedStorage.Shared.Config.Locations (the Beverly Hills location list).
return function(t)
	local Locations = require(game:GetService("ReplicatedStorage").Shared.Config.Locations)
	local expect = t.expect

	-- Every location the design brief requires for Beverly Hills exists.
	t.test("Beverly Hills required locations are configured", function()
		for _, id in
			{
				"bh_rodeo_drive",
				"bh_starter_apartments",
				"bh_mansion_hill",
				"bh_car_dealership",
				"bh_watch_boutique",
				"bh_clothing_store",
				"bh_nightclub",
				"bh_restaurant",
				"bh_valet",
				"bh_fountain_plaza",
			}
		do
			expect.truthy(Locations.ById[id] ~= nil)
		end
	end)

	-- Every entry is complete and pays a sane, non-negative integer XP.
	t.test("entries have a name and integer XP", function()
		for id, loc in Locations.ById do
			expect.equal(loc.Id, id)
			expect.truthy(type(loc.Name) == "string" and #loc.Name > 0)
			expect.truthy(loc.DiscoverXP >= 0 and loc.DiscoverXP % 1 == 0)
		end
	end)
end
