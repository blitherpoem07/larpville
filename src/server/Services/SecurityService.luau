--!strict
-- SecurityService: connects every client -> server remote through Guard
-- (rate limit, shape check, busy lock, contained errors) and counts violations
-- per player. Logs one summary per interval instead of one warn per request.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Guard = require(script.Parent.Parent.Domain.Guard)
local RateLimiter = require(ReplicatedStorage.Shared.Util.RateLimiter)
local Remotes = require(ReplicatedStorage.Shared.Remotes)

local SUMMARY_INTERVAL = 60

local SecurityService = {}

local violations: { [number]: { [string]: number } } = {}
local limiters: { any } = {}

local function record(player: Player, kind: string)
	local entry = violations[player.UserId]
	if not entry then
		entry = {}
		violations[player.UserId] = entry
	end
	entry[kind] = (entry[kind] or 0) + 1
end

export type ConnectSpec = {
	capacity: number, -- burst size
	refillPerSecond: number, -- sustained rate (set 1.5x to 2x the fastest honest use)
	validate: ((...any) -> boolean)?,
	handler: (player: Player, ...any) -> (),
}

-- The only sanctioned way to listen to a client -> server remote.
function SecurityService.connect(remoteName: string, spec: ConnectSpec)
	local remote = Remotes.get(remoteName)
	local limiter = RateLimiter.new(spec.capacity, spec.refillPerSecond)
	table.insert(limiters, limiter)
	local wrapped = Guard.wrap({
		name = remoteName,
		limiter = limiter,
		validate = spec.validate,
		handler = spec.handler :: any,
		onViolation = function(player, kind)
			record(player, `{remoteName}:{kind}`)
		end,
	})
	if remote:IsA("RemoteEvent") then
		remote.OnServerEvent:Connect(wrapped)
	else
		error(`SecurityService.connect supports RemoteEvents only ({remoteName})`)
	end
end

function SecurityService.violationsFor(player: Player): { [string]: number }
	return violations[player.UserId] or {}
end

function SecurityService.init() end

function SecurityService.start()
	Players.PlayerRemoving:Connect(function(player)
		violations[player.UserId] = nil
		for _, limiter in limiters do
			limiter:remove(player.UserId)
		end
	end)
	task.spawn(function()
		while true do
			task.wait(SUMMARY_INTERVAL)
			for userId, kinds in violations do
				local parts = {}
				for kind, count in kinds do
					table.insert(parts, `{kind}={count}`)
				end
				warn(`[Security] user {userId}: {table.concat(parts, " ")}`)
			end
		end
	end)
end

return SecurityService
