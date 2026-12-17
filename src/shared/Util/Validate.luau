--!strict
-- Argument checks for anything that crosses the client boundary.
-- Every remote argument is attacker-controlled; check type, finiteness and bounds first.
local Validate = {}

function Validate.isFiniteNumber(value: any): boolean
	return type(value) == "number" and value == value and value ~= math.huge and value ~= -math.huge
end

function Validate.isPositiveInteger(value: any, max: number?): boolean
	if not Validate.isFiniteNumber(value) or value <= 0 or value % 1 ~= 0 then
		return false
	end
	return max == nil or value <= max
end

function Validate.isBoundedString(value: any, maxLength: number): boolean
	if type(value) ~= "string" or #value > maxLength then
		return false
	end
	return utf8.len(value) ~= nil
end

function Validate.isOneOf(value: any, set: { [any]: any }): boolean
	return value ~= nil and set[value] ~= nil
end

return table.freeze(Validate)
