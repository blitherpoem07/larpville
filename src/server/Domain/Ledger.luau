--!strict
-- Pure, synchronous cash and XP mutations on a profile's Data table.
-- All-or-nothing: on failure nothing changes. The only place balances move.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Economy = require(ReplicatedStorage.Shared.Config.Economy)
local Progression = require(ReplicatedStorage.Shared.Progression)
local Ranks = require(ReplicatedStorage.Shared.Config.Ranks)
local Validate = require(ReplicatedStorage.Shared.Util.Validate)

local Ledger = {}

function Ledger.addCash(data: any, amount: number): (boolean, string?)
	if not Validate.isPositiveInteger(amount) then
		return false, "invalid"
	end
	data.Cash = math.min(Economy.MaxCash, data.Cash + amount)
	return true, nil
end

function Ledger.spendCash(data: any, amount: number): (boolean, string?)
	if not Validate.isPositiveInteger(amount) then
		return false, "invalid"
	end
	if data.Cash < amount then
		return false, "insufficient"
	end
	data.Cash -= amount
	return true, nil
end

function Ledger.addXP(data: any, amount: number): (boolean, string?, number, number)
	local oldRank = Progression.rankForXP(data.LarpXP)
	if not Validate.isPositiveInteger(amount) then
		return false, "invalid", oldRank, oldRank
	end
	data.LarpXP = math.min(Economy.MaxXP, data.LarpXP + amount)
	return true, nil, oldRank, Progression.rankForXP(data.LarpXP)
end

function Ledger.addClout(data: any, amount: number): (boolean, string?)
	if not Validate.isPositiveInteger(amount) then
		return false, "invalid"
	end
	data.Clout = math.min(Economy.MaxClout, (tonumber(data.Clout) or 0) + amount)
	return true, nil
end

function Ledger.addFollowers(data: any, amount: number): (boolean, string?)
	if not Validate.isPositiveInteger(amount) then
		return false, "invalid"
	end
	data.Followers = math.min(Economy.MaxFollowers, data.Followers + amount)
	return true, nil
end

-- Pays the one-time cash reward for every rank reached but not yet rewarded.
-- Idempotent: RankRewardsClaimed records the highest rank already paid.
function Ledger.claimRankRewards(data: any): number
	local rank = Progression.rankForXP(data.LarpXP)
	local claimed = tonumber(data.RankRewardsClaimed) or 1
	if claimed ~= claimed or claimed < 1 then
		claimed = 1
	end
	local paid = 0
	for r = math.floor(claimed) + 1, rank do
		paid += Ranks.List[r].Reward.Cash
	end
	if paid > 0 then
		data.Cash = math.min(Economy.MaxCash, data.Cash + paid)
	end
	data.RankRewardsClaimed = math.max(math.floor(claimed), rank)
	return paid
end

return table.freeze(Ledger)

