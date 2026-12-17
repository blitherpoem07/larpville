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
	-- "loading" | "ready" | "unsaved" (Studio without API access: progress is not kept)
	DataStatus = "DataStatus",
})
