--!strict
-- Requirement check for a LARP opportunity, shared so the camera viewfinder can show
-- what is available. The server (Domain.Opportunity) is the one that decides and pays.
export type Context = { LocationId: string?, JobId: string?, JobStep: string? }

local OpportunityRules = {}

function OpportunityRules.meets(opp: any, ctx: Context): boolean
	if opp.LocationId and ctx.LocationId ~= opp.LocationId then
		return false
	end
	if opp.Job and ctx.JobId ~= opp.Job then
		return false
	end
	if opp.JobStep and ctx.JobStep ~= opp.JobStep then
		return false
	end
	return true
end

return table.freeze(OpportunityRules)
