-- Difficulty checks and goal: a contract is won when its last day ends in success.
-- VictoryState sets self._success = true, then calls MissionEndState.at_enter.
dofile(ModPath .. "lua/core.lua")

Hooks:PostHook(MissionEndState, "at_enter", "Heistelago_MissionEnd", function(self)
	if self._success and managers.job:on_last_stage() then
		Heistelago:on_heist_completed(managers.job:current_job_id(), Global.game_settings.difficulty)
	end
end)
