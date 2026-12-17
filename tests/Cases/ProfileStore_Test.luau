-- Tests for ServerScriptService.Server.Data.ProfileStore (session-locked player data).
-- Uses an in-memory fake DataStore so no real data is touched.
return function(t)
	local Server = game:GetService("ServerScriptService").Server
	local ProfileStore = require(Server.Data.ProfileStore)
	local Schema = require(Server.Data.Schema)
	local expect = t.expect

	local function deepCopy(v)
		if type(v) ~= "table" then
			return v
		end
		local out = {}
		for k, x in v do
			out[k] = deepCopy(x)
		end
		return out
	end

	-- Fake DataStore: UpdateAsync semantics (nil return cancels), optional forced errors.
	local function makeFakeStore(initial)
		local fake = { data = initial or {}, failCalls = 0, writes = 0 }
		function fake:UpdateAsync(key, transform)
			if self.failCalls > 0 then
				self.failCalls -= 1
				error("502: fake backend error")
			end
			local result = transform(deepCopy(self.data[key]), nil)
			if result ~= nil then
				self.data[key] = deepCopy(result)
				self.writes += 1
			end
			return deepCopy(result)
		end
		return fake
	end

	local function makeClock(start)
		local clock = { now = start or 1000 }
		function clock.read()
			return clock.now
		end
		return clock
	end

	local function makeManager(store, clock, extra)
		local opts = {
			store = store,
			schema = Schema,
			leaseSeconds = 90,
			claimAttempts = 3,
			now = clock.read,
			wait = function() end,
			isStudio = false,
			jobId = "job-A",
		}
		for k, v in extra or {} do
			opts[k] = v
		end
		return ProfileStore.new(opts)
	end

	-- A key that has never been written loads as a new player with defaults.
	t.test("new player loads ready with default data", function()
		local store = makeFakeStore()
		local status, profile = makeManager(store, makeClock()):load(1, "User_1")
		expect.equal(status, "ready")
		expect.truthy(profile.IsNew)
		expect.equal(profile.Data.Cash, 250)
	end)

	-- Saved data is loaded, not replaced.
	t.test("existing save loads with its values", function()
		local saved = Schema.newProfile()
		saved.Cash = 37
		local store = makeFakeStore({ User_1 = { Data = saved, SaveVersion = 4 } })
		local status, profile = makeManager(store, makeClock()):load(1, "User_1")
		expect.equal(status, "ready")
		expect.falsy(profile.IsNew)
		expect.equal(profile.Data.Cash, 37)
		expect.equal(profile.SaveVersion, 4)
	end)

	-- Another server's live lease blocks the load.
	t.test("unexpired lease from another session returns locked", function()
		local clock = makeClock(1000)
		local store = makeFakeStore({
			User_1 = { Data = Schema.newProfile(), SaveVersion = 1, Session = { Token = "other", ExpiresAt = 1060 } },
		})
		local status, profile = makeManager(store, clock):load(1, "User_1")
		expect.equal(status, "locked")
		expect.equal(profile, nil)
	end)

	-- An expired lease (crashed server) can be claimed.
	t.test("expired lease is taken over", function()
		local clock = makeClock(1000)
		local store = makeFakeStore({
			User_1 = { Data = Schema.newProfile(), SaveVersion = 1, Session = { Token = "other", ExpiresAt = 999 } },
		})
		local status = makeManager(store, clock):load(1, "User_1")
		expect.equal(status, "ready")
	end)

	-- Backend failures never become a "new player" and never write defaults.
	t.test("repeated backend errors return failed and write nothing", function()
		local saved = Schema.newProfile()
		saved.Cash = 5000
		local store = makeFakeStore({ User_1 = { Data = saved, SaveVersion = 2 } })
		store.failCalls = 100
		local status, profile = makeManager(store, makeClock()):load(1, "User_1")
		expect.equal(status, "failed")
		expect.equal(profile, nil)
		expect.equal(store.data.User_1.Data.Cash, 5000)
	end)

	-- Data written by a newer release is refused and left exactly as stored.
	t.test("newer schema is refused and left untouched", function()
		local saved = Schema.newProfile()
		saved.Schema = Schema.VERSION + 1
		saved.Cash = 777
		local store = makeFakeStore({ User_1 = { Data = saved, SaveVersion = 9 } })
		local status = makeManager(store, makeClock()):load(1, "User_1")
		expect.equal(status, "failed")
		expect.equal(store.data.User_1.Data.Cash, 777)
		expect.equal(store.data.User_1.Session, nil)
	end)

	-- Errors that can never succeed (API access disabled) stop retries at once.
	t.test("permanent errors fail without retrying", function()
		local calls = 0
		local store = {
			UpdateAsync = function()
				calls += 1
				error(
					"502: API Services rejected request with error. Error code: 7 Reason: Studio access to APIs is not allowed."
				)
			end,
		}
		local status = makeManager(store, makeClock(), { claimAttempts = 6 }):load(1, "User_1")
		expect.equal(status, "failed")
		expect.equal(calls, 1)
	end)

	-- Leaving during load stops the claim.
	t.test("player who left during load returns left", function()
		local store = makeFakeStore()
		local status = makeManager(store, makeClock()):load(1, "User_1", function()
			return false
		end)
		expect.equal(status, "left")
	end)

	-- A save writes current data and bumps the version.
	t.test("save writes data and increments SaveVersion", function()
		local store = makeFakeStore()
		local manager = makeManager(store, makeClock())
		local _, profile = manager:load(1, "User_1")
		profile.Data.Cash = 900
		local result = manager:save(profile, false)
		expect.equal(result, "saved")
		expect.equal(store.data.User_1.Data.Cash, 900)
		expect.equal(store.data.User_1.SaveVersion, 1)
		expect.truthy(store.data.User_1.Session ~= nil)
	end)

	-- A releasing save clears the lease so the next server can load at once.
	t.test("release save clears the session lease", function()
		local store = makeFakeStore()
		local manager = makeManager(store, makeClock())
		local _, profile = manager:load(1, "User_1")
		local result = manager:save(profile, true)
		expect.equal(result, "saved")
		expect.equal(store.data.User_1.Session, nil)
		expect.equal(profile.State, "released")
	end)

	-- If another server took the key, this server must never write again.
	t.test("save after losing the lease returns lost and does not write", function()
		local store = makeFakeStore()
		local manager = makeManager(store, makeClock())
		local _, profile = manager:load(1, "User_1")
		store.data.User_1.Session = { Token = "thief", ExpiresAt = 99999 }
		store.data.User_1.Data = { Cash = 1 }
		profile.Data.Cash = 123456
		local result = manager:save(profile, false)
		expect.equal(result, "lost")
		expect.equal(profile.State, "lost")
		expect.equal(store.data.User_1.Data.Cash, 1)
		expect.equal(manager:save(profile, false), "lost")
	end)

	-- Later gameplay mutations cannot leak into an in-flight save.
	t.test("save snapshots data before writing", function()
		local store = makeFakeStore()
		local manager = makeManager(store, makeClock())
		local _, profile = manager:load(1, "User_1")
		profile.Data.Cash = 300
		manager:save(profile, false)
		profile.Data.Cash = 999
		expect.equal(store.data.User_1.Data.Cash, 300)
	end)

	-- A Studio lease may be reclaimed by Studio (the 90 second Studio trap).
	t.test("studio session may take over a studio lease", function()
		local clock = makeClock(1000)
		local store = makeFakeStore({
			User_1 = {
				Data = Schema.newProfile(),
				SaveVersion = 1,
				Session = { Token = "old-studio", ExpiresAt = 1080, Studio = true },
			},
		})
		local status = makeManager(store, clock, { isStudio = true }):load(1, "User_1")
		expect.equal(status, "ready")
	end)

	-- A live server never honours the Studio takeover rule.
	t.test("live server does not take over a studio lease", function()
		local clock = makeClock(1000)
		local store = makeFakeStore({
			User_1 = {
				Data = Schema.newProfile(),
				SaveVersion = 1,
				Session = { Token = "old-studio", ExpiresAt = 1080, Studio = true },
			},
		})
		local status = makeManager(store, clock, { isStudio = false }):load(1, "User_1")
		expect.equal(status, "locked")
	end)
end
