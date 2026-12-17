-- Tests for ServerScriptService.Server.Domain.CarIndex (weighted street spawns, discovery, achievements).
return function(t)
	local CarIndex = require(game:GetService("ServerScriptService").Server.Domain.CarIndex)
	local Cars = require(game:GetService("ReplicatedStorage").Shared.Config.Cars)
	local expect = t.expect

	local function makeData()
		return { CarIndex = {}, Achievements = {}, Clout = 0 }
	end

	t.test("pick follows spawn weights and never picks a zero-weight car", function()
		local counts = {}
		for i = 0, 999 do
			local id = CarIndex.pick(Cars.List, i / 1000)
			counts[id] = (counts[id] or 0) + 1
		end
		expect.equal(counts.velmont_sovereign_600, nil)
		expect.truthy((counts.sunline_cab or 0) > (counts.orsini_strada or 0))
		expect.truthy((counts.velmont_aria or 0) > 0)
	end)

	t.test("first discovery rewards by rarity; repeats reward nothing", function()
		local data = makeData()
		local first = CarIndex.discover(data, "orsini_strada", 100)
		expect.truthy(first.New)
		expect.equal(first.XP, Cars.Rarity.Rare.XP + Cars.Achievements[1].XP)
		expect.equal(first.Clout, Cars.Rarity.Rare.Clout + Cars.Achievements[1].Clout)
		expect.equal(first.Achievements[1], "first_find")
		expect.equal(data.CarIndex.orsini_strada, 100)
		local again = CarIndex.discover(data, "orsini_strada", 200)
		expect.falsy(again.New)
		expect.equal(again.XP, 0)
		expect.equal(data.CarIndex.orsini_strada, 100)
	end)

	t.test("unknown car ids are ignored", function()
		local data = makeData()
		local r = CarIndex.discover(data, "not_a_car", 1)
		expect.falsy(r.New)
		expect.equal(next(data.CarIndex), nil)
	end)

	t.test("collection milestones unlock once each", function()
		local data = makeData()
		local unlocked = {}
		for _, car in Cars.List do
			for _, a in CarIndex.discover(data, car.Id, 1).Achievements do
				table.insert(unlocked, a)
			end
		end
		expect.equal(#unlocked, #Cars.Achievements)
		expect.equal(CarIndex.count(data), #Cars.List)
	end)
end
