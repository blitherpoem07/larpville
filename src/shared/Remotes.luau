--!strict
-- Every remote in the game, in one list. The server creates them (Remotes.create)
-- after all services have registered; clients only look them up (Remotes.get).
-- Direction notes are documentation for reviewers; handlers live in services and
-- every client -> server handler must go through SecurityService.connect.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local FOLDER_NAME = "MB_Remotes"

local LIST: { [string]: { Class: string, Direction: string } } = {
	-- server -> client: toasts and moments (rank up, rewards). Payload built by the server.
	Notify = { Class = "RemoteEvent", Direction = "ServerToClient" },
	-- client -> server: phone camera shutter. No arguments; the server decides what was in the shot.
	TakePhoto = { Class = "RemoteEvent", Direction = "ClientToServer" },
	RequestInstaLARP = { Class = "RemoteEvent", Direction = "ClientToServer" },
	PublishPhoto = { Class = "RemoteEvent", Direction = "ClientToServer" },
	InstaLARPState = { Class = "RemoteEvent", Direction = "ServerToClient" },
}

local Remotes = {}

function Remotes.create(): Folder
	assert(RunService:IsServer(), "Remotes.create is server-only")
	local folder = ReplicatedStorage:FindFirstChild(FOLDER_NAME)
	if folder then
		folder:Destroy()
	end
	local newFolder = Instance.new("Folder")
	newFolder.Name = FOLDER_NAME
	for name, spec in LIST do
		local remote = Instance.new(spec.Class)
		remote.Name = name
		remote.Parent = newFolder
	end
	newFolder.Parent = ReplicatedStorage
	return newFolder
end

function Remotes.get(name: string): Instance
	assert(LIST[name], `unknown remote {name}`)
	local folder = ReplicatedStorage:WaitForChild(FOLDER_NAME)
	return folder:WaitForChild(name)
end

Remotes.List = LIST

return table.freeze(Remotes)

