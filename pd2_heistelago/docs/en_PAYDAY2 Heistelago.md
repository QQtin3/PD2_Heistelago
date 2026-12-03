# PAYDAY2 Heistelago

## What does randomization do to this game?

Heists and difficulties are locked behind items. You start with a few heists on Normal; every
other heist is unlocked by its own item (`Heist: Bank Heist`...), and each Progressive Difficulty
unlocks the next difficulty, up to Death Sentence. Locked heists are hidden from Crime.net and
greyed out in the Contract Broker, and only unlocked difficulties can be picked.

Other items are fillers (spending cash, offshore cash, XP, weapon mods), bonuses for your current or next
heist (keycard, body bag, extra pager, faster interactions, extra deployable, extra down, bags
thrown further) and traps (slower interactions, dropped bag, lost pager or an instant assault,
jammed drill, empty magazine, flashbang, smoke).

## What is considered a location check?

- **Completing a heist** on a difficulty. Checks are cumulative: winning on Overkill also sends
  Normal, Hard and Very Hard. A multi-day heist counts when its last day is won.
- **Securing bags:** 2 or 3 bag thresholds per heist day, reached within a single run.

## What is the goal?

Reach a configurable **infamy rank** (default 5). Heist XP is multiplied by a configurable XP
multiplier (default ×10) so a run takes roughly 20-25 hours.

## Which heists are included?

Every heist of the offline Crime.net and Contract Broker, including event heists, for the DLC you
list in `owned_dlc`. Crime Spree, Skirmish, the safehouse and the tutorials are not included.

## Anything else?

- Solo only (offline Crime.net).
- While the mod is enabled, PAYDAY 2 uses a separate profile (`save097.sav`): your normal profile
  is never touched.
