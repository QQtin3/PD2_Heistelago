-- Filler, bonus and trap effects. Fillers are applied in the main menu (see update_fillers).
-- Bonuses waiting in state.pending are applied as soon as the player is alive in an AP heist,
-- including bonuses received during that heist.
-- Traps are applied at the next valid moment of a heist (each one decides, see TRAP_EFFECTS).
-- Effects only last for the current level: PAYDAY 2 rebuilds the Lua state and tweak_data on each
-- level load, so nothing needs to be reverted.
local H = Heistelago

local TRAP_GRACE = 20  -- seconds after spawning before traps can fire
local NIMBLE_MULT = 0.75  -- interaction time multiplier per Nimble Fingers
local MIN_INTERACTION_MULT = 0.5  -- stacked Nimble Fingers never go below this
local SWEATY_MULT = 1.5  -- interaction time multiplier while Sweaty Hands is active
local SWEATY_DURATION = 60
local THROW_MULT = 1.5  -- bag throw distance multiplier per Throwing Arm
local SMOKE_DURATION = 15  -- seconds the Smoke Trap cloud lasts
local KEYCARD = "bank_manager_key"  -- tweak_data.equipments.specials ID of the keycard

-- Effects of the current level. Reset with the Lua state on every level load.
H.run = {
	started = false,  -- a live player was seen in this level (spawn_t is set)
	spawn_t = nil,  -- game time of the first frame with a live player
	interaction_mult = 1,  -- Nimble Fingers
	sweaty_until = 0,  -- game time when Sweaty Hands ends
	pager_offset = 0,  -- added to the answered pager count: -1 per Extra Pager, +1 per Lost Pager
	extra_body_bags = 0,  -- raises the body bag cap
	timers = setmetatable({}, { __mode = "k" }),  -- started TimerGui (drills, saws, hacks...)
}

local function now()
	return TimerManager:game():time()
end

local function is_stealth()
	local state = managers.groupai and managers.groupai:state()
	return state and state:whisper_mode() or false
end

-- --- Values read by the hooks (hooks/effects.lua) ------------------------------------------------

function H:interaction_multiplier()
	local mult = self.run.interaction_mult
	if now() < self.run.sweaty_until then
		mult = mult * SWEATY_MULT
	end
	return mult
end

-- The pager chance table is indexed by answered pagers + 1: shifting the count shifts the limit.
function H:pager_bluffs(answered)
	return math.max(0, answered + self.run.pager_offset)
end

function H:register_timer(timer_gui)
	self.run.timers[timer_gui] = true
end

-- --- Bonuses -------------------------------------------------------------------------------------

-- name -> function(player_unit) returning the message shown to the player.
local BONUS_EFFECTS = {
	["Keycard"] = function()
		managers.player:add_special({ name = KEYCARD })
		return "keycard added"
	end,
	["Body Bag"] = function()
		H.run.extra_body_bags = H.run.extra_body_bags + 1  -- raise the cap first, the amount is clamped to it
		managers.player:add_body_bags_amount(1)
		return "+1 body bag"
	end,
	["Extra Pager"] = function()
		H.run.pager_offset = H.run.pager_offset - 1
		return "+1 pager allowed"
	end,
	["Nimble Fingers"] = function()
		H.run.interaction_mult = math.max(MIN_INTERACTION_MULT, H.run.interaction_mult * NIMBLE_MULT)
		return "faster interactions"
	end,
	["Free Deployable"] = function()
		-- +1 charge on the first deployable slot (ECM, ammo bag, doctor bag...).
		local selection = managers.player._equipment.selections[1]
		if not selection then
			return "no deployable equipped, wasted"
		end
		managers.player:add_equipment_amount(selection.equipment, 1)
		return "+1 " .. tostring(selection.equipment)
	end,
	["Extra Down"] = function(unit)
		local damage = unit:character_damage()
		-- _lives_init is the max used when revives are refilled (custody), _revives the current count.
		damage._lives_init = damage._lives_init + 1
		damage._revives = Application:digest_value(Application:digest_value(damage._revives, false) + 1, true)
		damage:_send_set_revives(true)  -- updates the HUD
		return "+1 down"
	end,
	["Throwing Arm"] = function()
		for _, carry_type in pairs(tweak_data.carry.types) do
			if carry_type.throw_distance_multiplier then
				carry_type.throw_distance_multiplier = carry_type.throw_distance_multiplier * THROW_MULT
			end
		end
		return "bags thrown further"
	end,
}

-- --- Traps ---------------------------------------------------------------------------------------

-- Loud: start an assault now, ending the break between two assaults if needed.
-- Returns nil (wait) during an assault, so the trap skips the next break.
local function force_assault()
	local state = managers.groupai:state()
	local task_data = state._task_data
	if not task_data or not task_data.assault then
		return "no police here, lucky you"  -- not a besiege map
	end
	if task_data.assault.active then
		return nil
	end
	if task_data.regroup and task_data.regroup.active then
		state:_end_regroup_task()
	end
	task_data.assault.next_dispatch_t = state._t
	return "assault incoming!"
end

local function jammable_timer()
	for timer in pairs(H.run.timers) do
		if alive(timer._unit) and timer._started and not timer._done and not timer._jammed and timer._can_jam then
			return timer
		end
	end
	return nil
end

-- name -> function(player_unit, stealth) returning the message shown to the player,
-- or nil when the trap cannot apply yet (it stays queued).
local TRAP_EFFECTS = {
	["Sweaty Hands Trap"] = function()
		H.run.sweaty_until = math.max(H.run.sweaty_until, now()) + SWEATY_DURATION
		return "interactions slower for " .. SWEATY_DURATION .. " s"
	end,
	["Dropped Bag Trap"] = function()
		if not managers.player:is_carrying() then
			return nil
		end
		managers.player:drop_carry()
		return "you dropped your bag"
	end,
	["Lost Pager Trap"] = function(_, stealth)
		if stealth then
			H.run.pager_offset = H.run.pager_offset + 1
			return "one pager less"
		end
		return force_assault()
	end,
	["Jammed Drill Trap"] = function(_, stealth)
		if stealth then
			if managers.player:get_body_bags_amount() > 0 then
				managers.player:add_body_bags_amount(-1)
				return "-1 body bag"
			end
			return "no body bag to lose, lucky you"
		end
		local timer = jammable_timer()
		if not timer then
			return nil  -- wait for a drill or saw to run
		end
		timer:set_jammed(true)
		return "your drill jammed"
	end,
	["Empty Magazine Trap"] = function(unit, stealth)
		if stealth then
			return nil
		end
		local weapon = unit:inventory():equipped_unit()
		if not alive(weapon) then
			return nil
		end
		local base = weapon:base()
		base:set_ammo_remaining_in_clip(0)
		managers.hud:set_ammo_amount(base:selection_index(), base:ammo_info())
		return "magazine emptied"
	end,
	["Flashbang Trap"] = function(unit, stealth)
		if stealth then
			return nil
		end
		-- Instant flash, no grenade: same calls as an enemy flashbang hitting the player
		-- (QuickFlashGrenade:make_flash). At the camera position, the flash is always at full strength.
		local pos = unit:camera():position()
		managers.environment_controller:set_flashbang(pos, true, 0, 0, tweak_data.character.flashbang_multiplier, true, true)
		unit:character_damage():on_flashbanged(1)  -- ringing ears
		return "flashbang!"
	end,
	["Smoke Trap"] = function(unit)
		-- Stealth and loud alike. Same smoke grenade the police throws
		-- (GroupAIStateBase:detonate_smoke_grenade), at the player's feet. Also synced to other peers,
		-- so it will keep working in multiplayer.
		local pos = unit:position()
		managers.groupai:state():detonate_smoke_grenade(pos, pos, SMOKE_DURATION, false)
		return "smoke at your feet!"
	end,
}

-- --- Update --------------------------------------------------------------------------------------

-- Runs an effect protected: a game error must not crash the heist. Returns ok, message.
local function run_effect(name, effect, ...)
	local ok, result = pcall(effect, ...)
	if not ok then
		H:log("Effect " .. name .. " failed: " .. tostring(result))
		return true, nil  -- consumed anyway, retrying would fail the same way
	end
	return result ~= nil, result
end

-- Applies the pending entries accepted by `apply`, keeps the others. Returns true if any applied.
function H:consume_pending(apply)
	local kept, changed = {}, false
	for _, item in ipairs(self.state.pending) do
		if apply(item) then
			changed = true
		else
			table.insert(kept, item)
		end
	end
	if changed then
		self.state.pending = kept
		self:save_state()
	end
	return changed
end

-- Called every poll. Only acts in an AP heist with a live player.
function H:update_effects()
	if not self.state or not Utils:IsInHeist() then
		return
	end
	if not self:heist_for_job(managers.job:current_job_id()) then
		return  -- safehouse, or a job outside the seed
	end
	local unit = managers.player:player_unit()
	if not alive(unit) or unit:character_damage():dead() then
		return
	end

	local t = now()
	if not self.run.started then
		self.run.started = true
		self.run.spawn_t = t
	end

	-- Bonuses: right away, including those received during the heist.
	self:consume_pending(function(item)
		local effect = BONUS_EFFECTS[item.name]
		if not effect then
			return false
		end
		local _, message = run_effect(item.name, effect, unit)
		self:notify("Bonus " .. item.name .. (message and (": " .. message) or ""))
		return true
	end)

	if t - self.run.spawn_t < TRAP_GRACE then
		return
	end
	local stealth = is_stealth()
	self:consume_pending(function(item)
		local effect = TRAP_EFFECTS[item.name]
		if not effect then
			return false
		end
		local applied, message = run_effect(item.name, effect, unit, stealth)
		if applied then
			self:notify(item.name .. " (from " .. tostring(item.from) .. ")" .. (message and (": " .. message) or ""))
		end
		return applied
	end)
end

-- --- Fillers -------------------------------------------------------------------------------------

local SPENDING_CASH = 100000
local OFFSHORE_CASH = 500000
local MAX_LEVEL_XP = 500000  -- XP Bundle at the level cap (still counts for infamy)
local DROP_ATTEMPTS = 5  -- a drop roll can come back empty (no droppable item of that type)

local function money(amount)
	return managers.experience:cash_string(amount)
end

-- Random loot drop of one type (e.g. "weapon_mods"), added to the inventory like a heist card.
-- Returns the localized name of the item, or nil.
local function random_drop(drop_type)
	for _ = 1, DROP_ATTEMPTS do
		local result = {}
		managers.lootdrop:new_make_drop(result, { preferred_type_drop = drop_type })
		if result.item_entry then
			local item = tweak_data.blackmarket[drop_type][result.item_entry]
			return item and item.name_id and managers.localization:text(item.name_id) or result.item_entry
		end
	end
	return nil
end

-- Must match NEUTRAL_FILLERS in items.py.
-- name -> function() returning the message shown to the player. Applied in the main menu only,
-- then the game progress is saved.
local FILLER_EFFECTS = {
	["Spending Cash"] = function()
		managers.money:add_to_spending(SPENDING_CASH)
		return "+" .. money(SPENDING_CASH) .. " spending cash"
	end,
	["Offshore Cash"] = function()
		managers.money:add_to_offshore(OFFSHORE_CASH)
		return "+" .. money(OFFSHORE_CASH) .. " offshore"
	end,
	["XP Bundle"] = function()
		-- One level up, whatever the current level.
		local xp = managers.experience
		local points = xp:reached_level_cap() and MAX_LEVEL_XP
			or xp:next_level_data_points() - xp:next_level_data_current_points()
		xp:add_points(points, false, true)  -- debug = true: skips the "only during a heist" check
		return "+" .. points .. " XP"
	end,
	["Random Weapon Mod"] = function()
		local name = random_drop("weapon_mods")
		return name and ("got " .. name) or "nothing to drop"
	end,
}

-- True for items that go through state.pending (fillers, bonuses, traps).
function H:is_queued_item(name)
	return FILLER_EFFECTS[name] ~= nil or BONUS_EFFECTS[name] ~= nil or TRAP_EFFECTS[name] ~= nil
end

-- Called every poll. Only acts in the main menu, once the profile is loaded: changing money or
-- XP during a heist could be lost if the player quits.
function H:update_fillers()
	if not self.state or Utils:IsInHeist() then
		return
	end
	if not game_state_machine or game_state_machine:current_state_name() ~= "menu_main" then
		return
	end
	if not managers.savefile or managers.savefile:is_in_loading_sequence() or managers.savefile:is_active() then
		return
	end
	local applied = self:consume_pending(function(item)
		local effect = FILLER_EFFECTS[item.name]
		if not effect then
			return false
		end
		local _, message = run_effect(item.name, effect)
		self:notify(item.name .. " (from " .. tostring(item.from) .. ")" .. (message and (": " .. message) or ""))
		return true
	end)
	if applied then
		managers.savefile:save_progress()
	end
end
