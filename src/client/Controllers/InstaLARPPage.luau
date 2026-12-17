--!strict
-- Original in-game social app. All content is preset roleplay records, not screenshots.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Build = require(ReplicatedStorage.Shared.UI.Build)
local Theme = require(ReplicatedStorage.Shared.UI.Theme)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Remotes = require(ReplicatedStorage.Shared.Remotes)

local Page = {}
local make, text, corner = Build.make, Build.text, Build.corner
local status: TextLabel
local summary: TextLabel
local list: ScrollingFrame
local tabButtons: { [string]: TextButton } = {}
local selected = "drafts"
local snapshot: any = nil
local pending = false
local requestId = 0
local takePhoto: () -> ()
local render: () -> ()

local function button(label: string, size: UDim2, callback: () -> (), background: Color3?): TextButton
	local b = make("TextButton", {
		Size = size, BackgroundColor3 = background or Theme.Color.Graphite,
		FontFace = Theme.Font.Label, TextSize = 12, Text = label,
		TextColor3 = Theme.Color.White, AutoButtonColor = true,
		BorderSizePixel = 0,
	}, { corner(UDim.new(0, 8)) })
	b.Activated:Connect(callback)
	return b
end

local function request()
	if pending then return end
	pending = true
	requestId += 1
	local thisRequest = requestId
	status.Text = "Refreshing..."
	local remote = Remotes.get("RequestInstaLARP") :: RemoteEvent
	remote:FireServer()
	task.delay(5, function()
		if pending and requestId == thisRequest then
			pending = false
			status.Text = "No reply. Tap refresh to retry."
			render()
		end
	end)
end

local function publish(record: any)
	if pending then return end
	pending = true
	requestId += 1
	local thisRequest = requestId
	status.Text = "Publishing..."
	render()
	local remote = Remotes.get("PublishPhoto") :: RemoteEvent
	remote:FireServer(record.Id, record.At)
	task.delay(5, function()
		if pending and requestId == thisRequest then
			pending = false
			status.Text = "No reply. Refresh before retrying."
			request()
		end
	end)
end

local function addRow(record: any, i: number)
	local isDraft = selected == "drafts"
	local card = make("Frame", {
		Name = "Post", LayoutOrder = i,
		Size = UDim2.new(1, -4, 0, if isDraft then 128 else 112),
		BackgroundColor3 = Theme.Color.Charcoal, BorderSizePixel = 0,
	}, { corner(Theme.Radius.Card) })
	text({
		Position = UDim2.fromOffset(12, 8), Size = UDim2.new(1, -24, 0, 20),
		Text = if record.Author then "@" .. record.Author else record.Name,
		FontFace = Theme.Font.Heavy, TextSize = 13,
	}).Parent = card
	text({
		Position = UDim2.fromOffset(12, 30), Size = UDim2.new(1, -24, 0, 38),
		Text = if record.Author then record.Name .. " · " .. record.Caption else record.Caption,
		TextWrapped = true, TextTruncate = Enum.TextTruncate.None,
		TextYAlignment = Enum.TextYAlignment.Top, TextSize = 12,
		TextColor3 = Theme.Color.Silver,
	}).Parent = card
	text({
		Position = UDim2.fromOffset(12, 70), Size = UDim2.new(1, -24, 0, 18),
		Text = if isDraft then "+" .. Format.compact(record.Followers) .. " followers on publish"
			else "+" .. Format.compact(record.Followers) .. " followers earned",
		TextSize = 11, TextColor3 = Theme.Color.Gold,
	}).Parent = card
	if isDraft then
		local publishButton = button(if pending then "Please wait" else "Publish",
			UDim2.new(1, -24, 0, 32), function() publish(record) end,
			if pending then Theme.Color.Graphite else Theme.Color.Gold)
		publishButton.Position = UDim2.fromOffset(12, 91)
		publishButton.TextColor3 = if pending then Theme.Color.Silver else Theme.Color.Black
		publishButton.Active = not pending
		publishButton.Parent = card
	end
	card.Parent = list
end

render = function()
	for _, child in list:GetChildren() do
		if child:IsA("GuiObject") then child:Destroy() end
	end
	for key, b in tabButtons do
		b.BackgroundColor3 = if selected == key then Theme.Color.Gold else Theme.Color.Graphite
		b.TextColor3 = if selected == key then Theme.Color.Black else Theme.Color.White
	end
	if not snapshot or not snapshot.Ready then
		summary.Text = "Your roleplay profile"
		return
	end
	summary.Text = Format.compact(snapshot.Followers) .. " followers  ·  "
		.. Format.compact(snapshot.TotalPosts) .. " posts"
	local records = if selected == "drafts" then snapshot.Drafts
		elseif selected == "profile" then snapshot.Posts else snapshot.Feed
	if #records == 0 then
		local empty = text({
			Size = UDim2.new(1, -8, 0, 86),
			Text = if selected == "drafts" then "No drafts yet. Visit a photo spot and take a shot."
				elseif selected == "profile" then "Your published posts will appear here."
				else "No posts from players in this server yet.",
			TextWrapped = true, TextTruncate = Enum.TextTruncate.None,
			TextColor3 = Theme.Color.Silver, TextYAlignment = Enum.TextYAlignment.Center,
			TextXAlignment = Enum.TextXAlignment.Center,
		})
		empty.Parent = list
		if selected == "drafts" then
			button("Open camera", UDim2.new(1, -4, 0, 36), takePhoto).Parent = list
		end
	else
		for i, record in records do addRow(record, i) end
	end
end

function Page.build(parent: Frame, openCamera: () -> ())
	takePhoto = openCamera
	summary = text({
		Position = UDim2.fromOffset(16, 0), Size = UDim2.new(1, -32, 0, 25),
		Text = "Your roleplay profile", FontFace = Theme.Font.Heavy,
		TextSize = 14, TextColor3 = Theme.Color.Gold,
	})
	summary.Parent = parent
	local tabs = make("Frame", {
		Position = UDim2.fromOffset(16, 34), Size = UDim2.new(1, -32, 0, 32),
		BackgroundTransparency = 1,
	}, { make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal,
		Padding = UDim.new(0, 5), SortOrder = Enum.SortOrder.LayoutOrder }) })
	tabs.Parent = parent
	for i, spec in { {"drafts", "Roll"}, {"profile", "Profile"}, {"feed", "Feed"} } do
		local key, label = spec[1], spec[2]
		local b = button(label, UDim2.new(1/3, -4, 1, 0), function()
			selected = key
			list.CanvasPosition = Vector2.zero
			render()
			if key == "feed" then request() end
		end)
		b.LayoutOrder = i
		b.Parent = tabs
		tabButtons[key] = b
	end
	list = make("ScrollingFrame", {
		Position = UDim2.fromOffset(16, 76), Size = UDim2.new(1, -32, 1, -132),
		BackgroundTransparency = 1, BorderSizePixel = 0, ScrollBarThickness = 3,
		ScrollBarImageColor3 = Theme.Color.SilverDim, CanvasSize = UDim2.fromOffset(0, 0),
		AutomaticCanvasSize = Enum.AutomaticSize.Y, ScrollingDirection = Enum.ScrollingDirection.Y,
	}, { make("UIListLayout", { SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }) })
	list.Parent = parent
	status = text({
		Position = UDim2.new(0, 16, 1, -50), Size = UDim2.new(1, -100, 0, 44),
		TextSize = 11, TextWrapped = true, TextTruncate = Enum.TextTruncate.None,
		TextColor3 = Theme.Color.Silver,
	})
	status.Parent = parent
	local refresh = button("Refresh", UDim2.fromOffset(68, 32), request)
	refresh.Position = UDim2.new(1, -84, 1, -44)
	refresh.Parent = parent
	render()
end

function Page.open()
	selected = "drafts"
	list.CanvasPosition = Vector2.zero
	render()
	request()
end

function Page.start()
	local remote = Remotes.get("InstaLARPState") :: RemoteEvent
	remote.OnClientEvent:Connect(function(payload: any)
		if type(payload) ~= "table" then return end
		pending = false
		snapshot = payload
		status.Text = payload.Message or ""
		render()
	end)
end

return Page
