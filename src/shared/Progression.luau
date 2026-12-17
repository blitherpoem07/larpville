--!strict
-- Pure XP -> rank math, shared so the HUD shows the same rank the server grants.
local Ranks = require(script.Parent.Config.Ranks)

local Progression = {}

export type Info = {
	Rank: number,
	Title: string,
	XP: number,
	CurrentAt: number,
	NextAt: number?,
	Fraction: number,
}

local function sanitize(xp: number): number
	if type(xp) ~= "number" or xp ~= xp or xp == math.huge or xp == -math.huge or xp < 0 then
		return 0
	end
	return xp
end

function Progression.rankForXP(xp: number): number
	local value = sanitize(xp)
	local rank = 1
	for i, entry in Ranks.List do
		if value >= entry.XP then
			rank = i
		else
			break
		end
	end
	return rank
end

function Progression.info(xp: number): Info
	local value = sanitize(xp)
	local rank = Progression.rankForXP(value)
	local current = Ranks.List[rank]
	local nextEntry = Ranks.List[rank + 1]
	local fraction = 1
	if nextEntry then
		fraction = (value - current.XP) / (nextEntry.XP - current.XP)
	end
	return {
		Rank = rank,
		Title = current.Title,
		XP = value,
		CurrentAt = current.XP,
		NextAt = if nextEntry then nextEntry.XP else nil,
		Fraction = fraction,
	}
end

return table.freeze(Progression)
