--!strict
-- SpawnService: characters spawn only once the player's device has loaded
-- (Player.Presence == Connected, which also covers pre-roll ads) AND their data
-- is ready, so nobody walks around with placeholder stats. Respawns after death.
local Players = game:GetService("Players")

local PlayerDataService = require(script.Parent.PlayerDataService)

local RESPAWN_DELAY = 3

local SpawnService = {}

local function waitForConnected(player: Player)
	local ok, presence = pcall(function()
		return (player :: any).Presence
	end)
	if not ok or presence == nil then
		return -- engine without Presence: nothing to wait for
	end
	while player.Parent and (player :: any).Presence ~= Enum.PlayerPresence.Connected do
		player:GetPropertyChangedSignal("Presence"):Wait()
	end
end

local function loadCharacter(player: Player)
	if player.Parent then
		player:LoadCharacterAsync()
	end
end

local function onCharacterAdded(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10) :: Humanoid?
	if not humanoid then
		return
	end
	humanoid.Died:Once(function()
		task.wait(RESPAWN_DELAY)
		if player.Parent and player.Character == character then
			loadCharacter(player)
		end
	end)
end

function SpawnService.init()
	Players.CharacterAutoLoads = false
end

function SpawnService.start()
	Players.PlayerAdded:Connect(function(player)
		player.CharacterAdded:Connect(function(character)
			onCharacterAdded(player, character)
		end)
	end)
	for _, player in Players:GetPlayers() do
		player.CharacterAdded:Connect(function(character)
			onCharacterAdded(player, character)
		end)
	end
	PlayerDataService.onReady(function(player)
		waitForConnected(player)
		if not player.Character then
			loadCharacter(player)
		end
	end)
end

return SpawnService
