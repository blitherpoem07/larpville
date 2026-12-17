--!strict
-- Client entry point: the only client Script. Controllers render server-owned
-- state and send intent only; they never decide money, XP or inventory.
local Controllers = script.Parent.Controllers

local ORDER = {
	"HUDController",
	"LocationController",
	"JobController",
	"PhoneController",
}

local loaded = {}
for _, name in ORDER do
	local ok, module = pcall(require, Controllers:FindFirstChild(name))
	if ok then
		table.insert(loaded, { name = name, module = module })
	else
		warn(`[ClientBoot] require {name} FAILED: {module}`)
	end
end

for _, label in { "init", "start" } do
	for _, entry in loaded do
		local fn = entry.module[label]
		if fn then
			local ok, err = pcall(fn)
			if not ok then
				warn(`[ClientBoot] {entry.name}.{label} FAILED: {err}`)
			end
		end
	end
end
