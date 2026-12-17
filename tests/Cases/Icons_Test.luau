-- Tests for ReplicatedStorage.Shared.UI.Icons (native line icons).
return function(t)
	local Icons = require(game:GetService("ReplicatedStorage").Shared.UI.Icons)
	local expect = t.expect

	t.test("every icon builds at its size with parts inside the box", function()
		for _, name in Icons.names() do
			local icon = Icons.draw(name, 48, Color3.new(1, 1, 1))
			expect.equal(icon.Size, UDim2.fromOffset(48, 48))
			expect.truthy(#icon:GetChildren() > 0)
			for _, part in icon:GetChildren() do
				local p = (part :: Frame).Position
				expect.truthy(p.X.Offset >= -1 and p.X.Offset <= 49 and p.Y.Offset >= -1 and p.Y.Offset <= 49)
			end
			icon:Destroy()
		end
	end)

	t.test("phone app icons exist", function()
		local have = {}
		for _, name in Icons.names() do
			have[name] = true
		end
		for _, name in { "camera", "image", "car", "pin", "bank", "briefcase", "home", "plus", "user", "close", "back" } do
			expect.truthy(have[name])
		end
	end)

	t.test("tint recolours lines and outlines", function()
		local icon = Icons.draw("camera", 24, Color3.new(1, 1, 1))
		local gold = Color3.fromRGB(201, 169, 110)
		Icons.tint(icon, gold)
		for _, d in icon:GetDescendants() do
			if d:IsA("UIStroke") then
				expect.equal(d.Color, gold)
			end
		end
		icon:Destroy()
	end)

	t.test("unknown icon names fail loudly", function()
		expect.falsy(pcall(Icons.draw, "nope", 24, Color3.new()))
	end)
end
