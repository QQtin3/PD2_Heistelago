import math
from typing import TYPE_CHECKING

from BaseClasses import CollectionState

from .items import PROGRESSIVE_DIFFICULTY, heist_item_name
from .locations import LocationInfo

if TYPE_CHECKING:
    from . import Payday2World


def can_play(state: CollectionState, player: int, heist_name: str, difficulty: int = 0) -> bool:
    """Heist X at difficulty N (0 = Normal) needs the heist item + N Progressive Difficulty."""
    return state.has(heist_item_name(heist_name), player) and state.has(PROGRESSIVE_DIFFICULTY, player, difficulty)


def set_rules(world: "Payday2World", infos: list[LocationInfo]) -> None:
    player = world.player
    for info in infos:
        location = world.get_location(info.name)
        difficulty = info.difficulty or 0   # by default, info.difficulty is None

        # The access rule is a lambda that returns True if the player can play the heist at the given difficulty.
        location.access_rule = (
            lambda state, h=info.heist.name, d=difficulty: can_play(state, player, h, d)
        )


# Share of the available heists the goal needs in logic (rounded up).
GOAL_HEIST_SHARE = 0.5


def goal_heist_count(world: "Payday2World") -> int:
    return max(1, math.ceil(len(world.available_heists) * GOAL_HEIST_SHARE))


def set_completion_condition(world: "Payday2World") -> None:
    """Goal: reach infamy rank goal_infamy (checked by the mod).
    The rank depends on XP, which grows with difficulty and the heists you can play, so in logic the
    goal needs every Progressive Difficulty and GOAL_HEIST_SHARE of the heists."""
    player = world.player
    difficulties = world.options.max_difficulty.value
    heists = [heist_item_name(h.name) for h in world.available_heists]
    needed = goal_heist_count(world)
    world.multiworld.completion_condition[player] = (
        lambda state: state.has(PROGRESSIVE_DIFFICULTY, player, difficulties)
        and state.has_from_list_unique(heists, player, needed)
    )
