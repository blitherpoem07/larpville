--!strict
-- PhoneController: the in-game phone, built natively from the Figma file "LARPVILLE Phone UI"
-- (concept: vault images/ref_ui_phone_concept.png). Every app shown here works:
--   Camera    -> full-screen photo mode; the shutter asks the server to take the shot
--   InstaLARP -> profile, reach and income the server publishes; posts the latest photo
--   Car Index -> every car, discovered ones named; locked ones show only their rarity
--   Bank      -> live stats (cash, clout, followers, rank, photos, income)
--   Jobs      -> current shift, or where to find work
--   Map       -> where you are and every place in Beverly Hills
-- Input goes through the Input Action System (keyboard, gamepad and touch bindings).
-- Photos are game records kept by the server; nothing here captures the screen.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Build = require(ReplicatedStorage.Shared.UI.Build)
local CarsConfig = require(ReplicatedStorage.Shared.Config.Cars)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Icons = require(ReplicatedStorage.Shared.UI.Icons)
local Insta = require(ReplicatedStorage.Shared.Config.InstaLarp)
local Jobs = require(ReplicatedStorage.Shared.Config.Jobs)
local Locations = require(ReplicatedStorage.Shared.Config.Locations)
local Opportunities = require(ReplicatedStorage.Shared.Config.Opportunities)
local OpportunityRules = require(ReplicatedStorage.Shared.OpportunityRules)
local PlayerStats = require(ReplicatedStorage.Shared.PlayerStats)
local Progression = require(ReplicatedStorage.Shared.Progression)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Theme = require(ReplicatedStorage.Shared.UI.Theme)

local player = Players.LocalPlayer
local make, corner, stroke = Build.make, Build.corner, Build.stroke
local C, Fnt, M = Theme.Color, Theme.Font, Theme.Motion

local PhoneController = {}

local DEVICE_W, DEVICE_H = 300, 620
local SCREEN_W, SCREEN_H = 280, 600
local SHUTTER_COOLDOWN = 1.2
local OPEN_POS = UDim2.new(1, -96, 1, -24) -- left of the phone button, so touch can still close it
local CLOSED_POS = UDim2.new(1, -24, 1, DEVICE_H * 1.4)

local gui: ScreenGui
local phoneButton: TextButton
local buttonHint: TextLabel
local device: Frame
local deviceScale: UIScale
local screen: CanvasGroup
local pages: { [string]: CanvasGroup } = {}
local pageOrigin: { [string]: GuiObject } = {}
local clock: TextLabel
local dateLabel: TextLabel
local tiles: { [string]: TextButton } = {}
local tileBadges: { [string]: TextLabel } = {}
local walletRows: { [string]: TextLabel } = {}
local insta: { [string]: any } = {}
local carRows: { [string]: { [string]: any } } = {}
local carCount: TextLabel
local jobsBody: TextLabel
local mapRows: { [string]: { Row: Frame, Stroke: UIStroke } } = {}
local mapHere: TextLabel
local viewfinder: Frame
local shotHint: TextLabel
local shotPlace: TextLabel
local rollCount: TextLabel
local readyButton: TextButton
local shutterButton: TextButton
local closeButton: TextButton
local flash: Frame

local phoneOpen = false
local photoMode = false
local currentPage = "home"
local lastShutter = 0

local toggleAction: InputAction
local photoContext: InputContext

-- Helpers ---------------------------------------------------------------------

local function attr(name: string): number
	local v = player:GetAttribute(name)
	return if type(v) == "number" then v else 0
end

-- Letter-spaced caps, as the concept's sub-labels ("L A R P V I L L E"). TextLabels have no tracking.
local function spaced(s: string): string
	local out = {}
	for _, code in utf8.codes(string.upper(s)) do
		table.insert(out, utf8.char(code))
	end
	return table.concat(out, "\u{2009}")
end

local function label(props: { [string]: any }): TextLabel
	local base: { [string]: any } = { TextColor3 = C.Text, FontFace = Fnt.Medium, TextSize = 12 }
	for k, v in props do
		base[k] = v
	end
	return Build.text(base)
end

local function caps(text: string, size: number, color: Color3?, props: { [string]: any }?): TextLabel
	local base: { [string]: any } = {
		Text = spaced(text),
		FontFace = Fnt.Medium,
		TextSize = size,
		TextColor3 = color or C.TextDim,
	}
	for k, v in props or {} do
		base[k] = v
	end
	return label(base)
end

local function hairline(parent: Instance, pos: UDim2, size: UDim2, transparency: number?)
	make("Frame", {
		Name = "Hairline",
		Position = pos,
		Size = size,
		BackgroundColor3 = Color3.new(1, 1, 1),
		BackgroundTransparency = transparency or 0.9,
		BorderSizePixel = 0,
	}).Parent =
		parent
end

local function icon(
	parent: Instance,
	name: string,
	size: number,
	color: Color3,
	pos: UDim2,
	strokeUnits: number?
): Frame
	local i = Icons.draw(name, size, color, strokeUnits)
	i.Position = pos
	i.Parent = parent
	return i
end

-- Press feedback: scale to 0.96 and back (design system "Press", 0.12 s).
local function pressable(button: GuiButton)
	local s = make("UIScale", {})
	s.Parent = button
	button.MouseButton1Down:Connect(function()
		TweenService:Create(s, M.Press, { Scale = 0.96 }):Play()
	end)
	for _, signal in { button.MouseButton1Up, button.MouseLeave } do
		signal:Connect(function()
			TweenService:Create(s, M.Press, { Scale = 1 }):Play()
		end)
	end
end

local function button(props: { [string]: any }, children: { Instance }?): TextButton
	local base: { [string]: any } = { Text = "", AutoButtonColor = false, BorderSizePixel = 0 }
	for k, v in props do
		base[k] = v
	end
	local b = make("TextButton", base, children)
	pressable(b)
	return b
end

local function card(props: { [string]: any }, children: { Instance }?): Frame
	local base: { [string]: any } = { BackgroundColor3 = C.Surface, BorderSizePixel = 0 }
	for k, v in props do
		base[k] = v
	end
	local f = make("Frame", base, children)
	corner(UDim.new(0, 12)).Parent = f
	stroke(Color3.new(1, 1, 1), 0.93).Parent = f
	return f
end

-- App navigation: apps zoom out of their home tile and back into it --------------

local function rectOf(g: GuiObject): (UDim2, UDim2)
	local k = deviceScale.Scale
	local rel = (g.AbsolutePosition - screen.AbsolutePosition) / k
	return UDim2.fromOffset(rel.X, rel.Y), UDim2.fromOffset(g.AbsoluteSize.X / k, g.AbsoluteSize.Y / k)
end

local refreshers: { [string]: () -> () } = {}

local function openApp(id: string, from: GuiObject?)
	local p = pages[id]
	if not p then
		return
	end
	currentPage = id
	pageOrigin[id] = from :: GuiObject
	local refresh = refreshers[id]
	if refresh then
		refresh()
	end
	if from then
		p.Position, p.Size = rectOf(from)
	end
	p.GroupTransparency = 0.6
	p.Visible = true
	TweenService:Create(p, M.AppOpen, {
		Position = UDim2.new(),
		Size = UDim2.fromScale(1, 1),
		GroupTransparency = 0,
	}):Play()
end

local function goHome()
	local id = currentPage
	currentPage = "home"
	local p = pages[id]
	if not p then
		return
	end
	local from = pageOrigin[id]
	local goal: { [string]: any } = { GroupTransparency = 1 }
	if from then
		goal.Position, goal.Size = rectOf(from)
	end
	local tween = TweenService:Create(p, M.AppClose, goal)
	tween:Play()
	tween.Completed:Once(function()
		if currentPage ~= id then
			p.Visible = false
		end
	end)
end

local function page(id: string): CanvasGroup
	local p = make("CanvasGroup", {
		Name = id,
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = C.Ink,
		BorderSizePixel = 0,
		Visible = false,
		ZIndex = 5,
	})
	p.Parent = screen
	pages[id] = p
	return p
end

-- Standard app page: back chevron, serif title, spaced caps subtitle, hairline.
local function appPage(id: string, title: string, subtitle: string): (CanvasGroup, Frame)
	local p = page(id)
	local back = button({
		Name = "Back",
		Position = UDim2.fromOffset(6, 18),
		Size = UDim2.fromOffset(36, 36),
		BackgroundTransparency = 1,
	})
	icon(back, "back", 22, C.Text, UDim2.fromOffset(7, 7), 1.6)
	back.Activated:Connect(goHome)
	back.Parent = p
	label({
		Position = UDim2.fromOffset(44, 16),
		Size = UDim2.new(1, -88, 0, 34),
		Text = title,
		FontFace = Fnt.Serif,
		TextSize = 24,
		TextXAlignment = Enum.TextXAlignment.Center,
	}).Parent =
		p
	caps(subtitle, 7, C.TextDim, {
		Position = UDim2.fromOffset(0, 54),
		Size = UDim2.new(1, 0, 0, 12),
		TextXAlignment = Enum.TextXAlignment.Center,
	}).Parent =
		p
	hairline(p, UDim2.fromOffset(16, 74), UDim2.new(1, -32, 0, 1))
	local body = make("Frame", {
		Name = "Body",
		Position = UDim2.fromOffset(12, 84),
		Size = UDim2.new(1, -24, 1, -100),
		BackgroundTransparency = 1,
	})
	body.Parent = p
	return p, body
end

local function statRow(parent: Instance, order: number, key: string, name: string)
	local row = card({ Name = key, LayoutOrder = order, Size = UDim2.new(1, 0, 0, 44) })
	caps(name, 8, C.TextDim, { Position = UDim2.fromOffset(14, 0), Size = UDim2.new(0.5, -14, 1, 0) }).Parent = row
	local value = label({
		Name = "Value",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -14, 0, 0),
		Size = UDim2.fromScale(0.6, 1),
		TextXAlignment = Enum.TextXAlignment.Right,
		FontFace = Fnt.Label,
		TextSize = 14,
	})
	value.Parent = row
	row.Parent = parent
	walletRows[key] = value
end

local function list(parent: Instance, padding: number): ScrollingFrame
	local s = make("ScrollingFrame", {
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 2,
		ScrollBarImageColor3 = C.Champagne,
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		CanvasSize = UDim2.new(),
	}, {
		make("UIListLayout", { Padding = UDim.new(0, padding), SortOrder = Enum.SortOrder.LayoutOrder }),
		make("UIPadding", { PaddingTop = UDim.new(0, 1), PaddingLeft = UDim.new(0, 1), PaddingRight = UDim.new(0, 3) }),
	})
	s.Parent = parent
	return s
end

-- Home screen -------------------------------------------------------------------

local SILHOUETTE = Color3.fromRGB(14, 11, 16)

-- A palm silhouette for the wallpaper: a leaning trunk and a drooping fan of fronds.
local function palm(parent: Instance, x: number, baseY: number, height: number, lean: number)
	local top = Vector2.new(x + math.sin(math.rad(lean)) * height, baseY - math.cos(math.rad(lean)) * height)
	make("Frame", {
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.fromOffset(x + (top.X - x) / 2, baseY),
		Size = UDim2.fromOffset(2.5, height),
		Rotation = lean / 2,
		BackgroundColor3 = SILHOUETTE,
		BorderSizePixel = 0,
	}).Parent =
		parent
	for i = 0, 10 do
		local a = math.rad(-180 + i * 18 + (i % 2) * 6)
		local len = 14 + (i % 3) * 4
		local droop = math.abs(math.cos(a)) * 6
		local tip = top + Vector2.new(math.cos(a) * len, math.sin(a) * len * 0.55 + droop)
		local mid = (top + tip) / 2
		make("Frame", {
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromOffset(mid.X, mid.Y),
			Size = UDim2.fromOffset((tip - top).Magnitude + 2, 2.2),
			Rotation = math.deg(math.atan2(tip.Y - top.Y, tip.X - top.X)),
			BackgroundColor3 = SILHOUETTE,
			BorderSizePixel = 0,
		}, { corner(UDim.new(1, 0)) }).Parent =
			parent
	end
end

local function wallpaper(parent: Instance)
	local w = make("Frame", {
		Name = "Wallpaper",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Color3.new(1, 1, 1),
		BorderSizePixel = 0,
	}, {
		make("UIGradient", {
			Rotation = 90,
			Color = ColorSequence.new({
				ColorSequenceKeypoint.new(0, Color3.fromRGB(43, 36, 54)),
				ColorSequenceKeypoint.new(0.5, Color3.fromRGB(107, 74, 82)),
				ColorSequenceKeypoint.new(0.62, Color3.fromRGB(150, 98, 86)),
				ColorSequenceKeypoint.new(0.78, Color3.fromRGB(58, 42, 48)),
				ColorSequenceKeypoint.new(1, Color3.fromRGB(14, 12, 16)),
			}),
		}),
	})
	-- hills with a few city lights, then palms in front
	for _, h in { { -60, 318, 260, 120 }, { 120, 330, 320, 120 } } do
		make("Frame", {
			Position = UDim2.fromOffset(h[1], h[2]),
			Size = UDim2.fromOffset(h[3], h[4]),
			BackgroundColor3 = Color3.fromRGB(24, 19, 26),
			BorderSizePixel = 0,
		}, { corner(UDim.new(1, 0)) }).Parent =
			w
	end
	local rng = Random.new(7)
	for _ = 1, 26 do
		make("Frame", {
			Position = UDim2.fromOffset(rng:NextNumber(10, 270), rng:NextNumber(330, 360)),
			Size = UDim2.fromOffset(1.5, 1.5),
			BackgroundColor3 = C.ChampagneBright,
			BackgroundTransparency = rng:NextNumber(0.1, 0.6),
			BorderSizePixel = 0,
		}).Parent =
			w
	end
	make("Frame", {
		Position = UDim2.fromOffset(0, 352),
		Size = UDim2.new(1, 0, 1, -352),
		BackgroundColor3 = SILHOUETTE,
		BorderSizePixel = 0,
	}).Parent =
		w
	for _, p in
		{ { 34, 360, 150, -6 }, { 74, 360, 112, 5 }, { 196, 360, 168, 4 }, { 246, 360, 120, -8 }, { 140, 360, 84, 2 } }
	do
		palm(w, p[1], p[2], p[3], p[4])
	end
	w.Parent = parent
end

local function appTile(
	parent: Instance,
	index: number,
	id: string,
	name: string,
	glyph: string,
	onOpen: (TextButton) -> ()
)
	local tile = button({
		Name = id,
		Position = UDim2.fromOffset(16 + ((index - 1) % 3) * 86, 384 + math.floor((index - 1) / 3) * 88),
		Size = UDim2.fromOffset(76, 76),
		BackgroundColor3 = C.Ink,
		BackgroundTransparency = 0.38,
	}, { corner(UDim.new(0, 14)), stroke(Color3.new(1, 1, 1), 0.9) })
	icon(tile, glyph, 28, C.Champagne, UDim2.fromOffset(24, 13))
	label({
		Position = UDim2.fromOffset(0, 50),
		Size = UDim2.new(1, 0, 0, 16),
		Text = name,
		TextSize = 10,
		TextXAlignment = Enum.TextXAlignment.Center,
	}).Parent =
		tile
	local badge = label({
		Name = "Badge",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, 5, 0, -5),
		Size = UDim2.fromOffset(18, 18),
		BackgroundTransparency = 0,
		BackgroundColor3 = C.Champagne,
		TextColor3 = C.Ink,
		FontFace = Fnt.Label,
		TextSize = 10,
		TextXAlignment = Enum.TextXAlignment.Center,
		Visible = false,
	})
	corner(UDim.new(1, 0)).Parent = badge
	badge.Parent = tile
	tile.Activated:Connect(function()
		onOpen(tile)
	end)
	tile.Parent = parent
	tiles[id] = tile
	tileBadges[id] = badge
end

local function buildHome()
	local home = make("Frame", { Name = "home", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1 })
	wallpaper(home)
	caps(
		"LARPVILLE",
		11,
		C.Text,
		{ Position = UDim2.fromOffset(22, 26), Size = UDim2.fromOffset(160, 16), FontFace = Fnt.Label }
	).Parent =
		home
	caps("Beverly Hills", 6.5, C.TextDim, { Position = UDim2.fromOffset(22, 42), Size = UDim2.fromOffset(160, 10) }).Parent =
		home
	for i = 0, 3 do
		make("Frame", {
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.fromOffset(222 + i * 4, 41),
			Size = UDim2.fromOffset(2.5, 4 + i * 2),
			BackgroundColor3 = C.Text,
			BorderSizePixel = 0,
		}).Parent =
			home
	end
	make("Frame", {
		Position = UDim2.fromOffset(242, 31),
		Size = UDim2.fromOffset(18, 9),
		BackgroundTransparency = 1,
	}, {
		corner(UDim.new(0, 2.5)),
		stroke(C.Text, 0, 1),
		make("Frame", {
			Position = UDim2.fromOffset(2, 2),
			Size = UDim2.fromOffset(12, 5),
			BackgroundColor3 = C.Text,
			BorderSizePixel = 0,
		}),
	}).Parent =
		home
	clock = label({
		Position = UDim2.fromOffset(0, 74),
		Size = UDim2.new(1, 0, 0, 84),
		FontFace = Fnt.SerifLight,
		TextSize = 62,
		TextXAlignment = Enum.TextXAlignment.Center,
	})
	clock.Parent = home
	dateLabel = caps("", 10, C.Text, {
		Position = UDim2.fromOffset(0, 162),
		Size = UDim2.new(1, 0, 0, 16),
		TextXAlignment = Enum.TextXAlignment.Center,
	})
	dateLabel.Parent = home
	appTile(home, 1, "camera", "Camera", "camera", function()
		PhoneController.enterPhotoMode()
	end)
	appTile(home, 2, "instalarp", "InstaLARP", "image", function(t)
		openApp("instalarp", t)
	end)
	appTile(home, 3, "cars", "Car Index", "car", function(t)
		openApp("cars", t)
	end)
	appTile(home, 4, "bank", "Bank", "bank", function(t)
		openApp("bank", t)
	end)
	appTile(home, 5, "jobs", "Jobs", "briefcase", function(t)
		openApp("jobs", t)
	end)
	appTile(home, 6, "map", "Map", "pin", function(t)
		openApp("map", t)
	end)
	home.Parent = screen
end

-- Apps --------------------------------------------------------------------------

local function postLatest()
	(Remotes.get("PostPhoto") :: RemoteEvent):FireServer()
end

local function buildInsta()
	local p = page("instalarp")
	local rail = make(
		"Frame",
		{ Name = "Rail", Size = UDim2.new(0, 44, 1, 0), BackgroundColor3 = C.Surface, BorderSizePixel = 0 }
	)
	hairline(rail, UDim2.new(1, -1, 0, 0), UDim2.new(0, 1, 1, 0), 0.92)
	label({
		Position = UDim2.fromOffset(0, 16),
		Size = UDim2.fromOffset(44, 36),
		Text = "L",
		FontFace = Fnt.SerifItalic,
		TextSize = 26,
		TextColor3 = C.Champagne,
		TextXAlignment = Enum.TextXAlignment.Center,
	}).Parent =
		rail
	for i, spec in
		{ { "home", C.TextDim, goHome }, { "plus", C.TextDim, postLatest }, { "user", C.Champagne, nil :: any } }
	do
		local b = button({
			Name = spec[1],
			Position = UDim2.fromOffset(4, 98 + (i - 1) * 62),
			Size = UDim2.fromOffset(36, 36),
			BackgroundTransparency = 1,
		})
		icon(b, spec[1], 22, spec[2], UDim2.fromOffset(7, 7))
		if spec[3] then
			b.Activated:Connect(spec[3])
		end
		b.Parent = rail
	end
	make("Frame", {
		Position = UDim2.fromOffset(0, 226),
		Size = UDim2.fromOffset(2, 30),
		BackgroundColor3 = C.Champagne,
		BorderSizePixel = 0,
	}).Parent =
		rail
	rail.Parent = p
	label({
		Position = UDim2.fromOffset(58, 18),
		Size = UDim2.fromOffset(180, 32),
		Text = "InstaLARP",
		FontFace = Fnt.SerifItalic,
		TextSize = 22,
	}).Parent =
		p
	caps(
		"LARPVILLE Photography",
		6.5,
		C.TextDim,
		{ Position = UDim2.fromOffset(59, 52), Size = UDim2.fromOffset(200, 10) }
	).Parent =
		p

	local avatar = make("ImageLabel", {
		Position = UDim2.fromOffset(116, 80),
		Size = UDim2.fromOffset(100, 100),
		BackgroundColor3 = C.Raised,
		Image = "",
	}, { corner(UDim.new(1, 0)), stroke(C.Champagne, 0, 2) })
	avatar.Parent = p
	task.spawn(function()
		local ok, url = pcall(function()
			return Players:GetUserThumbnailAsync(
				player.UserId,
				Enum.ThumbnailType.HeadShot,
				Enum.ThumbnailSize.Size180x180
			)
		end)
		if ok then
			avatar.Image = url
		end
	end)
	local nameRow = make(
		"Frame",
		{ Position = UDim2.fromOffset(44, 188), Size = UDim2.fromOffset(236, 30), BackgroundTransparency = 1 },
		{
			make("UIListLayout", {
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, 6),
			}),
		}
	)
	label({
		Size = UDim2.fromOffset(0, 30),
		AutomaticSize = Enum.AutomaticSize.X,
		Text = player.DisplayName,
		FontFace = Fnt.Serif,
		TextSize = 20,
		TextTruncate = Enum.TextTruncate.None,
	}).Parent =
		nameRow
	local badge = make(
		"Frame",
		{ Size = UDim2.fromOffset(16, 16), BackgroundColor3 = C.Champagne, Visible = false },
		{ corner(UDim.new(1, 0)) }
	)
	icon(badge, "check", 16, C.Ink, UDim2.new(), 2.2)
	badge.Parent = nameRow
	nameRow.Parent = p
	insta.Badge = badge
	insta.Caption = caps("", 6.5, C.TextDim, {
		Position = UDim2.fromOffset(44, 222),
		Size = UDim2.fromOffset(236, 10),
		TextXAlignment = Enum.TextXAlignment.Center,
	})
	insta.Caption.Parent = p
	for i, key in { "Posts", "Followers", "Income" } do
		local x = 44 + (i - 1) * 78.6
		local v = label({
			Position = UDim2.fromOffset(x, 244),
			Size = UDim2.fromOffset(78, 20),
			FontFace = Fnt.Label,
			TextSize = 15,
			TextXAlignment = Enum.TextXAlignment.Center,
		})
		v.Parent = p
		label({
			Position = UDim2.fromOffset(x, 266),
			Size = UDim2.fromOffset(78, 14),
			Text = if key == "Income" then "Per Minute" else key,
			TextSize = 9,
			TextColor3 = C.TextDim,
			TextXAlignment = Enum.TextXAlignment.Center,
		}).Parent =
			p
		if i > 1 then
			hairline(p, UDim2.fromOffset(x, 248), UDim2.fromOffset(1, 30), 0.86)
		end
		insta[key] = v
	end
	local post = button({
		Name = "Post",
		Position = UDim2.fromOffset(56, 300),
		Size = UDim2.fromOffset(212, 44),
		BackgroundColor3 = C.Champagne,
		FontFace = Fnt.Label,
		TextSize = 11,
		TextColor3 = C.Ink,
	}, { corner(UDim.new(0, 10)) })
	post.Activated:Connect(postLatest)
	post.Parent = p
	insta.Post = post
	local verify = card({ Position = UDim2.fromOffset(56, 356), Size = UDim2.fromOffset(212, 74) })
	caps("Verification", 7, C.TextDim, { Position = UDim2.fromOffset(14, 12), Size = UDim2.fromOffset(180, 12) }).Parent =
		verify
	local track = make("Frame", {
		Position = UDim2.fromOffset(14, 32),
		Size = UDim2.new(1, -28, 0, 4),
		BackgroundColor3 = C.Raised,
		BorderSizePixel = 0,
	}, {
		corner(UDim.new(1, 0)),
	})
	insta.Fill = make(
		"Frame",
		{ Size = UDim2.fromScale(0, 1), BackgroundColor3 = C.Champagne, BorderSizePixel = 0 },
		{ corner(UDim.new(1, 0)) }
	)
	insta.Fill.Parent = track
	track.Parent = verify
	insta.VerifyText = label({
		Position = UDim2.fromOffset(14, 44),
		Size = UDim2.new(1, -28, 0, 18),
		TextSize = 11,
		TextColor3 = C.Text,
	})
	insta.VerifyText.Parent = verify
	verify.Parent = p
	local roll = card({ Position = UDim2.fromOffset(56, 442), Size = UDim2.fromOffset(212, 58) })
	caps("Camera Roll", 7, C.TextDim, { Position = UDim2.fromOffset(14, 12), Size = UDim2.fromOffset(180, 12) }).Parent =
		roll
	insta.Roll = label({ Position = UDim2.fromOffset(14, 28), Size = UDim2.new(1, -28, 0, 18), TextSize = 11 })
	insta.Roll.Parent = roll
	roll.Parent = p
end

local function buildCars()
	local _, body = appPage("cars", "Car Index", "LARPVILLE Vehicle Collection")
	carCount = label({ Size = UDim2.new(1, 0, 0, 20), TextSize = 13, TextXAlignment = Enum.TextXAlignment.Center })
	carCount.Parent = body
	local holder = make(
		"Frame",
		{ Position = UDim2.fromOffset(0, 28), Size = UDim2.new(1, 0, 1, -28), BackgroundTransparency = 1 }
	)
	holder.Parent = body
	local rows = list(holder, 6)
	local order = table.clone(CarsConfig.List)
	table.sort(order, function(a, b) -- rarest first, like the concept
		return CarsConfig.Rarity[a.Rarity].Order > CarsConfig.Rarity[b.Rarity].Order
	end)
	for i, car in order do
		local rarity = CarsConfig.Rarity[car.Rarity]
		local row = card({ LayoutOrder = i, Size = UDim2.new(1, 0, 0, 62) })
		local thumb = make("Frame", {
			Position = UDim2.fromOffset(8, 8),
			Size = UDim2.fromOffset(84, 46),
			BackgroundColor3 = Color3.new(1, 1, 1),
		}, {
			corner(UDim.new(0, 6)),
			make("UIGradient", {
				Rotation = 90,
				Color = ColorSequence.new(Color3.fromRGB(46, 46, 52), Color3.fromRGB(17, 17, 20)),
			}),
		})
		local glyph = icon(thumb, "car", 38, C.TextFaint, UDim2.fromOffset(23, 4))
		thumb.Parent = row
		local name = label({
			Position = UDim2.fromOffset(102, 12),
			Size = UDim2.fromOffset(84, 18),
			FontFace = Fnt.Label,
			TextSize = 12,
		})
		name.Parent = row
		local class = label({
			Position = UDim2.fromOffset(102, 31),
			Size = UDim2.fromOffset(84, 16),
			TextSize = 10,
			TextColor3 = C.TextDim,
		})
		class.Parent = row
		local chip = make("Frame", {
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.new(1, -8, 0.5, 0),
			Size = UDim2.fromOffset(64, 20),
			BackgroundColor3 = C.Raised,
		}, { corner(UDim.new(0, 6)), stroke(rarity.Color, 0.15) })
		label({
			Size = UDim2.fromScale(1, 1),
			Text = rarity.Name,
			FontFace = Fnt.Label,
			TextSize = 9,
			TextColor3 = rarity.Color,
			TextXAlignment = Enum.TextXAlignment.Center,
		}).Parent =
			chip
		chip.Parent = row
		row.Parent = rows
		carRows[car.Id] = { Name = name, Class = class, Glyph = glyph, Thumb = thumb, Color = rarity.Color }
	end
end

local function buildBank()
	local _, body = appPage("bank", "Bank", "LARPVILLE Private Banking")
	caps("Available Balance", 7, C.TextDim, {
		Position = UDim2.fromOffset(0, 4),
		Size = UDim2.new(1, 0, 0, 12),
		TextXAlignment = Enum.TextXAlignment.Center,
	}).Parent =
		body
	local cash = label({
		Position = UDim2.fromOffset(0, 18),
		Size = UDim2.new(1, 0, 0, 44),
		FontFace = Fnt.Serif,
		TextSize = 32,
		TextColor3 = C.ChampagneBright,
		TextXAlignment = Enum.TextXAlignment.Center,
	})
	cash.Parent = body
	walletRows.Cash = cash
	local holder = make(
		"Frame",
		{ Position = UDim2.fromOffset(0, 76), Size = UDim2.new(1, 0, 1, -76), BackgroundTransparency = 1 }
	)
	holder.Parent = body
	local rows = list(holder, 8)
	statRow(rows, 1, "Income", "Income / Min")
	statRow(rows, 2, "Clout", "Clout")
	statRow(rows, 3, "Followers", "Followers")
	statRow(rows, 4, "Rank", "Rank")
	statRow(rows, 5, "XP", "LARP XP")
	statRow(rows, 6, "Photos", "Camera Roll")
end

local function buildJobs()
	local _, body = appPage("jobs", "Jobs", "Work the Boulevard")
	local c = card({ Size = UDim2.fromScale(1, 0), AutomaticSize = Enum.AutomaticSize.Y })
	make("UIPadding", {
		PaddingLeft = UDim.new(0, 14),
		PaddingRight = UDim.new(0, 14),
		PaddingTop = UDim.new(0, 12),
		PaddingBottom = UDim.new(0, 12),
	}).Parent =
		c
	jobsBody = label({
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		TextWrapped = true,
		TextTruncate = Enum.TextTruncate.None,
		TextYAlignment = Enum.TextYAlignment.Top,
		RichText = true,
		TextSize = 12,
		LineHeight = 1.2,
	})
	jobsBody.Parent = c
	c.Parent = body
end

local function buildMap()
	local _, body = appPage("map", "Map", "Beverly Hills Directory")
	caps("You Are At", 7, C.TextDim, {
		Position = UDim2.fromOffset(0, 2),
		Size = UDim2.new(1, 0, 0, 12),
		TextXAlignment = Enum.TextXAlignment.Center,
	}).Parent =
		body
	mapHere = label({
		Position = UDim2.fromOffset(0, 16),
		Size = UDim2.new(1, 0, 0, 26),
		FontFace = Fnt.Serif,
		TextSize = 18,
		TextXAlignment = Enum.TextXAlignment.Center,
	})
	mapHere.Parent = body
	local holder = make(
		"Frame",
		{ Position = UDim2.fromOffset(0, 52), Size = UDim2.new(1, 0, 1, -52), BackgroundTransparency = 1 }
	)
	holder.Parent = body
	local rows = list(holder, 6)
	for i, loc in Locations.List do
		local row = card({ LayoutOrder = i, Size = UDim2.new(1, 0, 0, 44) })
		icon(row, "pin", 18, C.Champagne, UDim2.fromOffset(12, 13))
		label({
			Position = UDim2.fromOffset(38, 6),
			Size = UDim2.new(1, -48, 0, 18),
			Text = loc.Name,
			FontFace = Fnt.Label,
			TextSize = 12,
		}).Parent =
			row
		label({
			Position = UDim2.fromOffset(38, 23),
			Size = UDim2.new(1, -48, 0, 14),
			Text = loc.Subtitle or "",
			TextSize = 10,
			TextColor3 = C.TextDim,
		}).Parent =
			row
		row.Parent = rows
		mapRows[loc.Id] = { Row = row, Stroke = row:FindFirstChildOfClass("UIStroke") :: UIStroke }
	end
end

local function buildPhone()
	device = make("Frame", {
		Name = "Device",
		AnchorPoint = Vector2.new(1, 1),
		Position = CLOSED_POS,
		Size = UDim2.fromOffset(DEVICE_W, DEVICE_H),
		BackgroundColor3 = Color3.new(1, 1, 1),
		Visible = false,
	}, {
		corner(UDim.new(0, 42)),
		stroke(C.Champagne, 0.62, 1),
		make(
			"UIGradient",
			{ Rotation = 90, Color = ColorSequence.new(Color3.fromRGB(58, 58, 63), Color3.fromRGB(28, 28, 32)) }
		),
	})
	deviceScale = make("UIScale", {})
	deviceScale.Parent = device
	screen = make("CanvasGroup", {
		Name = "Screen",
		Position = UDim2.fromOffset(10, 10),
		Size = UDim2.fromOffset(SCREEN_W, SCREEN_H),
		BackgroundColor3 = C.Ink,
		BorderSizePixel = 0,
	}, { corner(UDim.new(0, 32)) })
	screen.Parent = device
	buildHome()
	buildInsta()
	buildCars()
	buildBank()
	buildJobs()
	buildMap()
	make("Frame", {
		Name = "HomeIndicator",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -13),
		Size = UDim2.fromOffset(96, 3),
		BackgroundColor3 = C.Champagne,
		BorderSizePixel = 0,
		ZIndex = 20,
	}, { corner(UDim.new(1, 0)) }).Parent =
		screen
	device.Parent = gui
end

-- Camera (full screen) ------------------------------------------------------------

local function bracket(anchor: Vector2, pos: UDim2)
	for _, horizontal in { true, false } do
		make("Frame", {
			AnchorPoint = anchor,
			Position = pos,
			Size = if horizontal then UDim2.fromOffset(30, 2) else UDim2.fromOffset(2, 30),
			BackgroundColor3 = Color3.new(1, 1, 1),
			BackgroundTransparency = 0.08,
			BorderSizePixel = 0,
		}).Parent =
			viewfinder
	end
end

local function buildViewfinder()
	viewfinder = make(
		"Frame",
		{ Name = "Viewfinder", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false }
	)
	local top = make(
		"Frame",
		{ Size = UDim2.new(1, 0, 0, 70), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.25, BorderSizePixel = 0 }
	)
	top.Parent = viewfinder
	closeButton = button({
		Name = "Close",
		Position = UDim2.fromOffset(20, 17),
		Size = UDim2.fromOffset(36, 36),
		BackgroundTransparency = 1,
	})
	icon(closeButton, "close", 22, C.Text, UDim2.fromOffset(7, 7), 1.6)
	closeButton.Parent = top
	caps("LARPVILLE Camera", 10, C.Text, {
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 16),
		Size = UDim2.fromOffset(360, 16),
		FontFace = Fnt.Label,
		TextXAlignment = Enum.TextXAlignment.Center,
	}).Parent =
		top
	shotPlace = caps("", 8, C.Champagne, {
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 38),
		Size = UDim2.fromOffset(360, 14),
		TextXAlignment = Enum.TextXAlignment.Center,
	})
	shotPlace.Parent = top
	shotHint = label({
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 92),
		Size = UDim2.fromOffset(460, 26),
		FontFace = Fnt.Serif,
		TextSize = 20,
		TextXAlignment = Enum.TextXAlignment.Center,
	})
	make("UIStroke", { Color = C.Ink, Transparency = 0.45, Thickness = 1.5 }).Parent = shotHint
	shotHint.Parent = viewfinder
	local inX, inTop, inBottom = 0.16, 150, 170
	bracket(Vector2.new(0, 0), UDim2.new(inX, 0, 0, inTop))
	bracket(Vector2.new(1, 0), UDim2.new(1 - inX, 0, 0, inTop))
	bracket(Vector2.new(0, 1), UDim2.new(inX, 0, 1, -inBottom))
	bracket(Vector2.new(1, 1), UDim2.new(1 - inX, 0, 1, -inBottom))

	local bottom = make("Frame", {
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, 130),
		BackgroundColor3 = C.Ink,
		BackgroundTransparency = 0.25,
		BorderSizePixel = 0,
	})
	bottom.Parent = viewfinder
	local thumb = make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, -150, 0.5, 0),
		Size = UDim2.fromOffset(52, 52),
		BackgroundColor3 = Color3.new(1, 1, 1),
	}, {
		corner(UDim.new(0, 10)),
		stroke(Color3.new(1, 1, 1), 0.75),
		make("UIGradient", {
			Rotation = 90,
			Color = ColorSequence.new(Color3.fromRGB(70, 56, 72), Color3.fromRGB(150, 98, 86)),
		}),
	})
	rollCount = label({
		Size = UDim2.fromScale(1, 1),
		FontFace = Fnt.Label,
		TextSize = 14,
		TextXAlignment = Enum.TextXAlignment.Center,
	})
	rollCount.Parent = thumb
	thumb.Parent = bottom
	shutterButton = button({
		Name = "Shutter",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(76, 76),
		BackgroundTransparency = 1,
	}, {
		corner(UDim.new(1, 0)),
		make("UIStroke", { Color = Color3.new(1, 1, 1), Thickness = 3, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }),
		make("Frame", {
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromOffset(62, 62),
			BackgroundColor3 = C.Text,
		}, { corner(UDim.new(1, 0)) }),
	})
	shutterButton.Parent = bottom
	readyButton = button({
		Name = "Ready",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, 150, 0.5, 0),
		Size = UDim2.fromOffset(92, 34),
		BackgroundColor3 = C.Ink,
		BackgroundTransparency = 0.2,
		FontFace = Fnt.Label,
		TextSize = 10,
		TextColor3 = C.Champagne,
	}, { corner(UDim.new(1, 0)), stroke(C.Champagne, 0.4) })
	readyButton.Activated:Connect(function()
		PhoneController.exitPhotoMode()
		PhoneController.open("instalarp")
	end)
	readyButton.Parent = bottom
	flash = make("Frame", {
		Name = "Flash",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Color3.new(1, 1, 1),
		BackgroundTransparency = 1,
		ZIndex = 10,
	})
	flash.Parent = viewfinder
	viewfinder.Parent = gui
end

local function build()
	gui = make("ScreenGui", {
		Name = "Phone",
		ResetOnSpawn = false,
		DisplayOrder = 20,
		ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	})
	phoneButton = button({
		Name = "PhoneButton",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.new(1, -20, 1, -20),
		Size = UDim2.fromOffset(60, 60),
		BackgroundColor3 = C.Ink,
		BackgroundTransparency = 0.15,
	}, { corner(UDim.new(1, 0)), stroke(C.Champagne, 0.35) })
	icon(phoneButton, "phone", 26, C.Champagne, UDim2.fromOffset(17, 17))
	buttonHint = label({
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 0, -4),
		Size = UDim2.fromOffset(60, 12),
		TextXAlignment = Enum.TextXAlignment.Center,
		FontFace = Fnt.Label,
		TextSize = 10,
		TextColor3 = C.TextDim,
	})
	buttonHint.Parent = phoneButton
	phoneButton.Parent = gui
	buildPhone()
	buildViewfinder()
	gui.Parent = player:WaitForChild("PlayerGui")
end

-- Live content ----------------------------------------------------------------

local function refreshClock()
	clock.Text = os.date("%H:%M") :: string
	dateLabel.Text = spaced(os.date("%a, %b %d") :: string)
end

local function refreshBadges()
	local waiting = attr(PlayerStats.UnpostedPhotos)
	tileBadges.instalarp.Visible = waiting > 0
	tileBadges.instalarp.Text = tostring(math.min(waiting, 9))
end

local function refreshWallet()
	walletRows.Cash.Text = Format.cash(attr(PlayerStats.Cash))
	walletRows.Income.Text = `{Format.cash(attr(PlayerStats.IncomePerMinute))}`
	walletRows.Clout.Text = Format.compact(attr(PlayerStats.Clout))
	walletRows.Followers.Text = Format.compact(attr(PlayerStats.Followers))
	local info = Progression.info(attr(PlayerStats.LarpXP))
	walletRows.Rank.Text = `{info.Rank} · {info.Title}`
	walletRows.XP.Text = if info.NextAt
		then `{Format.compact(info.XP)} / {Format.compact(info.NextAt)}`
		else Format.compact(info.XP)
	walletRows.Photos.Text = `{attr(PlayerStats.PhotoCount)} photos`
end

function PhoneController.refreshInsta()
	if not insta.Post then
		return
	end
	local followers = attr(PlayerStats.Followers)
	insta.Posts.Text = Format.compact(attr(PlayerStats.Posts))
	insta.Followers.Text = Format.compact(followers)
	insta.Income.Text = Format.cash(attr(PlayerStats.IncomePerMinute))
	local info = Progression.info(attr(PlayerStats.LarpXP))
	insta.Caption.Text = spaced(`Rank {info.Rank} · {info.Title}`)
	local waiting = attr(PlayerStats.UnpostedPhotos)
	insta.Post.Text = if waiting > 0
		then spaced(`Post latest photo · {waiting} ready`)
		else spaced("Take a photo to post")
	insta.Post.BackgroundColor3 = if waiting > 0 then C.Champagne else C.Raised
	insta.Post.TextColor3 = if waiting > 0 then C.Ink else C.TextDim
	local verified = player:GetAttribute(PlayerStats.Verified) == true
	insta.Badge.Visible = verified
	insta.Fill.Size = UDim2.fromScale(math.clamp(followers / Insta.VerifiedFollowers, 0, 1), 1)
	insta.VerifyText.Text = if verified
		then "Verified creator"
		else `{Format.compact(math.max(0, Insta.VerifiedFollowers - followers))} followers to go`
	insta.Roll.Text = `{waiting} ready to post · {attr(PlayerStats.PhotoCount)} in roll`
end

function PhoneController.refreshCars()
	if not carCount then
		return
	end
	local found = {}
	local raw = player:GetAttribute(PlayerStats.CarIndex)
	for id in string.gmatch(if type(raw) == "string" then raw else "", "[^,]+") do
		found[id] = true
	end
	for _, car in CarsConfig.List do
		local row = carRows[car.Id]
		local seen = found[car.Id] == true
		row.Name.Text = if seen then car.Name else "???"
		row.Name.TextColor3 = if seen then C.Text else C.TextDim
		row.Class.Text = if seen then car.Class else "Undiscovered"
		Icons.tint(row.Glyph, if seen then row.Color else C.TextFaint)
		row.Thumb.BackgroundTransparency = if seen then 0 else 0.55
	end
	carCount.Text = `{attr(PlayerStats.CarsFound)} of {#CarsConfig.List}`
end

local function refreshJobs()
	local jobId = player:GetAttribute(PlayerStats.JobId)
	local current = if type(jobId) == "string" then Jobs.ById[jobId] else nil
	local lines = {}
	local gold = C.Champagne:ToHex()
	if current then
		table.insert(lines, `<font color="#{gold}"><b>ON SHIFT · {string.upper(current.Name)}</b></font>`)
		table.insert(
			lines,
			`{attr(PlayerStats.JobTasksDone)} of {attr(PlayerStats.JobTasksMax)} done · {Format.cash(
				attr(PlayerStats.JobEarned)
			)} earned`
		)
		table.insert(lines, "End the shift at the stand.\n")
	end
	for _, job in Jobs.List do
		local where = Locations.ById[job.LocationId]
		table.insert(lines, `<b>{string.upper(job.Name)}</b>`)
		table.insert(lines, `<font color="#A9A49B">{where and where.Name or job.LocationId} · Rodeo Drive</font>`)
		table.insert(
			lines,
			`{Format.cash(job.PayPerTask)} + {job.XPPerTask} LARP XP per car, up to {job.MaxTasksPerShift} cars a shift.`
		)
		table.insert(lines, "Clock in at the stand outside Kazu.")
	end
	jobsBody.Text = table.concat(lines, "\n")
end

local function refreshMap()
	local here = player:GetAttribute(PlayerStats.CurrentLocation)
	local loc = if type(here) == "string" then Locations.ById[here] else nil
	mapHere.Text = if loc then loc.Name else "Beverly Hills"
	for id, r in mapRows do
		r.Stroke.Color = if id == here then C.Champagne else Color3.new(1, 1, 1)
		r.Stroke.Transparency = if id == here then 0.1 else 0.93
	end
end

refreshers.instalarp = function()
	PhoneController.refreshInsta()
end
refreshers.cars = function()
	PhoneController.refreshCars()
end
refreshers.bank = refreshWallet
refreshers.jobs = refreshJobs
refreshers.map = refreshMap

local function context(): OpportunityRules.Context
	local loc = player:GetAttribute(PlayerStats.CurrentLocation)
	local job = player:GetAttribute(PlayerStats.JobId)
	local step = player:GetAttribute(PlayerStats.JobStep)
	return {
		LocationId = if type(loc) == "string" and loc ~= "" then loc else nil,
		JobId = if type(job) == "string" and job ~= "" then job else nil,
		JobStep = if type(step) == "string" and step ~= "" then step else nil,
	}
end

local function refreshViewfinder()
	local ctx = context()
	local where = ctx.LocationId and Locations.ById[ctx.LocationId]
	shotPlace.Text = spaced(if where then where.Name else "Beverly Hills")
	local waiting = attr(PlayerStats.UnpostedPhotos)
	rollCount.Text = tostring(attr(PlayerStats.PhotoCount))
	readyButton.Visible = waiting > 0
	readyButton.Text = spaced(`{waiting} ready`)
	for _, opp in Opportunities.List do
		if OpportunityRules.meets(opp, ctx) then
			shotHint.Text = if opp.CatchChance > 0 then `{opp.Name} · risky` else opp.Name
			shotHint.TextColor3 = if opp.CatchChance > 0 then C.Cancel else C.Text
			return
		end
	end
	shotHint.Text = "Frame a car or a landmark"
	shotHint.TextColor3 = C.TextDim
end

local function refreshHint()
	local binding = toggleAction and toggleAction.PreferredBinding
	if binding and binding.KeyCode ~= Enum.KeyCode.None then
		buttonHint.Text = UserInputService:GetStringForKeyCode(binding.KeyCode)
	else
		buttonHint.Text = ""
	end
end

-- Size: one scale per screen (design system: height / 1080, clamped); 82% of the
-- screen height on touch.
local function refreshScale()
	local camera = Workspace.CurrentCamera
	local h = if camera then camera.ViewportSize.Y else 1080
	local ok, touch = pcall(function()
		return (UserInputService :: any).PreferredInput == Enum.PreferredInput.Touch
	end)
	deviceScale.Scale = if ok and touch then math.min(1.25, h * 0.82 / DEVICE_H) else math.clamp(h / 1080, 0.72, 1.25)
end

-- Open / close ----------------------------------------------------------------

local function setPhoneOpen(open: boolean)
	if open == phoneOpen then
		return
	end
	phoneOpen = open
	local target = deviceScale.Scale
	if open then
		refreshScale()
		target = deviceScale.Scale
		refreshClock()
		refreshBadges()
		device.Position = CLOSED_POS
		deviceScale.Scale = target * 0.96
		device.Visible = true
		TweenService:Create(device, M.PhoneOpen, { Position = OPEN_POS }):Play()
		TweenService:Create(deviceScale, M.PhoneOpen, { Scale = target }):Play()
	else
		local tween = TweenService:Create(device, M.PhoneClose, { Position = CLOSED_POS })
		tween:Play()
		tween.Completed:Once(function()
			if not phoneOpen then
				device.Visible = false
				for id, p in pages do -- next open starts on the home screen
					p.Visible = false
					pageOrigin[id] = nil
				end
				currentPage = "home"
			end
		end)
	end
end

-- Open the phone, optionally straight into an app (used by the camera's "ready" chip).
function PhoneController.open(app: string?)
	setPhoneOpen(true)
	if app and pages[app] then
		openApp(app, tiles[app])
	end
end

-- The HUD stat card sits under the camera's top bar; hide it while framing a shot.
local function setStatCardVisible(visible: boolean)
	local hud = player.PlayerGui:FindFirstChild("MainHUD")
	local cardFrame = hud and hud:FindFirstChild("StatCard")
	if cardFrame and cardFrame:IsA("GuiObject") then
		cardFrame.Visible = visible
	end
end

function PhoneController.enterPhotoMode()
	setPhoneOpen(false)
	photoMode = true
	setStatCardVisible(false)
	refreshViewfinder()
	viewfinder.Visible = true
	phoneButton.Visible = false
	photoContext.Enabled = true
end

function PhoneController.exitPhotoMode()
	photoMode = false
	setStatCardVisible(true)
	viewfinder.Visible = false
	phoneButton.Visible = true
	photoContext.Enabled = false
end

local function shutter()
	if not photoMode or os.clock() - lastShutter < SHUTTER_COOLDOWN then
		return
	end
	lastShutter = os.clock()
	flash.BackgroundTransparency = 0.1
	TweenService:Create(flash, M.Slow, { BackgroundTransparency = 1 }):Play()
	local remote = Remotes.get("TakePhoto") :: RemoteEvent
	remote:FireServer()
end

-- Input -----------------------------------------------------------------------

local function binding(action: InputAction, props: { [string]: any })
	local b = Instance.new("InputBinding")
	for k, v in props do
		(b :: any)[k] = v
	end
	b.Parent = action
end

local function action(inputContext: InputContext, name: string): InputAction
	local a = Instance.new("InputAction")
	a.Name = name
	a.Type = Enum.InputActionType.Bool
	a.Parent = inputContext
	return a
end

local function buildInputs()
	local folder = Instance.new("Folder")
	folder.Name = "MB_Inputs"
	local phoneContext = Instance.new("InputContext")
	phoneContext.Name = "PhoneContext"
	phoneContext.Parent = folder
	toggleAction = action(phoneContext, "TogglePhone")
	binding(toggleAction, { Name = "Keyboard", KeyCode = Enum.KeyCode.P })
	binding(toggleAction, { Name = "Gamepad", KeyCode = Enum.KeyCode.DPadUp })
	binding(toggleAction, { Name = "Touch", UIButton = phoneButton })

	photoContext = Instance.new("InputContext")
	photoContext.Name = "PhotoContext"
	photoContext.Enabled = false
	photoContext.Parent = folder
	local shutterAction = action(photoContext, "Shutter")
	binding(shutterAction, { Name = "Keyboard", KeyCode = Enum.KeyCode.F })
	binding(shutterAction, { Name = "Gamepad", KeyCode = Enum.KeyCode.ButtonR2 })
	binding(shutterAction, { Name = "Touch", UIButton = shutterButton })
	local closeAction = action(photoContext, "ClosePhoto")
	binding(closeAction, { Name = "Keyboard", KeyCode = Enum.KeyCode.Backspace })
	binding(closeAction, { Name = "Gamepad", KeyCode = Enum.KeyCode.ButtonB })
	binding(closeAction, { Name = "Touch", UIButton = closeButton })
	folder.Parent = ReplicatedStorage

	toggleAction.Pressed:Connect(function()
		if photoMode then
			PhoneController.exitPhotoMode()
		else
			setPhoneOpen(not phoneOpen)
		end
	end)
	shutterAction.Pressed:Connect(shutter)
	closeAction.Pressed:Connect(PhoneController.exitPhotoMode)
	toggleAction:GetPropertyChangedSignal("PreferredBinding"):Connect(refreshHint)
	refreshHint()
end

function PhoneController.init()
	build()
	buildInputs()
end

function PhoneController.start()
	local function watch(names: { string }, fn: () -> ())
		for _, name in names do
			player:GetAttributeChangedSignal(name):Connect(fn)
		end
	end
	watch({
		PlayerStats.Cash,
		PlayerStats.Clout,
		PlayerStats.Followers,
		PlayerStats.LarpXP,
		PlayerStats.PhotoCount,
		PlayerStats.IncomePerMinute,
	}, function()
		if phoneOpen and currentPage == "bank" then
			refreshWallet()
		end
	end)
	watch({
		PlayerStats.Followers,
		PlayerStats.Posts,
		PlayerStats.IncomePerMinute,
		PlayerStats.UnpostedPhotos,
		PlayerStats.PhotoCount,
		PlayerStats.Verified,
		PlayerStats.LarpXP,
	}, function()
		refreshBadges()
		if phoneOpen and currentPage == "instalarp" then
			PhoneController.refreshInsta()
		end
		if photoMode then
			refreshViewfinder()
		end
	end)
	watch({ PlayerStats.CarIndex, PlayerStats.CarsFound }, function()
		if phoneOpen and currentPage == "cars" then
			PhoneController.refreshCars()
		end
	end)
	watch({ PlayerStats.JobId, PlayerStats.JobStep, PlayerStats.JobTasksDone, PlayerStats.CurrentLocation }, function()
		if photoMode then
			refreshViewfinder()
		end
		if phoneOpen and currentPage == "jobs" then
			refreshJobs()
		end
		if phoneOpen and currentPage == "map" then
			refreshMap()
		end
	end)
	task.spawn(function()
		while true do
			task.wait(15)
			if phoneOpen then
				refreshClock()
			end
		end
	end)
end

return PhoneController
