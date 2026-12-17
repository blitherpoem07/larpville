--!strict
-- DevService: Studio-only test hooks for the command bar / MCP, so tests reach the
-- real running services (the command bar runs in its own Luau VM and module cache).
-- Exists ONLY when RunService:IsStudio(); lives in ServerStorage, which never replicates.
-- Usage: game.ServerStorage.MB_Dev:Invoke("grantCash", userId, 100)
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local EconomyService = require(script.Parent.EconomyService)
local PlayerDataService = require(script.Parent.PlayerDataService)
local ProgressionService = require(script.Parent.ProgressionService)

local DevService = {}

local COMMANDS: { [string]: (player: Player, ...any) -> ...any } = {
	grantCash = function(player, amount)
		return EconomyService.grantCash(player, amount, "dev")
	end,
	spendCash = function(player, amount)
		return EconomyService.spendCash(player, amount, "dev")
	end,
	grantXP = function(player, amount)
		return ProgressionService.grantXP(player, amount, "dev")
	end,
	save = function(player)
		return PlayerDataService.saveNow(player)
	end,
	data = function(player)
		return PlayerDataService.get(player)
	end,
}

function DevService.init() end

function DevService.start()
	if not RunService:IsStudio() then
		return
	end
	local fn = Instance.new("BindableFunction")
	fn.Name = "MB_Dev"
	fn.OnInvoke = function(command: string, userId: number, ...: any)
		local handler = COMMANDS[command]
		local player = Players:GetPlayerByUserId(userId)
		if not handler or not player then
			return false, "unknown command or player"
		end
		return handler(player, ...)
	end
	fn.Parent = ServerStorage
	print("[Dev] Studio dev hooks ready: ServerStorage.MB_Dev")
end

return DevService
