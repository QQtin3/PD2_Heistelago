-- Blocks locked heists and difficulties when a contract is started (Crime.net and Contract Broker).
dofile(ModPath .. "lua/core.lua")

local function guard(original)
	return function(self, job_data, ...)
		local ok, reason = Heistelago:can_start_job(job_data)
		if not ok then
			Heistelago:show_message(reason)
			return
		end
		return original(self, job_data, ...)
	end
end

MenuCallbackHandler.start_job = guard(MenuCallbackHandler.start_job)
MenuCallbackHandler.start_single_player_job = guard(MenuCallbackHandler.start_single_player_job)
