-- Premium contracts (Contract Broker "buy") take the money before starting the job:
-- check first, so the player is never charged for a locked heist.
dofile(ModPath .. "lua/core.lua")

local original_buy = MenuCallbackHandler._buy_crimenet_contract

function MenuCallbackHandler:_buy_crimenet_contract(item, node)
	local job_data = item:parameters().gui_node.node:parameters().menu_component_data
	local ok, reason = Heistelago:can_start_job(job_data)
	if not ok then
		Heistelago:show_message(reason)
		return
	end
	return original_buy(self, item, node)
end
