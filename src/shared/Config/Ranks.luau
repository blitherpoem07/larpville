--!strict
-- The 20 LARP ranks. XP is the total LARP XP needed to reach the rank.
-- Reward.Cash is paid once, the first time a player reaches the rank.
-- Unlocks are content ids later phases gate on (locations, shops, opportunities).
export type Rank = {
	Title: string,
	XP: number,
	Reward: { Cash: number },
	Unlocks: { string },
}

local List: { Rank } = {
	{ Title = "Broke Boy", XP = 0, Reward = { Cash = 0 }, Unlocks = {} },
	{ Title = "Wannabe", XP = 100, Reward = { Cash = 100 }, Unlocks = { "watch_rentals" } },
	{ Title = "Instagram Model", XP = 300, Reward = { Cash = 150 }, Unlocks = { "insta_stories" } },
	{ Title = "Local Larper", XP = 650, Reward = { Cash = 250 }, Unlocks = { "nightclub_vip_flex" } },
	{ Title = "Certified Flexer", XP = 1_200, Reward = { Cash = 400 }, Unlocks = { "sponsorships" } },
	{ Title = "Club Regular", XP = 2_000, Reward = { Cash = 600 }, Unlocks = { "club_outfits" } },
	{ Title = "Watch Collector", XP = 3_200, Reward = { Cash = 900 }, Unlocks = { "rare_watches" } },
	{ Title = "Fake Millionaire", XP = 4_800, Reward = { Cash = 1_300 }, Unlocks = { "supercar_rentals" } },
	{ Title = "High Roller", XP = 7_000, Reward = { Cash = 1_800 }, Unlocks = { "trading_terminal" } },
	{ Title = "Maybach Mogul", XP = 10_000, Reward = { Cash = 2_500 }, Unlocks = { "luxury_sedan_rentals" } },
	{ Title = "Club Owner (Allegedly)", XP = 14_000, Reward = { Cash = 3_500 }, Unlocks = { "club_owner_flex" } },
	{ Title = "Fake Billionaire", XP = 19_000, Reward = { Cash = 5_000 }, Unlocks = { "location_miami" } },
	{ Title = "Jetsetter", XP = 25_500, Reward = { Cash = 7_000 }, Unlocks = { "private_jet_experience" } },
	{ Title = "Trust Fund Baby", XP = 33_500, Reward = { Cash = 9_500 }, Unlocks = { "location_aspen" } },
	{ Title = "Crypto Whale", XP = 43_500, Reward = { Cash = 12_500 }, Unlocks = { "meme_coins" } },
	{ Title = "International Flexer", XP = 56_000, Reward = { Cash = 16_000 }, Unlocks = { "location_nyc" } },
	{ Title = "Industry Plant", XP = 71_000, Reward = { Cash = 20_000 }, Unlocks = { "location_st_barts" } },
	{ Title = "Generational Wealth", XP = 89_000, Reward = { Cash = 25_000 }, Unlocks = { "location_turks_caicos" } },
	{ Title = "Untouchable", XP = 110_000, Reward = { Cash = 32_000 }, Unlocks = { "exclusive_watches" } },
	{ Title = "LARP GOD", XP = 135_000, Reward = { Cash = 50_000 }, Unlocks = { "larp_god_title" } },
}

for i, rank in List do
	assert(rank.Title ~= "", `rank {i} needs a title`)
	if i == 1 then
		assert(rank.XP == 0, "rank 1 must need 0 XP")
	else
		assert(rank.XP > List[i - 1].XP, `rank {i} XP must exceed rank {i - 1}`)
	end
	table.freeze(rank.Reward)
	table.freeze(rank.Unlocks)
	table.freeze(rank)
end

return table.freeze({ List = table.freeze(List) })
