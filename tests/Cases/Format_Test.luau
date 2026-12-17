-- Tests for ReplicatedStorage.Shared.Util.Format (HUD and profile number display).
return function(t)
	local Format = require(game:GetService("ReplicatedStorage").Shared.Util.Format)
	local expect = t.expect

	-- Exact cash uses thousands separators.
	t.test("cash adds thousands separators", function()
		expect.equal(Format.cash(250), "$250")
		expect.equal(Format.cash(1234), "$1,234")
		expect.equal(Format.cash(1234567), "$1,234,567")
		expect.equal(Format.cash(0), "$0")
	end)

	-- Negative values keep the sign before the dollar sign.
	t.test("cash formats negatives", function()
		expect.equal(Format.cash(-37), "-$37")
	end)

	-- Compact form for flexing big claimed numbers.
	t.test("compact abbreviates with K, M, B, T", function()
		expect.equal(Format.compact(999), "999")
		expect.equal(Format.compact(1500), "1.5K")
		expect.equal(Format.compact(400000000), "400M")
		expect.equal(Format.compact(2500000000), "2.5B")
		expect.equal(Format.compact(7000000000000), "7T")
	end)

	-- Garbage never crashes the HUD.
	t.test("non-finite values render as 0", function()
		expect.equal(Format.cash(0 / 0), "$0")
		expect.equal(Format.compact(math.huge), "0")
	end)
end
