--!strict
-- The one wrapper every remote handler goes through, in the fixed order from the
-- LihFolk "Secure Remotes" skill: rate limit -> shape -> busy lock -> act (contained).
-- Rejections are reported via onViolation (counted by SecurityService), never warned per call.
local Guard = {}

export type Spec = {
	limiter: any, -- RateLimiter
	handler: (player: any, ...any) -> (),
	validate: ((...any) -> boolean)?,
	onViolation: ((player: any, kind: string) -> ())?,
	name: string?,
}

function Guard.wrap(spec: Spec): (player: any, ...any) -> ()
	local busy: { [number]: boolean } = {}
	local function violation(player: any, kind: string)
		if spec.onViolation then
			spec.onViolation(player, kind)
		end
	end
	return function(player: any, ...: any)
		local userId = player.UserId
		if not spec.limiter:allow(userId) then
			violation(player, "rate")
			return
		end
		if spec.validate then
			local okShape, valid = pcall(spec.validate, ...)
			if not okShape or valid ~= true then
				violation(player, "shape")
				return
			end
		end
		if busy[userId] then
			violation(player, "busy")
			return
		end
		busy[userId] = true
		local ok, err = pcall(spec.handler, player, ...)
		busy[userId] = nil
		if not ok then
			warn(`[Guard] {spec.name or "remote"} handler error: {err}`)
		end
	end
end

return table.freeze(Guard)
