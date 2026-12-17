--!strict
-- Number display helpers. Display only: never parse these strings back into values.
local Format = {}

local function finite(n: number): number
	if type(n) ~= "number" or n ~= n or n == math.huge or n == -math.huge then
		return 0
	end
	return n
end

local function commas(whole: number): string
	local s = tostring(whole)
	local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
	if out:sub(1, 1) == "," then
		out = out:sub(2)
	end
	return out
end

function Format.cash(n: number): string
	local value = math.floor(finite(n))
	if value < 0 then
		return "-$" .. commas(-value)
	end
	return "$" .. commas(value)
end

local SUFFIXES = { { 1e12, "T" }, { 1e9, "B" }, { 1e6, "M" }, { 1e3, "K" } }

function Format.compact(n: number): string
	local value = finite(n)
	local sign = if value < 0 then "-" else ""
	value = math.abs(value)
	for _, pair in SUFFIXES do
		if value >= pair[1] then
			local scaled = math.floor(value / pair[1] * 10) / 10
			local text = if scaled % 1 == 0 then string.format("%d", scaled) else string.format("%.1f", scaled)
			return sign .. text .. pair[2]
		end
	end
	return sign .. tostring(math.floor(value))
end

return table.freeze(Format)
