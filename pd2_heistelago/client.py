"""PAYDAY 2 client: bridges the Archipelago server and the BLT mod through JSON files.

The PAYDAY 2 Lua side cannot open a websocket, so both sides exchange two files in
the exchange folder (PAYDAY 2 `mods/saves`, see `Payday2Settings`). Each file has a
single writer. The client writes atomically (write to `.tmp`, then rename); the mod
writes directly (Lua's os.rename can't replace a file on Windows), so an incomplete
game_to_ap.json is simply retried at the next poll.

ap_to_game.json (written by this client, read by the mod):
    {
      "connected": true,
      "slot": "Player1",
      "seed": "12345678901234567890",
      "slot_data": {...},                      # Payday2World.fill_slot_data()
      "items": [                               # every item received, in order
        {"index": 0, "id": 97648641, "name": "Heist: Bank Heist", "from": "Player2"},
        ...
      ],
      "checked_locations": [97648640, ...],    # already checked on the server
      "applied_index": 41                      # last item index the mod applied, from the server
    }
    The mod remembers the last `index` it applied (in its own save, per seed), so
    consumables and traps are never applied twice. That index is also saved on the
    server (data storage), so a lost mod save doesn't apply every item again: the mod
    then rebuilds its state from `applied_index` and `checked_locations`.

heistelago_dlc.json (written by the mod at each game start, read by /dlc and on connect):
    {
      "owned": ["big_bank", "pd2_clan", ...],      # game DLC IDs a contract needs, unlocked
      "not_owned": ["kenaz", ...]                   # same, locked
    }

game_to_ap.json (written by the mod, read by this client):
    {
      "seed": "12345678901234567890",          # seed the checks belong to
      "checks": [97648640, 97648652],          # append-only list of location IDs
      "goal": false,                           # true once the goal is reached
      "applied_index": 41                      # last item index applied, saved on the server
    }
    The file is ignored if `seed` does not match the connected seed, so checks from
    a previous seed are never sent to a new one.
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any

import Utils
from CommonClient import (ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled,
                          handle_url_arg, logger, server_loop)
from NetUtils import ClientStatus

from .heists import DLCS
from .items import GAME, item_name_to_id
from .options import ALL_DLC

AP_TO_GAME = "ap_to_game.json"
GAME_TO_AP = "game_to_ap.json"
DLC_FILE = "heistelago_dlc.json"
POLL_INTERVAL = 1.0  # seconds between two file exchanges

# Reverse lookup to write readable item names for the mod.
item_id_to_name: dict[int, str] = {item_id: name for name, item_id in item_name_to_id.items()}
# Game DLC ID -> display name used by the owned_dlc YAML option.
dlc_id_to_name: dict[str, str] = {dlc_id: name for name, dlc_id in DLCS.items()}


def exchange_folder() -> Path:
    """Folder shared with the mod, read from host.yaml (payday2_options.save_folder)."""
    from . import Payday2World  # imported here to avoid a circular import with __init__.py
    return Path(Payday2World.settings.save_folder)


def read_owned_dlc() -> set[str] | None:
    """Game DLC IDs the player owns, from the file the mod writes. None if the game never wrote it."""
    try:
        data = json.loads((exchange_folder() / DLC_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    owned = data.get("owned")
    # The Lua JSON encoder writes an empty table as {} instead of [].
    return set(owned) if isinstance(owned, list) else set()


def write_json_atomic(path: Path, data: Any) -> None:
    """Write to a temp file then rename, so the mod never reads a half-written file."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
    os.replace(tmp, path)


class Payday2CommandProcessor(ClientCommandProcessor):
    """Extra /commands for this client."""
    ctx: Payday2Context

    def _cmd_folder(self) -> None:
        """Show the folder used to exchange files with PAYDAY 2."""
        folder = exchange_folder()
        if folder.is_dir():
            state = "exists"
        else:
            state = "NOT FOUND, set payday2_options.save_folder in host.yaml"
        self.output(f"Exchange folder: {folder} ({state})")

    def _cmd_dlc(self) -> None:
        """Show the owned_dlc line to put in your YAML, from the DLC PAYDAY 2 says you own."""
        owned = read_owned_dlc()
        if owned is None:
            self.output(f"No {DLC_FILE} yet: start PAYDAY 2 once with the Heistelago mod, then retry.")
            return
        names = sorted(dlc_id_to_name[dlc_id] for dlc_id in owned if dlc_id in dlc_id_to_name)
        if len(names) == len(dlc_id_to_name):
            names = [ALL_DLC]
        self.output("Put this in your YAML (PAYDAY2 Heistelago section):")
        self.output(f"  owned_dlc: {json.dumps(names)}")


class Payday2Context(CommonContext):
    """Client state. CommonContext handles the server connection, received items and checked locations."""
    game = GAME
    command_processor = Payday2CommandProcessor
    items_handling = 0b111  # items from other worlds, own world, and starting inventory

    def __init__(self, server_address: str | None, password: str | None) -> None:
        super().__init__(server_address, password)
        self.slot_data: dict[str, Any] = {}
        self.last_written: str | None = None  # last ap_to_game.json content, to skip useless writes
        self.last_read_mtime: float | None = None  # last game_to_ap.json modification time read
        # Last item index the mod applied, as saved on the server. None until the server answered.
        self.applied_index: int | None = None

    @property
    def applied_index_key(self) -> str:
        """Data storage key of the applied item index, one per slot."""
        return f"pd2_heistelago_applied_index_{self.team}_{self.slot}"

    async def server_auth(self, password_requested: bool = False) -> None:
        """Called when the server asks who we are: ask for the slot name if needed, then connect."""
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict) -> None:
        """Called for every message from the server (after CommonContext handled it)."""
        if cmd == "Connected":
            self.slot_data = args.get("slot_data", {})
            self.last_read_mtime = None  # re-read the game's file for this seed
            self.applied_index = None
            # Ask the server for the applied item index (answer: "Retrieved" below).
            Utils.async_start(self.send_msgs([{"cmd": "Get", "keys": [self.applied_index_key]}]))
            self.check_dlc()
        elif cmd == "Retrieved":
            keys = args.get("keys", {})
            if self.applied_index_key in keys:
                value = keys[self.applied_index_key]
                self.applied_index = value if isinstance(value, int) else -1

    def check_dlc(self) -> None:
        """Warn if the seed has heists from DLC the game says the player doesn't own."""
        owned = read_owned_dlc()
        if owned is None:
            return  # game never started with the mod: nothing to compare with
        missing = sorted(name for name, heist in self.slot_data.get("heists", {}).items()
                         if heist.get("dlc") and heist["dlc"] not in owned)
        if missing:
            logger.warning(f"Your seed has {len(missing)} heist(s) from DLC PAYDAY 2 says you don't own: "
                           f"{', '.join(missing)}. They can't be played. Use /dlc to get the right "
                           f"owned_dlc for your YAML.")

    async def disconnect(self, allow_autoreconnect: bool = False) -> None:
        self.slot_data = {}
        self.applied_index = None
        await super().disconnect(allow_autoreconnect)

    def run_gui(self) -> None:
        """Open the standard Archipelago client window."""
        # kvui (Kivy) is imported here, not at the top, so --nogui never loads the GUI library.
        from kvui import GameManager

        # Class defined inside the method for the same reason: it inherits from GameManager,
        # which only exists once kvui is imported. It just sets the window title and log tab.
        class Payday2Manager(GameManager):
            logging_pairs = [("Client", "Archipelago")]
            base_title = "Archipelago PAYDAY2 Heistelago Client"

        self.ui = Payday2Manager(self)
        # create_task runs the window in the background, alongside the server connection.
        self.ui_task = asyncio.create_task(self.ui.async_run(), name="UI")

    @property
    def is_connected(self) -> bool:
        """True once connected to a slot, with slot_data and the applied item index received.
        The mod must not see the items before the index, or a lost mod save would apply them all again."""
        return self.slot is not None and bool(self.slot_data) and self.applied_index is not None

    def build_ap_to_game(self) -> dict[str, Any]:
        """Content of ap_to_game.json (format described at the top of this file)."""
        # Not connected yet (or disconnected): the mod only learns that, and keeps its current state.
        if not self.is_connected:
            return {"connected": False}
        return {
            "connected": True,
            "slot": self.auth,  # slot name the player connected with
            "seed": self.server_seed_name,  # seed of the server, the mod copies it back in game_to_ap.json
            "slot_data": self.slot_data,  # dict from Payday2World.fill_slot_data(), passed through as is
            # One dict per received item. self.items_received is the list of NetworkItem kept by
            # CommonContext, in the order the server sent them; enumerate() gives each one its index.
            "items": [
                {
                    "index": index,  # position in the list, the mod uses it to know what it already applied
                    "id": item.item,  # numeric item ID (see items.py)
                    # .get(key, default): readable name, with a fallback if the ID is unknown.
                    "name": item_id_to_name.get(item.item, f"Unknown item {item.item}"),
                    # item.player is the slot number of the sender, player_names turns it into a name.
                    "from": self.player_names.get(item.player, f"Player {item.player}"),
                }
                for index, item in enumerate(self.items_received)
            ],
            # Set kept up to date by CommonContext; sorted() turns it into a list (JSON has no sets).
            "checked_locations": sorted(self.checked_locations),
            "applied_index": self.applied_index,
        }

    def write_game_file(self, folder: Path) -> None:
        """Write ap_to_game.json, only if its content changed."""
        # Serialize to a string first: comparing two strings is the simplest way to detect a change.
        content = json.dumps(self.build_ap_to_game(), indent=1)
        if content == self.last_written:
            return
        # `folder / AP_TO_GAME`: pathlib joins paths with `/`.
        write_json_atomic(folder / AP_TO_GAME, json.loads(content))
        self.last_written = content

    async def read_game_file(self, folder: Path) -> None:
        """Read game_to_ap.json (if it changed) and send new checks and the goal to the server."""
        path = folder / GAME_TO_AP
        if not self.is_connected or not path.is_file():
            return
        # Skip if the file hasn't been modified since the last read.
        mtime = path.stat().st_mtime
        if mtime == self.last_read_mtime:
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            logger.debug(f"Could not read {path}: {e}")  # mid-write or locked: retry next poll
            return
        self.last_read_mtime = mtime

        # Checks from another seed (old save) must never be sent.
        if data.get("seed") != self.server_seed_name:
            return
        # Only send locations the server still considers unchecked.
        # Set comprehension: keeps each location ID from the file's "checks" list (empty list if the key
        # is missing) that is also in missing_locations (set kept by CommonContext).
        new_checks = {loc for loc in data.get("checks", []) if loc in self.missing_locations}
        if new_checks:
            # send_msgs takes a list of messages; each message is a dict with a "cmd" key
            # (Archipelago network protocol). LocationChecks = "these locations were checked".
            await self.send_msgs([{"cmd": "LocationChecks", "locations": sorted(new_checks)}])
        # Save the mod's applied item index on the server ("max": it never goes back).
        applied = data.get("applied_index")
        if isinstance(applied, int) and applied > self.applied_index:
            self.applied_index = applied
            await self.send_msgs([{"cmd": "Set", "key": self.applied_index_key, "default": -1,
                                   "want_reply": False, "operations": [{"operation": "max", "value": applied}]}])
        # Tell the server the goal is reached (once).
        if data.get("goal") and not self.finished_game:
            # StatusUpdate with CLIENT_GOAL = "this slot has completed its goal".
            await self.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}])
            self.finished_game = True


async def game_sync_loop(ctx: Payday2Context) -> None:
    """Exchange files with the game every POLL_INTERVAL seconds until the client closes."""
    warned_missing = False  # warn only once about a missing folder, not every second
    while not ctx.exit_event.is_set():
        folder = exchange_folder()
        if folder.is_dir():
            warned_missing = False
            try:
                ctx.write_game_file(folder)
                await ctx.read_game_file(folder)
            except OSError as e:
                logger.warning(f"File exchange with PAYDAY 2 failed: {e}")
        elif not warned_missing:
            logger.warning(f"PAYDAY 2 exchange folder not found: {folder}. "
                           f"Set payday2_options.save_folder in host.yaml.")
            warned_missing = True
        # Wait POLL_INTERVAL, but wake up immediately if the client is closing.
        try:
            await asyncio.wait_for(ctx.exit_event.wait(), POLL_INTERVAL)
        except asyncio.TimeoutError:
            pass


async def main(args) -> None:
    """Start the server connection, the GUI/console and the file sync, then wait for exit."""
    ctx = Payday2Context(args.connect, args.password)
    ctx.auth = args.name  # slot name from --name or the URL, None = asked on connect
    # Three things run at the same time on the same asyncio loop (tasks):
    #   1. server_loop: websocket connection to the AP server (receives items, sends checks)
    #   2. the GUI window (or the console with --nogui) for /commands and logs
    #   3. game_sync_loop: file exchange with PAYDAY 2 every second
    ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
    if gui_enabled:
        ctx.run_gui()
    ctx.run_cli()
    sync_task = asyncio.create_task(game_sync_loop(ctx), name="PAYDAY 2 sync")

    # Block here until the client is closed (window closed or /exit), then stop everything cleanly.
    await ctx.exit_event.wait()
    ctx.server_address = None  # prevents auto-reconnect while shutting down
    await sync_task
    await ctx.shutdown()


def launch(*launch_args: str) -> None:
    """Client entry point (called from the Launcher, see launch_client in __init__.py)."""
    import colorama

    # Standard client arguments: --connect, --password, --nogui, plus --name and an archipelago:// URL.
    parser = get_base_parser(description="PAYDAY2 Heistelago Archipelago client.")
    parser.add_argument("--name", default=None, help="Slot name to connect as.")
    parser.add_argument("url", nargs="?", help="Archipelago connection url")
    # handle_url_arg splits an "archipelago://name:password@host:port" URL into --name/--password/--connect.
    args = handle_url_arg(parser.parse_args(launch_args), parser=parser)

    Utils.init_logging("HeistelagoClient", exception_logger="Client")
    colorama.just_fix_windows_console()  # colored console output on Windows
    asyncio.run(main(args))
    colorama.deinit()
