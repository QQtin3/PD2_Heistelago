-- Menu cleanup for solo Archipelago play: removes main menu buttons and Crime.net sidebar buttons
-- that are online-only or unrelated to the run.
-- One file for several game scripts: RequiredScript is the script this file is hooked to.
dofile(ModPath .. "lua/core.lua")

local script = RequiredScript:lower()

if script == "lib/tweak_data/guitweakdata" then
	-- Crime.net sidebar buttons to remove, by callback (offline Crime.net map).
	local REMOVED_SIDEBAR_CALLBACKS = {
		clbk_the_basics = true,  -- Tutorials
		clbk_side_jobs = true,  -- Side Jobs
		clbk_leakedrecording = true,  -- Lost Tapes
		clbk_contact_database = true,  -- Contact Database
	}
	local REMOVED_SIDEBAR_NAMES = {
		menu_cn_leakedrecording_separator = true,  -- separator above Lost Tapes
	}

	Hooks:PostHook(GuiTweakData, "init", "Heistelago_CleanSidebar", function(self)
		local sidebar = self.crime_net and self.crime_net.sidebar
		if not sidebar then
			return
		end
		for i = #sidebar, 1, -1 do
			local entry = sidebar[i]
			if REMOVED_SIDEBAR_CALLBACKS[entry.callback] or REMOVED_SIDEBAR_NAMES[entry.name_id] then
				table.remove(sidebar, i)
			end
		end
	end)

elseif script == "lib/managers/menu/menucomponentmanager" then
	-- Main menu panels: announcements / news feed (NewsFeedGui) and the rotating banner of
	-- recent heists and DLC (NewHeistsGui). Never created.
	function MenuComponentManager:_create_newsfeed_gui()
	end

	function MenuComponentManager:create_newsfeed_gui()
	end

	function MenuComponentManager:create_new_heists_gui()
	end

elseif script == "lib/managers/menumanager" then
	-- Main menu buttons to remove, by item name (from the game's menu XML).
	local REMOVED_MAIN_ITEMS = {
		"dlc_buy_win32",  -- "Buy DLC" button
		"divider_dlc_buy_pc",  -- divider under the "Buy DLC" button
		"story_missions",  -- Career (story line)
		"crimenet",  -- Crime.net (online)
		"social_hub",  -- Social hub (Epic crossplay)
		"fbi_files",  -- FBI Files (website)
		"gamehub",  -- Community (Steam community hub)
	}

	Hooks:Add("MenuManagerBuildCustomMenus", "Heistelago_CleanMainMenu", function(menu_manager, nodes)
		local main = nodes.main
		if not main then
			return  -- pause menu: no main node
		end
		for _, name in ipairs(REMOVED_MAIN_ITEMS) do
			main:delete_item(name)
		end
		-- The menu opens on Crime.net by default: start on Crime.net Offline instead.
		if not main:item(main:default_item_name()) then
			main:set_default_item_name("crimenet_offline")
		end
	end)
end
