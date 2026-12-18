--!strict
-- Car Index: original fictional vehicles, their rarity and how often they appear on the street.
-- Data only. Discovering a car (photographing it) pays LARP XP and Clout as an achievement,
-- never Cash. Followers is the photo's subject value for its InstaLARP post.
export type Rarity = { Name: string, Order: number, XP: number, Clout: number, Followers: number, Color: Color3 }
export type Car = {
	Id: string,
	Name: string,
	Class: string,
	Maker: string,
	Rarity: string,
	SpawnWeight: number,
	Body: Color3,
}

local RARITY: { [string]: Rarity } = {
	Common = { Name = "Common", Order = 1, XP = 15, Clout = 3, Followers = 20, Color = Color3.fromRGB(170, 172, 178) },
	Uncommon = {
		Name = "Uncommon",
		Order = 2,
		XP = 30,
		Clout = 6,
		Followers = 45,
		Color = Color3.fromRGB(110, 190, 140),
	},
	Rare = { Name = "Rare", Order = 3, XP = 60, Clout = 12, Followers = 90, Color = Color3.fromRGB(100, 150, 230) },
	Epic = { Name = "Epic", Order = 4, XP = 120, Clout = 25, Followers = 180, Color = Color3.fromRGB(170, 110, 230) },
	Legendary = {
		Name = "Legendary",
		Order = 5,
		XP = 250,
		Clout = 50,
		Followers = 400,
		Color = Color3.fromRGB(212, 175, 95),
	},
}

-- SpawnWeight: relative chance a street spot shows this car (0 = only at fixed spots).
local LIST: { Car } = {
	{
		Id = "sunline_cab",
		Thumb = "rbxassetid://79723228389188", -- Car Index thumbnail (assets/ui/renders/car_thumbs)
		Class = "City Taxi",
		Name = "Sunline Cab",
		Maker = "Sunline",
		Rarity = "Common",
		SpawnWeight = 16,
		Body = Color3.fromRGB(232, 196, 64),
	},
	{
		Id = "pacific_hatch",
		Thumb = "rbxassetid://79756402484269", -- Car Index thumbnail (assets/ui/renders/car_thumbs)
		Class = "City Hatch",
		Name = "Pacific Hatch",
		Maker = "Coastline",
		Rarity = "Common",
		SpawnWeight = 16,
		Body = Color3.fromRGB(120, 160, 190),
	},
	{
		Id = "marlowe_es",
		Thumb = "rbxassetid://121799996148157", -- Car Index thumbnail (assets/ui/renders/car_thumbs)
		Class = "Executive Sedan",
		Name = "Marlowe ES",
		Maker = "Marlowe",
		Rarity = "Uncommon",
		SpawnWeight = 9,
		Body = Color3.fromRGB(205, 205, 210),
	},
	{
		Id = "halden_cruiser",
		Thumb = "rbxassetid://93370660804157", -- Car Index thumbnail (assets/ui/renders/car_thumbs)
		Class = "Luxury SUV",
		Name = "Halden Cruiser",
		Maker = "Halden",
		Rarity = "Uncommon",
		SpawnWeight = 9,
		Body = Color3.fromRGB(40, 44, 52),
	},
	{
		Id = "orsini_strada",
		Thumb = "rbxassetid://136802722559782", -- Car Index thumbnail (assets/ui/renders/car_thumbs)
		Class = "Grand Tourer",
		Name = "Orsini Strada GT",
		Maker = "Orsini",
		Rarity = "Rare",
		SpawnWeight = 4,
		Body = Color3.fromRGB(150, 24, 30),
	},
	{
		Id = "kessler_vento",
		Thumb = "rbxassetid://110708538048663", -- Car Index thumbnail (assets/ui/renders/car_thumbs)
		Class = "Sports Coupe",
		Name = "Kessler Vento",
		Maker = "Kessler",
		Rarity = "Rare",
		SpawnWeight = 4,
		Body = Color3.fromRGB(28, 70, 130),
	},
	{
		Id = "velmont_aria",
		Thumb = "rbxassetid://106336278857214", -- Car Index thumbnail (assets/ui/renders/car_thumbs)
		Class = "Supercar",
		Name = "Velmont Aria Coupe",
		Maker = "Velmont",
		Rarity = "Epic",
		SpawnWeight = 1,
		Body = Color3.fromRGB(230, 120, 30),
	},
	{
		Id = "velmont_sovereign_600",
		Thumb = "rbxassetid://95440124966063", -- Car Index thumbnail (assets/ui/renders/car_thumbs)
		Class = "Luxury SUV",
		Name = "Velmont Sovereign 600",
		Maker = "Velmont",
		Rarity = "Legendary",
		SpawnWeight = 0,
		Body = Color3.fromRGB(18, 18, 22),
	},
}

-- Spots that always show a set car (model name -> car id); every other spot rolls SpawnWeight.
local FIXED = { DisplaySupercar = "velmont_aria", MansionCar = "velmont_sovereign_600" }

-- Collection achievements: reached when the player has discovered Count cars.
local ACHIEVEMENTS = {
	{ Id = "first_find", Name = "First Find", Count = 1, XP = 25, Clout = 5 },
	{ Id = "spotter", Name = "Car Spotter", Count = 4, XP = 100, Clout = 20 },
	{ Id = "full_index", Name = "Full Index", Count = #LIST, XP = 500, Clout = 100 },
}

local BY_ID: { [string]: Car } = {}
for _, car in LIST do
	assert(RARITY[car.Rarity], `unknown rarity {car.Rarity}`)
	BY_ID[car.Id] = car
end

return table.freeze({
	List = table.freeze(LIST),
	ById = table.freeze(BY_ID),
	Rarity = table.freeze(RARITY),
	Fixed = table.freeze(FIXED),
	Achievements = table.freeze(ACHIEVEMENTS),
	-- Photo range: the car must be this close and roughly in front of the player.
	PhotoRange = 45,
	PhotoMinDot = 0.35,
	-- Street cars are re-rolled this often (seconds).
	RespawnSeconds = 600,
})
