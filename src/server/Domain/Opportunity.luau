--!strict
-- Pure LARP photo-opportunity rules: requirements, cooldowns, risk of getting caught.
-- A successful photo pays Clout now and is stored in data.Photos with the followers
-- it can earn; InstaLARP (Phase 4) turns those photos into posts and followers.
local Ledger = require(script.Parent.Ledger)
local OpportunityRules = require(game:GetService("ReplicatedStorage").Shared.OpportunityRules)

local Opportunity = {}

Opportunity.MAX_PHOTOS = 30

export type Context = OpportunityRules.Context

local function cooldowns(data: any): { [string]: number }
	if type(data.OpportunityCooldowns) ~= "table" then
		data.OpportunityCooldowns = {}
	end
	return data.OpportunityCooldowns
end

local meets = OpportunityRules.meets

-- Returns ok, reason ("requirement" | "cooldown"), secondsLeft.
function Opportunity.check(data: any, opp: any, nowEpoch: number, ctx: Context): (boolean, string?, number?)
	if not meets(opp, ctx) then
		return false, "requirement", nil
	end
	local untilTime = cooldowns(data)[opp.Id]
	if type(untilTime) == "number" and nowEpoch < untilTime then
		return false, "cooldown", math.ceil(untilTime - nowEpoch)
	end
	return true, nil, nil
end

-- First eligible opportunity in list order, or nil with "cooldown" (and seconds) or "nothing".
function Opportunity.pick(data: any, list: { any }, nowEpoch: number, ctx: Context): (any, string?, number?)
	local soonest: number? = nil
	for _, opp in list do
		local ok, reason, wait = Opportunity.check(data, opp, nowEpoch, ctx)
		if ok then
			return opp, nil, nil
		elseif reason == "cooldown" and wait and (soonest == nil or wait < soonest) then
			soonest = wait
		end
	end
	if soonest then
		return nil, "cooldown", soonest
	end
	return nil, "nothing", nil
end

-- roll in [0, 1): below CatchChance means caught. XP is returned for the caller to grant
-- through ProgressionService (rank-up rewards); Clout is applied here.
function Opportunity.resolve(data: any, opp: any, nowEpoch: number, roll: number)
	cooldowns(data)[opp.Id] = nowEpoch + opp.CooldownSeconds
	if roll < opp.CatchChance then
		return { Caught = true, Penalty = opp.CaughtPenalty, Clout = 0, XP = 0 }
	end
	if opp.Clout > 0 then
		Ledger.addClout(data, opp.Clout)
	end
	if type(data.Photos) ~= "table" then
		data.Photos = {}
	end
	table.insert(data.Photos, { Id = opp.Id, At = nowEpoch, Followers = opp.Followers })
	while #data.Photos > Opportunity.MAX_PHOTOS do
		table.remove(data.Photos, 1)
	end
	return { Caught = false, Penalty = nil, Clout = opp.Clout, XP = opp.XP }
end

return table.freeze(Opportunity)
