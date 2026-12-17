--!strict
-- Names of the replicated stat attributes on each Player. The server writes them;
-- clients read them. Client-side attribute writes never replicate, so they cannot cheat.
return table.freeze({
	Cash = "Cash",
	Clout = "Clout",
	Followers = "Followers",
	LarpXP = "LarpXP",
	ClaimedNetWorth = "ClaimedNetWorth",
	Rank = "Rank",
	RankTitle = "RankTitle",
	-- Location id the player is standing in ("" when none). Server-set.
	CurrentLocation = "CurrentLocation",
	-- Photos in the camera roll (count only). Server-set.
	PhotoCount = "PhotoCount",
	-- InstaLARP, all server-set: photos waiting to be posted, posts made, Cash per minute, badge.
	UnpostedPhotos = "UnpostedPhotos",
	Posts = "Posts",
	IncomePerMinute = "IncomePerMinute",
	Verified = "Verified",
	-- Car Index, server-set: comma list of discovered car ids, and their count.
	CarIndex = "CarIndex",
	CarsFound = "CarsFound",
	-- Current job shift, all server-set ("" / 0 when off shift).
	JobId = "JobId",
	JobStep = "JobStep", -- "pickup" | "park" | "wait"
	JobTasksDone = "JobTasksDone",
	JobTasksMax = "JobTasksMax",
	JobEarned = "JobEarned",
	JobBay = "JobBay",
	-- "loading" | "ready" | "unsaved" (Studio without API access: progress is not kept)
	DataStatus = "DataStatus",
})
