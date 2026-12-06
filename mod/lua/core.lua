-- Heistelago core: state, file exchange with the Archipelago client, unlocks and checks.
-- Loaded by every hook file (dofile). PAYDAY 2 rebuilds the Lua state on each menu/level load,
-- so this runs again each time and reloads the persistent state from disk.
if Heistelago then
	return
end

Heistelago = {
	-- Files shared with the client (format: see client.py in the APWorld).
	ap_file = SavePath .. "ap_to_game.json",  -- written by the client, read here
	game_file = SavePath .. "game_to_ap.json",  -- written here, read by the client
	-- Mod's own save: applied items, sent checks, cleared heists... (per seed).
	state_file = SavePath .. "heistelago_state.json",
	-- Last ap_file content seen while connected, so locks still work when the client is closed.
	-- Kept out of state_file: it is large, and re-encoding it at every save causes stutters.
	ap_cache_file = SavePath .. "heistelago_ap_cache.json",
	-- DLC ownership, read by the client's /dlc command to build the YAML owned_dlc option.
	dlc_file = SavePath .. "heistelago_dlc.json",
	dlc_written = false,  -- dlc_file written for this game start
	poll_interval = 1,  -- seconds between two reads of ap_file

	ap = nil,  -- last ap_to_game.json content with connected = true (or cached copy)
	ap_raw = nil,  -- raw text of the last ap_file read: decoding is skipped while it is unchanged
	connected = false,  -- client currently connected to the AP server
	state = nil,  -- persistent state, see new_state()
	bags = { level_id = nil, count = 0 },  -- bags secured in the current run
	timer = 0,
}

local H = Heistelago

local HEIST_PREFIX = "Heist: "
local PROGRESSIVE_DIFFICULTY = "Progressive Difficulty"
local MAX_BURST_NOTIFICATIONS = 3  -- more items than this at once: one summary message instead
local RECENT_ITEMS = 10  -- items kept for the status screen
local CHAT_COLOR = Color(1, 0.55, 0.15)  -- name color of "Archipelago" chat messages
local ARCHIPELAGO_PROGRESS_SLOT = 97  -- must match hooks/savefilemanager.lua
local MAX_CHAT_BACKLOG = 15  -- messages kept while no chat is available (older ones are dropped)

-- Internal difficulty ID -> name shown to the player.
local DIFFICULTY_NAMES = {
	normal = "Normal",
	hard = "Hard",
	overkill = "Very Hard",
	overkill_145 = "Overkill",
	easy_wish = "Mayhem",
	overkill_290 = "Death Wish",
	sm_wish = "Death Sentence",
}

-- Non-heist jobs that are never locked.
local ALWAYS_ALLOWED_JOBS = {
	safehouse = true,  -- old safehouse
	chill = true,  -- safehouse
	chill_combat = true,  -- safehouse raid
	short1 = true,  -- tutorials
	short2 = true,
}

-- --- Helpers -------------------------------------------------------------------------------------

function H:log(msg)
	log("[Heistelago] " .. tostring(msg))
end

local function read_file(path)
	local file = io.open(path, "r")
	if not file then
		return nil
	end
	local content = file:read("*all")
	file:close()
	return content
end

-- SuperBLT's JSON is pure Lua and slow on big files: only decode when the content matters.
local function decode_json(content)
	if not content then
		return nil
	end
	-- pcall: a file being rewritten may be incomplete, just retry next poll.
	local ok, data = pcall(json.decode, content)
	if ok and type(data) == "table" then
		return data
	end
	return nil
end

local function read_json(path)
	return decode_json(read_file(path))
end

local function write_file(path, content)
	local file = io.open(path, "w")
	if not file then
		H:log("Cannot write " .. path)
		return
	end
	file:write(content)
	file:close()
end

local function write_json(path, data)
	write_file(path, json.encode(data))
end

-- --- Persistent state ----------------------------------------------------------------------------

function H:new_state(seed)
	return {
		seed = seed,
		applied_index = -1,  -- index of the last item processed from ap_file
		checks = {},  -- location IDs sent (append-only)
		cleared = {},  -- heist name -> true, heists won at least once (shown on the status screen)
		goal = false,  -- infamy goal reached (see check_goal)
		pending = {},  -- bonuses and traps waiting to be applied: { name, from }
		recent = {},  -- last items received, newest first: { name, from }
		chat_backlog = {},  -- messages sent while no chat was available, posted in the next heist
	}
end

-- Load the state from disk. With a seed, a state from another seed is discarded.
-- Returns true if a saved state was loaded, false if a fresh one was created.
function H:load_state(seed)
	local saved = read_json(self.state_file)
	if saved and (seed == nil or saved.seed == seed) then
		self.state = saved
		self.state.checks = self.state.checks or {}
		self.state.cleared = self.state.cleared or {}
		self.state.pending = self.state.pending or {}
		self.state.recent = self.state.recent or {}
		self.state.chat_backlog = self.state.chat_backlog or {}
		-- Older versions cached ap_file inside the state: keep it as a fallback, but out of the state.
		self.legacy_ap = self.state.ap
		self.state.ap = nil
		return true
	end
	self.state = self:new_state(seed)
	return false
end

-- Fresh state for a seed already in progress (state file deleted, mod reinstalled...): rebuild it
-- from the server, so items already applied are not applied twice.
--   applied_index: last item index the mod applied, saved on the server by the client.
--   checked_locations: checks sent, also used to rebuild the cleared heists.
function H:restore_state(data)
	self.state.applied_index = tonumber(data.applied_index) or -1
	local checked = {}
	for _, id in ipairs(data.checked_locations or {}) do
		table.insert(self.state.checks, id)
		checked[id] = true
	end
	local slot_data = data.slot_data or {}
	for name, heist in pairs(slot_data.heists or {}) do
		local normal = heist.difficulty_locations and heist.difficulty_locations[1]
		if normal and checked[normal] then
			self.state.cleared[name] = true
		end
	end
	if self.state.applied_index >= 0 or #self.state.checks > 0 then
		self:log("State restored from the server: " .. (self.state.applied_index + 1) .. " item(s) already applied, "
			.. #self.state.checks .. " check(s) sent")
	end
end

function H:save_state()
	if self.state then
		write_json(self.state_file, self.state)
	end
end

function H:write_game_file()
	if not self.state or not self.state.seed then
		return
	end
	write_json(self.game_file, {
		seed = self.state.seed,
		checks = self.state.checks,
		goal = self.state.goal,
		applied_index = self.state.applied_index,
	})
end

-- --- Polling the client --------------------------------------------------------------------------

function H:poll()
	-- Reading the file is cheap; decoding it is not (slot_data + every item received).
	-- The client only rewrites it when something changed, so most polls stop here.
	local raw = read_file(self.ap_file)
	if raw ~= nil and raw == self.ap_raw and self.state then
		return
	end
	local data = decode_json(raw)
	if raw ~= nil and data == nil and self.state then
		return  -- unreadable (being replaced): keep the current state, retry next poll
	end
	self.ap_raw = raw
	self.connected = data ~= nil and data.connected == true

	if self.connected then
		-- New seed (or first poll): load the matching state, or start a fresh one.
		local reloaded = false
		if not self.state or self.state.seed ~= data.seed then
			if not self:load_state(data.seed) then
				self:restore_state(data)
			end
			reloaded = true
		end
		local changed = reloaded or self.ap == nil or #(data.items or {}) ~= #(self.ap.items or {})
		self.ap = data
		self.legacy_ap = nil
		-- Raw copy, no re-encoding: the content only changes when the client rewrites the file.
		write_file(self.ap_cache_file, raw)
		if changed then
			self:process_new_items()
			self:warn_unplayable_heists()
			self:save_state()
			self:write_game_file()  -- applied_index, saved on the server by the client
		end
	elseif not self.state then
		-- Client closed or not connected yet: use the last known data from the cache.
		self:load_state(nil)
		local cached = read_json(self.ap_cache_file)
		if cached and cached.seed == self.state.seed then
			self.ap = cached
		else
			self.ap = self.legacy_ap
		end
		self.legacy_ap = nil
	end
end

-- Handle items received since the last poll. Heists and difficulties need nothing here:
-- they are derived from the full item list (see unlocked_heists / difficulty_count).
function H:process_new_items()
	local new_items = {}
	for _, item in ipairs(self.ap.items or {}) do
		if item.index > self.state.applied_index then
			self:log("Received " .. tostring(item.name) .. " from " .. tostring(item.from))
			if self:is_queued_item(item.name) then
				-- Fillers, bonuses and traps: applied later (effects.lua).
				table.insert(self.state.pending, { name = item.name, from = item.from })
			end
			table.insert(self.state.recent, 1, { name = item.name, from = item.from })
			table.insert(new_items, item)
			self.state.applied_index = item.index
		end
	end
	-- Keep only the last RECENT_ITEMS entries.
	while #self.state.recent > RECENT_ITEMS do
		table.remove(self.state.recent)
	end

	-- One message per item, or a summary when many arrive at once (e.g. first connection).
	if #new_items > MAX_BURST_NOTIFICATIONS then
		self:notify("Received " .. #new_items .. " items. See Mod Options > Archipelago.")
	else
		for _, item in ipairs(new_items) do
			self:notify(item.name .. "  (from " .. tostring(item.from) .. ")")
		end
	end
end

-- --- Unlocks -------------------------------------------------------------------------------------

function H:slot_data()
	return self.ap and self.ap.slot_data
end

-- --- DLC -----------------------------------------------------------------------------------------

-- DLC ID -> owned, for every DLC a contract needs. Same check as Crime.net uses to lock contracts,
-- so a DLC unlocked by any means (purchase, free, unlocker) counts as owned. nil if not ready yet.
function H:owned_dlc()
	if not managers.dlc or not tweak_data or not tweak_data.narrative then
		return nil
	end
	local result = {}
	for _, job in pairs(tweak_data.narrative.jobs) do
		if job.dlc and result[job.dlc] == nil then
			result[job.dlc] = managers.dlc:is_dlc_unlocked(job.dlc) and true or false
		end
	end
	return result
end

-- Writes dlc_file once per game start (any seed, even without the client).
function H:write_dlc_file()
	if self.dlc_written or Utils:IsInHeist() then
		return
	end
	local dlc = self:owned_dlc()
	if not dlc then
		return
	end
	local owned, not_owned = {}, {}
	for id, has in pairs(dlc) do
		table.insert(has and owned or not_owned, id)
	end
	table.sort(owned)
	table.sort(not_owned)
	write_json(self.dlc_file, { owned = owned, not_owned = not_owned })
	self.dlc_written = true
end

-- Heists of the seed that need a DLC the player doesn't own (wrong owned_dlc in the YAML), sorted.
-- nil if DLC can't be checked yet: before tweak_data loads, BeardLib's is_dlc_unlocked hook crashes.
function H:unplayable_heists()
	if not managers.dlc or not tweak_data then
		return nil
	end
	local result = {}
	local slot_data = self:slot_data()
	for name, heist in pairs(slot_data and slot_data.heists or {}) do
		if heist.dlc and managers.dlc and not managers.dlc:is_dlc_unlocked(heist.dlc) then
			table.insert(result, name)
		end
	end
	table.sort(result)
	return result
end

-- Once per seed: warn if the seed has heists the player can't start.
function H:warn_unplayable_heists()
	if not self.state or self.state.dlc_warned or not self:slot_data() then
		return
	end
	local heists = self:unplayable_heists()
	if not heists then
		return  -- too early, retried at the next poll
	end
	if #heists > 0 then
		self:notify("WARNING: your seed has " .. #heists .. " heist(s) from DLC you don't own: "
			.. table.concat(heists, ", ") .. ". Check owned_dlc in your YAML (client command /dlc).")
	end
	self.state.dlc_warned = true
end

-- Heist name -> slot_data entry for a job_id, or nil if the job is not an AP heist.
function H:heist_for_job(job_id)
	local slot_data = self:slot_data()
	if not slot_data or not job_id then
		return nil
	end
	for name, heist in pairs(slot_data.heists or {}) do
		for _, id in ipairs(heist.job_ids or {}) do
			if id == job_id then
				return name, heist
			end
		end
	end
	return nil
end

function H:unlocked_heists()
	local unlocked = {}
	for _, item in ipairs(self.ap and self.ap.items or {}) do
		if item.name:sub(1, #HEIST_PREFIX) == HEIST_PREFIX then
			unlocked[item.name:sub(#HEIST_PREFIX + 1)] = true
		end
	end
	return unlocked
end

-- Number of Progressive Difficulty received = highest unlocked difficulty index (0 = Normal).
function H:difficulty_count()
	local count = 0
	for _, item in ipairs(self.ap and self.ap.items or {}) do
		if item.name == PROGRESSIVE_DIFFICULTY then
			count = count + 1
		end
	end
	return count
end

-- Internal difficulty ID ("overkill_145"...) -> index (0 = Normal), or nil.
function H:difficulty_index(difficulty)
	local slot_data = self:slot_data()
	for i, id in ipairs(slot_data and slot_data.difficulties or {}) do
		if id == difficulty then
			return i - 1
		end
	end
	return nil
end

-- True if the job can't be started in this seed (not received, not in the seed, no AP data yet).
-- Used by NarrativeTweakData:is_job_locked: hides the job from Crime.net and greys it out in the
-- Contract Broker (see hooks/access.lua).
function H:is_job_locked(job_id)
	if ALWAYS_ALLOWED_JOBS[job_id] then
		return false
	end
	if not self.ap then
		return true
	end
	local name = self:heist_for_job(job_id)
	return not name or not self:unlocked_heists()[name]
end

-- True if the difficulty ("overkill_145"...) is unlocked by Progressive Difficulty.
function H:is_difficulty_unlocked(difficulty)
	local index = self:difficulty_index(difficulty)
	return index ~= nil and index <= self:difficulty_count()
end

-- Returns true, or false and a message for the player.
function H:can_start_job(job_data)
	local job_id = job_data and job_data.job_id
	if ALWAYS_ALLOWED_JOBS[job_id] then
		return true
	end
	if not self.ap then
		return false, "No Archipelago data yet. Start the PAYDAY 2 Client from the Archipelago launcher and connect."
	end
	if job_data.professional then
		return false, "Pro Jobs are disabled in Archipelago."
	end
	local name = self:heist_for_job(job_id)
	if not name then
		return false, "This heist is not part of your Archipelago seed."
	end
	if not self:unlocked_heists()[name] then
		return false, name .. " is locked. Receive \"Heist: " .. name .. "\" to unlock it."
	end
	local index = self:difficulty_index(job_data.difficulty)
	local unlocked = self:difficulty_count()
	if index == nil or index > unlocked then
		local slot_data = self:slot_data()
		return false, "This difficulty is locked. Highest unlocked: " .. tostring(slot_data.difficulties[unlocked + 1]) .. "."
	end
	return true
end

function H:show_message(text)
	QuickMenu:new("Archipelago", text, { { text = "OK", is_cancel_button = true } }, true)
end

-- True when the heist HUD chat exists (not in menus, loading screens or the end screen).
local function can_chat()
	return Utils:IsInHeist() and managers.chat and managers.hud and managers.hud._hud_chat ~= nil
end

local function post_chat(text)
	pcall(managers.chat._receive_message, managers.chat, ChatManager.GAME, "Archipelago", text, CHAT_COLOR)
end

-- Message in the in-game chat, sent as "Archipelago". Local only: never sent to other players.
-- Without a chat (menus...), the message is saved and posted in the next heist.
function H:notify(text)
	self:log(text)
	if can_chat() then
		post_chat(text)
	elseif self.state then
		local backlog = self.state.chat_backlog
		table.insert(backlog, text)
		while #backlog > MAX_CHAT_BACKLOG do
			table.remove(backlog, 1)  -- drop the oldest
			self.state.chat_backlog_dropped = (self.state.chat_backlog_dropped or 0) + 1
		end
		self:save_state()
	end
end

-- Posts the saved messages once the heist chat is available.
function H:flush_chat_backlog()
	if not self.state or #self.state.chat_backlog == 0 or not can_chat() then
		return
	end
	local dropped = self.state.chat_backlog_dropped or 0
	if dropped > 0 then
		post_chat(dropped .. " older message(s) skipped. See Mod Options > Archipelago.")
	end
	for _, text in ipairs(self.state.chat_backlog) do
		post_chat(text)
	end
	self.state.chat_backlog = {}
	self.state.chat_backlog_dropped = nil
	self:save_state()
end

function H:difficulty_name(index)
	local slot_data = self:slot_data()
	local id = slot_data and slot_data.difficulties and slot_data.difficulties[index + 1]
	return DIFFICULTY_NAMES[id] or tostring(id)
end

-- Profile in use (see hooks/savefilemanager.lua): Archipelago runs on its own save slot.
function H:profile_text()
	local slot = SavefileManager and SavefileManager.PROGRESS_SLOT
	local file = slot and string.format("save%03d.sav", slot) or "unknown"
	if slot == ARCHIPELAGO_PROGRESS_SLOT then
		return "Profile: Archipelago (" .. file .. ")"
	end
	return "Profile: NORMAL profile (" .. file .. ") - the Archipelago profile is not active!"
end

-- Text of the status screen (Mod Options > Archipelago).
function H:status_text()
	local slot_data = self:slot_data()
	if not slot_data then
		return self:profile_text() .. "\n\nNo Archipelago data yet.\n"
			.. "Start the PAYDAY2 Heistelago Client from the Archipelago launcher and connect."
	end
	local lines = {}
	local function add(line)
		table.insert(lines, line)
	end

	add(self:profile_text())
	add("Client: " .. (self.connected and "connected" or "NOT connected (using last known data)"))
	add("Slot: " .. tostring(self.ap.slot))
	add("")

	local unlocked_diff = self:difficulty_count()
	add("Difficulty: up to " .. self:difficulty_name(unlocked_diff)
		.. "  (max " .. self:difficulty_name(slot_data.max_difficulty) .. ")")
	add("Goal: infamy " .. self:infamy_rank() .. "/" .. tostring(slot_data.goal_infamy)
		.. "  (level " .. managers.experience:current_level() .. ")"
		.. (self.state.goal and "  - DONE!" or ""))
	add("XP multiplier: x" .. self:xp_multiplier())
	add("Checks sent: " .. #self.state.checks)
	add("")

	-- Heists, sorted by name.
	local unlocked, locked = {}, {}
	local owned = self:unlocked_heists()
	for name in pairs(slot_data.heists or {}) do
		if owned[name] then
			table.insert(unlocked, name .. (self.state.cleared[name] and " (cleared)" or ""))
		else
			table.insert(locked, name)
		end
	end
	table.sort(unlocked)
	table.sort(locked)
	add("Unlocked heists (" .. #unlocked .. "): " .. table.concat(unlocked, ", "))
	add("Locked heists (" .. #locked .. "): " .. (#locked > 0 and table.concat(locked, ", ") or "none"))
	local unplayable = self:unplayable_heists()
	if #unplayable > 0 then
		add("DLC NOT OWNED, can't be played (" .. #unplayable .. "): " .. table.concat(unplayable, ", "))
	end
	add("")

	local pending = {}
	for _, item in ipairs(self.state.pending) do
		table.insert(pending, item.name)
	end
	add("Waiting items: " .. (#pending > 0 and table.concat(pending, ", ") or "none"))

	local recent = {}
	for _, item in ipairs(self.state.recent) do
		table.insert(recent, item.name .. " (" .. tostring(item.from) .. ")")
	end
	add("Last received: " .. (#recent > 0 and table.concat(recent, ", ") or "nothing yet"))
	return table.concat(lines, "\n")
end

function H:show_status()
	QuickMenu:new("Archipelago", self:status_text(), { { text = "OK", is_cancel_button = true } }, true)
end

-- --- Checks --------------------------------------------------------------------------------------

-- Returns true if the check is new (not sent before).
function H:send_check(location_id)
	if not self.state then
		return false
	end
	for _, id in ipairs(self.state.checks) do
		if id == location_id then
			return false
		end
	end
	table.insert(self.state.checks, location_id)
	self:log("Check " .. tostring(location_id))
	self:save_state()
	self:write_game_file()
	return true
end

-- Called for every secured bag (LootManager:sync_secure_loot).
function H:on_bag_secured(carry_id)
	if tweak_data.carry.small_loot[carry_id] then
		return  -- small loot (money stacks, jewelry pieces...) is not a bag
	end
	local level_id = managers.job:current_level_id()
	if self.bags.level_id ~= level_id then
		self.bags = { level_id = level_id, count = 0 }
	end
	self.bags.count = self.bags.count + 1

	local _, heist = self:heist_for_job(managers.job:current_job_id())
	local thresholds = heist and heist.bag_locations and heist.bag_locations[level_id]
	for _, threshold in ipairs(thresholds or {}) do
		-- threshold = { bags, location ID }
		if self.bags.count >= threshold[1] and self:send_check(threshold[2]) then
			self:notify(threshold[1] .. " bags secured - check sent!")
		end
	end
end

function H:reset_bags()
	self.bags = { level_id = nil, count = 0 }
end

-- Called when a whole contract is won (last day of a multi-day heist).
function H:on_heist_completed(job_id, difficulty)
	local name, heist = self:heist_for_job(job_id)
	local index = self:difficulty_index(difficulty)
	if not name or not index then
		return
	end
	-- Cumulative: winning on difficulty N also checks every difficulty below it.
	local locations = heist.difficulty_locations or {}
	local sent = 0
	for i = 1, math.min(index + 1, #locations) do
		if self:send_check(locations[i]) then
			sent = sent + 1
		end
	end
	if sent > 0 then
		self:notify(name .. " cleared on " .. self:difficulty_name(index) .. " - " .. sent .. " check(s) sent!")
	end

	if not self.state.cleared[name] then
		self.state.cleared[name] = true
		self:save_state()
	end
end

-- --- Goal ----------------------------------------------------------------------------------------

function H:infamy_rank()
	return managers.experience and managers.experience:current_rank() or 0
end

-- Heist XP multiplier of the seed (YAML xp_multiplier), applied in hooks/experience.lua.
function H:xp_multiplier()
	local slot_data = self:slot_data()
	return slot_data and tonumber(slot_data.xp_multiplier) or 1
end

-- Called every poll: the goal is reached once the player's infamy rank hits goal_infamy.
function H:check_goal()
	local slot_data = self:slot_data()
	if not self.state or self.state.goal or not slot_data or not slot_data.goal_infamy then
		return
	end
	if self:infamy_rank() >= slot_data.goal_infamy then
		self.state.goal = true
		self:save_state()
		self:write_game_file()
		self:notify("GOAL REACHED: infamy " .. slot_data.goal_infamy .. "! Congratulations!")
	end
end

-- --- Update loop ---------------------------------------------------------------------------------

local function on_update(t, dt)
	H.timer = H.timer + dt
	if H.timer >= H.poll_interval then
		H.timer = 0
		H:poll()
		H:write_dlc_file()
		H:warn_unplayable_heists()
		H:check_goal()
		H:flush_chat_backlog()
		H:update_fillers()
		H:update_effects()
	end
end

-- Called every frame by SuperBLT, in menus and during heists.
Hooks:Add("MenuUpdate", "Heistelago_MenuUpdate", on_update)
Hooks:Add("GameSetupUpdate", "Heistelago_GameSetupUpdate", on_update)

dofile(ModPath .. "lua/effects.lua")
dofile(ModPath .. "lua/menu.lua")

H:poll()
