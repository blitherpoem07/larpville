--!strict
-- Point-in-oriented-box test used for location zones (server checks, client banners).
local Zone = {}

function Zone.contains(cframe: CFrame, size: Vector3, point: Vector3): boolean
	if point.X ~= point.X or point.Y ~= point.Y or point.Z ~= point.Z then
		return false
	end
	local localPoint = cframe:PointToObjectSpace(point)
	local half = size / 2
	return math.abs(localPoint.X) <= half.X + 1e-6
		and math.abs(localPoint.Y) <= half.Y + 1e-6
		and math.abs(localPoint.Z) <= half.Z + 1e-6
end

export type ZoneSpec = { Id: string, Priority: number, CFrame: CFrame, Size: Vector3 }

-- Highest-priority zone containing the point, or nil.
function Zone.pick(zones: { ZoneSpec }, point: Vector3): string?
	local bestId, bestPriority = nil, -math.huge
	for _, z in zones do
		if z.Priority > bestPriority and Zone.contains(z.CFrame, z.Size, point) then
			bestId, bestPriority = z.Id, z.Priority
		end
	end
	return bestId
end

return table.freeze(Zone)
