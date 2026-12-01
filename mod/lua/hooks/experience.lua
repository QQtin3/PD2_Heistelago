-- XP multiplier of the seed (YAML xp_multiplier): the goal is an infamy rank, which would take
-- 150+ hours at vanilla XP rates.
-- get_xp_by_params computes every heist XP award and the XP shown on contracts. The extra XP is
-- added to the "extra bonus" line of the end screen breakdown, so the breakdown still adds up.
-- XP Bundle items (effects.lua) call add_points directly and are not multiplied.
dofile(ModPath .. "lua/core.lua")

local H = Heistelago

local original = ExperienceManager.get_xp_by_params
function ExperienceManager:get_xp_by_params(...)
	local total, dissection = original(self, ...)
	local multiplier = H:xp_multiplier()
	if multiplier > 1 and type(total) == "number" and total > 0 then
		local extra = math.round(total * (multiplier - 1))
		total = total + extra
		if type(dissection) == "table" then
			dissection.bonus_extra = (dissection.bonus_extra or 0) + extra
			dissection.total = total
		end
	end
	return total, dissection
end
