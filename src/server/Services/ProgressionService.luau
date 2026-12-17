--!strict
-- ProgressionService: server-authoritative LARP XP and ranks.
-- Pays each rank's one-time reward (Ledger.claimRankRewards is idempotent) and
-- tells the client with a server-built Notify payload.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Ledger = require(script.Parent.Parent.Domain.Ledger)
local PlayerDataService = require(script.Parent.PlayerDataService)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Ranks = require(ReplicatedStorage.Shared.Config.Ranks)

local ProgressionService = {}

local notify: RemoteEvent

local function announceRankUp(player: Player, newRank: number, cashPaid: number)
	notify:FireClient(player, {
		Kind = "RankUp",
		Rank = newRank,
		Title = Ranks.List[newRank].Title,
		Cash = cashPaid,
		Unlocks = Ranks.List[newRank].Unlocks,
	})
end

-- Returns ok, reason.
function ProgressionService.grantXP(player: Player, amount: number, source: string): (boolean, string?)
	assert(type(source) == "string" and source ~= "", "grantXP needs a source label")
	if not PlayerDataService.isReady(player) then
		return false, "not_ready"
	end
	local ok, reason, oldRank, newRank, paid = PlayerDataService.update(player, function(data)
		local okXP, why, before, after = Ledger.addXP(data, amount)
		local cash = if okXP then Ledger.claimRankRewards(data) else 0
		return okXP, why, before, after, cash
	end)
	if ok and newRank > oldRank then
		announceRankUp(player, newRank, paid)
	end
	return ok, reason
end

function ProgressionService.init() end

function ProgressionService.start()
	notify = Remotes.get("Notify") :: RemoteEvent
	-- Catch up on rewards when rank thresholds changed since the player's last session.
	PlayerDataService.onReady(function(player)
		PlayerDataService.update(player, function(data)
			Ledger.claimRankRewards(data)
		end)
	end)
end

return ProgressionService
