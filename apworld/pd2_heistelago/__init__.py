from typing import Any, ClassVar

import settings
from BaseClasses import ItemClassification, Region, Tutorial
from Options import OptionError
from worlds.AutoWorld import WebWorld, World
from worlds.LauncherComponents import Component, Type, components, launch

from .heists import DIFFICULTIES, DLCS, HEISTS, Heist
from .items import (BONUSES, GAME, HEIST_CLEARED, NEUTRAL_FILLERS, PROGRESSIVE_DIFFICULTY, TRAPS, Payday2Item,
                    classification_of, heist_item_name, item_name_groups, item_name_to_id)
from .locations import (LocationInfo, Payday2Location, cleared_event_name, location_name_to_id,
                        locations_for)
from .options import Payday2Options
from .rules import set_completion_condition, set_rules


def launch_client(*args: str) -> None:
    from .client import launch as launch_payday2_client
    launch(launch_payday2_client, name="HeistelagoClient", args=args)


components.append(Component("PAYDAY2 Heistelago Client", func=launch_client, component_type=Type.CLIENT))


class Payday2Settings(settings.Group):
    class SaveFolder(settings.UserFolderPath):
        """Folder where the client and the BLT mod exchange files: <PAYDAY 2 install>/mods/saves"""
        description = "PAYDAY 2 mods/saves folder"
        required = False

    save_folder: SaveFolder = SaveFolder("C:/Program Files (x86)/Steam/steamapps/common/PAYDAY 2/mods/saves")


# Weights of neutral fillers vs bonuses among non-trap filler slots.
NEUTRAL_WEIGHT = 3
BONUS_WEIGHT = 1


class Payday2Web(WebWorld):
    theme = "partyTime"
    tutorials = [Tutorial(
        "Setup Guide",
        "How to set up PAYDAY 2 for Archipelago.",
        "English",
        "setup_en.md",
        "setup/en",
        ["QQtin"],
    )]


class Payday2World(World):
    """PAYDAY 2: unlock heists and difficulties, secure bags and finish heists to send checks."""

    game = GAME
    web = Payday2Web()
    settings: ClassVar[Payday2Settings]
    settings_key = "payday2_options"
    options_dataclass = Payday2Options
    options: Payday2Options
    item_name_to_id: ClassVar[dict[str, int]] = item_name_to_id
    location_name_to_id: ClassVar[dict[str, int]] = location_name_to_id
    item_name_groups = item_name_groups

    available_heists: list[Heist]
    starting_heists: list[Heist]
    location_infos: list[LocationInfo]

    def generate_early(self) -> None:
        owned = self.options.owned_dlc.owned()
        self.available_heists = [h for h in HEISTS if h.dlc is None or h.dlc in owned]

        max_diff = self.options.max_difficulty.value
        if self.options.goal_difficulty.value > max_diff:
            raise OptionError(f"{self.player_name}: goal_difficulty "
                              f"({self.options.goal_difficulty.current_key}) "
                              f"exceeds max_difficulty ({self.options.max_difficulty.current_key}).")
        if self.options.goal_heist_count.value > len(self.available_heists):
            raise OptionError(f"{self.player_name}: goal_heist_count "
                              f"({self.options.goal_heist_count.value}) exceeds the number of "
                              f"available heists ({len(self.available_heists)}).")

        count = min(self.options.starting_heists.value, len(self.available_heists))
        self.starting_heists = self.random.sample(self.available_heists, count)
        for heist in self.starting_heists:
            self.multiworld.push_precollected(self.create_item(heist_item_name(heist.name)))

        bag_checks = self.options.bag_checks.value
        self.location_infos = [
            info for heist in self.available_heists
            for info in locations_for(heist, max_diff, bag_checks)
        ]

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        crimenet = Region("Crime.net", self.player, self.multiworld)
        for info in self.location_infos:
            crimenet.locations.append(Payday2Location(self.player, info.name, info.id, crimenet))
        # Event locations (no ID): "heist cleared at goal difficulty", counted by the completion condition.
        for heist in self.available_heists:
            event = Payday2Location(self.player, cleared_event_name(heist), None, crimenet)
            event.place_locked_item(
                Payday2Item(HEIST_CLEARED, ItemClassification.progression, None, self.player))
            crimenet.locations.append(event)
        menu.connect(crimenet)
        self.multiworld.regions += [menu, crimenet]

    def create_item(self, name: str) -> Payday2Item:
        return Payday2Item(name, classification_of(name), self.item_name_to_id[name], self.player)

    def create_items(self) -> None:
        starting = {h.name for h in self.starting_heists}
        pool = [self.create_item(heist_item_name(h.name))
                for h in self.available_heists if h.name not in starting]
        pool += [self.create_item(PROGRESSIVE_DIFFICULTY)
                 for _ in range(self.options.max_difficulty.value)]

        filler_slots = len(self.location_infos) - len(pool)
        if filler_slots < 0:
            raise OptionError(f"{self.player_name}: not enough locations ({len(self.location_infos)}) "
                              f"for progression items ({len(pool)}). Enable more checks.")
        pool += [self.create_item(self.random_filler_or_trap()) for _ in range(filler_slots)]
        self.multiworld.itempool += pool

    def random_filler_or_trap(self) -> str:
        if self.random.randrange(100) < self.options.trap_percentage.value:
            return self.random.choice(TRAPS)
        if self.random.randrange(NEUTRAL_WEIGHT + BONUS_WEIGHT) < BONUS_WEIGHT:
            return self.random.choice(BONUSES)
        return self.random.choice(NEUTRAL_FILLERS)

    def get_filler_item_name(self) -> str:
        return self.random.choice(NEUTRAL_FILLERS)

    def set_rules(self) -> None:
        set_rules(self, self.location_infos)
        set_completion_condition(self)

    def fill_slot_data(self) -> dict[str, Any]:
        # Per heist: game IDs to recognise it, and the location IDs the mod must send.
        heists: dict[str, dict[str, Any]] = {
            h.name: {
                "job_ids": list(h.job_ids),
                "dlc": DLCS[h.dlc] if h.dlc else None,  # game DLC ID, None = base game
                "levels": [list(d.level_ids) for d in h.days],  # per day, all levels that can be played
                "difficulty_locations": [],  # location IDs, index = difficulty (Normal first)
                "bag_locations": {},  # level_id -> [[bags, location ID], ...], lowest threshold first
            }
            for h in self.available_heists
        }
        for info in self.location_infos:
            entry = heists[info.heist.name]
            if info.difficulty is not None:
                entry["difficulty_locations"].append(info.id)
            else:
                entry["bag_locations"].setdefault(info.level_id, []).append([info.bags, info.id])
        # Alternative levels of a day (night version...) share the bag checks of the day.
        for h in self.available_heists:
            bag_locations = heists[h.name]["bag_locations"]
            for day in h.days:
                if day.level_id in bag_locations:
                    for alt in day.alt_level_ids:
                        bag_locations[alt] = bag_locations[day.level_id]

        return {
            "difficulties": [diff_id for _, diff_id in DIFFICULTIES],
            "max_difficulty": self.options.max_difficulty.value,
            "goal_heist_count": self.options.goal_heist_count.value,
            "goal_difficulty": self.options.goal_difficulty.value,
            "bag_checks": self.options.bag_checks.value,
            "heists": heists,
        }
