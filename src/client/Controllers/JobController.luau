--!strict
-- JobController: shows the player's own job state. Display only:
--   * hides other players' task prompts and bay markers (server ignores them anyway)
--   * highlights this player's current target (client car or bay)
--   * renames the shared stand prompt to "End shift" while clocked in
--   * job tracker card under the stat card
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Build = require(ReplicatedStorage.Shared.UI.Build)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Jobs = require(ReplicatedStorage.Shared.Config.Jobs)
local PlayerStats = require(ReplicatedStorage.Shared.PlayerStats)
local Theme = require(ReplicatedStorage.Shared.UI.Theme)

local player = Players.LocalPlayer
local make, text, corner, stroke = Build.make, Build.text, Build.corner, Build.stroke

local JobController = {}

local card: Frame
local kicker: TextLabel
local instruction: TextLabel
local earned: TextLabel

local STEP_TEXT = {
	pickup = "Take the client's keys at the curb",
	park = "Park the car in bay %d (lot behind Kazu)",
	wait = "Next client arriving...",
}

local function isMine(inst: Instance): boolean
	return inst:GetAttribute("OwnerUserId") == player.UserId
end

local function onOwnedPrompt(prompt: Instance)
	if prompt:IsA("ProximityPrompt") and not isMine(prompt) then
		prompt.Enabled = false
	end
end

local function onTarget(target: Instance)
	if isMine(target) then
		local highlight = Instance.new("Highlight")
		highlight.FillColor = Theme.Color.Gold
		highlight.FillTransparency = 0.75
		highlight.OutlineColor = Theme.Color.GoldBright
		highlight.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
		highlight.Parent = target
	elseif target:IsA("BasePart") then
		target.Transparency = 1 -- another player's bay marker
	end
end

local function refreshStandPrompts()
	local current = player:GetAttribute(PlayerStats.JobId)
	for _, prompt in CollectionService:GetTagged("MB_ShiftPrompt") do
		if prompt:IsA("ProximityPrompt") then
			prompt.ActionText = if current == prompt:GetAttribute("JobId") then "End shift" else "Start shift"
		end
	end
end

local function refreshCard()
	local jobId = player:GetAttribute(PlayerStats.JobId)
	local job = if type(jobId) == "string" then Jobs.ById[jobId] else nil
	card.Visible = job ~= nil
	refreshStandPrompts()
	if not job then
		return
	end
	local done = player:GetAttribute(PlayerStats.JobTasksDone) or 0
	local max = player:GetAttribute(PlayerStats.JobTasksMax) or 0
	kicker.Text = `{string.upper(job.Name)} SHIFT · {done}/{max}`
	local step = player:GetAttribute(PlayerStats.JobStep)
	local template = STEP_TEXT[step] or ""
	instruction.Text = string.format(template, player:GetAttribute(PlayerStats.JobBay) or 0)
	earned.Text = `{Format.cash(player:GetAttribute(PlayerStats.JobEarned) or 0)} earned`
end

local function build()
	local gui = make("ScreenGui", {
		Name = "JobTracker",
		ResetOnSpawn = false,
		ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets,
	})
	card = make("Frame", {
		Name = "Card",
		Position = UDim2.fromOffset(12, 112),
		Size = UDim2.fromOffset(260, 66),
		BackgroundColor3 = Theme.Color.Black,
		BackgroundTransparency = Theme.Transparency.Glass,
		Visible = false,
	}, {
		corner(Theme.Radius.Card),
		stroke(Theme.Color.Gold, 0.5),
	})
	kicker = text({
		Name = "Kicker",
		Position = UDim2.fromOffset(14, 8),
		Size = UDim2.new(1, -28, 0, 12),
		FontFace = Theme.Font.Label,
		TextSize = 10,
		TextColor3 = Theme.Color.Gold,
	})
	instruction = text({
		Name = "Instruction",
		Position = UDim2.fromOffset(14, 22),
		Size = UDim2.new(1, -28, 0, 20),
		FontFace = Theme.Font.Heavy,
		TextSize = 14,
	})
	earned = text({
		Name = "Earned",
		Position = UDim2.fromOffset(14, 44),
		Size = UDim2.new(1, -28, 0, 14),
		TextSize = 12,
		TextColor3 = Theme.Color.Silver,
	})
	kicker.Parent = card
	instruction.Parent = card
	earned.Parent = card
	card.Parent = gui
	gui.Parent = player:WaitForChild("PlayerGui")
end

function JobController.init()
	build()
end

function JobController.start()
	for tag, handler in { MB_OwnedPrompt = onOwnedPrompt, MB_JobTarget = onTarget } do
		CollectionService:GetInstanceAddedSignal(tag):Connect(handler)
		for _, inst in CollectionService:GetTagged(tag) do
			handler(inst)
		end
	end
	CollectionService:GetInstanceAddedSignal("MB_ShiftPrompt"):Connect(refreshStandPrompts)
	for _, name in
		{
			PlayerStats.JobId,
			PlayerStats.JobStep,
			PlayerStats.JobTasksDone,
			PlayerStats.JobEarned,
			PlayerStats.JobBay,
		}
	do
		player:GetAttributeChangedSignal(name):Connect(refreshCard)
	end
	refreshCard()
end

return JobController
