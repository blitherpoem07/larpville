--!strict
-- Named places. Zones in Workspace (tag "MB_Zone", attribute LocationId) map to these ids.
-- DiscoverXP is paid once per player, the first time they enter the zone.
-- Priority: when zones overlap, the highest Priority wins the location banner.
export type Location = {
	Id: string,
	Name: string,
	Subtitle: string,
	DiscoverXP: number,
	Priority: number,
}

local LIST: { Location } = {
	{ Id = "bh_rodeo_drive", Name = "Rodeo Drive", Subtitle = "Beverly Hills", DiscoverXP = 10, Priority = 1 },
	{
		Id = "bh_starter_apartments",
		Name = "The Palms Residences",
		Subtitle = "Starter apartments · rent due",
		DiscoverXP = 0,
		Priority = 2,
	},
	{
		Id = "bh_fountain_plaza",
		Name = "Fountain Plaza",
		Subtitle = "Photo spot",
		DiscoverXP = 25,
		Priority = 2,
	},
	{
		Id = "bh_mansion_hill",
		Name = "Mansion Hill",
		Subtitle = "You do not live here",
		DiscoverXP = 40,
		Priority = 1,
	},
	{
		Id = "bh_mansion_overlook",
		Name = "The Overlook",
		Subtitle = "Photo spot",
		DiscoverXP = 30,
		Priority = 3,
	},
	{ Id = "bh_car_dealership", Name = "Apex Motors", Subtitle = "Exotic cars", DiscoverXP = 20, Priority = 2 },
	{ Id = "bh_watch_boutique", Name = "Horologe", Subtitle = "Fine watches", DiscoverXP = 20, Priority = 2 },
	{ Id = "bh_clothing_store", Name = "Maison Noir", Subtitle = "Designer clothing", DiscoverXP = 20, Priority = 2 },
	{ Id = "bh_nightclub", Name = "Velvet", Subtitle = "Nightclub · strict door", DiscoverXP = 20, Priority = 2 },
	{ Id = "bh_restaurant", Name = "Kazu", Subtitle = "Omakase · reservations only", DiscoverXP = 20, Priority = 2 },
	{ Id = "bh_valet", Name = "Valet Stand", Subtitle = "Now hiring", DiscoverXP = 15, Priority = 3 },
}

local ById: { [string]: Location } = {}
for _, loc in LIST do
	assert(ById[loc.Id] == nil, `duplicate location id {loc.Id}`)
	assert(loc.DiscoverXP >= 0 and loc.DiscoverXP % 1 == 0, `bad DiscoverXP for {loc.Id}`)
	ById[loc.Id] = table.freeze(loc)
end

return table.freeze({ List = table.freeze(LIST), ById = table.freeze(ById) })
