"""
Static heist table.
`index` values are used to derive item and location IDs: they must stay stable
once released. Never reuse or renumber an index, only append new ones.

- Contract variants of the same heist (wrapper, day/night, `_prof`) are one heist: all their
  job_ids are listed. Pro Jobs no longer exist in the game: some heists are only listed under
  their `_prof` ID (Ukrainian Job, Big Oil...), these are normal contracts.
- Excluded: safehouse (chill, chill_combat), Crime Spree, Skirmish, tutorials.
- Event heists (Lab Rats, Prison Nightmare, Safehouse Nightmare, Cursed Kill Room) are included.

Bag thresholds are ROUGH ESTIMATES.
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

# DLC display name (YAML `owned_dlc`) -> game DLC ID (managers.dlc:is_dlc_unlocked).
DLCS: dict[str, str] = {
	"Armored Transport": "armored_transport",
	"The Big Bank": "big_bank",
	"Hotline Miami": "hl_miami",
	"PAYDAY 2 Steam Group": "pd2_clan",  # free, joining the Steam group unlocks it
	"The Diamond Heist": "hope_diamond",
	"The Bomb Heists": "the_bomb",
	"The Alesso Heist": "arena",
	"Golden Grin Casino": "kenaz",
	"The Point Break Heists": "berry",
	"Goat Simulator Heist": "peta",
	"Counterfeit & Undercover": "pal",
	"Boiling Point & Murky Station": "mad",
	"The Biker Heist": "born",
	"Scarface Heist": "friend",
	"John Wick Heists": "spa",
	"Reservoir Dogs Heist": "rvd",
	"Border Crossing Heist": "mex",
	"San Martin Bank Heist": "bex",
	"Breakfast in Tijuana Heist": "pex",
	"Buluc's Mansion Heist": "fex",
	"Dragon Heist": "chas",
	"The Ukrainian Prisoner Heist": "sand",
	"Black Cat Heist": "chca",
	"Mountain Master Heist": "pent",
	"Midland Ranch Heist": "ranc",
	"Lost in Transit Heist": "trai",
	"Hostile Takeover Heist": "corp",
	"Crude Awakening Heist": "deep",
	"Under the Hammer Heist": "auc",
}


@dataclass(frozen=True)
class Day:
	level_id: str
	# Exactly 3 values (to allow up to 3 bag checks within a heist), or empty if the day has no bag checks.
	bag_thresholds: tuple[int, ...] = ()
	# Other levels that can be played as this day (night version, alternative route...).
	# They share the bag checks of level_id.
	alt_level_ids: tuple[str, ...] = ()

	@property
	def level_ids(self) -> tuple[str, ...]:
		return (self.level_id,) + self.alt_level_ids


@dataclass(frozen=True)
class Heist:
	index: int
	name: str
	job_ids: tuple[str, ...]  # all contract variants mapping to this heist
	dlc: str | None  # key of DLCS, None = base game
	days: tuple[Day, ...]

	@property
	def multi_day(self) -> bool:
		return len(self.days) > 1


# Bag threshold presets.
FEW = (1, 2, 3)
SOME = (2, 4, 6)
MANY = (2, 4, 8)
ENDLESS = (3, 6, 10)  # infinite or RNG loot (meth cooking, presents...)

HEISTS: tuple[Heist, ...] = (
	# --- Kept from the first table (indexes 0..8) ---
	Heist(0, "Jewelry Store", ("jewelry_store",), None,
	      (Day("jewelry_store", SOME),)),
	Heist(1, "Bank Heist", ("branchbank_cash", "branchbank_deposit", "branchbank_gold_prof", "branchbank_prof"), None,
	      (Day("branchbank", MANY),)),
	Heist(2, "Four Stores", ("four_stores",), None,
	      (Day("four_stores"),)),
	Heist(3, "Mallcrasher", ("mallcrasher",), None,
	      (Day("mallcrasher"),)),
	Heist(4, "Nightclub", ("nightclub",), None,
	      (Day("nightclub", (1, 2, 4)),)),
	Heist(5, "Rats", ("alex",), None,
	      (Day("alex_1", (3, 5, 7)), Day("alex_2"), Day("alex_3"))),
	Heist(6, "Firestarter", ("firestarter",), None,
	      (Day("firestarter_1", SOME), Day("firestarter_2"), Day("firestarter_3", MANY))),
	Heist(7, "Watchdogs", ("watchdogs_wrapper", "watchdogs", "watchdogs_night"), None,
	      (Day("watchdogs_1", SOME, ("watchdogs_1_night",)), Day("watchdogs_2", MANY, ("watchdogs_2_day",)))),
	Heist(8, "The Big Bank", ("big",), "The Big Bank",
	      (Day("big", MANY),)),

	# --- Base game and free heists ---
	Heist(9, "Ukrainian Job", ("ukrainian_job_prof",), None,
	      (Day("ukrainian_job"),)),
	Heist(10, "Framing Frame", ("framing_frame",), None,
	      (Day("framing_frame_1", SOME), Day("framing_frame_2"), Day("framing_frame_3", MANY))),
	Heist(11, "Big Oil", ("welcome_to_the_jungle_wrapper_prof", "welcome_to_the_jungle_prof",
	                      "welcome_to_the_jungle_night_prof"), None,
	      (Day("welcome_to_the_jungle_1", FEW, ("welcome_to_the_jungle_1_night",)), Day("welcome_to_the_jungle_2"))),
	Heist(12, "Diamond Store", ("family",), None,
	      (Day("family", MANY),)),
	Heist(13, "Election Day", ("election_day",), None,
	      (Day("election_day_1"),
	       Day("election_day_2", SOME, ("election_day_3", "election_day_3_skip1", "election_day_3_skip2")))),
	Heist(14, "Shadow Raid", ("kosugi",), None,
	      (Day("kosugi", (4, 8, 12)),)),
	Heist(15, "Hoxton Revenge", ("hox_3",), None,
	      (Day("hox_3", SOME),)),  # evidence bags
	Heist(16, "White Xmas", ("pines",), None,
	      (Day("pines", ENDLESS),)),
	Heist(17, "Car Shop", ("cage",), None,
	      (Day("cage"),)),
	Heist(18, "Cook Off", ("rat",), None,
	      (Day("rat", ENDLESS),)),
	Heist(19, "Meltdown", ("shoutout_raid",), None,
	      (Day("shoutout_raid", (1, 3, 5)),)),
	Heist(20, "Aftershock", ("jolly",), None,
	      (Day("jolly", SOME),)),
	Heist(21, "First World Bank", ("red2",), None,
	      (Day("red2", MANY),)),
	Heist(22, "Slaughterhouse", ("dinner",), None,
	      (Day("dinner", MANY),)),
	Heist(23, "Santa's Workshop", ("cane",), None,
	      (Day("cane", ENDLESS),)),
	Heist(24, "Panic Room", ("flat",), None,
	      (Day("flat", SOME),)),
	Heist(25, "Stealing Xmas", ("moon",), None,
	      (Day("moon", SOME),)),
	Heist(26, "Heat Street", ("run",), None,
	      (Day("run"),)),
	Heist(27, "Green Bridge", ("glace",), None,
	      (Day("glace"),)),
	Heist(28, "Diamond Heist", ("dah",), None,
	      (Day("dah", SOME),)),
	Heist(29, "Alaskan Deal", ("wwh",), None,
	      (Day("wwh"),)),
	Heist(30, "Brooklyn Bank", ("brb",), None,
	      (Day("brb", MANY),)),
	Heist(31, "Breakin' Feds", ("tag",), None,
	      (Day("tag"),)),
	Heist(32, "Henry's Rock", ("des",), None,
	      (Day("des", SOME),)),
	Heist(33, "No Mercy", ("nmh",), None,
	      (Day("nmh"),)),
	Heist(34, "Shacklethorne Auction", ("sah",), None,
	      (Day("sah", SOME),)),
	Heist(35, "The White House", ("vit",), None,
	      (Day("vit"),)),
	Heist(36, "Hell's Island", ("bph",), None,
	      (Day("bph"),)),

	# --- Event heists ---
	Heist(37, "Lab Rats", ("nail",), None,
	      (Day("nail", ENDLESS),)),
	Heist(38, "Prison Nightmare", ("help",), None,
	      (Day("help", SOME),)),
	Heist(39, "Safehouse Nightmare", ("haunted",), None,
	      (Day("haunted"),)),
	Heist(40, "Cursed Kill Room", ("hvh",), None,
	      (Day("hvh"),)),

	# --- DLC heists ---
	Heist(41, "Transport: Harbor", ("arm_fac",), "Armored Transport",
	      (Day("arm_fac", SOME),)),
	Heist(42, "Transport: Park", ("arm_par",), "Armored Transport",
	      (Day("arm_par", SOME),)),
	Heist(43, "Transport: Downtown", ("arm_hcm",), "Armored Transport",
	      (Day("arm_hcm", SOME),)),
	Heist(44, "Transport: Underpass", ("arm_und",), "Armored Transport",
	      (Day("arm_und", SOME),)),
	Heist(45, "Transport: Crossroads", ("arm_cro",), "Armored Transport",
	      (Day("arm_cro", SOME),)),
	Heist(46, "Transport: Train Heist", ("arm_for",), "Armored Transport",
	      (Day("arm_for", SOME),)),
	Heist(47, "Hotline Miami", ("mia",), "Hotline Miami",
	      (Day("mia_1", SOME), Day("mia_2", SOME))),
	Heist(48, "Art Gallery", ("gallery",), "PAYDAY 2 Steam Group",
	      (Day("gallery", SOME),)),
	Heist(49, "Hoxton Breakout", ("hox",), "PAYDAY 2 Steam Group",
	      (Day("hox_1"), Day("hox_2"))),
	Heist(50, "The Diamond", ("mus",), "The Diamond Heist",
	      (Day("mus", SOME),)),
	Heist(51, "The Bomb: Dockyard", ("crojob1",), "The Bomb Heists",
	      (Day("crojob2", SOME),)),
	Heist(52, "The Bomb: Forest", ("crojob_wrapper", "crojob2", "crojob2_night"), "The Bomb Heists",
	      (Day("crojob3", (1, 3, 5), ("crojob3_night",)),)),
	Heist(53, "The Alesso Heist", ("arena",), "The Alesso Heist",
	      (Day("arena", SOME),)),
	Heist(54, "Golden Grin Casino", ("kenaz",), "Golden Grin Casino",
	      (Day("kenaz", MANY),)),
	Heist(55, "Beneath the Mountain", ("pbr",), "The Point Break Heists",
	      (Day("pbr", SOME),)),
	Heist(56, "Birth of Sky", ("pbr2",), "The Point Break Heists",
	      (Day("pbr2", SOME),)),
	Heist(57, "Goat Simulator", ("peta",), "Goat Simulator Heist",
	      (Day("peta", SOME), Day("peta2", SOME))),
	Heist(58, "Counterfeit", ("pal",), "Counterfeit & Undercover",
	      (Day("pal", (3, 6, 12)),)),
	Heist(59, "Undercover", ("man",), "Counterfeit & Undercover",
	      (Day("man"),)),
	Heist(60, "Boiling Point", ("mad",), "Boiling Point & Murky Station",
	      (Day("mad", FEW),)),
	Heist(61, "Murky Station", ("dark",), "Boiling Point & Murky Station",
	      (Day("dark", SOME),)),
	Heist(62, "The Biker Heist", ("born",), "The Biker Heist",
	      (Day("born", SOME), Day("chew"))),
	Heist(63, "Scarface Mansion", ("friend",), "Scarface Heist",
	      (Day("friend", MANY),)),
	Heist(64, "Brooklyn 10-10", ("spa",), "John Wick Heists",
	      (Day("spa"),)),
	Heist(65, "The Yacht Heist", ("fish",), "John Wick Heists",
	      (Day("fish", SOME),)),
	Heist(66, "Reservoir Dogs", ("rvd",), "Reservoir Dogs Heist",
	      (Day("rvd1"), Day("rvd2", SOME))),
	Heist(67, "Border Crossing", ("mex",), "Border Crossing Heist",
	      (Day("mex", SOME),)),
	Heist(68, "Border Crystals", ("mex_cooking",), "Border Crossing Heist",
	      (Day("mex_cooking", ENDLESS),)),
	Heist(69, "San Martin Bank", ("bex",), "San Martin Bank Heist",
	      (Day("bex", MANY),)),
	Heist(70, "Breakfast in Tijuana", ("pex",), "Breakfast in Tijuana Heist",
	      (Day("pex", SOME),)),
	Heist(71, "Buluc's Mansion", ("fex",), "Buluc's Mansion Heist",
	      (Day("fex", (4, 8, 12)),)),
	Heist(72, "Dragon Heist", ("chas",), "Dragon Heist",
	      (Day("chas", MANY),)),
	Heist(73, "The Ukrainian Prisoner", ("sand",), "The Ukrainian Prisoner Heist",
	      (Day("sand", MANY),)),
	Heist(74, "Black Cat", ("chca",), "Black Cat Heist",
	      (Day("chca", SOME),)),
	Heist(75, "Mountain Master", ("pent",), "Mountain Master Heist",
	      (Day("pent", (2, 3, 4)),)),
	Heist(76, "Midland Ranch", ("ranc",), "Midland Ranch Heist",
	      (Day("ranc", SOME),)),
	Heist(77, "Lost in Transit", ("trai",), "Lost in Transit Heist",
	      (Day("trai", SOME),)),
	Heist(78, "Hostile Takeover", ("corp",), "Hostile Takeover Heist",
	      (Day("corp", SOME),)),
	Heist(79, "Crude Awakening", ("deep",), "Crude Awakening Heist",
	      (Day("deep"),)),  # no loot
	Heist(80, "Under the Hammer", ("auc",), "Under the Hammer Heist",
	      (Day("auc", FEW),)),
)

# Keeping track of DLCs to enable/disable them.
DLC_NAMES: frozenset[str] = frozenset(DLCS)

assert all(h.dlc is None or h.dlc in DLCS for h in HEISTS), "unknown DLC in HEISTS"
assert len({h.index for h in HEISTS}) == len(HEISTS), "duplicate heist index"
assert len({h.name for h in HEISTS}) == len(HEISTS), "duplicate heist name"
