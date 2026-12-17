--!strict
-- InstaLARP: posting camera-roll photos to the in-game social app. Pure functions over
-- profile data so they unit-test without players. Reach is simulated from what the
-- server says was photographed (photo.Followers value) and the player's audience.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Shared.Config.InstaLarp)
local Economy = require(ReplicatedStorage.Shared.Config.Economy)

local InstaLarp = {}

export type Post = { Id: string, Views: number, Likes: number, NewFollowers: number }

-- roll in [0, 1) picks the luck factor; the caller supplies it so tests are deterministic.
function InstaLarp.reach(followers: number, subjectValue: number, roll: number): Post
	local boost = 1 + math.sqrt(math.max(0, followers)) / Config.AudienceDivisor
	local luck = Config.LuckMin + (Config.LuckMax - Config.LuckMin) * roll
	local views = math.floor((Config.BaseViews + subjectValue * Config.SubjectViews) * boost * luck)
	return {
		Id = "",
		Views = views,
		Likes = math.floor(views * Config.LikeRate),
		NewFollowers = math.max(1, math.floor(views * Config.FollowRate)),
	}
end

function InstaLarp.unposted(data: any): (number?, any)
	local photos = if type(data.Photos) == "table" then data.Photos else {}
	for i = #photos, 1, -1 do
		if not photos[i].Posted then
			return i, photos[i]
		end
	end
	return nil, nil
end

function InstaLarp.unpostedCount(data: any): number
	local n = 0
	for _, photo in (if type(data.Photos) == "table" then data.Photos else {}) do
		if not photo.Posted then
			n += 1
		end
	end
	return n
end

-- Posts the newest unposted photo. Returns post, or nil and "no_photo" | "cooldown".
function InstaLarp.post(data: any, nowEpoch: number, roll: number): (Post?, string?)
	if nowEpoch < (tonumber(data.LastPostAt) or 0) + Config.PostCooldownSeconds then
		return nil, "cooldown"
	end
	local _, photo = InstaLarp.unposted(data)
	if not photo then
		return nil, "no_photo"
	end
	local post = InstaLarp.reach(data.Followers or 0, tonumber(photo.Followers) or 0, roll)
	post.Id = photo.Id
	photo.Posted = true
	photo.Views, photo.Likes = post.Views, post.Likes
	data.Followers = math.min(Economy.MaxFollowers, (data.Followers or 0) + post.NewFollowers)
	data.Stats.PostsPublished += 1
	data.LastPostAt = nowEpoch
	return post, nil
end

function InstaLarp.incomePerMinute(followers: number): number
	return math.min(Config.MaxIncomePerMinute, math.floor(math.sqrt(math.max(0, followers)) * Config.IncomeFactor))
end

function InstaLarp.isVerified(followers: number): boolean
	return followers >= Config.VerifiedFollowers
end

return table.freeze(InstaLarp)
