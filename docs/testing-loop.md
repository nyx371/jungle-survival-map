# How a change is made and tested

Every change goes the same way: edit `game/`, build, test in the headless game, look at it, install it into `map/`, commit. The map in `map/` is build output: a change made in StarDraft is lost at the next build.

```
edit game/*.py ──► build --test ──► test_game.py ──► screenshots ──► bots ──► release build ──► copy to map/ ──► commit
     ▲                                   │ fails                                                  
     └───────────────────────────────────┘                                                        
```

## Tools

| What | Where | Setting |
| --- | --- | --- |
| StarDraft's command line, which builds the project | `stardraft-cli` from the StarDraft (scedit) repository | `STARDRAFT_CLI`, if not in the default place |
| The headless game: the 1.17 engine of Hyperion, with no window, driven by JSON lines | `ver.exe` | `GAME_TEST_TOOL` |
| Python 3 with Pillow (for picture sheets) | | `PYTHONPATH=.` in `game/` |

Run everything from `game/`. On Windows set `PYTHONIOENCODING=utf-8`: the tests print names with accents.

## 1. Build

```bash
python build.py <new folder> --test                      # the map with the test hooks: for tests and bots
python build.py <new folder> --test --terrain <terrain.scx> # the same, on the terrain of an earlier build: faster
python build.py <new folder>                             # the release: no hooks
python build.py <new folder> --lab                       # the hero starts by a cage, tentacles strike beside it: to look at one thing
```

- The folder must be new; the build stops if it exists.
- `--terrain` takes the `terrain.scx` of an earlier build, so the terrain is not made again. Not its `base.scx`: that one has the units already, and they would all be there twice.
- The map is `<folder>/Aiur Survival/Aiur Survival_EUD.scx`. `world.json` beside it says where the camp, gates, places, nests and nodes are; the tests read it.
- `check_blocks.py` runs inside the build and stops it on a broken trigger block.

## 2. Test

```bash
python test_game.py "<folder>/Aiur Survival/Aiur Survival_EUD.scx"                 # all tests
python test_game.py "<folder>/Aiur Survival/Aiur Survival_EUD.scx" footsteps traps  # some, by name
```

- Each test is a function with `@test` in `test_game.py`. One process runs eight games at a time. For the whole suite, split the names into a few groups and run the groups side by side: about 100 tests take a few minutes that way.
- A test starts a game with `Play()`: the first weapon taken, the first day's lessons skipped (`Play(lessons=True)` keeps them). It ends with `g.close()`.
- `ok(condition, what)` and `eq(got, wanted, what)` fail the test with the text.
- A new feature gets a test that plays it as a player would: a click on the card, an order, a walk. Cheats (`poke`, `jump`) only set up the scene.

### The test hooks

A `--test` build adds two triggers (`game.test_hooks`):

- **State for the test tool** copies variables into death counts every cycle, so `g.get("name")` can read them. The list is `game.mirror`: `STATE` (Player 11), `MORE` (Player 9 from 20), `MORE2` (Player 9 from 150) and some arrays. **A new variable that a test reads goes at the end of `MORE2`.** A player has room up to unit 227.
- **Commands of the test tool**: `g.jump(x, y)` moves the hero, `g.heal()` applies the night and heals, `g.poke(name, value)` sets a variable of `POKE`.

### What a test can do (`harness.py`, `Play` in `test_game.py`)

| Call | What it does |
| --- | --- |
| `g.step(n)` | Runs n frames (24 a second at Fastest; `SEC` in `rules.py`) |
| `g.get(name)`, `g.state(*names)` | Variables, through the hooks |
| `g.hero()`, `g.units(player)`, `g.of(player, type)` | Units with type, place, hit points, order |
| `g.press(k)`, `g.button(k)`, `g.cast(k, x, y)` | A key, a click on a card button, a spell on a place |
| `g.go(x, y)`, `g.mine(i)` | Orders as a player gives them: a move, a right-click on node i |
| `g.aim(x, y)` | The camera there and the mouse over the point |
| `g.spawn(unit=, player=, x=, y=)`, `g.put(type, dx, dy)` | Make units, near the hero with `put` |
| `g.phase(p, night=)` | Jump to day (0), dusk (1), night (2) or dawn (3) |
| `g.purse(m, e)` | Read or set minerals and gas |
| `g("view", x=, y=, center=True)` | Move the camera |
| `g.shot(path)` | The player's 640×480 screen as a PNG |
| `g("eud_read", addr=)`, `g("eud_write", addr=, value=)` | Game memory, at the addresses EUD maps use |

`ver.exe --help` lists every command.

## 3. Look at it

Tests and numbers do not show what a change looks like. For every change, take screenshots in the headless game of the thing that changed (a card, a building, an effect, a menu), put the frames that matter side by side in one picture (Pillow), and look at them before calling it done. `play.py --shots <folder>` saves screens from whole games.

## 4. Play whole games with the bot

```bash
python play.py "<map>" --seeds 3,4                  # the careful bot; the seed also picks the first weapon
python play.py "<map>" --seeds 1 --style camper     # never leaves the Beacon: must lose
python play.py "<map>" --seeds 1 --style idle       # buys nothing: must lose
python fun.py "<map>" --seeds 8 --save new.json --old old.json   # the scorecard; about 45 minutes
```

A bot game takes a few minutes and finds hangs and crashes that short tests miss. Compare the night the bot reaches with the last build. The balance goals are in [`../game/README.md`](../game/README.md#test-and-balance).

## 5. Install and commit

```bash
python build.py <new folder>                         # the release build
# copy <folder>/Aiur Survival/* over map/Aiur Survival/ (the files git tracks)
# copy <folder>/Aiur Survival/Aiur Survival_EUD.scx to "map/Aiur Survival.scx"
```

Commit `game/`, `docs/` and the two `map/` paths. Leave out the files the editor writes for itself (`Recent.txt`, `jc.e2s`, `jc.scx`) and scratch maps. Before a commit, check the diff for personal names and local paths.

## When it goes wrong

- **A test never ends and `ver.exe` runs at full CPU**: the game is in an endless loop, not slow. Step one frame at a time with a long timeout (starting takes about 40 seconds) and print the clock to find the frame. Known causes:
  - a unit created on top of units that already overlap;
  - a unit whose picture lacks an animation the game asks for: a trap type has no "Built" animation, so finishing one, or creating one while units.dat says it is a building, hangs;
  - an enemy that the AI tells to cast a spell its picture cannot show;
  - the death of a hidden gun unit.
- **The game crashed**: the tool answers `{"crash": true, "at": ...}`. Look the address up in Hyperion's `hyperion-headless.map` (same build as the tool) and read the engine source for it before trying variants.
- **A crash that depends on one frame**: try the click or order on every frame around the event (arrival, placing), not one timing again and again.
- **Every test times out**: look for leftover `ver.exe` processes from earlier runs and stop them.
- **A build order drops to idle in the test tool only**: the unit's requirement list lies past the part of the requirement block that the tool copies. Free unused stock lists in `build.py` ("used": False) to move it back.
- **Create Unit makes nothing**: the type's Staredit Availability Flags need 0x2.
- **A unit placed in the map has the wrong hit points**: map units are made before the map's units.dat applies, and keep the game's own values. Fix them at the start.
- More traps of the engine are in [`../game/README.md`](../game/README.md#things-that-cost-time).

## The test tool is not StarCraft: Remastered

The tool runs the 1.17 engine. Things it does not show:

- Remastered keeps a copy of a button set, redraws the card only when a unit comes or goes, and draws pictures by image id. Changes to the card, to orders and to pictures must also be tried in Remastered.
- Sound: the tool plays none, so a test can check only the variables that decide a sound (for example `camN`, the camera check).
- The screen: the tool's is 640×480; Remastered's is wider on a 16:9 display.

Nothing is done until it has been played in Remastered at least once; say so when it has not.
