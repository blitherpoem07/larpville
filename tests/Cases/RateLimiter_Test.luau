-- Tests for ReplicatedStorage.Shared.Util.RateLimiter (token bucket, injected clock).
return function(t)
	local RateLimiter = require(game:GetService("ReplicatedStorage").Shared.Util.RateLimiter)
	local expect = t.expect

	local function makeClock()
		local clock = { now = 0 }
		function clock.read()
			return clock.now
		end
		return clock
	end

	-- A full bucket allows exactly `capacity` requests, then refuses.
	t.test("allows up to capacity then refuses", function()
		local clock = makeClock()
		local limiter = RateLimiter.new(3, 1, clock.read)
		expect.truthy(limiter:allow("p1"))
		expect.truthy(limiter:allow("p1"))
		expect.truthy(limiter:allow("p1"))
		expect.falsy(limiter:allow("p1"))
	end)

	-- Tokens come back over time at the refill rate.
	t.test("refills over time", function()
		local clock = makeClock()
		local limiter = RateLimiter.new(1, 2, clock.read)
		expect.truthy(limiter:allow("p1"))
		expect.falsy(limiter:allow("p1"))
		clock.now = 0.5
		expect.truthy(limiter:allow("p1"))
	end)

	-- Refill never exceeds capacity even after a long idle time.
	t.test("refill is capped at capacity", function()
		local clock = makeClock()
		local limiter = RateLimiter.new(2, 10, clock.read)
		clock.now = 1000
		expect.truthy(limiter:allow("p1"))
		expect.truthy(limiter:allow("p1"))
		expect.falsy(limiter:allow("p1"))
	end)

	-- Each key has its own bucket.
	t.test("keys are independent", function()
		local clock = makeClock()
		local limiter = RateLimiter.new(1, 1, clock.read)
		expect.truthy(limiter:allow("p1"))
		expect.falsy(limiter:allow("p1"))
		expect.truthy(limiter:allow("p2"))
	end)

	-- Removing a key frees its memory and resets it to full.
	t.test("remove resets a key", function()
		local clock = makeClock()
		local limiter = RateLimiter.new(1, 1, clock.read)
		expect.truthy(limiter:allow("p1"))
		limiter:remove("p1")
		expect.truthy(limiter:allow("p1"))
	end)
end
