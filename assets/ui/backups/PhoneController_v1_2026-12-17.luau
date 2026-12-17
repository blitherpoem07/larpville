--!strict
-- PhoneController: the in-game phone. Every app shown here works:
--   Camera  -> photo mode viewfinder; the shutter asks the server to take the shot
--   Wallet  -> live stats the server publishes (cash, clout, followers, rank, photos)
--   Jobs    -> current shift, or where to find work
-- Input goes through the Input Action System (keyboard, gamepad and touch bindings).
-- Photos are game records kept by the server; nothing here captures the screen.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Build = require(ReplicatedStorage.Shared.UI.Build)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Jobs = require(ReplicatedStorage.Shared.Config.Jobs)
local Locations = require(ReplicatedStorage.Shared.Config.Locations)
local Opportunities = require(ReplicatedStorage.Shared.Config.Opportunities)
local OpportunityRules = require(ReplicatedStorage.Shared.OpportunityRules)
local PlayerStats = require(ReplicatedStorage.Shared.PlayerStats)
local Progression = require(ReplicatedStorage.Shared.Progression)
local CarsConfig = require(ReplicatedStorage.Shared.Config.Cars)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Theme = require(ReplicatedStorage.Shared.UI.Theme)

local player = Players.LocalPlayer
local make, text, corner, stroke = Build.make, Build.text, Build.corner, Build.stroke

local PhoneController = {}

local PHONE_W, PHONE_H = 270, 500
local SHUTTER_COOLDOWN = 1.2

local gui: ScreenGui
local phoneButton: TextButton
local buttonHint: TextLabel
local phone: Frame
local pages: { [string]: Frame } = {}
local header: TextLabel
local backButton: TextButton
local clock: TextLabel
local walletRows: { [string]: TextLabel } = {}
local instaRows: { [string]: TextLabel } = {}
local instaBadge: TextLabel
local postButton: TextButton
local carRows: { [string]: { Name: TextLabel, Tag: TextLabel } } = {}
local carCount: TextLabel
local jobsBody: TextLabel
local viewfinder: Frame
local shotHint: TextLabel
local shotPlace: TextLabel
local shutterButton: TextButton
local closeButton: TextButton
local flash: Frame

local phoneOpen = false
local photoMode = false
local currentPage = "home"
local lastShutter = 0

local toggleAction: InputAction
local photoContext: InputContext

-- UI construction -------------------------------------------------------------

local function appTile(name: string, glyph: string, order: number, onOpen: () -> ()): TextButton
	local tile = make("TextButton", {
		Name = name,
		LayoutOrder = order,
		Size = UDim2.fromOffset(70, 92),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
	}, {
		make("Frame", {
			Name = "Icon",
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.fromScale(0.5, 0),
			Size = UDim2.fromOffset(62, 62),
			BackgroundColor3 = Theme.Color.Graphite,
		}, {
			corner(UDim.new(0, 16)),
			stroke(Theme.Color.Gold, 0.55),
			text({
				Size = UDim2.fromScale(1, 1),
				Text = glyph,
				TextXAlignment = Enum.TextXAlignment.Center,
				FontFace = Theme.Font.Heavy,
				TextSize = 24,
				TextColor3 = Theme.Color.Gold,
			}),
		}),
		text({
			Name = "Label",
			Position = UDim2.fromOffset(0, 68),
			Size = UDim2.new(1, 0, 0, 16),
			Text = name,
			TextXAlignment = Enum.TextXAlignment.Center,
			FontFace = Theme.Font.Label,
			TextSize = 12,
		}),
	})
	tile.Activated:Connect(onOpen)
	return tile
end

local function page(name: string): Frame
	local p = make("Frame", {
		Name = name,
		Position = UDim2.fromOffset(0, 74),
		Size = UDim2.new(1, 0, 1, -96),
		BackgroundTransparency = 1,
		Visible = false,
	})
	p.Parent = phone
	pages[name] = p
	return p
end

local function showPage(name: string)
	currentPage = name
	for id, p in pages do
		p.Visible = id == name
	end
	backButton.Visible = name ~= "home"
	header.Text = if name == "home" then "" else string.upper(name)
end

local function walletRow(parent: Instance, order: number, key: string, label: string)
	local row = make("Frame", {
		Name = key,
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 44),
		BackgroundColor3 = Theme.Color.Charcoal,
	}, {
		corner(UDim.new(0, 10)),
		text({
			Position = UDim2.fromOffset(14, 0),
			Size = UDim2.new(0.5, -14, 1, 0),
			Text = label,
			FontFace = Theme.Font.Label,
			TextSize = 12,
			TextColor3 = Theme.Color.SilverDim,
		}),
	})
	local value = text({
		Name = "Value",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -14, 0, 0),
		Size = UDim2.fromScale(0.6, 1),
		TextXAlignment = Enum.TextXAlignment.Right,
		FontFace = Theme.Font.Heavy,
		TextSize = 15,
	})
	value.Parent = row
	row.Parent = parent
	walletRows[key] = value
end

local function buildPhone()
	phone = make("Frame", {
		Name = "Device",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.new(1, -16, 1, PHONE_H + 40),
		Size = UDim2.fromOffset(PHONE_W, PHONE_H),
		BackgroundColor3 = Theme.Color.Black,
		Visible = false,
	}, {
		corner(UDim.new(0, 34)),
		stroke(Theme.Color.Silver, 0.4, 2),
	})
	-- Status bar
	clock = text({
		Name = "Clock",
		Position = UDim2.fromOffset(26, 14),
		Size = UDim2.fromOffset(80, 16),
		FontFace = Theme.Font.Label,
		TextSize = 12,
	})
	clock.Parent = phone
	text({
		Name = "Carrier",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -26, 0, 14),
		Size = UDim2.fromOffset(100, 16),
		Text = "LARPTEL 5G",
		TextXAlignment = Enum.TextXAlignment.Right,
		FontFace = Theme.Font.Label,
		TextSize = 11,
		TextColor3 = Theme.Color.SilverDim,
	}).Parent =
		phone
	backButton = make("TextButton", {
		Name = "Back",
		Position = UDim2.fromOffset(18, 40),
		Size = UDim2.fromOffset(70, 26),
		BackgroundTransparency = 1,
		Text = "< Back",
		TextXAlignment = Enum.TextXAlignment.Left,
		FontFace = Theme.Font.Label,
		TextSize = 13,
		TextColor3 = Theme.Color.Gold,
		Visible = false,
	})
	backButton.Activated:Connect(function()
		showPage("home")
	end)
	backButton.Parent = phone
	header = text({
		Name = "Header",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 40),
		Size = UDim2.fromOffset(140, 26),
		TextXAlignment = Enum.TextXAlignment.Center,
		FontFace = Theme.Font.Heavy,
		TextSize = 15,
	})
	header.Parent = phone
	-- Home bar
	make("Frame", {
		Name = "HomeBar",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -10),
		Size = UDim2.fromOffset(90, 4),
		BackgroundColor3 = Theme.Color.SilverDim,
	}, { corner(Theme.Radius.Pill) }).Parent =
		phone

	-- Home screen
	local home = page("home")
	make("UIPadding", { PaddingLeft = UDim.new(0, 22), PaddingRight = UDim.new(0, 22) }).Parent = home
	make("UIGridLayout", {
		CellSize = UDim2.fromOffset(70, 92),
		CellPadding = UDim2.fromOffset(8, 8),
		SortOrder = Enum.SortOrder.LayoutOrder,
	}).Parent =
		home
	appTile("Camera", "CAM", 1, function()
		PhoneController.enterPhotoMode()
	end).Parent = home
	appTile("Wallet", "$", 2, function()
		showPage("wallet")
	end).Parent = home
	appTile("Jobs", "JOB", 3, function()
		showPage("jobs")
	end).Parent = home
	appTile("InstaLARP", "IL", 4, function()
		showPage("instalarp")
		PhoneController.refreshInsta()
	end).Parent =
		home

	-- InstaLARP: avatar profile, simulated reach, post button. No Following counter by design.
	local insta = page("instalarp")
	make("UIPadding", { PaddingLeft = UDim.new(0, 16), PaddingRight = UDim.new(0, 16) }).Parent = insta
	make("UIListLayout", { Padding = UDim.new(0, 8), SortOrder = Enum.SortOrder.LayoutOrder }).Parent = insta
	local profile = make("Frame", { LayoutOrder = 0, Size = UDim2.new(1, 0, 0, 64), BackgroundTransparency = 1 })
	local avatar = make("ImageLabel", {
		Size = UDim2.fromOffset(56, 56),
		Position = UDim2.fromOffset(0, 4),
		BackgroundColor3 = Theme.Color.Graphite,
		Image = "",
	}, { corner(Theme.Radius.Pill), stroke(Theme.Color.Gold, 0.3) })
	avatar.Parent = profile
	task.spawn(function()
		local ok, url = pcall(function()
			return Players:GetUserThumbnailAsync(
				player.UserId,
				Enum.ThumbnailType.HeadShot,
				Enum.ThumbnailSize.Size150x150
			)
		end)
		if ok then
			avatar.Image = url
		end
	end)
	text({
		Position = UDim2.fromOffset(66, 10),
		Size = UDim2.new(1, -96, 0, 22),
		FontFace = Theme.Font.Heavy,
		TextSize = 15,
		TextColor3 = Theme.Color.White,
		Text = "@" .. player.Name,
	}).Parent =
		profile
	instaBadge = text({
		Position = UDim2.fromOffset(66, 34),
		Size = UDim2.new(1, -66, 0, 16),
		FontFace = Theme.Font.Label,
		TextSize = 11,
		TextColor3 = Theme.Color.SilverDim,
		Text = "",
	})
	instaBadge.Parent = profile
	profile.Parent = insta
	walletRow(insta, 1, "InstaFollowers", "FOLLOWERS")
	walletRow(insta, 2, "InstaPosts", "POSTS")
	walletRow(insta, 3, "InstaIncome", "INCOME / MIN")
	for _, key in { "Followers", "Posts", "Income" } do
		instaRows[key] = walletRows["Insta" .. key]
	end
	postButton = make("TextButton", {
		LayoutOrder = 4,
		Size = UDim2.new(1, 0, 0, 44),
		BackgroundColor3 = Theme.Color.Gold,
		FontFace = Theme.Font.Heavy,
		TextSize = 13,
		TextColor3 = Theme.Color.Black,
		Text = "POST LATEST PHOTO",
		AutoButtonColor = true,
	}, { corner(UDim.new(0, 10)) })
	postButton.Activated:Connect(function()
		(Remotes.get("PostPhoto") :: RemoteEvent):FireServer()
	end)
	postButton.Parent = insta

	appTile("Car Index", "IDX", 5, function()
		showPage("car index")
		PhoneController.refreshCars()
	end).Parent =
		home
	-- Car Index: every car listed; undiscovered ones show only their rarity.
	local index = page("car index")
	make("UIPadding", { PaddingLeft = UDim.new(0, 16), PaddingRight = UDim.new(0, 16) }).Parent = index
	carCount = text({
		Size = UDim2.new(1, 0, 0, 20),
		FontFace = Theme.Font.Label,
		TextSize = 11,
		TextColor3 = Theme.Color.SilverDim,
		Text = "",
	})
	carCount.Parent = index
	local list = make("ScrollingFrame", {
		Position = UDim2.fromOffset(0, 26),
		Size = UDim2.new(1, 0, 1, -26),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 2,
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		CanvasSize = UDim2.new(),
	}, { make("UIListLayout", { Padding = UDim.new(0, 6), SortOrder = Enum.SortOrder.LayoutOrder }) })
	list.Parent = index
	for i, car in CarsConfig.List do
		local rarity = CarsConfig.Rarity[car.Rarity]
		local row = make("Frame", {
			LayoutOrder = i,
			Size = UDim2.new(1, -4, 0, 40),
			BackgroundColor3 = Theme.Color.Charcoal,
		}, {
			corner(UDim.new(0, 10)),
			make(
				"Frame",
				{ Size = UDim2.new(0, 3, 1, -16), Position = UDim2.fromOffset(8, 8), BackgroundColor3 = rarity.Color }
			),
		})
		local name = text({
			Position = UDim2.fromOffset(20, 4),
			Size = UDim2.new(1, -24, 0, 18),
			FontFace = Theme.Font.Heavy,
			TextSize = 13,
			Text = "",
		})
		local tag = text({
			Position = UDim2.fromOffset(20, 21),
			Size = UDim2.new(1, -24, 0, 14),
			FontFace = Theme.Font.Label,
			TextSize = 10,
			TextColor3 = rarity.Color,
			Text = string.upper(car.Rarity),
		})
		name.Parent = row
		tag.Parent = row
		row.Parent = list
		carRows[car.Id] = { Name = name, Tag = tag }
	end

	-- Wallet
	local wallet = page("wallet")
	make("UIPadding", { PaddingLeft = UDim.new(0, 16), PaddingRight = UDim.new(0, 16) }).Parent = wallet
	make("UIListLayout", { Padding = UDim.new(0, 8), SortOrder = Enum.SortOrder.LayoutOrder }).Parent = wallet
	walletRow(wallet, 1, "Cash", "CASH")
	walletRow(wallet, 2, "Clout", "CLOUT")
	walletRow(wallet, 3, "Followers", "FOLLOWERS")
	walletRow(wallet, 4, "Rank", "RANK")
	walletRow(wallet, 5, "XP", "LARP XP")
	walletRow(wallet, 6, "Photos", "CAMERA ROLL")

	-- Jobs
	local jobs = page("jobs")
	make("UIPadding", { PaddingLeft = UDim.new(0, 18), PaddingRight = UDim.new(0, 18) }).Parent = jobs
	jobsBody = text({
		Name = "Body",
		Size = UDim2.fromScale(1, 1),
		TextWrapped = true,
		TextTruncate = Enum.TextTruncate.None,
		TextYAlignment = Enum.TextYAlignment.Top,
		RichText = true,
		TextSize = 13,
		LineHeight = 1.15,
	})
	jobsBody.Parent = jobs

	phone.Parent = gui
	showPage("home")
end

local function bracket(anchor: Vector2, pos: UDim2, horizontal: boolean): Frame
	return make("Frame", {
		AnchorPoint = anchor,
		Position = pos,
		Size = if horizontal then UDim2.fromOffset(40, 3) else UDim2.fromOffset(3, 40),
		BackgroundColor3 = Theme.Color.White,
		BorderSizePixel = 0,
	})
end

local function buildViewfinder()
	viewfinder = make("Frame", {
		Name = "Viewfinder",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = false,
	})
	local inset = 40
	for _, spec in
		{
			{ Vector2.new(0, 0), UDim2.fromOffset(inset, inset) },
			{ Vector2.new(1, 0), UDim2.new(1, -inset, 0, inset) },
			{ Vector2.new(0, 1), UDim2.new(0, inset, 1, -inset) },
			{ Vector2.new(1, 1), UDim2.new(1, -inset, 1, -inset) },
		}
	do
		bracket(spec[1], spec[2], true).Parent = viewfinder
		bracket(spec[1], spec[2], false).Parent = viewfinder
	end
	shotPlace = text({
		Name = "Place",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 56),
		Size = UDim2.fromOffset(420, 16),
		TextXAlignment = Enum.TextXAlignment.Center,
		FontFace = Theme.Font.Label,
		TextSize = 12,
		TextColor3 = Theme.Color.Gold,
	})
	shotPlace.Parent = viewfinder
	shotHint = text({
		Name = "Hint",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, 74),
		Size = UDim2.fromOffset(420, 24),
		TextXAlignment = Enum.TextXAlignment.Center,
		FontFace = Theme.Font.Heavy,
		TextSize = 18,
	})
	make("UIStroke", { Color = Theme.Color.Black, Transparency = 0.5, Thickness = 1.5 }).Parent = shotHint
	shotHint.Parent = viewfinder
	shutterButton = make("TextButton", {
		Name = "Shutter",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -50),
		Size = UDim2.fromOffset(76, 76),
		BackgroundColor3 = Theme.Color.White,
		BackgroundTransparency = 0.1,
		Text = "",
		AutoButtonColor = true,
	}, {
		corner(Theme.Radius.Pill),
		make("UIStroke", { Color = Theme.Color.Gold, Thickness = 4, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }),
	})
	shutterButton.Parent = viewfinder
	closeButton = make("TextButton", {
		Name = "Close",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -56, 0, 52),
		Size = UDim2.fromOffset(88, 32),
		BackgroundColor3 = Theme.Color.Black,
		BackgroundTransparency = Theme.Transparency.Glass,
		Text = "CLOSE",
		FontFace = Theme.Font.Label,
		TextSize = 12,
		TextColor3 = Theme.Color.White,
	}, { corner(Theme.Radius.Pill), stroke(Theme.Color.Silver, 0.5) })
	closeButton.Parent = viewfinder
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
		DisplayOrder = 10,
		ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	})
	phoneButton = make("TextButton", {
		Name = "PhoneButton",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.new(1, -16, 1, -16),
		Size = UDim2.fromOffset(64, 64),
		BackgroundColor3 = Theme.Color.Black,
		BackgroundTransparency = Theme.Transparency.Glass,
		Text = "PHONE",
		FontFace = Theme.Font.Heavy,
		TextSize = 11,
		TextColor3 = Theme.Color.Gold,
	}, { corner(Theme.Radius.Pill), stroke(Theme.Color.Gold, 0.3) })
	buttonHint = text({
		Name = "Hint",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 0, -4),
		Size = UDim2.fromOffset(64, 12),
		TextXAlignment = Enum.TextXAlignment.Center,
		FontFace = Theme.Font.Label,
		TextSize = 10,
		TextColor3 = Theme.Color.Silver,
	})
	buttonHint.Parent = phoneButton
	phoneButton.Parent = gui
	buildPhone()
	buildViewfinder()
	gui.Parent = player:WaitForChild("PlayerGui")
end

-- Live content ----------------------------------------------------------------

local function attr(name: string): number
	local v = player:GetAttribute(name)
	return if type(v) == "number" then v else 0
end

local function refreshWallet()
	walletRows.Cash.Text = Format.cash(attr(PlayerStats.Cash))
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
	if not postButton then
		return
	end
	instaRows.Followers.Text = Format.compact(attr(PlayerStats.Followers))
	instaRows.Posts.Text = Format.compact(attr(PlayerStats.Posts))
	instaRows.Income.Text = Format.cash(attr(PlayerStats.IncomePerMinute))
	local waiting = attr(PlayerStats.UnpostedPhotos)
	postButton.Text = if waiting > 0 then `POST LATEST PHOTO · {waiting} READY` else "TAKE A PHOTO TO POST"
	postButton.BackgroundColor3 = if waiting > 0 then Theme.Color.Gold else Theme.Color.Graphite
	postButton.TextColor3 = if waiting > 0 then Theme.Color.Black else Theme.Color.SilverDim
	if player:GetAttribute(PlayerStats.Verified) == true then
		instaBadge.Text = "✓ VERIFIED CREATOR"
		instaBadge.TextColor3 = Theme.Color.Gold
	else
		local Insta = require(ReplicatedStorage.Shared.Config.InstaLarp)
		instaBadge.Text =
			`{Format.compact(math.max(0, Insta.VerifiedFollowers - attr(PlayerStats.Followers)))} followers to verification`
		instaBadge.TextColor3 = Theme.Color.SilverDim
	end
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
		row.Name.Text = if found[car.Id] then car.Name else "? ? ?"
		row.Name.TextColor3 = if found[car.Id] then Theme.Color.White else Theme.Color.SilverDim
		row.Tag.Text = if found[car.Id]
			then `{string.upper(car.Rarity)} · {car.Maker}`
			else `{string.upper(car.Rarity)} · photograph it to unlock`
	end
	carCount.Text = `{attr(PlayerStats.CarsFound)} OF {#CarsConfig.List} DISCOVERED`
end

local function refreshJobs()
	local jobId = player:GetAttribute(PlayerStats.JobId)
	local current = if type(jobId) == "string" then Jobs.ById[jobId] else nil
	local lines = {}
	if current then
		table.insert(lines, `<b>ON SHIFT · {string.upper(current.Name)}</b>`)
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
		table.insert(lines, `{where and where.Name or job.LocationId} · Rodeo Drive`)
		table.insert(
			lines,
			`{Format.cash(job.PayPerTask)} + {job.XPPerTask} LARP XP per car, up to {job.MaxTasksPerShift} cars a shift.`
		)
		table.insert(lines, "Clock in at the stand outside Kazu.")
	end
	jobsBody.Text = table.concat(lines, "\n")
end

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
	shotPlace.Text = if where then string.upper(where.Name) else "BEVERLY HILLS"
	for _, opp in Opportunities.List do
		if OpportunityRules.meets(opp, ctx) then
			local risk = if opp.CatchChance > 0 then "  ·  RISKY" else ""
			shotHint.Text = `{opp.Name}{risk}`
			shotHint.TextColor3 = if opp.CatchChance > 0 then Theme.Color.Danger else Theme.Color.White
			return
		end
	end
	shotHint.Text = "Nothing to flex here"
	shotHint.TextColor3 = Theme.Color.Silver
end

local function refreshHint()
	local binding = toggleAction and toggleAction.PreferredBinding
	if binding and binding.KeyCode ~= Enum.KeyCode.None then
		buttonHint.Text = UserInputService:GetStringForKeyCode(binding.KeyCode)
	else
		buttonHint.Text = ""
	end
end

-- Open / close ----------------------------------------------------------------

local function setPhoneOpen(open: boolean)
	if open == phoneOpen then
		return
	end
	phoneOpen = open
	if open then
		clock.Text = os.date("%H:%M") :: string
		refreshWallet()
		refreshJobs()
		showPage("home")
		phone.Visible = true
		TweenService:Create(phone, Theme.Motion.Base, { Position = UDim2.new(1, -16, 1, -92) }):Play()
	else
		local tween = TweenService:Create(phone, Theme.Motion.Fast, { Position = UDim2.new(1, -16, 1, PHONE_H + 40) })
		tween:Play()
		tween.Completed:Once(function()
			if not phoneOpen then
				phone.Visible = false
			end
		end)
	end
end

function PhoneController.enterPhotoMode()
	setPhoneOpen(false)
	photoMode = true
	refreshViewfinder()
	viewfinder.Visible = true
	phoneButton.Visible = false
	photoContext.Enabled = true
end

function PhoneController.exitPhotoMode()
	photoMode = false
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
	TweenService:Create(flash, Theme.Motion.Slow, { BackgroundTransparency = 1 }):Play()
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
	for _, name in
		{
			PlayerStats.Cash,
			PlayerStats.Clout,
			PlayerStats.Followers,
			PlayerStats.LarpXP,
			PlayerStats.PhotoCount,
		}
	do
		player:GetAttributeChangedSignal(name):Connect(function()
			if phoneOpen and currentPage == "wallet" then
				refreshWallet()
			end
		end)
	end
	for _, name in
		{
			PlayerStats.Followers,
			PlayerStats.Posts,
			PlayerStats.IncomePerMinute,
			PlayerStats.UnpostedPhotos,
			PlayerStats.Verified,
		}
	do
		player:GetAttributeChangedSignal(name):Connect(function()
			if phoneOpen and currentPage == "instalarp" then
				PhoneController.refreshInsta()
			end
		end)
	end
	for _, name in { PlayerStats.CarIndex, PlayerStats.CarsFound } do
		player:GetAttributeChangedSignal(name):Connect(function()
			if phoneOpen and currentPage == "car index" then
				PhoneController.refreshCars()
			end
		end)
	end
	for _, name in { PlayerStats.JobId, PlayerStats.JobStep, PlayerStats.JobTasksDone, PlayerStats.CurrentLocation } do
		player:GetAttributeChangedSignal(name):Connect(function()
			if photoMode then
				refreshViewfinder()
			end
			if phoneOpen and currentPage == "jobs" then
				refreshJobs()
			end
		end)
	end
end

return PhoneController
