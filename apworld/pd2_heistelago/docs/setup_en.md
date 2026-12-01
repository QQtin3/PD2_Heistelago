# PAYDAY 2 Archipelago Setup Guide

Work in progress.

## Requirements
- PAYDAY 2 with SuperBLT installed.
- The PAYDAY 2 Archipelago BLT mod.
- The PAYDAY 2 Archipelago client.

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
