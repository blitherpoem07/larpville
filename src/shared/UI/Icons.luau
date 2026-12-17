--!strict
-- Thin line icons drawn from native GUI frames, so they need no uploaded images.
-- Each icon is a list of primitives on a 24 x 24 grid (the same grid as the Figma
-- "LARPVILLE Phone UI" icons): lines, stroked circles, stroked rounded rects, dots.
-- Icons.draw(name, sizePx, color) returns a Frame of that size.
-- { "line", x1, y1, x2, y2 } | { "circle", cx, cy, r } | { "rect", x, y, w, h, radius } | { "dot", cx, cy, r }
type Prim = { any }

local SPECS: { [string]: { Prim } } = {
	camera = {
		{ "rect", 3, 7, 18, 13, 2 },
		{ "line", 8, 7, 9.5, 4.5 },
		{ "line", 9.5, 4.5, 14.5, 4.5 },
		{ "line", 14.5, 4.5, 16, 7 },
		{ "circle", 12, 13.5, 3.5 },
	},
	image = {
		{ "rect", 3, 4, 18, 16, 2 },
		{ "line", 3.5, 17, 8, 12.5 },
		{ "line", 8, 12.5, 12, 16.5 },
		{ "line", 12, 16.5, 15, 13.5 },
		{ "line", 15, 13.5, 20.5, 19 },
		{ "circle", 16, 9, 1.5 },
	},
	car = {
		{ "line", 2.5, 15.5, 2.5, 12.3 },
		{ "line", 2.5, 12.3, 4.7, 8 },
		{ "line", 4.7, 8, 19.3, 8 },
		{ "line", 19.3, 8, 21.5, 12.3 },
		{ "line", 21.5, 12.3, 21.5, 15.5 },
		{ "line", 2.5, 15.5, 5.2, 15.5 },
		{ "line", 8.8, 15.5, 15.2, 15.5 },
		{ "line", 18.8, 15.5, 21.5, 15.5 },
		{ "line", 6.5, 11.5, 17.5, 11.5 },
		{ "circle", 7, 16, 1.8 },
		{ "circle", 17, 16, 1.8 },
	},
	pin = {
		{ "circle", 12, 10, 5.6 },
		{ "line", 7.4, 13.3, 12, 20 },
		{ "line", 16.6, 13.3, 12, 20 },
		{ "circle", 12, 10, 2 },
	},
	bank = {
		{ "line", 3, 9, 12, 4 },
		{ "line", 12, 4, 21, 9 },
		{ "line", 3, 9, 21, 9 },
		{ "line", 5.5, 11.5, 5.5, 17.5 },
		{ "line", 10, 11.5, 10, 17.5 },
		{ "line", 14, 11.5, 14, 17.5 },
		{ "line", 18.5, 11.5, 18.5, 17.5 },
		{ "line", 3, 20, 21, 20 },
	},
	briefcase = {
		{ "rect", 3, 8, 18, 12, 2 },
		{ "rect", 8.5, 4.5, 7, 3.5, 1 },
		{ "line", 3.5, 13, 20.5, 13 },
	},
	home = {
		{ "line", 4, 11, 12, 4 },
		{ "line", 12, 4, 20, 11 },
		{ "line", 5.5, 10, 5.5, 20 },
		{ "line", 18.5, 10, 18.5, 20 },
		{ "line", 5.5, 20, 18.5, 20 },
	},
	plus = {
		{ "rect", 4, 4, 16, 16, 3 },
		{ "line", 12, 8, 12, 16 },
		{ "line", 8, 12, 16, 12 },
	},
	user = {
		{ "circle", 12, 8.5, 3.8 },
		{ "line", 4.5, 20.5, 7, 16.2 },
		{ "line", 7, 16.2, 12, 14.5 },
		{ "line", 12, 14.5, 17, 16.2 },
		{ "line", 17, 16.2, 19.5, 20.5 },
	},
	close = {
		{ "line", 6, 6, 18, 18 },
		{ "line", 18, 6, 6, 18 },
	},
	back = {
		{ "line", 15, 5, 8, 12 },
		{ "line", 8, 12, 15, 19 },
	},
	phone = {
		{ "rect", 7, 2.5, 10, 19, 2.5 },
		{ "line", 10.5, 18.5, 13.5, 18.5 },
	},
	check = {
		{ "line", 5.5, 12.5, 10, 17 },
		{ "line", 10, 17, 18.5, 7.5 },
	},
}

local Icons = {}

Icons.STROKE = 1.4 -- grid units, like the Figma icons' stroke-width

function Icons.names(): { string }
	local out = {}
	for name in SPECS do
		table.insert(out, name)
	end
	table.sort(out)
	return out
end

function Icons.draw(name: string, size: number, color: Color3, strokeUnits: number?): Frame
	local spec = SPECS[name]
	assert(spec, `unknown icon {name}`)
	local k = size / 24
	local sw = math.max(1, (strokeUnits or Icons.STROKE) * k)
	local root = Instance.new("Frame")
	root.Name = "Icon_" .. name
	root.Size = UDim2.fromOffset(size, size)
	root.BackgroundTransparency = 1
	for _, p in spec do
		local f = Instance.new("Frame")
		f.BorderSizePixel = 0
		if p[1] == "line" then
			local x1, y1, x2, y2 = p[2] * k, p[3] * k, p[4] * k, p[5] * k
			local len = math.sqrt((x2 - x1) ^ 2 + (y2 - y1) ^ 2)
			f.AnchorPoint = Vector2.new(0.5, 0.5)
			f.Position = UDim2.fromOffset((x1 + x2) / 2, (y1 + y2) / 2)
			f.Size = UDim2.fromOffset(len + sw, sw) -- + sw: round caps close the joints
			f.Rotation = math.deg(math.atan2(y2 - y1, x2 - x1))
			f.BackgroundColor3 = color
			local c = Instance.new("UICorner")
			c.CornerRadius = UDim.new(1, 0)
			c.Parent = f
		elseif p[1] == "dot" then
			local r = p[4] * k
			f.AnchorPoint = Vector2.new(0.5, 0.5)
			f.Position = UDim2.fromOffset(p[2] * k, p[3] * k)
			f.Size = UDim2.fromOffset(r * 2, r * 2)
			f.BackgroundColor3 = color
			local c = Instance.new("UICorner")
			c.CornerRadius = UDim.new(1, 0)
			c.Parent = f
		else
			local x, y, w, h, radius
			if p[1] == "circle" then
				local r = p[4] * k
				x, y, w, h, radius = p[2] * k - r, p[3] * k - r, r * 2, r * 2, UDim.new(1, 0)
			else
				x, y, w, h = p[2] * k, p[3] * k, p[4] * k, p[5] * k
				radius = UDim.new(0, p[6] * k)
			end
			-- UIStroke draws outside the box: inset by half the stroke so it centres on the path
			f.Position = UDim2.fromOffset(x + sw / 2, y + sw / 2)
			f.Size = UDim2.fromOffset(math.max(0, w - sw), math.max(0, h - sw))
			f.BackgroundTransparency = 1
			local c = Instance.new("UICorner")
			c.CornerRadius = radius
			c.Parent = f
			local s = Instance.new("UIStroke")
			s.Color = color
			s.Thickness = sw
			s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
			s.Parent = f
		end
		f.Parent = root
	end
	return root
end

-- Recolour every part of an icon (lines and dots by fill, outlines by stroke).
function Icons.tint(icon: Instance, color: Color3)
	for _, d in icon:GetDescendants() do
		if d:IsA("UIStroke") then
			d.Color = color
		elseif d:IsA("Frame") and d.BackgroundTransparency < 1 then
			d.BackgroundColor3 = color
		end
	end
end

return table.freeze(Icons)
