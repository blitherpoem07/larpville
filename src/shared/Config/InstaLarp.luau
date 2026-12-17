--!strict
-- InstaLARP tuning. Data only. Every number is simulated fictional reach: no real
-- social network, no real money. Read by the server (authoritative) and client (display).
return table.freeze({
	PostCooldownSeconds = 20,
	-- Views = (BaseViews + subject Followers value * SubjectViews) * audience boost * luck
	BaseViews = 60,
	SubjectViews = 6,
	-- Audience boost = 1 + sqrt(followers) / AudienceDivisor
	AudienceDivisor = 40,
	-- Luck spreads results between LuckMin and LuckMax.
	LuckMin = 0.7,
	LuckMax = 1.5,
	LikeRate = 0.14,
	FollowRate = 0.035,
	-- Passive fictional income: floor(sqrt(followers) * IncomeFactor) Cash per minute.
	IncomeFactor = 3,
	MaxIncomePerMinute = 50_000,
	IncomeIntervalSeconds = 60,
	VerifiedFollowers = 10_000,
})
