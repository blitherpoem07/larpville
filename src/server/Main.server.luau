--!strict
-- Server entry point: the only server Script. Everything else is a ModuleScript.
-- Two-phase boot (LihFolk "Project Structure and Bootstrapping"):
--   1. require + init every service in order (no yielding, no remotes yet)
--   2. create remotes, then start every service (may yield, connects events)
-- Each phase is error-isolated and timed so one broken service is obvious.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local Remotes = require(ReplicatedStorage.Shared.Remotes)

local Services = script.Parent.Services

-- Order matters: dependencies first.
local ORDER = {
	"PlayerDataService",
	"SecurityService",
	"EconomyService",
	"ProgressionService",
	"SpawnService",
	"LocationService",
	"JobService",
	"CarIndexService",
	"PhotoService",
	"InstaLarpService",
	"DevService", -- Studio-only hooks; inert on live servers
}

local loaded: { { name: string, module: any } } = {}

local function phase(label: string, fn: (name: string, module: any) -> ())
	for _, entry in loaded do
		local started = os.clock()
		local ok, err = pcall(fn, entry.name, entry.module)
		local ms = (os.clock() - started) * 1000
		if not ok then
			warn(`[Boot] {entry.name}.{label} FAILED: {err}`)
		elseif ms > 50 then
			warn(`[Boot] {entry.name}.{label} took {string.format("%.0f", ms)} ms`)
		end
	end
end

for _, name in ORDER do
	local ok, module = pcall(require, Services:FindFirstChild(name))
	if ok then
		table.insert(loaded, { name = name, module = module })
	else
		warn(`[Boot] require {name} FAILED: {module}`)
	end
end

phase("init", function(_, module)
	if module.init then
		module.init()
	end
end)

Remotes.create()

phase("start", function(_, module)
	if module.start then
		module.start()
	end
end)

if not RunService:IsStudio() and ServerStorage:GetAttribute("TestProfileKey") ~= nil then
	warn("[Boot] Test flags are set on a live server")
end

print(`[Boot] MAYBACHS BOUNCING server ready ({#loaded}/{#ORDER} services)`)
