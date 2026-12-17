--!strict
-- EconomyService: server-authoritative Cash. Every grant and spend goes through here,
-- with a source/sink label for later analytics. Amounts come from server config,
-- never from client payloads.
local Ledger = require(script.Parent.Parent.Domain.Ledger)
local PlayerDataService = require(script.Parent.PlayerDataService)

local EconomyService = {}

-- Returns ok, reason ("invalid" | "insufficient" | "not_ready").
function EconomyService.grantCash(player: Player, amount: number, source: string): (boolean, string?)
	assert(type(source) == "string" and source ~= "", "grantCash needs a source label")
	if not PlayerDataService.isReady(player) then
		return false, "not_ready"
	end
	return PlayerDataService.update(player, function(data)
		local ok, reason = Ledger.addCash(data, amount)
		if ok then
			data.Stats.CashEarned += amount
		end
		return ok, reason
	end)
end

function EconomyService.spendCash(player: Player, amount: number, sink: string): (boolean, string?)
	assert(type(sink) == "string" and sink ~= "", "spendCash needs a sink label")
	if not PlayerDataService.isReady(player) then
		return false, "not_ready"
	end
	return PlayerDataService.update(player, function(data)
		return Ledger.spendCash(data, amount)
	end)
end

function EconomyService.getCash(player: Player): number?
	local data = PlayerDataService.get(player)
	return if data then data.Cash else nil
end

function EconomyService.init() end
function EconomyService.start() end

return EconomyService
