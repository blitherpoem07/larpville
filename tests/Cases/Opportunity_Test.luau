-- Tests for ServerScriptService.Server.Domain.Opportunity (LARP photo opportunities: rules, risk, rewards).
return function(t)
	local Opportunity = require(game:GetService("ServerScriptService").Server.Domain.Opportunity)
	local expect = t.expect

	local SAFE = {
		Id = "safe_spot",
		LocationId = "loc_a",
		Clout = 3,
		Followers = 10,
		XP = 5,
		CatchChance = 0,
		CooldownSeconds = 60,
	}
	local RISKY = {
		Id = "risky_car",
		Job = "valet",
		JobStep = "park",
		Clout = 12,
		Followers = 60,
		XP = 20,
		CatchChance = 0.3,
		CaughtPenalty = "fired",
		CooldownSeconds = 90,
	}

	local function newData()
		return { Clout = 0, OpportunityCooldowns = {}, Photos = {} }
	end

	-- Location requirement.
	t.test("check needs the right location", function()
		expect.truthy((Opportunity.check(newData(), SAFE, 0, { LocationId = "loc_a" })))
		local ok, reason = Opportunity.check(newData(), SAFE, 0, { LocationId = "loc_b" })
		expect.falsy(ok)
		expect.equal(reason, "requirement")
	end)

	-- Job and job step requirement.
	t.test("check needs the job and step", function()
		expect.truthy((Opportunity.check(newData(), RISKY, 0, { JobId = "valet", JobStep = "park" })))
		expect.falsy((Opportunity.check(newData(), RISKY, 0, { JobId = "valet", JobStep = "pickup" })))
		expect.falsy((Opportunity.check(newData(), RISKY, 0, {})))
	end)

	-- Success pays clout, sets a cooldown and records the photo for InstaLARP.
	t.test("resolve on success adds clout, cooldown and a photo record", function()
		local data = newData()
		local result = Opportunity.resolve(data, SAFE, 1000, 0.99)
		expect.falsy(result.Caught)
		expect.equal(result.Clout, 3)
		expect.equal(result.XP, 5)
		expect.equal(data.Clout, 3)
		expect.equal(data.OpportunityCooldowns.safe_spot, 1060)
		expect.equal(#data.Photos, 1)
		expect.equal(data.Photos[1].Id, "safe_spot")
		expect.equal(data.Photos[1].Followers, 10)
		expect.equal(data.Photos[1].At, 1000)
	end)

	-- Caught: no rewards, penalty reported, cooldown still applies.
	t.test("resolve when caught pays nothing and reports the penalty", function()
		local data = newData()
		local result = Opportunity.resolve(data, RISKY, 1000, 0.1)
		expect.truthy(result.Caught)
		expect.equal(result.Penalty, "fired")
		expect.equal(result.Clout, 0)
		expect.equal(result.XP, 0)
		expect.equal(data.Clout, 0)
		expect.equal(#data.Photos, 0)
		expect.equal(data.OpportunityCooldowns.risky_car, 1090)
	end)

	-- Cooldown blocks repeats.
	t.test("check refuses during cooldown with seconds left", function()
		local data = newData()
		Opportunity.resolve(data, SAFE, 1000, 0.99)
		local ok, reason, wait = Opportunity.check(data, SAFE, 1020, { LocationId = "loc_a" })
		expect.falsy(ok)
		expect.equal(reason, "cooldown")
		expect.equal(wait, 40)
	end)

	-- Pick returns the first eligible entry in list order.
	t.test("pick prefers list order among eligible opportunities", function()
		local ctx = { LocationId = "loc_a", JobId = "valet", JobStep = "park" }
		local opp = Opportunity.pick(newData(), { RISKY, SAFE }, 0, ctx)
		expect.equal(opp.Id, "risky_car")
	end)

	-- Pick explains why nothing is available.
	t.test("pick returns nil with cooldown when the only match is cooling down", function()
		local data = newData()
		Opportunity.resolve(data, SAFE, 1000, 0.99)
		local opp, reason, wait = Opportunity.pick(data, { RISKY, SAFE }, 1010, { LocationId = "loc_a" })
		expect.equal(opp, nil)
		expect.equal(reason, "cooldown")
		expect.equal(wait, 50)
		local opp2, reason2 = Opportunity.pick(newData(), { RISKY, SAFE }, 0, { LocationId = "nowhere" })
		expect.equal(opp2, nil)
		expect.equal(reason2, "nothing")
	end)

	-- The camera roll is capped so saves stay small.
	t.test("photo records are capped, oldest dropped first", function()
		local data = newData()
		for i = 1, Opportunity.MAX_PHOTOS + 5 do
			data.OpportunityCooldowns = {}
			Opportunity.resolve(data, SAFE, i, 0.99)
		end
		expect.equal(#data.Photos, Opportunity.MAX_PHOTOS)
		expect.equal(data.Photos[1].At, 6)
	end)

	-- Old profiles without the new tables still work.
	t.test("missing tables are created", function()
		local data = { Clout = 0 }
		expect.truthy((Opportunity.check(data, SAFE, 0, { LocationId = "loc_a" })))
		Opportunity.resolve(data, SAFE, 0, 0.99)
		expect.equal(#data.Photos, 1)
	end)
end
