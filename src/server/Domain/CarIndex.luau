--!strict
-- Car Index rules: weighted street spawns, first-time discovery and collection milestones.
-- Pure functions over profile data. Rewards are XP and Clout (achievements), never Cash.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Cars = require(ReplicatedStorage.Shared.Config.Cars)

local CarIndex = {}

export type Discovery = { New: boolean, XP: number, Clout: number, Achievements: { string } }

-- roll in [0, 1). Cars with SpawnWeight 0 are never picked.
function CarIndex.pick(list: { any }, roll: number): string
	local total = 0
	for _, car in list do
		total += car.SpawnWeight
	end
	local target = roll * total
	for _, car in list do
		target -= car.SpawnWeight
		if car.SpawnWeight > 0 and target < 0 then
			return car.Id
		end
	end
	for i = #list, 1, -1 do
		if list[i].SpawnWeight > 0 then
			return list[i].Id
		end
	end
	error("no spawnable cars")
end

function CarIndex.count(data: any): number
	local n = 0
	for id in (if type(data.CarIndex) == "table" then data.CarIndex else {}) do
		if Cars.ById[id] then
			n += 1
		end
	end
	return n
end

function CarIndex.discover(data: any, carId: string, nowEpoch: number): Discovery
	local result: Discovery = { New = false, XP = 0, Clout = 0, Achievements = {} }
	local car = Cars.ById[carId]
	if not car then
		return result
	end
	data.CarIndex = if type(data.CarIndex) == "table" then data.CarIndex else {}
	data.Achievements = if type(data.Achievements) == "table" then data.Achievements else {}
	if data.CarIndex[carId] then
		return result
	end
	data.CarIndex[carId] = nowEpoch
	local rarity = Cars.Rarity[car.Rarity]
	result.New, result.XP, result.Clout = true, rarity.XP, rarity.Clout
	local found = CarIndex.count(data)
	for _, a in Cars.Achievements do
		if found >= a.Count and not data.Achievements[a.Id] then
			data.Achievements[a.Id] = nowEpoch
			result.XP += a.XP
			result.Clout += a.Clout
			table.insert(result.Achievements, a.Id)
		end
	end
	return result
end

-- Comma list of discovered ids, for the client's Index screen (a Player attribute).
function CarIndex.serialize(data: any): string
	local ids = {}
	for _, car in Cars.List do
		if type(data.CarIndex) == "table" and data.CarIndex[car.Id] then
			table.insert(ids, car.Id)
		end
	end
	return table.concat(ids, ",")
end

return table.freeze(CarIndex)
