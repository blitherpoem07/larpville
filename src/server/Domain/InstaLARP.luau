-- Pure publish logic. No client-supplied captions, followers or economic rewards.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Opportunities = require(ReplicatedStorage.Shared.Config.Opportunities)
local Validate = require(ReplicatedStorage.Shared.Util.Validate)
local Ledger = require(script.Parent.Ledger)

local InstaLARP = { MAX_POSTS = 30 }

local function validRecord(record)
	return type(record) == "table"
		and type(record.Id) == "string"
		and Opportunities.ById[record.Id] ~= nil
		and Validate.isPositiveInteger(record.At)
		and Validate.isPositiveInteger(record.Followers)
end

function InstaLARP.publish(data, id, at, now)
	if type(data.Photos) ~= "table" or type(data.Posts) ~= "table" then
		return false, "not_ready"
	end
	for index, draft in ipairs(data.Photos) do
		if validRecord(draft) and draft.Id == id and draft.At == at then
			local before = data.Followers
			-- Only server-created draft rewards are used.
			local ok = Ledger.addFollowers(data, draft.Followers)
			if not ok then
				return false, "invalid"
			end
			local gained = data.Followers - before
			table.remove(data.Photos, index)
			table.insert(data.Posts, { Id = id, At = at, PublishedAt = now, Followers = gained })
			while #data.Posts > InstaLARP.MAX_POSTS do
				table.remove(data.Posts, 1)
			end
			data.Stats.PostsPublished = data.Stats.PostsPublished + 1
			return true, gained
		end
	end
	return false, "missing"
end

-- Return new display-only records, newest first. No profile-table references.
function InstaLARP.records(records, published, limit)
	local result = {}
	if type(records) ~= "table" then
		return result
	end
	for i = #records, 1, -1 do
		local record = records[i]
		-- Published posts can have zero followers awarded at the cap.
		local valid = type(record) == "table"
			and type(record.Id) == "string"
			and Opportunities.ById[record.Id] ~= nil
			and Validate.isPositiveInteger(record.At)
			and (Validate.isPositiveInteger(record.Followers) or (published and record.Followers == 0))
			and (not published or Validate.isPositiveInteger(record.PublishedAt))
		if valid then
			local opp = Opportunities.ById[record.Id]
			table.insert(result, {
				Id = record.Id, At = record.At, PublishedAt = record.PublishedAt,
				Followers = record.Followers, Name = opp.Name, Caption = opp.Caption,
			})
			if #result >= limit then
				break
			end
		end
	end
	return result
end

return table.freeze(InstaLARP)
