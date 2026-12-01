-- Game hooks used by the bonus and trap effects (lua/effects.lua).
-- One file for several classes: RequiredScript is the game script this file is hooked to.
dofile(ModPath .. "lua/core.lua")

local H = Heistelago
local script = RequiredScript:lower()

if script == "lib/units/interactions/interactionext" then
	-- Nimble Fingers / Sweaty Hands. Pager answers are left alone (vanilla skills skip them too).
	local original = BaseInteractionExt._get_timer
	function BaseInteractionExt:_get_timer(...)
		local timer = original(self, ...)
		if self.tweak_data == "corpse_alarm_pager" then
			return timer
		end
		return timer * H:interaction_multiplier()
	end

elseif script == "lib/managers/group_ai_states/groupaistatebase" then
	-- Extra Pager / Lost Pager: CopBrain reads this count to pick the pager success chance.
	local original = GroupAIStateBase.get_nr_successful_alarm_pager_bluffs
	function GroupAIStateBase:get_nr_successful_alarm_pager_bluffs(...)
		return H:pager_bluffs(original(self, ...))
	end

elseif script == "lib/units/props/timergui" then
	-- Jammed Drill: remember started drills, saws and hacks.
	Hooks:PostHook(TimerGui, "_start", "Heistelago_TimerStart", function(self)
		H:register_timer(self)
	end)

elseif script == "lib/managers/playermanager" then
	-- Body Bag: raise the cap, or the extra bag would be clamped away.
	local original = PlayerManager.max_body_bags
	function PlayerManager:max_body_bags(...)
		return original(self, ...) + H.run.extra_body_bags
	end
end
