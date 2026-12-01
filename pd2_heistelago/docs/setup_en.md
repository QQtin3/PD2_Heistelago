# PAYDAY2 Heistelago Setup Guide

## Requirements

- PAYDAY 2 on PC (Steam).
- [SuperBLT](https://superblt.znix.xyz) installed in PAYDAY 2.
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.6 or newer.
- The Heistelago BLT mod and `pd2_heistelago.apworld`, from the
  [project page](https://github.com/QQtin3/PD2_Heistelago).

## Installation

1. **Install the mod.** Copy the mod folder into `PAYDAY 2/mods/` as `Heistelago`, so you get
   `PAYDAY 2/mods/Heistelago/mod.txt`.
2. **Install the APWorld.** Put `pd2_heistelago.apworld` in the `custom_worlds` folder of your
   Archipelago install. The **PAYDAY2 Heistelago Client** then appears in the Archipelago Launcher.
3. **Point the client to the game.** The client and the mod exchange files in
   `PAYDAY 2/mods/saves`. The default is the standard Steam path; if PAYDAY 2 is installed
   elsewhere, set `payday2_options` > `save_folder` in Archipelago's `host.yaml`. In the client,
   `/folder` shows the folder in use.

While the mod is enabled, PAYDAY 2 uses a separate profile (`save097.sav`): your normal profile
(`save098.sav`) is never touched and comes back when you disable the mod. Backing it up first
doesn't hurt (`Steam/userdata/<your id>/218620/remote/`).

## Generating your YAML

You don't need to edit the YAML by hand: the Archipelago Launcher has an **Options Creator**.

1. **Find your DLC (optional).** Start PAYDAY 2 once with the Heistelago mod, then open
   **PAYDAY2 Heistelago Client** from the Archipelago Launcher and type `/dlc`. No need to connect
   to a server. It prints the `owned_dlc` line matching the DLC PAYDAY 2 says you own.
2. **Open the Options Creator** from the Archipelago Launcher and pick **PAYDAY2 Heistelago**.
3. **Set your options.** In **Owned DLC**, add the DLC listed by `/dlc`, or just **All DLC** if
   you own everything. Heists from DLC you don't own are left out of the seed.
4. **Export the YAML** and put it in the `Players` folder of your Archipelago install, then
   generate as usual.

If your seed ends up with heists from DLC you don't own, the client warns you when you connect,
and the mod warns you in the chat. Fix `owned_dlc` and generate again: those heists can't be
played.

## Playing

1. Generate and host the multiworld as usual (Archipelago Launcher > Generate, then Host).
2. Open **PAYDAY2 Heistelago Client** from the Archipelago Launcher and connect to the server.
3. Start PAYDAY 2 and go to **Crime.net Offline**. Keep the client open while you play: items
   arrive and checks are sent while you play, no restart needed.

Archipelago messages show in the in-game chat. *Mod Options > Archipelago > Show status* shows
your goal progress, unlocked heists and difficulty, and the items waiting to be applied.
