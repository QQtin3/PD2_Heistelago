-- Heist access in the menus: locked heists are hidden from Crime.net and greyed out in the
-- Contract Broker, locked difficulties can't be picked, level and infamy requirements are removed.
-- Starting a locked contract anyway is still refused by hooks/menumanagerpd2.lua.
-- One file for several game scripts: RequiredScript is the script this file is hooked to.
dofile(ModPath .. "lua/core.lua")

local H = Heistelago
local script = RequiredScript:lower()

if script == "lib/tweak_data/tweakdata" then
	-- Difficulty level requirements (Death Wish and Death Sentence need level 80 without infamy).
	-- After init rather than on the global: this file can run before tweak_data is created.
	Hooks:PostHook(TweakData, "init", "Heistelago_NoLevelLocks", function(self)
		for i in pairs(self.difficulty_level_locks or {}) do
			self.difficulty_level_locks[i] = 0
		end
	end)
	if tweak_data and tweak_data.difficulty_level_locks then  -- already created before this hook
		for i in pairs(tweak_data.difficulty_level_locks) do
			tweak_data.difficulty_level_locks[i] = 0
		end
	end

elseif script == "lib/tweak_data/narrativetweakdata" then
	-- Vanilla always returns false. Crime.net skips locked jobs, the Contract Broker greys them out.
	function NarrativeTweakData:is_job_locked(job_id)
		return H:is_job_locked(job_id)
	end

	-- Contract levels (jc) offered for the player's level: always the full range, as at max level.
	-- Also lifts the Contract Broker level requirement (JobManager:get_max_jc_for_player uses it).
	local original_jcs = NarrativeTweakData.get_jcs_from_stars
	function NarrativeTweakData:get_jcs_from_stars(stars, infamy, ...)
		return original_jcs(self, 10, infamy, ...)
	end

elseif script == "lib/managers/crimenetmanager" then
	-- Crime.net contracts: drop the difficulties not unlocked yet. Result: jc -> list of contracts.
	local original = CrimeNetManager._get_jobs_by_jc
	function CrimeNetManager:_get_jobs_by_jc(...)
		local jobs_by_jc = original(self, ...)
		for jc, jobs in pairs(jobs_by_jc) do
			for i = #jobs, 1, -1 do
				if not H:is_difficulty_unlocked(jobs[i].difficulty) then
					table.remove(jobs, i)
				end
			end
			if #jobs == 0 then
				jobs_by_jc[jc] = nil
			end
		end
		return jobs_by_jc
	end

elseif script == "lib/managers/menumanager" then
	-- Difficulty picker of a contract (Contract Broker, Crime.net): only unlocked difficulties.
	-- item:value() is the difficulty index (2 = Normal ... 8 = Death Sentence).
	local original = MenuCallbackHandler.is_contract_difficulty_allowed
	function MenuCallbackHandler:is_contract_difficulty_allowed(item, ...)
		return original(self, item, ...) and H:is_difficulty_unlocked(tweak_data:index_to_difficulty(item:value()))
	end
end
