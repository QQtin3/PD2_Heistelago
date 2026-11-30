-- Bag checks: count bags secured in the current run.
dofile(ModPath .. "lua/core.lua")

-- Called for every secured bag (in solo, the player is the server).
Hooks:PostHook(LootManager, "sync_secure_loot", "Heistelago_SecureLoot", function(self, carry_id)
	Heistelago:on_bag_secured(carry_id)
end)

-- Restarting a day starts a new run.
Hooks:PostHook(LootManager, "on_retry_job_stage", "Heistelago_RetryStage", function(self)
	Heistelago:reset_bags()
end)
