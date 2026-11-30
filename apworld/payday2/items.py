from BaseClasses import Item, ItemClassification

from .heists import HEISTS

GAME = "PAYDAY 2"
BASE_ID = 0x5D2_0000

# ID layout (offsets from BASE_ID):
#   0..999      heist items (heist.index)
#   1000        Progressive Difficulty (1 item that increases difficulty by 1, stackable, 0 = normal, 1 = hard, ...)
#   1100..1199  neutral fillers
#   1200..1299  bonuses
#   1300..1399  traps
PROGRESSIVE_DIFFICULTY = "Progressive Difficulty"
# Event item (no ID, never sent over the network): one per heist cleared at goal difficulty.
HEIST_CLEARED = "Heist Cleared"

NEUTRAL_FILLERS = (
    "Spending Cash",
    "Offshore Cash",
    "XP Bundle",
    "Continental Coins",
    "Random Weapon Mod",
)

BONUSES = (
    "Keycard",
    "Body Bag",
    "Extra Pager",
    "Nimble Fingers",
    "Free Deployable",
    "Extra Down",
    "Throwing Arm",
)

TRAPS = (
    "Sweaty Hands Trap",
    "Dropped Bag Trap",
    "Lost Pager Trap",
    "Jammed Drill Trap",
    "Empty Magazine Trap",
    "Flashbang Trap",
)


class Payday2Item(Item):
    game = GAME


def heist_item_name(heist_name: str) -> str:
    return f"Heist: {heist_name}"


item_name_to_id: dict[str, int] = {heist_item_name(h.name): BASE_ID + h.index for h in HEISTS}

# Setting up the item ID ranges and names.
item_name_to_id[PROGRESSIVE_DIFFICULTY] = BASE_ID + 1000
item_name_to_id.update({name: BASE_ID + 1100 + i for i, name in enumerate(NEUTRAL_FILLERS)})
item_name_to_id.update({name: BASE_ID + 1200 + i for i, name in enumerate(BONUSES)})
item_name_to_id.update({name: BASE_ID + 1300 + i for i, name in enumerate(TRAPS)})

item_name_groups: dict[str, set[str]] = {
    "Heists": {heist_item_name(h.name) for h in HEISTS},
    "Bonuses": set(BONUSES),
    "Traps": set(TRAPS),
}

# Classify items whether they are useful, progression, filler, or trap.
def classification_of(name: str) -> ItemClassification:
    if name == PROGRESSIVE_DIFFICULTY or name in item_name_groups["Heists"]:
        return ItemClassification.progression
    if name in BONUSES:
        return ItemClassification.useful
    if name in TRAPS:
        return ItemClassification.trap
    return ItemClassification.filler
