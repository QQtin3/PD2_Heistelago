# PAYDAY 2 Heistelago

An [Archipelago](https://archipelago.gg) randomizer for **PAYDAY 2**.

Heists and difficulties are locked behind items found across the multiworld. Securing bags and
completing heists send checks. Your goal is to reach a chosen **infamy rank**. Vanilla gameplay is
untouched: no global timer, no reworked mechanics, just a different road through Crime.net.

> Solo only for now (offline Crime.net). Multiplayer may come later.

## How it works

The project has three parts:

| Part | Where | Role |
|---|---|---|
| **BLT mod** (Lua, SuperBLT) | `mod/` | Locks heists and difficulties, detects checks, applies received items in game |
| **APWorld** (Python) | `pd2_heistelago/` | Items, locations, logic and YAML options for Archipelago |
| **Client** (Python, inside the APWorld) | `pd2_heistelago/client.py` | Connects to the Archipelago server and talks to the game |

PAYDAY 2's Lua can't open a network connection, so the client and the mod exchange JSON files in
`PAYDAY 2/mods/saves`, about once per second. Items arrive and checks leave while you play, with no
restart needed.

### Locations (checks)

- **Difficulty checks:** one per heist and difficulty, from Normal up to your `max_difficulty`.
  They are cumulative: winning on Overkill also sends Normal, Hard and Very Hard. A multi-day heist
  counts when its last day is won.
- **Bag checks:** 2 or 3 bag thresholds per heist day, reached within a single run (e.g.
  "Rats - Day 1 - 6 Bags"). A check is sent the moment the threshold is reached; failing the heist
  afterwards doesn't take it back.

### Items

- **Heists:** one item per heist (`Heist: Bank Heist`...). A heist stays locked until you receive it.
- **Progressive Difficulty:** each one unlocks the next difficulty (Normal → Hard → ... → Death Sentence).
- **Fillers:** Spending Cash, Offshore Cash, XP Bundle (one level's worth of XP), Random Weapon Mod.
  Applied in the main menu, then the game saves.
- **Bonuses** (applied right away during a heist, or when you spawn in your next one): Keycard, Body Bag, Extra Pager,
  Nimble Fingers (faster interactions), Free Deployable, Extra Down, Throwing Arm (bags thrown further).
- **Traps** (applied during a heist, with a different effect in stealth and loud): Sweaty Hands
  (slower interactions), Dropped Bag, Lost Pager (one pager less / an assault right now),
  Jammed Drill, Empty Magazine, Flashbang, Smoke.

All Archipelago messages (items received, checks sent, traps...) show in the in-game chat as
"Archipelago". Messages received in menus are posted at the start of your next heist.

### Goal

Reach the infamy rank set by `goal_infamy` (default **5**). Each rank needs level 100, then going
infamous, which costs **20M** offshore instead of 200M. To keep a run around **20-25 hours**, heist XP is multiplied by `xp_multiplier`
(default **×10**). In logic, the goal needs every Progressive Difficulty and half of the
available heists.

### What the mod changes in the game

- **A separate profile.** While the mod is enabled, progress is saved to `save097.sav` instead of
  your usual `save098.sav`. Your normal profile is never touched and comes back when you disable
  the mod. Settings (controls, video, audio) are shared.
- **Heist access.** Locked heists are hidden from Crime.net and greyed out in the Contract Broker,
  and you can only pick unlocked difficulties. Level and infamy requirements on contracts and
  difficulties are removed.
- **Menu cleanup.** Online and unrelated entries are removed: Crime.net (online), Career, Social
  hub, FBI Files, Community, the DLC store button, the news feed and the new heists banner, and the
  Tutorials, Side Jobs, Lost Tapes and Contact Database buttons of the offline Crime.net.
- **Status screen.** *Mod Options > Archipelago > Show status* shows the profile in use, your goal
  progress, unlocked difficulty and heists, and waiting items.

## Requirements

- **PAYDAY 2** on PC (Steam).
- **[SuperBLT](https://superblt.znix.xyz)** installed in PAYDAY 2.
- **[Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases)** 0.6.6 or newer
  (tested with 0.6.8).

## Installation

1. **Install SuperBLT** in your PAYDAY 2 folder, if you don't have it yet.
2. **Install the mod.** Copy the `mod` folder into `PAYDAY 2/mods/` and rename it `Heistelago`,
   so you get `PAYDAY 2/mods/Heistelago/mod.txt`.
3. **Install the APWorld.** Put `pd2_heistelago.apworld` in the `custom_worlds` folder of your
   Archipelago install.
   To build it from source, zip the `pd2_heistelago` folder (the folder itself must be at
   the root of the archive) and rename the `.zip` to `.apworld`.
4. **Point the client to the game.** The client looks for `mods/saves` in the default Steam path
   (`C:/Program Files (x86)/Steam/steamapps/common/PAYDAY 2/mods/saves`). If PAYDAY 2 is installed
   elsewhere, set `payday2_options` > `save_folder` in Archipelago's `host.yaml`.
5. **Back up your save (recommended).** The mod never writes to your normal profile, but a copy of
   `save098.sav` (in `Steam/userdata/<your id>/218620/remote/`) doesn't hurt.

## Playing

1. **Find your DLC.** Start PAYDAY 2 once with the mod, then open **PAYDAY2 Heistelago Client**
   from the Archipelago Launcher and type `/dlc`. It prints the `owned_dlc` line for your YAML.
2. **Create your YAML.** Open the **Options Creator** from the Archipelago Launcher, pick
   **PAYDAY2 Heistelago**, set your options, and add your DLC to **Owned DLC** (or **All DLC**).
   Export the YAML into Archipelago's `Players` folder.
3. **Generate and host** the multiworld as usual (Launcher > Generate, then Host).
4. **Connect.** Open **PAYDAY2 Heistelago Client**, connect to the server, then start PAYDAY 2
   and go to Crime.net Offline. Keep the client open while you play.

More details: [`setup_en.md`](pd2_heistelago/docs/setup_en.md).

### Options

| Option | Default | Description |
|---|---|---|
| `owned_dlc` | none | DLC you own. Heists from other DLC are left out. "All DLC" selects everything. |
| `starting_heists` | 8 | Heists unlocked at the start (1-15), heists with bag checks first. |
| `max_difficulty` | Overkill | Highest difficulty that gives checks; also the number of Progressive Difficulty items. |
| `goal_infamy` | 5 | Infamy rank to reach to win (1-25). |
| `xp_multiplier` | 10 | Multiplies heist XP (1-50). |
| `bag_checks` | three_thresholds | Bag checks per heist day: off, two or three thresholds. |
| `trap_percentage` | 10 | Share of filler items replaced by traps (0-100). |

The standard Archipelago options (`local_items`, `early_items`, `start_inventory`...) also work.

## Known limitations

- **Solo only.** Online Crime.net is removed from the menus.
- **Bag thresholds are estimates for now** and still need to be checked heist by heist.
- Heist names, DLC groupings and bag thresholds live in
  [`heists.py`](pd2_heistelago/heists.py). Corrections are welcome.

## Contact

- **Bugs, ideas, questions:** open an issue on
  [GitHub](https://github.com/QQtin3/PD2_Heistelago/issues).
- **Sensitive information** (security issues, anything private): email
  [dev@qqtinworks.fr](mailto:dev@qqtinworks.fr).

## License

This project is released under the [MIT License](LICENSE).

PAYDAY 2 is a trademark of Starbreeze. This project is a fan-made mod and isn't affiliated with or
endorsed by Starbreeze or the Archipelago project.
