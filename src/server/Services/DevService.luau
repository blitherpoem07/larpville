--!strict
-- DevService: Studio-only test hooks for the command bar / MCP, so tests reach the
-- real running services (the command bar runs in its own Luau VM and module cache).
-- Exists ONLY when RunService:IsStudio(); lives in ServerStorage, which never replicates.
-- Usage: game.ServerStorage.MB_Dev:Invoke("grantCash", userId, 100)
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local EconomyService = require(script.Parent.EconomyService)
local InstaLarpService = require(script.Parent.InstaLarpService)
local JobService = require(script.Parent.JobService)
local PhotoService = require(script.Parent.PhotoService)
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
	-- job(player, "valet" | "keys" | "park"): same handler as the prompt.
	job = function(player, which)
		JobService._devTrigger(player, which)
		return player:GetAttribute("JobStep"), player:GetAttribute("JobTasksDone")
	end,
	-- Teleports the character next to the current job target (stand, car or bay).
	gotoJob = function(player)
		local target = JobService._devTarget(player)
		if target and player.Character then
			player.Character:PivotTo(CFrame.new(target + Vector3.new(2, 3, 0)))
		end
		return target
	end,
	photo = function(player)
		PhotoService._devShutter(player)
	end,
	-- Adds a camera-roll photo of a known subject, so the post path can be tested anywhere.
	addPhoto = function(player, followers)
		return PlayerDataService.update(player, function(data)
			table.insert(data.Photos, { Id = "dev_photo", At = os.time(), Followers = tonumber(followers) or 100 })
			data.LastPostAt = 0
			return #data.Photos
		end)
	end,
	post = function(player)
		InstaLarpService._devPost(player)
		return player:GetAttribute("Followers"), player:GetAttribute("Posts")
	end,
	payIncome = function(player)
		InstaLarpService._devPayIncome()
		return player:GetAttribute("Cash")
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
