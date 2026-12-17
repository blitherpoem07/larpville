--!strict
-- JobService: server-run job shifts. First job: valet at Kazu.
--   Clock in at the stand -> a client car pulls up at the curb -> take the keys ->
--   walk to the marked bay in the valet lot -> park -> paid -> next client.
-- The map only marks places (tags MB_JobStart, MB_ValetPickup, MB_ValetBay); this service
-- adds the prompts. Each step is checked here (distance + minimum time, see Domain.Shift),
-- never trusted from the prompt alone. Prompts and markers for one player's task carry
-- OwnerUserId; other clients hide them and the server ignores anyone else who triggers them.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local EconomyService = require(script.Parent.EconomyService)
local Jobs = require(ReplicatedStorage.Shared.Config.Jobs)
local PlayerDataService = require(script.Parent.PlayerDataService)
local PlayerStats = require(ReplicatedStorage.Shared.PlayerStats)
local ProgressionService = require(script.Parent.ProgressionService)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Shift = require(script.Parent.Parent.Domain.Shift)

local WALK_SPEED = 16
local STAND_REACH = 14
local NEXT_CLIENT_DELAY = 3
local PARKED_CAR_SECONDS = 30

local JobService = {}

type Active = {
	Job: any,
	State: Shift.State,
	Step: string,
	Car: Model?,
	CarTemplate: Model?,
	Marker: BasePart?,
	Pickup: BasePart?,
	Bay: BasePart?,
	Ending: boolean,
	Connections: { RBXScriptConnection },
}

local active: { [Player]: Active } = {}
local notify: RemoteEvent
local rng = Random.new()
local templates: { Model } = {}
local pickups: { BasePart } = {}
local bays: { BasePart } = {}
local occupied: { [BasePart]: boolean } = {}
local standPositions: { [string]: Vector3 } = {}
local standHandlers: { [string]: (Player) -> () } = {}

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 then
		return nil
	end
	return character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function send(player: Player, payload: { [string]: any })
	payload.Kind = "Job"
	notify:FireClient(player, payload)
end

local function publish(player: Player)
	local a = active[player]
	player:SetAttribute(PlayerStats.JobId, if a then a.Job.Id else "")
	player:SetAttribute(PlayerStats.JobStep, if a then a.Step else "")
	player:SetAttribute(PlayerStats.JobTasksDone, if a then a.State.TasksDone else 0)
	player:SetAttribute(PlayerStats.JobTasksMax, if a then a.Job.MaxTasksPerShift else 0)
	player:SetAttribute(PlayerStats.JobEarned, if a then a.State.Earned else 0)
	local bayNumber = if a and a.Bay and a.Step == "park" then a.Bay:GetAttribute("BayNumber") else 0
	player:SetAttribute(PlayerStats.JobBay, bayNumber or 0)
end

local function ownedPrompt(parent: Instance, owner: Player, action: string, object: string, onTrigger: () -> ())
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = action
	prompt.ObjectText = object
	prompt.HoldDuration = 0.35
	prompt.MaxActivationDistance = 12
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("OwnerUserId", owner.UserId)
	CollectionService:AddTag(prompt, "MB_OwnedPrompt")
	prompt.Triggered:Connect(function(who)
		if who == owner then
			onTrigger()
		end
	end)
	prompt.Parent = parent
	return prompt
end

-- Places a template so its ground footprint sits on `ground` (templates are built at the origin).
local function placeCar(template: Model, ground: CFrame, name: string): Model
	local car = template:Clone()
	car.Name = name
	car:PivotTo(ground * template:GetPivot())
	return car
end

local function groundOf(part: BasePart): CFrame
	return part.CFrame * CFrame.new(0, -part.Size.Y / 2, 0)
end

local function pickFree(list: { BasePart }): BasePart?
	local free = {}
	for _, p in list do
		if not occupied[p] then
			table.insert(free, p)
		end
	end
	if #free == 0 then
		return nil
	end
	return free[rng:NextInteger(1, #free)]
end

local function clearTask(a: Active)
	if a.Car then
		a.Car:Destroy()
		a.Car = nil
	end
	if a.Marker then
		a.Marker:Destroy()
		a.Marker = nil
	end
	if a.Pickup then
		occupied[a.Pickup] = nil
		a.Pickup = nil
	end
	if a.Bay then
		occupied[a.Bay] = nil
		a.Bay = nil
	end
end

local function endShift(player: Player, reason: string, detail: string?)
	local a = active[player]
	if not a or a.Ending then
		return
	end
	a.Ending = true
	clearTask(a)
	for _, c in a.Connections do
		c:Disconnect()
	end
	PlayerDataService.update(player, function(data)
		Shift.finish(data, a.Job, os.time(), reason == "fired")
	end)
	active[player] = nil
	if player.Parent then
		publish(player)
		send(player, {
			Event = "ended",
			Reason = reason,
			Name = a.Job.Name,
			Done = a.State.TasksDone,
			Earned = a.State.Earned,
			Detail = detail,
		})
	end
end

local nextClient: (Player) -> ()

local function onPark(player: Player)
	local a = active[player]
	local root = rootOf(player)
	if not a or a.Step ~= "park" or not root then
		return
	end
	local status, reason, pay = Shift.advance(a.State, a.Job, os.clock(), root.Position)
	if status ~= "done" then
		send(player, { Event = "rejected", Reason = reason })
		return
	end
	-- Leave the client's car in the bay for a while, then free the bay.
	local bay = a.Bay :: BasePart
	local template = a.CarTemplate :: Model
	a.Bay = nil
	if a.Marker then
		a.Marker:Destroy()
		a.Marker = nil
	end
	local parked = placeCar(template, groundOf(bay), "ParkedClientCar")
	parked.Parent = workspace
	task.delay(PARKED_CAR_SECONDS, function()
		parked:Destroy()
		occupied[bay] = nil
	end)

	EconomyService.grantCash(player, pay.Cash, `job:{a.Job.Id}`)
	ProgressionService.grantXP(player, pay.XP, `job:{a.Job.Id}`)
	PlayerDataService.update(player, function(data)
		data.Stats.JobsCompleted += 1
	end)
	send(player, {
		Event = "parked",
		Cash = pay.Cash,
		XP = pay.XP,
		Done = a.State.TasksDone,
		Max = a.Job.MaxTasksPerShift,
	})
	if Shift.isFull(a.State, a.Job) then
		endShift(player, "complete")
		return
	end
	a.Step = "wait"
	publish(player)
	task.delay(NEXT_CLIENT_DELAY, nextClient, player)
end

local function onTakeKeys(player: Player)
	local a = active[player]
	local root = rootOf(player)
	if not a or a.Step ~= "pickup" or not root then
		return
	end
	local status, reason = Shift.advance(a.State, a.Job, os.clock(), root.Position)
	if status ~= "next" then
		send(player, { Event = "rejected", Reason = reason })
		return
	end
	if a.Car then
		a.Car:Destroy()
		a.Car = nil
	end
	if a.Pickup then
		occupied[a.Pickup] = nil
		a.Pickup = nil
	end
	local bay = a.Bay :: BasePart
	local marker = Instance.new("Part")
	marker.Name = "ValetBayMarker"
	marker.Anchored = true
	marker.CanCollide = false
	marker.CanQuery = false
	marker.CanTouch = false
	marker.Material = Enum.Material.Neon
	marker.Color = Color3.fromRGB(212, 175, 95)
	marker.Transparency = 0.45
	marker.Size = Vector3.new(bay.Size.X, 0.2, bay.Size.Z)
	marker.CFrame = groundOf(bay) * CFrame.new(0, 0.15, 0)
	marker:SetAttribute("OwnerUserId", player.UserId)
	CollectionService:AddTag(marker, "MB_JobTarget")
	ownedPrompt(marker, player, "Park client's car", `Bay {bay:GetAttribute("BayNumber")}`, function()
		onPark(player)
	end)
	marker.Parent = workspace
	a.Marker = marker
	a.Step = "park"
	publish(player)
	send(player, { Event = "keys", Bay = bay:GetAttribute("BayNumber") })
end

nextClient = function(player: Player)
	local a = active[player]
	if not a or a.Ending or not player.Parent then
		return
	end
	local pickup = pickFree(pickups)
	local bay = pickup and pickFree(bays)
	if not pickup or not bay or #templates == 0 then
		a.Step = "wait"
		publish(player)
		task.delay(NEXT_CLIENT_DELAY, nextClient, player)
		return
	end
	occupied[pickup] = true
	occupied[bay] = true
	a.Pickup = pickup
	a.Bay = bay
	local template = templates[rng:NextInteger(1, #templates)]
	a.CarTemplate = template
	local car = placeCar(template, groundOf(pickup), "ClientCar")
	car:SetAttribute("OwnerUserId", player.UserId)
	CollectionService:AddTag(car, "MB_JobTarget")
	ownedPrompt(car.PrimaryPart :: BasePart, player, "Take keys", "Client's car", function()
		onTakeKeys(player)
	end)
	car.Parent = workspace
	a.Car = car
	local walkSeconds = (bay.Position - pickup.Position).Magnitude / WALK_SPEED
	Shift.assign(a.State, {
		{ Name = "pickup", Target = pickup.Position, MinSeconds = 0 },
		{ Name = "park", Target = bay.Position, MinSeconds = walkSeconds * a.Job.MinStepFactor },
	}, os.clock())
	a.Step = "pickup"
	publish(player)
	send(player, { Event = "client" })
end

local function startShift(player: Player, job: any)
	if active[player] then
		return
	end
	local data = PlayerDataService.get(player)
	if not data then
		return
	end
	local ok, reason, wait = Shift.canStart(data, job, os.time())
	if not ok then
		send(player, { Event = "refused", Reason = reason, Wait = wait, Name = job.Name, Rank = job.RequiredRank })
		return
	end
	local a: Active = {
		Job = job,
		State = Shift.new(job, os.clock()),
		Step = "wait",
		Ending = false,
		Connections = {},
	}
	active[player] = a
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		table.insert(
			a.Connections,
			humanoid.Died:Connect(function()
				endShift(player, "died")
			end)
		)
	end
	publish(player)
	send(player, { Event = "started", Name = job.Name, Max = job.MaxTasksPerShift })
	nextClient(player)
end

local function setupStand(anchor: Instance)
	local jobId = anchor:GetAttribute("JobId")
	local job = if type(jobId) == "string" then Jobs.ById[jobId] else nil
	if not job or not anchor:IsA("Attachment") then
		warn(`[Job] stand {anchor:GetFullName()} has unknown JobId {tostring(jobId)}`)
		return
	end
	standPositions[job.Id] = anchor.WorldPosition
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "ShiftPrompt"
	prompt.ActionText = "Start shift"
	prompt.ObjectText = `{job.Name} stand`
	prompt.HoldDuration = 0.4
	prompt.MaxActivationDistance = 10
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("JobId", job.Id)
	CollectionService:AddTag(prompt, "MB_ShiftPrompt")
	local function onStand(player: Player)
		local root = rootOf(player)
		if not root or (root.Position - anchor.WorldPosition).Magnitude > STAND_REACH then
			return
		end
		if not PlayerDataService.isReady(player) then
			return
		end
		local a = active[player]
		if a then
			if a.Job.Id == job.Id then
				endShift(player, "manual")
			end
		else
			startShift(player, job)
		end
	end
	standHandlers[job.Id] = onStand
	prompt.Triggered:Connect(onStand)
	prompt.Parent = anchor
end

-- Public API -----------------------------------------------------------------

function JobService.context(player: Player): { JobId: string?, JobStep: string? }
	local a = active[player]
	return { JobId = if a then a.Job.Id else nil, JobStep = if a then a.Step else nil }
end

-- Ends the player's shift as fired (longer cooldown). Used when a LARP photo goes wrong.
function JobService.fire(player: Player, detail: string?)
	endShift(player, "fired", detail)
end

-- Studio test hooks (called only by DevService). They run the same handlers a
-- prompt would, so every server check still applies.
function JobService._devTrigger(player: Player, which: string)
	if which == "keys" then
		onTakeKeys(player)
	elseif which == "park" then
		onPark(player)
	elseif standHandlers[which] then
		standHandlers[which](player)
	end
end

function JobService._devTarget(player: Player): Vector3?
	local a = active[player]
	if a and a.Step == "park" and a.Bay then
		return a.Bay.Position
	elseif a and a.Step == "pickup" and a.Pickup then
		return a.Pickup.Position
	end
	return standPositions.valet
end

function JobService.init() end

function JobService.start()
	notify = Remotes.get("Notify") :: RemoteEvent
	local folder = ServerStorage:FindFirstChild("MB_Templates")
	local cars = folder and folder:FindFirstChild("ValetCars")
	for _, m in if cars then cars:GetChildren() else {} do
		if m:IsA("Model") and m.PrimaryPart then
			table.insert(templates, m)
		end
	end
	for _, p in CollectionService:GetTagged("MB_ValetPickup") do
		if p:IsA("BasePart") and p:IsDescendantOf(workspace) then
			table.insert(pickups, p)
		end
	end
	for _, p in CollectionService:GetTagged("MB_ValetBay") do
		if p:IsA("BasePart") and p:IsDescendantOf(workspace) then
			table.insert(bays, p)
		end
	end
	for _, anchor in CollectionService:GetTagged("MB_JobStart") do
		if anchor:IsDescendantOf(workspace) then
			setupStand(anchor)
		end
	end
	if #templates == 0 or #pickups == 0 or #bays == 0 then
		warn(`[Job] valet missing map pieces: {#templates} cars, {#pickups} pickups, {#bays} bays`)
	end

	Players.PlayerRemoving:Connect(function(player)
		endShift(player, "left")
	end)
	-- Walking away from the job ends the shift.
	task.spawn(function()
		while true do
			task.wait(1)
			for player, a in active do
				local root = rootOf(player)
				local stand = standPositions[a.Job.Id]
				if root and stand and (root.Position - stand).Magnitude > a.Job.MaxShiftRadius then
					endShift(player, "abandoned")
				end
			end
		end
	end)
end

return JobService
