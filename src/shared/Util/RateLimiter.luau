--!strict
-- Token bucket per key. Keys must be fixed (player UserIds), never client strings.
-- clock is injectable for tests; defaults to os.clock.
local RateLimiter = {}
RateLimiter.__index = RateLimiter

type Bucket = { tokens: number, last: number }

export type RateLimiter = typeof(setmetatable(
	{} :: { capacity: number, refill: number, clock: () -> number, buckets: { [any]: Bucket } },
	RateLimiter
))

function RateLimiter.new(capacity: number, refillPerSecond: number, clock: (() -> number)?): RateLimiter
	assert(capacity > 0 and refillPerSecond > 0, "capacity and refill must be positive")
	return setmetatable({
		capacity = capacity,
		refill = refillPerSecond,
		clock = clock or os.clock,
		buckets = {},
	}, RateLimiter)
end

function RateLimiter.allow(self: RateLimiter, key: any, cost: number?): boolean
	local spend = cost or 1
	local now = self.clock()
	local bucket = self.buckets[key]
	if not bucket then
		bucket = { tokens = self.capacity, last = now }
		self.buckets[key] = bucket
	else
		bucket.tokens = math.min(self.capacity, bucket.tokens + (now - bucket.last) * self.refill)
		bucket.last = now
	end
	if bucket.tokens >= spend then
		bucket.tokens -= spend
		return true
	end
	return false
end

function RateLimiter.remove(self: RateLimiter, key: any)
	self.buckets[key] = nil
end

return RateLimiter
