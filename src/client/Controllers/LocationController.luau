--!strict
-- LocationController: cinematic location title when the player enters a named place.
-- Reads the server-set CurrentLocation attribute; display only.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Locations = require(ReplicatedStorage.Shared.Config.Locations)
local PlayerStats = require(ReplicatedStorage.Shared.PlayerStats)
local Theme = require(ReplicatedStorage.Shared.UI.Theme)

local player = Players.LocalPlayer

local LocationController = {}

local HOLD_SECONDS = 2.6

local gui: ScreenGui
local holder: Frame
local kicker: TextLabel
local title: TextLabel
local rule: Frame
local showToken = 0

local function label(props: { [string]: any }): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.TextXAlignment = Enum.TextXAlignment.Center
	l.TextTransparency = 1
	for k, v in props do
		(l :: any)[k] = v
	end
	return l
end

local function build()
	gui = Instance.new("ScreenGui")
	gui.Name = "LocationBanner"
	gui.ResetOnSpawn = false
	gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets
	gui.DisplayOrder = 5

	holder = Instance.new("Frame")
	holder.Name = "Holder"
	holder.AnchorPoint = Vector2.new(0.5, 0.5)
	holder.Position = UDim2.fromScale(0.5, 0.28)
	holder.Size = UDim2.fromOffset(520, 90)
	holder.BackgroundTransparency = 1
	holder.Parent = gui

	kicker = label({
		Name = "Subtitle",
		Size = UDim2.new(1, 0, 0, 16),
		FontFace = Theme.Font.Label,
		TextSize = 13,
		TextColor3 = Theme.Color.Gold,
	})
	kicker.Parent = holder

	title = label({
		Name = "Title",
		Position = UDim2.fromOffset(0, 18),
		Size = UDim2.new(1, 0, 0, 48),
		FontFace = Theme.Font.Heavy,
		TextSize = 42,
		TextColor3 = Theme.Color.White,
	})
	local textStroke = Instance.new("UIStroke")
	textStroke.Color = Theme.Color.Black
	textStroke.Transparency = 1
	textStroke.Thickness = 1.5
	textStroke.Parent = title
	title.Parent = holder

	rule = Instance.new("Frame")
	rule.Name = "Rule"
	rule.AnchorPoint = Vector2.new(0.5, 0)
	rule.Position = UDim2.new(0.5, 0, 0, 72)
	rule.Size = UDim2.fromOffset(0, 2)
	rule.BackgroundColor3 = Theme.Color.Gold
	rule.BorderSizePixel = 0
	rule.Parent = holder

	gui.Parent = player:WaitForChild("PlayerGui")
end

local function show(locationId: string)
	local location = Locations.ById[locationId]
	if not location then
		return
	end
	showToken += 1
	local token = showToken
	kicker.Text = string.upper(location.Subtitle)
	title.Text = location.Name
	local stroke = title:FindFirstChildOfClass("UIStroke") :: UIStroke
	TweenService:Create(kicker, Theme.Motion.Slow, { TextTransparency = 0 }):Play()
	TweenService:Create(title, Theme.Motion.Slow, { TextTransparency = 0 }):Play()
	TweenService:Create(stroke, Theme.Motion.Slow, { Transparency = 0.6 }):Play()
	rule.Size = UDim2.fromOffset(0, 2)
	TweenService:Create(rule, Theme.Motion.Slow, { Size = UDim2.fromOffset(140, 2) }):Play()
	task.delay(HOLD_SECONDS, function()
		if token ~= showToken then
			return
		end
		TweenService:Create(kicker, Theme.Motion.Slow, { TextTransparency = 1 }):Play()
		TweenService:Create(title, Theme.Motion.Slow, { TextTransparency = 1 }):Play()
		TweenService:Create(stroke, Theme.Motion.Slow, { Transparency = 1 }):Play()
		TweenService:Create(rule, Theme.Motion.Slow, { Size = UDim2.fromOffset(0, 2) }):Play()
	end)
end

function LocationController.init()
	build()
end

function LocationController.start()
	player:GetAttributeChangedSignal(PlayerStats.CurrentLocation):Connect(function()
		local id = player:GetAttribute(PlayerStats.CurrentLocation)
		if type(id) == "string" and id ~= "" then
			show(id)
		end
	end)
end

return LocationController
