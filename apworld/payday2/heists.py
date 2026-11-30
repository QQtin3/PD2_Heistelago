"""
Static heist table.
`index` values are used to derive item and location IDs: they must stay stable
once released. Never reuse or renumber an index, only append new ones.
"""
from dataclasses import dataclass

# (display name, internal difficulty id), in increasing order.
DIFFICULTIES: tuple[tuple[str, str], ...] = (
	("Normal", "normal"),
	("Hard", "hard"),
	("Very Hard", "overkill"),
	("Overkill", "overkill_145"),
	("Mayhem", "easy_wish"),
	("Death Wish", "overkill_290"),
	("Death Sentence", "sm_wish"),
)


@dataclass(frozen=True)
class Day:
	level_id: str
	# Exactly 3 values (to allow up to 3 bag checks within a heist), or empty if the day has no bag checks.
	bag_thresholds: tuple[int, ...] = ()


@dataclass(frozen=True)
class Heist:
	index: int
	name: str
	job_ids: tuple[str, ...]  # all contract variants mapping to this heist (no _prof)
	dlc: str | None  # None = base game
	days: tuple[Day, ...]

	@property
	def multi_day(self) -> bool:
		return len(self.days) > 1


# TODO: complete list. Bag thresholds below are placeholders to verify in game.
HEISTS: tuple[Heist, ...] = (
	Heist(0, "Jewelry Store", ("jewelry_store",), None,
	      (Day("jewelry_store", (2, 4, 6)),)),
	Heist(1, "Bank Heist", ("branchbank_cash", "branchbank_deposit", "branchbank_gold"), None,
	      (Day("branchbank", (2, 4, 8)),)),
	Heist(2, "Four Stores", ("four_stores",), None,
	      (Day("four_stores"),)),
	Heist(3, "Mallcrasher", ("mallcrasher",), None,
	      (Day("mallcrasher"),)),
	Heist(4, "Nightclub", ("nightclub",), None,
	      (Day("nightclub", (2, 4, 6)),)),
	Heist(5, "Rats", ("alex",), None,
	      (Day("alex_1", (3, 6, 10)), Day("alex_2"), Day("alex_3"))),
	Heist(6, "Firestarter", ("firestarter",), None,
	      (Day("firestarter_1", (2, 4, 6)), Day("firestarter_2"), Day("firestarter_3", (2, 4, 8)))),
	Heist(7, "Watchdogs", ("watchdogs",), None,
	      (Day("watchdogs_1", (2, 4, 6)), Day("watchdogs_2", (2, 4, 8)))),
	Heist(8, "The Big Bank", ("big",), "The Big Bank",
	      (Day("big", (2, 4, 8)),)),
)

# Keeping track of DLCs to enable/disable them.
DLC_NAMES: frozenset[str] = frozenset(h.dlc for h in HEISTS if h.dlc is not None)
