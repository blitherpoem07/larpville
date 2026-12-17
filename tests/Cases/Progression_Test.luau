-- Tests for ReplicatedStorage.Shared.Progression (XP -> LARP rank math).
return function(t)
	local Shared = game:GetService("ReplicatedStorage").Shared
	local Progression = require(Shared.Progression)
	local Ranks = require(Shared.Config.Ranks)
	local expect = t.expect

	-- The design calls for exactly 20 ranks, Broke Boy to LARP GOD.
	t.test("config defines 20 ranks from Broke Boy to LARP GOD", function()
		expect.equal(#Ranks.List, 20)
		expect.equal(Ranks.List[1].Title, "Broke Boy")
		expect.equal(Ranks.List[20].Title, "LARP GOD")
	end)

	-- Thresholds must strictly increase, starting at 0 XP.
	t.test("rank thresholds start at 0 and strictly increase", function()
		expect.equal(Ranks.List[1].XP, 0)
		for i = 2, #Ranks.List do
			expect.truthy(Ranks.List[i].XP > Ranks.List[i - 1].XP)
		end
	end)

	-- A new player with 0 XP is rank 1.
	t.test("0 XP is rank 1", function()
		expect.equal(Progression.rankForXP(0), 1)
	end)

	-- One XP below the rank 2 threshold is still rank 1; reaching it is rank 2.
	t.test("reaching a threshold exactly promotes", function()
		local need = Ranks.List[2].XP
		expect.equal(Progression.rankForXP(need - 1), 1)
		expect.equal(Progression.rankForXP(need), 2)
	end)

	-- Huge XP caps at the final rank.
	t.test("XP beyond the last threshold stays at rank 20", function()
		expect.equal(Progression.rankForXP(Ranks.List[20].XP * 100), 20)
	end)

	-- Garbage input never crashes and never grants a rank.
	t.test("negative, NaN and infinite XP resolve to rank 1", function()
		expect.equal(Progression.rankForXP(-50), 1)
		expect.equal(Progression.rankForXP(0 / 0), 1)
		expect.equal(Progression.rankForXP(math.huge), 1)
	end)

	-- info() reports how far into the current rank the player is.
	t.test("info reports progress toward the next rank", function()
		local low, high = Ranks.List[2].XP, Ranks.List[3].XP
		local mid = low + (high - low) / 2
		local info = Progression.info(mid)
		expect.equal(info.Rank, 2)
		expect.equal(info.Title, Ranks.List[2].Title)
		expect.equal(info.NextAt, high)
		expect.near(info.Fraction, 0.5, 1e-9)
	end)

	-- At max rank there is no next threshold and the bar is full.
	t.test("info at max rank has no next threshold and fraction 1", function()
		local info = Progression.info(Ranks.List[20].XP + 5)
		expect.equal(info.Rank, 20)
		expect.equal(info.NextAt, nil)
		expect.equal(info.Fraction, 1)
	end)
end
