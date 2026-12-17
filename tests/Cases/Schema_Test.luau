-- Tests for ServerScriptService.Server.Data.Schema (profile defaults and migrations).
return function(t)
	local Schema = require(game:GetService("ServerScriptService").Server.Data.Schema)
	local Economy = require(game:GetService("ReplicatedStorage").Shared.Config.Economy)
	local expect = t.expect

	-- New players start broke but equipped, per the design brief.
	t.test("newProfile matches the starting configuration", function()
		local p = Schema.newProfile()
		expect.equal(p.Schema, Schema.VERSION)
		expect.equal(p.Cash, Economy.StartingCash)
		expect.equal(p.Cash, 250)
		expect.equal(p.Followers, 0)
		expect.equal(p.Clout, 0)
		expect.equal(p.LarpXP, 0)
		expect.equal(p.ClaimedNetWorth, 0)
		expect.truthy(p.Inventory.starter_phone)
		expect.truthy(p.Inventory.starter_outfit)
		expect.truthy(p.OwnedProperties.starter_apartment)
		expect.truthy(p.UnlockedLocations.beverly_hills)
		expect.equal(type(p.CompletedOpportunities), "table")
		expect.equal(type(p.Stats), "table")
		expect.equal(type(p.DiscoveredLocations), "table")
		expect.equal(type(p.JobCooldowns), "table")
		expect.equal(type(p.OpportunityCooldowns), "table")
		expect.equal(type(p.Photos), "table")
	end)

	-- Each call returns an independent copy.
	t.test("newProfile returns independent tables", function()
		local a = Schema.newProfile()
		a.Inventory.hacked = true
		a.Cash = 999999
		local b = Schema.newProfile()
		expect.equal(b.Inventory.hacked, nil)
		expect.equal(b.Cash, Economy.StartingCash)
	end)

	-- Saved values survive migration untouched.
	t.test("migrate keeps saved values", function()
		local saved = Schema.newProfile()
		saved.Cash = 37
		saved.ClaimedNetWorth = 400000000
		local out = Schema.migrate(saved)
		expect.equal(out.Cash, 37)
		expect.equal(out.ClaimedNetWorth, 400000000)
	end)

	-- Fields added after a save was written are filled with defaults.
	t.test("migrate fills missing fields with defaults", function()
		local saved = Schema.newProfile()
		saved.Stats = nil
		saved.Clout = nil
		local out = Schema.migrate(saved)
		expect.equal(out.Clout, 0)
		expect.equal(type(out.Stats), "table")
	end)

	-- Data from a newer release must never be loaded (and later overwritten).
	t.test("migrate refuses data from a newer schema", function()
		local saved = Schema.newProfile()
		saved.Schema = Schema.VERSION + 1
		expect.throws(function()
			Schema.migrate(saved)
		end)
	end)

	-- Corrupt data is refused, not replaced with defaults.
	t.test("migrate refuses non-table data", function()
		expect.throws(function()
			Schema.migrate("corrupt" :: any)
		end)
	end)
end
