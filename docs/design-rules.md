# Design rules

Rules that every feature follows. They come from playtests and decisions on the design. What the game is and how a day plays is in [`gameplay-loop.md`](gameplay-loop.md); how a change is made and checked is in [`testing-loop.md`](testing-loop.md).

## The player's controls

- **Command cards only.** Everything the player does is a button on a command card, with the button's hotkey. No number keys (1, 2, 3, 4) or other hidden shortcuts.
- **New things go in the build menu (D).** A new building, gadget or screen is a button there, shown from the start, not hidden until something unlocks it. When a card is full, a button opens a second card (Defenses, slot 6; Deploy, slot 7) and the last slot goes back.
- **Add-ons are the only buildings.** The Ghost places and builds them as an SCV does. No light posts, regeneration stations or other structures outside the add-on list (`ADDONS` in `tables.py`). Each add-on has one clear role, and no two do the same work.
- **What the player owns stays out of sight when it is machinery.** Loads, hidden guns and helper units are never seen or selected: the player sees a button, a picture or an effect, not the unit behind it.
- **Every queue can be cancelled** (Esc), and the tooltip says so.

## Where text goes

| Place on the screen | What goes there |
| --- | --- |
| Top left (the corner board) | The goal now: a number and a short label ("22 of 60 minerals"). No keys. |
| Middle centre, above the console (the error line) | Only what happens right now and wants an answer: the harvest bar while mining, a sighting that will go, the dark, an attack on the Beacon, the way back from death. Never the goal. Empty the rest of the time. |
| The message lines | News: finds, gains, events, achievements, and how a new goal is done, with its keys, once. Messages stack. No standing status there. |
| The selected hero's panel | The player's status, written into the "Detector" and "Kills:" strings |
| The Status button (D, then 8) | Everything else |
| The minimap | The Beacon's health, by colored units; a ping when it is hit |

## Sound

- **World sounds only near the Ghost.** Steps, mining, hurt and heartbeat, explosions, Zerg, buildings: they play only while the camera shows the Ghost or a little around it (`camN`, set in "The hero" in `cycle.py`).
- **Menu, alert and story sounds always play**: clicks, errors, buying, story, level, finds, boss, night, elites (`ALWAYS` in `rules.py`), and unit voices on selection.
- A sound is added to `SND` in `rules.py` and played with `snd(name)`, which applies the camera rule. Add the name to `ALWAYS` only if the player must hear it wherever they look.

## Feel and fairness

- A danger is shown before it hits: burrow dust before a tentacle, a crouch before an elite jumps, the side of a surge ten seconds before it.
- The player is told why something failed: not enough energy, a cooldown, a full queue, with the error sound.
- Enemies attack the Ghost while it works or builds; nothing the player does makes it safe by itself.
- Balance goals (bot results, boss fight lengths, quiet stretches) are in [`../game/README.md`](../game/README.md#test-and-balance).

## How a feature is accepted

1. It fits the rules above and has a role no other feature has.
2. It has a test in `game/test_game.py` that uses it the way a player does (see [`testing-loop.md`](testing-loop.md)).
3. Screenshots from the headless game show it working.
4. The bots still play whole games without a hang or crash.
5. [`gameplay-loop.md`](gameplay-loop.md) describes it.
6. It is played in StarCraft: Remastered before it counts as finished.
