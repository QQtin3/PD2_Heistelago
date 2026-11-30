-- "Archipelago" entry in Mod Options, with a button that opens the status screen.
local MENU_ID = "heistelago_menu"

-- Text shown in the menus (BLT localization: key -> text).
Hooks:Add("MenuManagerSetupCustomMenus", "Heistelago_SetupMenu", function(menu_manager, nodes)
	managers.localization:add_localized_strings({
		heistelago_menu_title = "Archipelago",
		heistelago_menu_desc = "PAYDAY2 Heistelago: unlocked heists, difficulty, goal progress.",
		heistelago_status_title = "Show status",
		heistelago_status_desc = "Unlocked heists and difficulty, goal progress, waiting bonuses and traps.",
	})
	MenuHelper:NewMenu(MENU_ID)
end)

Hooks:Add("MenuManagerPopulateCustomMenus", "Heistelago_PopulateMenu", function(menu_manager, nodes)
	-- Menu buttons call a MenuCallbackHandler method by name.
	function MenuCallbackHandler:heistelago_show_status()
		Heistelago:show_status()
	end

	MenuHelper:AddButton({
		id = "heistelago_status",
		title = "heistelago_status_title",
		desc = "heistelago_status_desc",
		callback = "heistelago_show_status",
		menu_id = MENU_ID,
		localized = true,
	})
end)

Hooks:Add("MenuManagerBuildCustomMenus", "Heistelago_BuildMenu", function(menu_manager, nodes)
	nodes[MENU_ID] = MenuHelper:BuildMenu(MENU_ID)
	-- "blt_options" is SuperBLT's Mod Options menu.
	MenuHelper:AddMenuItem(nodes.blt_options, MENU_ID, "heistelago_menu_title", "heistelago_menu_desc")
end)
