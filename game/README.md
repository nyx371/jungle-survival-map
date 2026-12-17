# The map's source

These files write the StarDraft project of Jungle Commandos: terrain, units, `.dat` values, command card and EUD triggers. There is no hand-written epScript.

| File | What it holds |
| --- | --- |
| `tables.py` | All content and most balance numbers: weapons, abilities, upgrades, enemies, bosses, rocks, structures, events, story |
| `rules.py` | Constants, small block makers, the list of variables |
| `parts.py` | Triggers that other triggers run, and the command card |
| `cycle.py` | What happens in every trigger cycle |
| `game.py` | Puts the triggers together; the hooks for the tests |
| `terrain.py`, `build.py` | The terrain, and the whole build |
| `blocks.py`, `check_blocks.py` | Makers for StarDraft trigger blocks, and a check of the result |
| `harness.py`, `test_game.py`, `play.py` | Control of the game test tool, the tests, and a bot that plays whole games |

## Build

`stardraft-cli` is needed. Set `STARDRAFT_CLI` to its path if it is not in the default place.

```bash
python build.py <new folder>           # the map to play
python build.py <new folder> --test    # with the hooks that the tests and the bot need
```

## Test and balance

Set `GAME_TEST_TOOL` to the game test tool, then:

```bash
python test_game.py "<folder>/Jungle Commandos/Jungle Commandos_EUD.scx"
python play.py "<folder>/Jungle Commandos/Jungle Commandos_EUD.scx" --seeds 1,2,3 --shots shots
```

The seed also selects the first weapon. The bot plays like a careful beginner. At the last tuning it won 12 of 20 games: Railgun Carbine 4 of 5, Riot Incinerator 3 of 5, Storm Rifle 5 of 10.

## Things that cost time

- The block Not means "none of these is true". For "not near", use `off(...)` and not `Not(near(...))`.
- Splash spares only the units of the player who shoots. The Beacon and the squad are Player 6's, so "No friendly fire" gives the hit points back.
- A worker picks up minerals-like units, and the game stops when it dies with one. Drones have the worker flag off.
- The requirement lists have 4260 bytes. Key presses stop working when they are full.
- `stardraft-cli apply` changes the open document only. Save before the file is copied.
- A trigger can select a unit for the game, but the panel on the screen does not change. The map asks the player to press 1.
