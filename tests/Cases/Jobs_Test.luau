-- Tests for Config.Jobs and Config.Opportunities (content tables the services trust).
return function(t)
	local Shared = game:GetService("ReplicatedStorage").Shared
	local Jobs = require(Shared.Config.Jobs)
	local Opportunities = require(Shared.Config.Opportunities)
	local Locations = require(Shared.Config.Locations)
	local expect = t.expect

	local function isWhole(n)
		return type(n) == "number" and n >= 0 and n == math.floor(n)
	end

	-- The valet job exists and its numbers are sane.
	t.test("valet job is configured with whole-number pay and limits", function()
		local valet = Jobs.ById.valet
		expect.truthy(valet)
		for _, key in { "PayPerTask", "XPPerTask", "MaxTasksPerShift", "CooldownSeconds", "FiredCooldownSeconds" } do
			expect.truthy(isWhole(valet[key]))
		end
		expect.truthy(valet.FiredCooldownSeconds > valet.CooldownSeconds)
		expect.truthy(Locations.ById[valet.LocationId])
	end)

	-- Every opportunity has a real requirement and valid numbers.
	t.test("opportunities have ids, requirements and valid rewards", function()
		local seen = {}
		for _, opp in Opportunities.List do
			expect.falsy(seen[opp.Id])
			seen[opp.Id] = true
			expect.truthy(opp.LocationId or opp.Job)
			if opp.LocationId then
				expect.truthy(Locations.ById[opp.LocationId])
			end
			if opp.Job then
				expect.truthy(Jobs.ById[opp.Job])
			end
			for _, key in { "Clout", "Followers", "XP", "CooldownSeconds" } do
				expect.truthy(isWhole(opp[key]))
			end
			expect.truthy(opp.CatchChance >= 0 and opp.CatchChance < 1)
			expect.truthy(type(opp.Name) == "string" and opp.Name ~= "")
		end
	end)
end
