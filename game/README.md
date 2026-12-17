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

The seed also selects the first weapon. `--style` selects how the bot plays. At the last tuning:

| Style | What it does | Won |
| --- | --- | --- |
| `normal` | A careful beginner: mines, builds, explores, burns nests | 16 of 24 (Storm Rifle 7 of 8, Riot Incinerator 3 of 8, Railgun Carbine 6 of 8) |
| `camper` | Buys and drafts, but never leaves the Beacon | 0 of 6 |
| `idle` | Fights at the Beacon, buys and drafts nothing | 0 of 6 |

Goals for a change of the balance: `normal` wins 50 to 70%, the other two lose, a boss fight takes 15 to 75 seconds, the longest time in which nothing happens (`longest lull`) stays near a minute, and `held` (the hero has an order to walk and does not move) stays under 10 seconds. Deaths of the hero must climb from night to night without a jump: nights 4 to 10 had 12, 6, 12, 23, 17, 20 and 16 in those 24 games. No person has played these numbers yet.

## Things that cost time

- The block Not means "none of these is true". For "not near", use `off(...)` and not `Not(near(...))`.
- Splash spares only the units of the player who shoots. The Beacon and the squad are Player 6's, so "No friendly fire" gives the hit points back.
- A worker picks up minerals-like units, and the game stops when it dies with one. Drones have the worker flag off.
- The requirement lists have 4260 bytes. Key presses stop working when they are full.
- `stardraft-cli apply` changes the open document only. Save before the file is copied.
- A building with more hit points than its most freezes the game at the next hit: the engine looks for one more place for a fire, for ever. "No friendly fire" limits what it gives back.
- A hero one pixel inside a building does not move any more, whatever its order is. "Slip past" moves it to its own place, and that sets it free.
- `NoCollide` does nothing for a unit that walks. `IsGathering` lets it go through units.
- Create Unit on a place that is taken writes "WARNING: Unit unplaceable!" on the screen. The build triggers wipe the free lines.
- A trigger can select a unit for the game, but the panel on the screen does not change. The map asks the player to press 1.

## A line for each player (the corner board)

The leaderboard's label is a text variable, and each computer has its own copy, so each player reads another line in the top left corner ("Corner board" in `cycle.py`). Tested with three humans, a process each, compared every frame:

- The board lists every human. To show one row, each computer marks the other humans as something else. Kept that way, the game desyncs.
- The game fills the rows two frames after Show a leaderboard, and showing it again starts that time again. So the other players are marked for one frame at the start, and the board is then shown in every cycle: its rows stay as they are, and only the label changes.
- Mark them with 4, not 1 (computer): a computer's units think in that frame, and 5 of 30 games desynced. With 4, none of 30 did.
- The label has room for about 24 letters. A word that does not fit is left out. The number in the row stays as it was when the rows were made.
- Not yet tried in StarCraft: Remastered.
