from dataclasses import dataclass

from Options import Choice, OptionSet, PerGameCommonOptions, Range

from .heists import DLC_NAMES

ALL_DLC = "All DLC"


class OwnedDLC(OptionSet):
    """DLCs you own. Heists from DLCs not listed here get no locations.
    "All DLC" selects every DLC. The client command /dlc prints the list PAYDAY 2 detected."""
    display_name = "Owned DLC"
    valid_keys = [ALL_DLC] + sorted(DLC_NAMES)
    default = frozenset()

    def owned(self) -> frozenset[str]:
        """Owned DLC names, with "All DLC" expanded."""
        return DLC_NAMES if ALL_DLC in self.value else frozenset(self.value)


class StartingHeists(Range):
    """Number of heists unlocked at the start."""
    display_name = "Starting Heists"
    range_start = 1
    range_end = 10
    default = 5


class Difficulty(Choice):
    option_normal = 0
    option_hard = 1
    option_very_hard = 2
    option_overkill = 3
    option_mayhem = 4
    option_death_wish = 5
    option_death_sentence = 6


class MaxDifficulty(Difficulty):
    """Highest difficulty that gives checks. Also sets the number of Progressive Difficulty items."""
    display_name = "Max Difficulty"
    default = Difficulty.option_overkill


class GoalHeistCount(Range):
    """Number of distinct heists to complete (at Goal Difficulty or higher) to win."""
    display_name = "Goal Heist Count"
    range_start = 1
    range_end = 100
    default = 5


class GoalDifficulty(Difficulty):
    """Minimum difficulty for a heist completion to count towards the goal. Must not exceed Max Difficulty."""
    display_name = "Goal Difficulty"
    default = Difficulty.option_overkill


class BagChecks(Choice):
    """Checks for secured bags, per day, counted within a single run."""
    display_name = "Bag Checks"
    option_off = 0
    option_two_thresholds = 2
    option_three_thresholds = 3
    default = 3


class TrapPercentage(Range):
    """Percentage of filler items replaced by traps."""
    display_name = "Trap Percentage"
    range_start = 0
    range_end = 100
    default = 10


@dataclass
class Payday2Options(PerGameCommonOptions):
    owned_dlc: OwnedDLC
    starting_heists: StartingHeists
    max_difficulty: MaxDifficulty
    goal_heist_count: GoalHeistCount
    goal_difficulty: GoalDifficulty
    bag_checks: BagChecks
    trap_percentage: TrapPercentage
