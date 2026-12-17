--!strict
-- Session-locked player profiles on one DataStore.
-- Guarantees: one server owns a key at a time (lease + fencing token, checked in the
-- same UpdateAsync as the write); a failed load never saves over real data; data from
-- a newer schema is never overwritten.
-- Based on the LihFolk vault notes "Session Locking and Profile Libraries" and
-- "Saving Correctly - Autosave and BindToClose". Dependencies are injected for tests.
local HttpService = game:GetService("HttpService")

export type LoadStatus = "ready" | "locked" | "failed" | "left"
export type SaveResult = "saved" | "lost" | "error"

export type Profile = {
	UserId: number,
	Key: string,
	Token: string,
	Data: { [string]: any },
	SaveVersion: number,
	IsNew: boolean,
	State: "active" | "lost" | "released",
	Saving: boolean,
}

export type Options = {
	store: any, -- GlobalDataStore or a fake with UpdateAsync
	schema: { newProfile: () -> { [string]: any }, migrate: (any) -> { [string]: any } },
	leaseSeconds: number,
	claimAttempts: number,
	now: (() -> number)?,
	wait: ((number) -> ())?,
	isStudio: boolean?,
	jobId: string?,
	placeId: number?,
}

local ProfileStore = {}
ProfileStore.__index = ProfileStore

local function deepCopy(value: any): any
	if type(value) ~= "table" then
		return value
	end
	local out = {}
	for k, v in value do
		out[k] = deepCopy(v)
	end
	return out
end

-- Errors that retrying cannot fix: API access disabled, or not permitted.
local PERMANENT_PATTERNS = { "Studio access to APIs is not allowed", "API access", "Error code: 7", "^403", " 403" }

function ProfileStore.isPermanentError(message: string): boolean
	for _, pattern in PERMANENT_PATTERNS do
		if string.find(message, pattern, 1, pattern:sub(1, 1) ~= "^") then
			return true
		end
	end
	return false
end

function ProfileStore.new(options: Options)
	assert(options.store, "store required")
	assert(options.schema, "schema required")
	local self = setmetatable({}, ProfileStore)
	self.store = options.store
	self.schema = options.schema
	self.leaseSeconds = options.leaseSeconds
	self.claimAttempts = options.claimAttempts
	self.now = options.now or os.time
	self.wait = options.wait or function(seconds: number)
		task.wait(seconds)
	end
	self.isStudio = options.isStudio == true
	self.jobId = options.jobId or game.JobId
	self.placeId = options.placeId or game.PlaceId
	return self
end

function ProfileStore:_newSession(token: string)
	return {
		Token = token,
		JobId = self.jobId,
		PlaceId = self.placeId,
		ExpiresAt = self.now() + self.leaseSeconds,
		Studio = if self.isStudio then true else nil,
	}
end

-- One claim attempt: "claimed" (with record), "locked", "malformed" or "error".
function ProfileStore:_tryClaim(key: string, userId: number, token: string): (string, any)
	local outcome = "error"
	local ok, result = pcall(function()
		return self.store:UpdateAsync(key, function(old: any, keyInfo: DataStoreKeyInfo?)
			outcome = "error" -- the transform can run more than once
			if old ~= nil and type(old) ~= "table" then
				outcome = "malformed"
				return nil
			end
			local record = old or { SaveVersion = 0 }
			local held = record.Session
			if type(held) == "table" and held.Token ~= token then
				local expires = tonumber(held.ExpiresAt) or 0
				-- Studio may reclaim a Studio lease; live servers always honour leases.
				local studioTakeover = self.isStudio and held.Studio == true
				if expires > self.now() and not studioTakeover then
					outcome = "locked"
					return nil
				end
			end
			record.Session = self:_newSession(token)
			outcome = "claimed"
			local userIds = if keyInfo then keyInfo:GetUserIds() else { userId }
			local metadata = if keyInfo then keyInfo:GetMetadata() else nil
			return record, userIds, metadata
		end)
	end)
	if not ok then
		warn(`[ProfileStore] claim error for {key}: {result}`)
		if ProfileStore.isPermanentError(tostring(result)) then
			return "permanent", nil
		end
		return "error", nil
	end
	return outcome, result
end

-- isPresent: returns false once the player has left (stops retries).
function ProfileStore:load(userId: number, key: string, isPresent: (() -> boolean)?): (LoadStatus, Profile?)
	local token = HttpService:GenerateGUID(false)
	local lastOutcome = "error"
	for attempt = 1, self.claimAttempts do
		if isPresent and not isPresent() then
			return "left", nil
		end
		local outcome, record = self:_tryClaim(key, userId, token)
		lastOutcome = outcome
		if outcome == "claimed" and type(record) == "table" then
			local isNew = record.Data == nil
			local okMigrate, data = pcall(function()
				return if isNew then self.schema.newProfile() else self.schema.migrate(record.Data)
			end)
			if not okMigrate then
				warn(`[ProfileStore] migrate failed for {key}: {data}`)
				self:_releaseUnsaved(key, token)
				return "failed", nil
			end
			local profile: Profile = {
				UserId = userId,
				Key = key,
				Token = token,
				Data = data,
				SaveVersion = tonumber(record.SaveVersion) or 0,
				IsNew = isNew,
				State = "active",
				Saving = false,
			}
			return "ready", profile
		elseif outcome == "malformed" or outcome == "permanent" then
			return "failed", nil
		end
		if attempt < self.claimAttempts then
			self.wait(math.min(8, attempt * 1.5) + math.random())
		end
	end
	return if lastOutcome == "locked" then "locked" else "failed", nil
end

-- Writes Data, renewing the lease, or clearing it when release is true. Fenced by token.
function ProfileStore:save(profile: Profile, release: boolean): SaveResult
	if profile.State ~= "active" then
		return "lost"
	end
	while profile.Saving do
		self.wait(0.1)
	end
	if profile.State ~= "active" then
		return "lost"
	end
	profile.Saving = true
	local snapshot = deepCopy(profile.Data)
	local result: SaveResult = "error"
	local writtenVersion = profile.SaveVersion
	local ok, err = pcall(function()
		self.store:UpdateAsync(profile.Key, function(old: any, keyInfo: DataStoreKeyInfo?)
			result = "error"
			if type(old) ~= "table" or type(old.Session) ~= "table" or old.Session.Token ~= profile.Token then
				result = "lost"
				return nil
			end
			writtenVersion = math.max(tonumber(old.SaveVersion) or 0, profile.SaveVersion) + 1
			old.Data = snapshot
			old.SaveVersion = writtenVersion
			old.SavedAt = self.now()
			old.Session = if release then nil else self:_newSession(profile.Token)
			result = "saved"
			local userIds = if keyInfo then keyInfo:GetUserIds() else { profile.UserId }
			local metadata = if keyInfo then keyInfo:GetMetadata() else nil
			return old, userIds, metadata
		end)
	end)
	profile.Saving = false
	if not ok then
		warn(`[ProfileStore] save error for {profile.Key}: {err}`)
		return "error"
	end
	if result == "lost" then
		profile.State = "lost"
	elseif result == "saved" then
		profile.SaveVersion = writtenVersion
		if release then
			profile.State = "released"
		end
	end
	return result
end

-- Drops our lease without touching Data (used when a load is refused after claiming).
function ProfileStore:_releaseUnsaved(key: string, token: string)
	pcall(function()
		self.store:UpdateAsync(key, function(old: any, keyInfo: DataStoreKeyInfo?)
			if type(old) ~= "table" or type(old.Session) ~= "table" or old.Session.Token ~= token then
				return nil
			end
			old.Session = nil
			return old, if keyInfo then keyInfo:GetUserIds() else nil, if keyInfo then keyInfo:GetMetadata() else nil
		end)
	end)
end

return ProfileStore
