-- Tests for ReplicatedStorage.Shared.Util.Validate (remote argument checks).
return function(t)
	local Validate = require(game:GetService("ReplicatedStorage").Shared.Util.Validate)
	local expect = t.expect

	-- NaN is a number but must never pass a numeric check.
	t.test("isFiniteNumber rejects NaN, infinities and non-numbers", function()
		expect.truthy(Validate.isFiniteNumber(3.5))
		expect.falsy(Validate.isFiniteNumber(0 / 0))
		expect.falsy(Validate.isFiniteNumber(math.huge))
		expect.falsy(Validate.isFiniteNumber(-math.huge))
		expect.falsy(Validate.isFiniteNumber("5"))
		expect.falsy(Validate.isFiniteNumber(nil))
	end)

	-- Positive integers only: no zero, negatives or fractions.
	t.test("isPositiveInteger accepts only whole numbers above zero", function()
		expect.truthy(Validate.isPositiveInteger(1))
		expect.truthy(Validate.isPositiveInteger(250))
		expect.falsy(Validate.isPositiveInteger(0))
		expect.falsy(Validate.isPositiveInteger(-3))
		expect.falsy(Validate.isPositiveInteger(1.5))
		expect.falsy(Validate.isPositiveInteger(0 / 0))
	end)

	-- An optional upper bound is enforced inclusively.
	t.test("isPositiveInteger enforces an inclusive max", function()
		expect.truthy(Validate.isPositiveInteger(10, 10))
		expect.falsy(Validate.isPositiveInteger(11, 10))
	end)

	-- Strings are length capped and must be valid UTF-8.
	t.test("isBoundedString caps length and rejects invalid UTF-8", function()
		expect.truthy(Validate.isBoundedString("valet", 10))
		expect.falsy(Validate.isBoundedString(string.rep("a", 11), 10))
		expect.falsy(Validate.isBoundedString("\255\254", 10))
		expect.falsy(Validate.isBoundedString(42, 10))
	end)

	-- Ids must be one of a fixed set of keys.
	t.test("isOneOf only accepts keys present in the set", function()
		local set = { valet = true, nightclub = true }
		expect.truthy(Validate.isOneOf("valet", set))
		expect.falsy(Validate.isOneOf("admin", set))
		expect.falsy(Validate.isOneOf(nil, set))
	end)
end
