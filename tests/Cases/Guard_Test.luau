-- Tests for ServerScriptService.Server.Domain.Guard (the single wrapper every remote handler goes through).
return function(t)
	local Guard = require(game:GetService("ServerScriptService").Server.Domain.Guard)
	local RateLimiter = require(game:GetService("ReplicatedStorage").Shared.Util.RateLimiter)
	local expect = t.expect

	local function fakePlayer(id)
		return { UserId = id, Name = "p" .. id }
	end

	local function makeClock()
		local c = { now = 0 }
		function c.read()
			return c.now
		end
		return c
	end

	-- Allowed calls reach the handler with the caller first.
	t.test("passes the player and arguments to the handler", function()
		local seen
		local wrapped = Guard.wrap({
			limiter = RateLimiter.new(5, 1, makeClock().read),
			handler = function(player, a, b)
				seen = { player.UserId, a, b }
			end,
		})
		wrapped(fakePlayer(7), "x", 2)
		expect.deepEqual(seen, { 7, "x", 2 })
	end)

	-- Over-limit calls never reach the handler and are counted as violations.
	t.test("drops calls over the rate limit and records a violation", function()
		local calls = 0
		local violations = {}
		local wrapped = Guard.wrap({
			limiter = RateLimiter.new(1, 1, makeClock().read),
			handler = function()
				calls += 1
			end,
			onViolation = function(_, kind)
				table.insert(violations, kind)
			end,
		})
		local p = fakePlayer(1)
		wrapped(p)
		wrapped(p)
		expect.equal(calls, 1)
		expect.deepEqual(violations, { "rate" })
	end)

	-- Argument validation runs before the handler; bad shapes are rejected.
	t.test("rejects arguments that fail validation", function()
		local calls = 0
		local violations = {}
		local wrapped = Guard.wrap({
			limiter = RateLimiter.new(5, 1, makeClock().read),
			validate = function(amount)
				return type(amount) == "number" and amount == amount
			end,
			handler = function()
				calls += 1
			end,
			onViolation = function(_, kind)
				table.insert(violations, kind)
			end,
		})
		wrapped(fakePlayer(1), 0 / 0)
		expect.equal(calls, 0)
		expect.deepEqual(violations, { "shape" })
	end)

	-- A handler error is contained and does not propagate to the caller.
	t.test("contains handler errors", function()
		local wrapped = Guard.wrap({
			limiter = RateLimiter.new(5, 1, makeClock().read),
			handler = function()
				error("boom")
			end,
		})
		local ok = pcall(wrapped, fakePlayer(1))
		expect.truthy(ok)
	end)

	-- A second call while the first is still running is refused (no check-then-yield dupes).
	t.test("refuses overlapping calls from the same player", function()
		local calls = 0
		local release = false
		local violations = {}
		local wrapped = Guard.wrap({
			limiter = RateLimiter.new(5, 1, makeClock().read),
			handler = function()
				calls += 1
				while not release do
					task.wait()
				end
			end,
			onViolation = function(_, kind)
				table.insert(violations, kind)
			end,
		})
		local p = fakePlayer(1)
		task.spawn(wrapped, p)
		wrapped(p)
		release = true
		expect.equal(calls, 1)
		expect.deepEqual(violations, { "busy" })
	end)
end
