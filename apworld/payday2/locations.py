from dataclasses import dataclass

from BaseClasses import Location

from .heists import DIFFICULTIES, HEISTS, Day, Heist
from .items import BASE_ID, GAME

# Location ID layout: BASE_ID + heist.index * 100 + offset
#   offset 0..6               difficulty checks (index in DIFFICULTIES)
#   offset 10 + day*10 + t    bag threshold t (0..2) of day `day`


class Payday2Location(Location):
    game = GAME


@dataclass(frozen=True)
class LocationInfo:
    name: str
    id: int
    heist: Heist
    difficulty: int | None = None  # set for difficulty checks
    level_id: str | None = None  # set for bag checks
    bags: int | None = None  # set for bag checks


def day_label(heist: Heist, day_index: int) -> str:
    return f"{heist.name} - Day {day_index + 1}" if heist.multi_day else heist.name


def bag_location_name(heist: Heist, day_index: int, bags: int) -> str:
    return f"{day_label(heist, day_index)} - {bags} Bags"


def cleared_event_name(heist: Heist) -> str:
    return f"{heist.name} - Cleared"


def difficulty_location_name(heist: Heist, difficulty: int) -> str:
    return f"{heist.name} - {DIFFICULTIES[difficulty][0]}"


def selected_thresholds(day: Day, bag_checks: int) -> tuple[tuple[int, int], ...]:
    """Return (threshold_slot, bags) pairs kept for the given bag_checks option value."""
    if not day.bag_thresholds or bag_checks == 0:
        return ()
    # Slots are the bag thresholds picked depending on the bag_checks option value, if 3 means we check all thresholds,
    # otherwise only 0 and 2 suppressing the middle value.
    if bag_checks == 3:
        slots = (0, 1, 2)
    else:
        slots = (0, 2)
    return tuple((slot, day.bag_thresholds[slot]) for slot in slots)


def all_locations() -> list[LocationInfo]:
    result = []
    for heist in HEISTS:
        base = BASE_ID + heist.index * 100
        for diff in range(len(DIFFICULTIES)):
            result.append(LocationInfo(difficulty_location_name(heist, diff), base + diff, heist, difficulty=diff))
        for day_index, day in enumerate(heist.days):
            for slot, bags in selected_thresholds(day, 3):
                result.append(LocationInfo(bag_location_name(heist, day_index, bags),
                                           base + 10 + day_index * 10 + slot, heist,
                                           level_id=day.level_id, bags=bags))
    return result


ALL_LOCATIONS: list[LocationInfo] = all_locations()
location_name_to_id: dict[str, int] = {loc.name: loc.id for loc in ALL_LOCATIONS}


def locations_for(heist: Heist, max_difficulty: int, bag_checks: int) -> list[LocationInfo]:
    """Locations actually created for a heist under the given options."""
    kept_bag_ids = {
        BASE_ID + heist.index * 100 + 10 + day_index * 10 + slot
        for day_index, day in enumerate(heist.days)
        for slot, _ in selected_thresholds(day, bag_checks)
    }
    return [
        loc for loc in ALL_LOCATIONS
        if loc.heist is heist and (
            (loc.difficulty is not None and loc.difficulty <= max_difficulty)
            or loc.id in kept_bag_ids
        )
    ]
