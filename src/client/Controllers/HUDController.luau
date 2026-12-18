--!strict
-- HUDController: the always-on stat card (rank, XP bar, cash), the rank-up toast,
-- and a banner when a Studio session is not saving. Reads Player attributes the
-- server writes; never writes game state.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Format = require(ReplicatedStorage.Shared.Util.Format)
local CarsConfig = require(game:GetService("ReplicatedStorage").Shared.Config.Cars)
local PlayerStats = require(ReplicatedStorage.Shared.PlayerStats)
local Progression = require(ReplicatedStorage.Shared.Progression)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Icons = require(ReplicatedStorage.Shared.UI.Icons)
local Theme = require(ReplicatedStorage.Shared.UI.Theme)

local player = Players.LocalPlayer

local HUDController = {}

local gui: ScreenGui
local rankLabel: TextLabel
local rankNumber: TextLabel
local xpFill: Frame
local xpText: TextLabel
local cashLabel: TextLabel
local incomeLabel: TextLabel
local banner: Frame
local toastHolder: Frame

local function make(className: string, props: { [string]: any }, children: { Instance }?): any
	local inst = Instance.new(className)
	for k, v in props do
		(inst :: any)[k] = v
	end
	for _, child in children or {} do
		child.Parent = inst
	end
	return inst
end

local function corner(radius: UDim): UICorner
	return make("UICorner", { CornerRadius = radius })
end

local function stroke(color: Color3, transparency: number): UIStroke
	return make("UIStroke", {
		Color = color,
		Transparency = transparency,
		Thickness = 1,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
	})
end

local function text(props: { [string]: any }): TextLabel
	local base = {
		BackgroundTransparency = 1,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextColor3 = Theme.Color.White,
		FontFace = Theme.Font.Body,
		TextSize = 14,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}
	for k, v in props do
		base[k] = v
	end
	return make("TextLabel", base)
end

local function build()
	gui = make("ScreenGui", {
		Name = "MainHUD",
		ResetOnSpawn = false,
		IgnoreGuiInset = false,
		ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	})

	-- Stat card, top-left, below the Roblox menu buttons.
	local card = make("Frame", {
		Name = "StatCard",
		AnchorPoint = Vector2.new(0, 0),
		Position = UDim2.fromOffset(12, 8),
		Size = UDim2.fromOffset(260, 96),
		BackgroundColor3 = Theme.Color.Black,
		BackgroundTransparency = Theme.Transparency.Glass,
	}, {
		corner(Theme.Radius.Card),
		stroke(Theme.Color.Gold, 0.65),
		make("UIPadding", {
			PaddingLeft = UDim.new(0, 14),
			PaddingRight = UDim.new(0, 14),
			PaddingTop = UDim.new(0, 10),
			PaddingBottom = UDim.new(0, 10),
		}),
		make("UIGradient", {
			Color = ColorSequence.new(Theme.Color.Charcoal, Theme.Color.Black),
			Rotation = 90,
		}),
	})
	card.Parent = gui

	rankNumber = text({
		Name = "RankNumber",
		Size = UDim2.new(1, 0, 0, 12),
		FontFace = Theme.Font.Label,
		TextSize = 10,
		TextColor3 = Theme.Color.SilverDim,
		Text = "RANK 1",
	})
	rankNumber.Parent = card

	rankLabel = text({
		Name = "RankTitle",
		Position = UDim2.fromOffset(0, 12),
		Size = UDim2.new(1, 0, 0, 22),
		FontFace = Theme.Font.Heavy,
		TextSize = 18,
		TextColor3 = Theme.Color.Gold,
		Text = "Broke Boy",
	})
	rankLabel.Parent = card

	local track = make("Frame", {
		Name = "XPTrack",
		Position = UDim2.fromOffset(0, 40),
		Size = UDim2.new(1, 0, 0, 4),
		BackgroundColor3 = Theme.Color.Graphite,
		BorderSizePixel = 0,
	}, { corner(Theme.Radius.Pill) })
	track.Parent = card

	xpFill = make("Frame", {
		Name = "Fill",
		Size = UDim2.fromScale(0, 1),
		BackgroundColor3 = Theme.Color.Gold,
		BorderSizePixel = 0,
	}, {
		corner(Theme.Radius.Pill),
		make("UIGradient", { Color = ColorSequence.new(Theme.Color.Gold, Theme.Color.GoldBright) }),
	})
	xpFill.Parent = track

	xpText = text({
		Name = "XPText",
		Position = UDim2.fromOffset(0, 47),
		Size = UDim2.new(1, 0, 0, 12),
		FontFace = Theme.Font.Label,
		TextSize = 10,
		TextColor3 = Theme.Color.SilverDim,
		Text = "0 / 100 LARP XP",
	})
	xpText.Parent = card

	text({
		Name = "CashCaption",
		Position = UDim2.fromOffset(0, 62),
		Size = UDim2.fromOffset(40, 14),
		FontFace = Theme.Font.Label,
		TextSize = 10,
		TextColor3 = Theme.Color.SilverDim,
		Text = "CASH",
	}).Parent =
		card

	cashLabel = text({
		Name = "Cash",
		Position = UDim2.fromOffset(40, 58),
		Size = UDim2.new(1, -40, 0, 20),
		FontFace = Theme.Font.Display,
		TextSize = 17,
		TextColor3 = Theme.Color.Silver,
		Text = "$0",
	})
	cashLabel.Parent = card

	-- Fictional InstaLARP income, paid by the server every minute.
	incomeLabel = text({
		Name = "Income",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, 0, 0, 62),
		Size = UDim2.fromOffset(110, 14),
		TextXAlignment = Enum.TextXAlignment.Right,
		FontFace = Theme.Font.Label,
		TextSize = 11,
		TextColor3 = Theme.Color.Gold,
		Text = "",
	})
	incomeLabel.Parent = card

	-- Unsaved-session banner (Studio without API access).
	banner = make("Frame", {
		Name = "UnsavedBanner",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 8),
		Size = UDim2.fromOffset(300, 26),
		BackgroundColor3 = Theme.Color.Danger,
		BackgroundTransparency = 0.15,
		Visible = false,
	}, {
		corner(Theme.Radius.Pill),
		text({
			Size = UDim2.fromScale(1, 1),
			TextXAlignment = Enum.TextXAlignment.Center,
			FontFace = Theme.Font.Label,
			TextSize = 11,
			Text = "STUDIO SESSION · PROGRESS IS NOT SAVING",
		}),
	})
	banner.Parent = gui

	-- Notifications get their own ScreenGui above the phone and camera (design system: Toasts 40).
	local toastGui = make("ScreenGui", {
		Name = "Toasts",
		ResetOnSpawn = false,
		DisplayOrder = 40,
		ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets,
	})
	toastHolder = make("Frame", {
		Name = "Toasts",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 12),
		Size = UDim2.fromOffset(340, 300),
		BackgroundTransparency = 1,
	}, {
		make("UIListLayout", {
			HorizontalAlignment = Enum.HorizontalAlignment.Center,
			Padding = UDim.new(0, 8),
			SortOrder = Enum.SortOrder.LayoutOrder,
		}),
	})
	toastHolder.Parent = toastGui
	toastGui.Parent = player:WaitForChild("PlayerGui")

	gui.Parent = player:WaitForChild("PlayerGui")
end

local lastCash: number? = nil

local function refresh()
	local xp = player:GetAttribute(PlayerStats.LarpXP) or 0
	local info = Progression.info(xp)
	rankNumber.Text = `RANK {info.Rank}`
	rankLabel.Text = info.Title
	TweenService:Create(xpFill, Theme.Motion.Base, { Size = UDim2.fromScale(info.Fraction, 1) }):Play()
	xpText.Text = if info.NextAt
		then `{Format.compact(info.XP)} / {Format.compact(info.NextAt)} LARP XP`
		else `{Format.compact(info.XP)} LARP XP · MAX RANK`

	local cash = player:GetAttribute(PlayerStats.Cash) or 0
	cashLabel.Text = Format.cash(cash)
	if lastCash and cash ~= lastCash then
		cashLabel.TextColor3 = if cash > lastCash then Theme.Color.GoldBright else Theme.Color.Danger
		TweenService:Create(cashLabel, Theme.Motion.Slow, { TextColor3 = Theme.Color.Silver }):Play()
	end
	lastCash = cash
	local income = player:GetAttribute(PlayerStats.IncomePerMinute) or 0
	incomeLabel.Text = if income > 0 then `+{Format.cash(income)} / MIN` else ""

	banner.Visible = player:GetAttribute(PlayerStats.DataStatus) == "unsaved"
end

-- shortcut: icon picked from the kicker text, upgrade to an explicit icon per Notify kind if kinds multiply.
local ICON_RULES = {
	{ "CAR INDEX", "car" },
	{ "INSTALARP", "image" },
	{ "DISCOVERED", "pin" },
	{ "CAMERA", "camera" },
	{ "CLOUT", "camera" },
	{ "CAUGHT", "camera" },
	{ "SHIFT", "briefcase" },
	{ "CLIENT", "briefcase" },
	{ "KEYS", "briefcase" },
	{ "FIRED", "briefcase" },
	{ "RANK", "check" },
	{ "ACHIEVEMENT", "check" },
}

local function iconFor(kicker: string): string
	local k = string.upper(kicker)
	for _, rule in ICON_RULES do
		if string.find(k, rule[1], 1, true) then
			return rule[2]
		end
	end
	return "phone"
end

local NOTE_W, NOTE_H = 330, 68
local DROP_IN = TweenInfo.new(0.3, Enum.EasingStyle.Quint, Enum.EasingDirection.Out)
local RISE_OUT = TweenInfo.new(0.26, Enum.EasingStyle.Quint, Enum.EasingDirection.In)

-- A phone-style notification: drops in from above, holds 3.5 s, rises away (vault motion spec).
local function showToast(kicker: string, title: string, detail: string?)
	local C = Theme.Color
	local slot = make("Frame", { Size = UDim2.fromOffset(NOTE_W, NOTE_H), BackgroundTransparency = 1 })
	local note = make("CanvasGroup", {
		Position = UDim2.fromOffset(0, -NOTE_H - 12),
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = C.Surface,
		BackgroundTransparency = 0,
		GroupTransparency = 1,
	}, {
		corner(UDim.new(0, 18)),
		stroke(C.Champagne, 0.7),
		text({
			Name = "Kicker",
			Position = UDim2.fromOffset(62, 10),
			Size = UDim2.new(1, -74, 0, 12),
			FontFace = Theme.Font.Medium,
			TextSize = 9,
			TextColor3 = C.Champagne,
			Text = kicker,
		}),
		text({
			Name = "Title",
			Position = UDim2.fromOffset(62, 24),
			Size = UDim2.new(1, -74, 0, 18),
			FontFace = Theme.Font.Label,
			TextSize = 14,
			TextColor3 = C.Text,
			Text = title,
		}),
		text({
			Name = "Detail",
			Position = UDim2.fromOffset(62, 43),
			Size = UDim2.new(1, -74, 0, 14),
			FontFace = Theme.Font.Medium,
			TextSize = 11,
			TextColor3 = C.TextDim,
			Text = detail or "",
		}),
	})
	local tile = make("Frame", {
		Position = UDim2.fromOffset(12, 13),
		Size = UDim2.fromOffset(42, 42),
		BackgroundColor3 = C.Ink,
	}, { corner(UDim.new(0, 10)), stroke(Color3.new(1, 1, 1), 0.9) })
	local glyph = Icons.draw(iconFor(kicker), 24, C.Champagne)
	glyph.Position = UDim2.fromOffset(9, 9)
	glyph.Parent = tile
	tile.Parent = note
	note.Parent = slot
	slot.Parent = toastHolder
	TweenService:Create(note, DROP_IN, { Position = UDim2.new(), GroupTransparency = 0 }):Play()
	task.delay(3.8, function()
		local out =
			TweenService:Create(note, RISE_OUT, { Position = UDim2.fromOffset(0, -NOTE_H - 12), GroupTransparency = 1 })
		out:Play()
		out.Completed:Wait()
		slot:Destroy()
	end)
end

local function onNotify(payload: any)
	if type(payload) ~= "table" then
		return
	end
	if payload.Kind == "RankUp" and type(payload.Title) == "string" then
		local detail = if type(payload.Cash) == "number" and payload.Cash > 0
			then `+{Format.cash(payload.Cash)} rank bonus`
			else nil
		showToast(`RANK UP · RANK {tostring(payload.Rank)}`, payload.Title, detail)
	elseif payload.Kind == "Discovered" and type(payload.Name) == "string" and type(payload.XP) == "number" then
		showToast(`DISCOVERED · +{Format.compact(payload.XP)} LARP XP`, payload.Name, "New spot for your feed")
	elseif payload.Kind == "Job" then
		HUDController.onJob(payload)
	elseif payload.Kind == "Photo" then
		HUDController.onPhoto(payload)
	elseif payload.Kind == "Post" then
		if payload.Result == "posted" and type(payload.Views) == "number" then
			showToast(
				`INSTALARP · +{Format.compact(payload.NewFollowers or 0)} FOLLOWERS`,
				tostring(payload.Name),
				`{Format.compact(payload.Views)} views · {Format.compact(payload.Likes or 0)} likes`
			)
		else
			showToast(
				"INSTALARP",
				if payload.Result == "cooldown" then "Let the last post breathe" else "Nothing new to post",
				if payload.Result == "no_photo" then "Take a photo first" else nil
			)
		end
	elseif payload.Kind == "Car" and type(payload.Name) == "string" then
		if payload.New then
			showToast(
				`CAR INDEX · {string.upper(tostring(payload.Rarity))}`,
				payload.Name,
				`New discovery · +{Format.compact(payload.XP or 0)} LARP XP`
			)
		end
		for _, id in (if type(payload.Achievements) == "table" then payload.Achievements else {}) do
			for _, a in CarsConfig.Achievements do
				if a.Id == id then
					showToast("ACHIEVEMENT", a.Name, `+{Format.compact(a.XP)} LARP XP · +{a.Clout} Clout`)
				end
			end
		end
	elseif payload.Kind == "Verified" then
		showToast("ACHIEVEMENT", "Verified on InstaLARP", "The gold check is yours")
	end
end

local REASON_TEXT = {
	too_far = "Get closer to it first",
	too_fast = "Walk the car over, don't teleport it",
	no_task = "No client right now",
}

function HUDController.onJob(p: any)
	local name = if type(p.Name) == "string" then string.upper(p.Name) else "JOB"
	local n = function(v: any): number
		return if type(v) == "number" then v else 0
	end
	if p.Event == "started" then
		showToast(`{name} · SHIFT STARTED`, "Clocked in", "A client is pulling up at the curb")
	elseif p.Event == "client" then
		showToast("NEW CLIENT", "Take the keys", "Their car is waiting at the curb")
	elseif p.Event == "keys" then
		showToast("KEYS IN HAND", `Park it in bay {n(p.Bay)}`, "Valet lot behind Kazu. A pic with it is tempting...")
	elseif p.Event == "parked" then
		showToast(
			`+{Format.cash(n(p.Cash))} · +{Format.compact(n(p.XP))} LARP XP`,
			"Car parked",
			`{n(p.Done)} of {n(p.Max)} this shift`
		)
	elseif p.Event == "rejected" then
		showToast("NOT YET", REASON_TEXT[p.Reason] or "Try that again", nil)
	elseif p.Event == "refused" then
		if p.Reason == "cooldown" then
			showToast(name, "Not on the rota yet", `Back on shift in {n(p.Wait)}s`)
		elseif p.Reason == "rank" then
			showToast(name, "Not hiring you yet", `Reach rank {n(p.Rank)} first`)
		end
	elseif p.Event == "ended" then
		local summary = `{Format.cash(n(p.Earned))} earned · {n(p.Done)} cars`
		if p.Reason == "fired" then
			showToast(`{name} · FIRED`, "You're fired", if type(p.Detail) == "string" then p.Detail else summary)
		elseif p.Reason == "complete" then
			showToast(`{name} · SHIFT COMPLETE`, "Clocked out", summary)
		elseif p.Reason == "abandoned" then
			showToast(`{name} · SHIFT ENDED`, "You walked off the job", summary)
		elseif p.Reason == "died" then
			showToast(`{name} · SHIFT ENDED`, "Shift over", summary)
		else
			showToast(`{name} · SHIFT ENDED`, "Clocked out", summary)
		end
	end
end

function HUDController.onPhoto(p: any)
	if p.Result == "saved" and type(p.Name) == "string" then
		local clout = if type(p.Clout) == "number" then p.Clout else 0
		local xp = if type(p.XP) == "number" then p.XP else 0
		local caption = if type(p.Caption) == "string" then `"{p.Caption}"` else ""
		showToast(`+{clout} CLOUT · +{xp} LARP XP`, p.Name, `{caption} · saved to camera roll`)
	elseif p.Result == "caught" and type(p.Name) == "string" then
		showToast("CAUGHT LARPING", p.Name, if type(p.Text) == "string" then p.Text else nil)
	elseif p.Result == "cooldown" then
		showToast("CAMERA", "Already got that shot", `Try again in {tostring(p.Wait or "a few")}s`)
	else
		showToast("CAMERA", "Nothing to flex here", "Try the plaza, the Overlook or the shops")
	end
end

function HUDController.init()
	build()
end

function HUDController.start()
	for _, name in { PlayerStats.Cash, PlayerStats.LarpXP, PlayerStats.DataStatus, PlayerStats.IncomePerMinute } do
		player:GetAttributeChangedSignal(name):Connect(refresh)
	end
	refresh()
	local notify = Remotes.get("Notify") :: RemoteEvent
	notify.OnClientEvent:Connect(onNotify)
end

return HUDController
