-- Archipelago runs on its own profile, so the player's normal save is never touched.
-- PC progress is normally slot 98 (save098.sav). While this mod is enabled, progress goes to slot 97
-- (save097.sav, next to it in Steam's userdata folder); disabling the mod brings the normal profile back.
-- Settings (slot 0: controls, video, audio) stay shared.
--
-- BACKUP_SLOT must move too: on PC it is the same slot as progress, and when the progress save is
-- missing the game offers to restore it from the backup slot. Left on 98, a fresh Archipelago
-- profile would offer to copy the normal profile into it.
if IS_PC then
	SavefileManager.PROGRESS_SLOT = 97
	SavefileManager.BACKUP_SLOT = 97
end
