--!strict
-- Economy tuning. Data only: change numbers here, not in services.
-- Read by server (authoritative) and client (display only).
local Economy = {
	StartingCash = 250,
	-- Hard cap on any single stat so corrupt or exploited values cannot overflow saves.
	MaxCash = 1_000_000_000_000,
	MaxXP = 10_000_000,
	MaxFollowers = 1_000_000_000_000,
	MaxClout = 1_000_000_000,
	MaxClaimedNetWorth = 1_000_000_000_000_000,

	-- Data persistence timings (seconds). Autosave must stay shorter than the lease.
	AutosaveInterval = 60,
	SessionLeaseSeconds = 90,
	ClaimAttempts = 6,
}

assert(Economy.AutosaveInterval < Economy.SessionLeaseSeconds, "AutosaveInterval must be shorter than the lease")

return table.freeze(Economy)
