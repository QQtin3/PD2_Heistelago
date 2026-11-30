from typing import TYPE_CHECKING

from BaseClasses import CollectionState

from .items import HEIST_CLEARED, PROGRESSIVE_DIFFICULTY, heist_item_name
from .locations import LocationInfo, cleared_event_name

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


def set_completion_condition(world: "Payday2World") -> None:
    """Goal: clear goal_heist_count distinct heists at goal_difficulty or higher."""
    player = world.player
    goal_count = world.options.goal_heist_count.value
    goal_difficulty = world.options.goal_difficulty.value
    for heist in world.available_heists:
        world.get_location(cleared_event_name(heist)).access_rule = (
            lambda state, h=heist.name: can_play(state, player, h, goal_difficulty)
        )
    world.multiworld.completion_condition[player] = (
        lambda state: state.has(HEIST_CLEARED, player, goal_count)
    )
