# The map's source

These files write the StarDraft project of Aiur Survival: terrain, units, `.dat` values, command card and EUD triggers. One thing is epScript: how the command card is drawn again ("Draw the card" in `parts.py`).

| File | What it holds |
| --- | --- |
| `tables.py` | All content and most balance numbers: weapons, abilities, upgrades, enemies, bosses, resource nodes, structures, events, story |
| `rules.py` | Constants, small block makers, the list of variables |
| `parts.py` | The map's own actions (triggers in Definitions that others run), and the command card |
| `cycle.py` | What happens in every trigger cycle |
| `effects.py` | Effects, films and guns that any trigger can use, and what the Ghost deploys |
| `game.py` | Puts the triggers together; the hooks for the tests |
| `terrain.py`, `build.py` | The terrain, and the whole build |
| `blocks.py`, `check_blocks.py` | Makers for StarDraft trigger blocks, and a check of the result |
| `make_site.py`, `pack_site.py` | Write the website's weapons, abilities, upgrades and the numbers of its upgrade guide from the tables, and put the site together in `dist/site` for its artifact. Run both after a change |
| `harness.py`, `test_game.py`, `play.py` | Control of the game test tool, the tests, and a bot that plays whole games |
| `fun.py` | A scorecard of how the game plays, from many games of the bot |

The whole loop of a change, with the test hooks, what a test can do and what to do when the game hangs or crashes, is in [`../docs/testing-loop.md`](../docs/testing-loop.md). The rules every feature follows are in [`../docs/design-rules.md`](../docs/design-rules.md).

## Build

`stardraft-cli` is needed. Set `STARDRAFT_CLI` to its path if it is not in the default place.

```bash
python build.py <new folder>           # the map to play
python build.py <new folder> --test    # with the hooks that the tests and the bot need
python build.py <new folder> --lab     # to look at one thing: the hero starts by a cage
```

## In the cloud (Linux)

`bash game/cloud_setup.sh <folder with the uploaded files>` sets up a new Linux computer: psi (the game test tool), the game files of StarCraft 1.16.1, `stardraft-cli` and the map's terrain. The psi package and the four zips of game files are private uploads of the project: never put them in a repository. Then, in each shell, `. ~/aiur/env.sh`, and build with `--terrain $AIUR_TERRAIN`: without it, the 1.16.1 files give another terrain than the map has.

`standin_archive.py` writes a tiny `BroodWar.mpq`: without a disc archive psi waits for a CD forever, and the real one is 500 MB. A map file can't stand in: psi would load that map.

## Test and balance

Set `GAME_TEST_TOOL` to the game test tool, then:

```bash
python test_game.py "<folder>/Aiur Survival/Aiur Survival_EUD.scx"
python play.py "<folder>/Aiur Survival/Aiur Survival_EUD.scx" --seeds 1,2,3 --shots shots
```

The seed also selects the first weapon. `--style` selects how the bot plays. At the last tuning:

| Style | What it does | Won |
| --- | --- | --- |
| `normal` | A careful beginner: mines, refines, builds, explores, burns nests, goes for the goal of the day, dodges three shells of four. The seed picks its path | 14 of 20 (8 of 16 before the buildings got tougher) |
| `normal --skill 0` | Slow, and forgets its keys and its way home | 2 of 8 |
| `normal --skill 2` | Sharper, and dares the night in every second game | 6 of 8 |
| `camper` | Buys and drafts, but never leaves the Beacon | 1 of 3 (on an easier horde than now) |
| `idle` | Fights at the Beacon, buys and drafts nothing | 0 of 3 |

The horde's hit points are `100 + 88n + 10n²` percent, n nights after the first. Each path has won at least one game. The Captain's bot is a poor officer: it leaves its militia where they come out.

`python fun.py "<map>" --seeds 8 --save new.json --old old.json` plays `normal` at three levels of skill (`--skill 0`, `1`, `2` in `play.py`) and prints a scorecard: quiet stretches, kinds of things to do, finds, new ground, close calls, moments of power, deaths, and wins for each skill, each with a target. Eight games for each skill take ten minutes and say little about wins: two builds that were nearly the same gave 88% and 38%. Compare wins over 12 games or more. The expert (2) is the careful bot (1) with sharper dodges and strikes. Kiting between shots, running from each jump and going home early made it worse, so it does not do them. On this map the careful bot wins too often to show a difference: with the horde's hit points at `100 + 95n + 10n²` percent they won 5 and 7 of 12, and the clumsy one (0) none.

Goals for a change of the balance: the other two styles lose, a boss fight takes 15 to 75 seconds, the longest time in which nothing happens (`longest lull`) stays near a minute, and `held` (the hero has an order to walk and does not move) stays under 10 seconds. Deaths of the hero must climb from night to night without a jump: see `deaths` in what the bot writes. No person has played these numbers yet.

## Things that cost time

- The block Not means "none of these is true". For "not near", use `off(...)` and not `Not(near(...))`.
- Splash spares only the units of the player who shoots. The Beacon and the squad are Player 6's, so "No friendly fire" gives the hit points back.
- A worker picks up minerals-like units, and the game stops when it dies with one. Drones have the worker flag off.
- **How the Ghost mines.** A node is a mineral field with a doodad's picture: one of the units 220 to 225 is made with that picture and then gets the type 176. A right-click on it is a Follow (Right-click Action 1), and "A click on a picture" turns it into a walk onto the node; "Work" pays when the hero stands there. The game must never begin to mine: a Ghost keeps its nuke's target in the bytes where a worker keeps its mineral field. With the worker flag, StarCraft: Remastered crashes as soon as the order is given, and without it, Remastered gives no order at all (the test tool took it).
- The game takes a click on a node only on a solid pixel of its old, small picture, and the sharp picture of Remastered hides the holes. A walk that ends on the picture of a node is work there too.
- **StarCraft: Remastered and the test tool differ.** Remastered keeps a copy of a button set: add 0 to the set's pointer (`0x5187EC + 12 * set`) after a change. It draws the card again only when a unit of a player comes or goes; a unit of Player 12 cannot be created, so "Draw the card" makes a Kakaru of Player 6 for an instant. The table of texts must not be larger than the game's own. None of this shows in the test tool: try a change to the card or to orders in Remastered.
- Units 216 to 227 are pick-ups (flag 0x800). The game writes the place where one was made into the bytes where a mineral field has its queue, so the nodes have the flag off.
- Write what a node holds with "Set resources in fields", not as a property.
- The requirement lists have 4260 bytes. Key presses stop working when they are full.
- A unit slot counts the units it has had from 0 to 31 only, and starts again. A variable with a dead unit in it can so come alive again as another unit. "Forget the dead" (`cycle.py`) looks at every unit variable once in 8 cycles and gives a dead one a number that no unit has. A new variable of the type unit goes in the "Units" folder in `rules.py`, or it is not looked at.
- A unit whose picture has no walk (the dots of the minimap's bars) freezes the game when it is told to move.
- `stardraft-cli apply` changes the open document only. Save before the file is copied.
- A building with more hit points than its most freezes the game at the next hit: the engine looks for one more place for a fire, for ever. "No friendly fire" limits what it gives back.
- A hero one pixel inside a building does not move any more, whatever its order is. "Slip past" moves it to its own place, and that sets it free.
- A picture unit (the ring of a shell) shoves the hero out of itself, so a dodge went the wrong way. Its size is 0 and it has `NoCollide`.
- `NoCollide` does nothing for a unit that walks. `IsGathering` lets it go through units.
- Create Unit on a place that is taken writes "WARNING: Unit unplaceable!" on the screen. The build triggers wipe the free lines.
- A trigger can select a unit for the game, but the panel on the screen does not change. The map asks the player to click the Ghost.
- A trap type (the Floor Gun Trap, 209) has no "Built" animation: finishing one, or creating one while units.dat says it is a building, hangs the game. "Traps" in `cycle.py` swaps a nearly built one for one made with the building flag cleared for that instant.
- Create Unit makes only types whose Staredit Availability Flags have 0x2. Without it nothing is made and nothing is said: the Scanner Sweep lacked it, so for a while no effect of `fx` was ever drawn.
- An effect whose script deals the damage of a shot (images 519, 520, 531, 548, 985) crashes the game: there is no shot. To look at an image as an effect in a `--test` build, set the deaths of Player 11 for unit 93 to its number.
- A burning enemy keeps the time that it burns in its kill count. Militia are marked with `unknown0x106`.
- The test tool copies only the units' part of the requirement block (0x442 bytes). A list placed past it is never buildable there: `build.py` frees the stock lists of the Protoss buildings to keep all lists inside.
- Sounds are played with `snd()`: world sounds only while the camera is near the Ghost (see [`../docs/design-rules.md`](../docs/design-rules.md#sound)).

## The first day

`QUESTS` teaches one thing at a time: mine, refine, turret, fight, upgrade, one more and the reroll, night. Each step opens the next button (`OPEN_B`, `OPEN_ALL`, `OPEN_V` in `rules.py`), and no goal counts before it was on the screen for three seconds. The sunset waits with 45 seconds left until the lessons are done, at most 6 minutes, and comes at most 40 seconds after them. Three nodes stand at the refinery, and the first load of gas is made twice as fast, so all of it happens on one screen.

## The goal of a day

From day 2 on, `TASKS` and `DAYS` in `tables.py` give each day a goal: "Set the goal of the day" in `parts.py` picks one of two and puts it in the world, "The goal of the day" in `cycle.py` counts and pays. A trip (nest, survivor, gate, leader) stays open for one more day.

StarDraft randomizes the random numbers when the game starts.

## Paths, omens and what shoots for the player

- `PATHS` in `tables.py`: the variable `deed` counts what a path asks for, `at` is what ranks II and III need. What a path does is in "Apply the weapon" and "Apply the hero" (`parts.py`), and in `paths()` in `cycle.py`. `path("smith")` is the condition.
- `OMENS`: `omOn` has a 1 for each omen of the coming night, also the one that was dared. `om("swift")` is true only by night.
- `gunM` and `squadM` are the strength of guns and militia in percent. They follow `grow`, the horde's hit points before the threat, the event and the omen change them.
- The room for militia is the Terran supply: "What stands" writes `milCap`, and the game itself says when there is no more.
- `play.py --path n --dare 1 --threat 2` plays a path, dares each night, or plays Nightmare. Without `--path` the seed picks it.

## A unit type for each player

`HEROES` in `tables.py` gives each of the five players a unit type of their own, all with a Ghost's values. So a name, a wireframe, a portrait or a weapon of one player never changes another's. The game plays with Player 1's only, until co-op.

The sparks of mining are a unit too (`SPARKLER`): a Scourge with the picture of an SCV's cut, that nothing can hit, block or select. A Scanner Sweep with another picture, the usual trick, shows nothing in the test tool.

## A line for each player (the corner board)

In the top left corner each player sees one line, and nobody else's: how far the goal of now is, as a number and a label ("22 of 60 minerals"). Keys never go there. The sentence for it, with the keys, is news, told once when the goal comes ("A new goal"; the lessons of the first day again every 40 seconds, but not at night). `QUESTS` in `cycle.py` has the lessons; `GOALS` go before them. The middle of the screen, the line of the game's error messages, is for `MOMENTS` only: what happens right now, such as a sighting or the dark. The harvest bar has it while the hero mines. `LABEL_MOST` is the room. To change it:

- **The label:** the trigger "The goal now" sets the text variable `cornerT`. The usual words are `BOARD_LABEL` in `tables.py`. Each computer has its own copy, so it can say something else to each player. Score and label have room for about 24 letters; a word that does not fit is left out.
- **The number:** the list `show`, one for each player, from the `num` of the goal. The board follows within a second. The score (`points()` in `rules.py`: 1 a mineral mined, 2 an essence, and `SCORE_NIGHT`, `SCORE_BOSS` and `SCORE_NEST`) shows at dawn and at the end.

How it works ("Corner board" in `cycle.py`): the leaderboard lists every human, so each computer takes the others for something else for the one frame in which the game fills the rows, then puts them back.

- The game fills the rows two frames after Show a leaderboard, and showing it again starts that time again. Shown in every cycle, the board keeps its rows; it is let go for one cycle when a score changes.
- The others are marked with 7 (neutral). Marked all the time, the game desyncs. For one frame the kind matters: 1 (computer) makes units think, and 4 (rescuable) makes a unit that follows them walk in another way; both desync.
- What still asks for the kind in that frame, from the source of the 1.17 engine: placing a building (an SCV that arrives to build), a new unit that a building finishes, rescuable units, and the fog. This map has no SCVs, cancels all training (its buttons), makes its units from triggers (after the kinds are put back) and has no rescuable players. The frame in which the fog is renewed is left out to be safe.
- A player who leaves in that very frame is marked on all the computers that stay, so they still agree.
- The label needs none of this: it is text on each computer, and can change in every frame.
- Tested with the engine of 1.17, three humans, a process each, compared every frame: 24 fights of 3000 frames on a small map, 16 of them with 250 orders to follow another player's unit, and 6 games on this one, none desynced. The comparison leaves out the pictures of units that each player remembers in the fog, which differ without the board too.
- Not yet tried in StarCraft: Remastered. `dist/Corner board test.scx` is for that.

## Actions with parameters

A trigger in Definitions is an action of the map's own, and can have parameters: `T("Spawn a pack", ..., params=dict(many="Number", kind="UnitType", who="Player"))`. In the trigger each is a variable of its own, and `run("Spawn a pack", many=4, ...)` gives the values. `rules.py` has a short maker for each that is used often: `find_spot`, `pack`, `pick`, `wave`, `elite`, `lay`, `clear`, `mark`, `essence`.

- Give a new shared trigger parameters, not global variables that callers fill in first: a forgotten one keeps the value of the last caller.
- A parameter must not have the name of a variable (`check_blocks.py` says so).
- A unit type parameter takes a variable, but not a place in a list (`rUnit[k]`): put that in a variable first.
- What an action gives back is still in variables: `near1`, `x` and `y` of "Find a spawn point", `made`, `spN` and `spU`, `es`.

## The cards of a draft

Weapon levels, weapons and abilities are rows of `AUGMENTS` behind the legends (`CARD_TUNE`, `CARD_WEAPON`, `CARD_ABILITY`). "Offer upgrades" picks the three, "Take the upgrade" gives the one. `TUNE_CHANCE`, `NEW_CHANCE`, `FIRST_ABILITY` and `REROLL` in `tables.py` set the odds and the price. Nothing else may sell power: resources pay for survival and rerolls.

## Effects of levels

What an upgrade opens at a level is told in `tables.py` and done in the triggers:

- `LEVEL_FX`: three effects for each weapon, at the weapon levels `LEVELS` (2, 4, 7). `level("rail", 1)` is the condition. `MASTERY`: the third of a draft upgrade, `master("crit")`. `MORE_FX`: the suit, the plating and the feeding of the Beacon.
- Most of them happen in "What a shot does". `stP` and `thP` are the chances of any shot to stun and to throw back ("Apply the weapon"); `special` is the special shot of the weapon.
- The parts: `stun(u, time)`, `throw(u)`, `BURNS` (sets on fire), `crowd(r, ...)` for all near the target. Bosses and nests are never stunned or thrown.
- A throw moves the exact place (`haltX`, `haltY`) for `THROW_T` frames ("Thrown back"). The list `walk` has a bit for each tile where units can walk, so nobody lands on a cliff.
- `level()` is one condition on purpose: `Any(...)` takes each condition in it on its own, so a list of two in it would mean "or".
- The Arc Laser's jumps are made by the triggers. With the game's own bouncing bullet (Weapon Behavior 7) and a laser for a picture, only the last one that it reached was hurt.

## Effects, films and guns

Helpers in `effects.py`; add images and guns in `tables.py`.

- `fx(name, x, y)` plays an image of `FX` once. It makes a Scanner Sweep whose first sprite has that image, and sends the sweep away in the next frame. Use only images whose script ends. Never change the sweep's own sprite: the game crashes.
- `play(name, x, y, back=, every=, loops=, first=, last=)` shows a picture of `FILMS` frame by frame, forwards or backwards. Each frame is a new unit that faces another way: units.dat's start direction picks the frame. The unit needs the special ability flag `1 << 28`, or it always shows frame 0. At most 17 frames, and `FILM_N` films at one time.
- `fire(k, x, y)` shoots `GUNS[k]` from any place at the unit `gnT` ("Find a target" sets it). Four hidden guns (`GUN_UNITS`) take turns: they have the data of a Map Revealer and cast a spell order whose weapon is the missile, so nobody sees them, hits them or bumps into them. They must not be real Map Revealers (type 101): the game does not clear the target of one when that target dies, the missile then follows a unit that is gone, and the game crashes. They must never die either: the death of that picture hangs the game. Aim them with one single `unitorderunit` on a variable of its own (`gnT` in "Fire a gun", `caG` for the Carrier): eudplib keeps one address per unit variable but checks it apart in each block that reads it, so with more blocks an order can get a unit that is long gone, and that crashes the game too.
- **The Flamethrower.** The game draws the Firebat's flame (image 421) only from the Firebat's own script, and a shot that has it as its picture shows nothing or crashes. So `flame()` (through "Picture", which shows any image for a moment, at any elevation) makes a picture unit (`FRAME`) with that image and the image's own script, facing the way the hero does: the game picks the direction, moves the frames on and plays the sound. The unit's sprite is also that of the Veil, so its own image is put back at once. The unit must go before the script ends (10 frames), or the game crashes: its own `removeTimer` (`FLAME_T`) does it, not a trigger, which can come a frame late. The weapon itself is the Firebat's invisible hit on the target; "Shots" hurts what stands on the way.
- The psi emitter adds to `haltX` and `haltY` (1/256 pixel) of each Zerg near it. `removeTimer`, the timer of a Broodling, ends it: it counts frames.
