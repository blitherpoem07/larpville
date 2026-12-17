-- Tests for ServerScriptService.Server.Domain.Ledger (server-authoritative cash and XP math).
return function(t)
	local Ledger = require(game:GetService("ServerScriptService").Server.Domain.Ledger)
	local Economy = require(game:GetService("ReplicatedStorage").Shared.Config.Economy)
	local Ranks = require(game:GetService("ReplicatedStorage").Shared.Config.Ranks)
	local expect = t.expect

	local function makeData(cash, xp)
		return { Cash = cash or 0, LarpXP = xp or 0 }
	end

	-- Earning adds the exact amount.
	t.test("addCash adds a positive integer", function()
		local data = makeData(250)
		local ok = Ledger.addCash(data, 40)
		expect.truthy(ok)
		expect.equal(data.Cash, 290)
	end)

	-- Bad amounts change nothing and say why.
	t.test("addCash rejects zero, negative, fractional and NaN amounts", function()
		for _, bad in { 0, -5, 1.5, 0 / 0, math.huge } do
			local data = makeData(100)
			local ok, reason = Ledger.addCash(data, bad)
			expect.falsy(ok)
			expect.equal(reason, "invalid")
			expect.equal(data.Cash, 100)
		end
	end)

	-- Cash never grows past the configured cap.
	t.test("addCash clamps at Economy.MaxCash", function()
		local data = makeData(Economy.MaxCash - 1)
		local ok = Ledger.addCash(data, 50)
		expect.truthy(ok)
		expect.equal(data.Cash, Economy.MaxCash)
	end)

	-- Spending deducts the exact amount.
	t.test("spendCash deducts when affordable", function()
		local data = makeData(250)
		local ok = Ledger.spendCash(data, 250)
		expect.truthy(ok)
		expect.equal(data.Cash, 0)
	end)

	-- Spending more than the balance fails and leaves the balance intact.
	t.test("spendCash refuses when balance is too low", function()
		local data = makeData(37)
		local ok, reason = Ledger.spendCash(data, 38)
		expect.falsy(ok)
		expect.equal(reason, "insufficient")
		expect.equal(data.Cash, 37)
	end)

	-- A negative spend must not become a hidden grant.
	t.test("spendCash rejects negative amounts", function()
		local data = makeData(10)
		local ok, reason = Ledger.spendCash(data, -1000)
		expect.falsy(ok)
		expect.equal(reason, "invalid")
		expect.equal(data.Cash, 10)
	end)

	-- XP gain reports the rank before and after.
	t.test("addXP reports a rank up when crossing a threshold", function()
		local need = Ranks.List[2].XP
		local data = makeData(0, need - 1)
		local ok, _, oldRank, newRank = Ledger.addXP(data, 1)
		expect.truthy(ok)
		expect.equal(data.LarpXP, need)
		expect.equal(oldRank, 1)
		expect.equal(newRank, 2)
	end)

	-- Invalid XP changes nothing.
	t.test("addXP rejects invalid amounts", function()
		local data = makeData(0, 10)
		local ok, reason = Ledger.addXP(data, -10)
		expect.falsy(ok)
		expect.equal(reason, "invalid")
		expect.equal(data.LarpXP, 10)
	end)

	-- Jumping several ranks pays every skipped rank's reward once.
	t.test("claimRankRewards pays each newly reached rank once", function()
		local data = makeData(0, Ranks.List[4].XP)
		data.RankRewardsClaimed = 1
		local paid = Ledger.claimRankRewards(data)
		local expected = Ranks.List[2].Reward.Cash + Ranks.List[3].Reward.Cash + Ranks.List[4].Reward.Cash
		expect.equal(paid, expected)
		expect.equal(data.Cash, expected)
		expect.equal(data.RankRewardsClaimed, 4)
	end)

	-- Calling again without new XP pays nothing (no duplicate reward claims).
	t.test("claimRankRewards is idempotent", function()
		local data = makeData(0, Ranks.List[3].XP)
		data.RankRewardsClaimed = 1
		Ledger.claimRankRewards(data)
		local cashAfterFirst = data.Cash
		local paid = Ledger.claimRankRewards(data)
		expect.equal(paid, 0)
		expect.equal(data.Cash, cashAfterFirst)
	end)

	-- Missing or corrupt claim markers never pay rewards below the current rank twice.
	t.test("claimRankRewards treats a missing marker as rank 1", function()
		local data = makeData(0, Ranks.List[2].XP)
		local paid = Ledger.claimRankRewards(data)
		expect.equal(paid, Ranks.List[2].Reward.Cash)
		expect.equal(data.RankRewardsClaimed, 2)
	end)

	-- Clout only moves through the ledger.
	t.test("addClout adds whole numbers and rejects bad amounts", function()
		local data = { Clout = 5 }
		expect.truthy((Ledger.addClout(data, 3)))
		expect.equal(data.Clout, 8)
		for _, bad in { 0, -1, 1.5, 0 / 0, math.huge } do
			expect.falsy((Ledger.addClout(data, bad)))
		end
		expect.equal(data.Clout, 8)
	end)
end
