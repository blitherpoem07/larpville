-- Tests for ServerScriptService.Server.Domain.InstaLarp (posting photos, simulated reach, income per minute).
return function(t)
	local InstaLarp = require(game:GetService("ServerScriptService").Server.Domain.InstaLarp)
	local Config = require(game:GetService("ReplicatedStorage").Shared.Config.InstaLarp)
	local expect = t.expect

	local function makeData(followers, photos)
		return { Followers = followers or 0, Photos = photos or {}, Stats = { PostsPublished = 0 }, LastPostAt = 0 }
	end

	t.test("post publishes the newest unposted photo and grows followers", function()
		local data = makeData(0, { { Id = "a", At = 1, Followers = 40 }, { Id = "b", At = 2, Followers = 120 } })
		local post, reason = InstaLarp.post(data, 1000, 0.5)
		expect.truthy(post)
		expect.equal(reason, nil)
		expect.equal(post.Id, "b")
		expect.truthy(data.Photos[2].Posted)
		expect.falsy(data.Photos[1].Posted)
		expect.truthy(post.Views > 0 and post.Likes > 0 and post.Likes <= post.Views)
		expect.equal(data.Followers, post.NewFollowers)
		expect.equal(data.Stats.PostsPublished, 1)
	end)

	t.test("post refuses with nothing to post and during the cooldown", function()
		local data = makeData(0, {})
		local post, reason = InstaLarp.post(data, 1000, 0.5)
		expect.falsy(post)
		expect.equal(reason, "no_photo")
		data.Photos = { { Id = "a", At = 1, Followers = 40 }, { Id = "b", At = 2, Followers = 40 } }
		expect.truthy(InstaLarp.post(data, 1000, 0.5))
		local again, why = InstaLarp.post(data, 1000 + Config.PostCooldownSeconds - 1, 0.5)
		expect.falsy(again)
		expect.equal(why, "cooldown")
		expect.truthy(InstaLarp.post(data, 1000 + Config.PostCooldownSeconds, 0.5))
	end)

	t.test("rarer subjects reach more people", function()
		local small = InstaLarp.reach(1000, 20, 0.5)
		local big = InstaLarp.reach(1000, 400, 0.5)
		expect.truthy(big.Views > small.Views)
	end)

	t.test("income per minute grows with followers and is capped", function()
		expect.equal(InstaLarp.incomePerMinute(0), 0)
		expect.truthy(InstaLarp.incomePerMinute(5000) > InstaLarp.incomePerMinute(500))
		expect.equal(InstaLarp.incomePerMinute(1e15), Config.MaxIncomePerMinute)
	end)

	t.test("verification needs the follower threshold", function()
		expect.falsy(InstaLarp.isVerified(Config.VerifiedFollowers - 1))
		expect.truthy(InstaLarp.isVerified(Config.VerifiedFollowers))
	end)
end
