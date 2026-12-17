-- Tests for ReplicatedStorage.Shared.Util.Zone (point-in-oriented-box checks for location zones).
return function(t)
	local Zone = require(game:GetService("ReplicatedStorage").Shared.Util.Zone)
	local expect = t.expect

	-- A point at the centre is inside.
	t.test("centre point is inside", function()
		expect.truthy(Zone.contains(CFrame.new(10, 0, 10), Vector3.new(20, 10, 20), Vector3.new(10, 0, 10)))
	end)

	-- Points just inside and just outside an edge.
	t.test("edges are inclusive and outside is outside", function()
		local cf, size = CFrame.new(0, 0, 0), Vector3.new(20, 10, 20)
		expect.truthy(Zone.contains(cf, size, Vector3.new(10, 0, 0)))
		expect.falsy(Zone.contains(cf, size, Vector3.new(10.01, 0, 0)))
		expect.falsy(Zone.contains(cf, size, Vector3.new(0, 6, 0)))
	end)

	-- Rotation is respected (oriented boxes, not world-aligned).
	t.test("rotated zones use their own axes", function()
		local cf = CFrame.Angles(0, math.rad(45), 0)
		local size = Vector3.new(40, 10, 4)
		-- Along the rotated long axis: inside. Along world X at the same distance: outside.
		expect.truthy(Zone.contains(cf, size, cf * Vector3.new(15, 0, 0)))
		expect.falsy(Zone.contains(cf, size, cf * Vector3.new(0, 0, 15)))
	end)

	-- Overlapping zones: the highest priority containing the point wins.
	t.test("pick returns the highest-priority containing zone", function()
		local zones = {
			{ Id = "street", Priority = 1, CFrame = CFrame.new(0, 0, 0), Size = Vector3.new(100, 20, 100) },
			{ Id = "shop", Priority = 2, CFrame = CFrame.new(10, 0, 0), Size = Vector3.new(10, 20, 10) },
		}
		expect.equal(Zone.pick(zones, Vector3.new(10, 0, 0)), "shop")
		expect.equal(Zone.pick(zones, Vector3.new(-30, 0, 0)), "street")
		expect.equal(Zone.pick(zones, Vector3.new(500, 0, 0)), nil)
	end)

	-- Non-finite positions are never inside.
	t.test("NaN position is outside", function()
		expect.falsy(Zone.contains(CFrame.new(), Vector3.new(10, 10, 10), Vector3.new(0 / 0, 0, 0)))
	end)
end
