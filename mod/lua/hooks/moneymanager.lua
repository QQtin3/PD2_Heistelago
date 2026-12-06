-- Infamy cost: vanilla asks 200M offshore for each of ranks 1-5 (free from rank 6). With the goal
-- being an infamy rank, that is far more than a run earns, so the cost is capped.
-- Two layers: the cost table in tweak_data (read directly by the infamy menu), and
-- get_infamous_cost (used to check and deduct the offshore money), in case it reads another table.
-- Safe for the normal profile: the mod only ever plays on its own save (save097.sav).
dofile(ModPath .. "lua/core.lua")

local INFAMY_COST = 20000000  -- offshore cost per infamy rank, at most

local script = RequiredScript:lower()

-- Costs are stored digested (anti-cheat encoding): decode, cap, encode again.
local function cap_costs(costs)
	if type(costs) ~= "table" then
		return
	end
	for rank, digested in pairs(costs) do
		local ok, cost = pcall(Application.digest_value, Application, digested, false)
		if ok and type(cost) == "number" and cost > INFAMY_COST then
			costs[rank] = Application:digest_value(INFAMY_COST, true)
		end
	end
end

if script == "lib/tweak_data/infamytweakdata" then
	Hooks:PostHook(InfamyTweakData, "init", "Heistelago_InfamyCost", function(self)
		cap_costs(self.ranks)
		cap_costs(self.offshore_cost)
	end)

elseif script == "lib/managers/moneymanager" then
	local original = MoneyManager.get_infamous_cost
	function MoneyManager:get_infamous_cost(...)
		local cost = original(self, ...)
		if type(cost) == "number" and cost > INFAMY_COST then
			return INFAMY_COST
		end
		return cost
	end
end
