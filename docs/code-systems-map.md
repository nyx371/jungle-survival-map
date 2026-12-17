# Code systems map

Python files in `game/` write a StarDraft project: trigger blocks (`triggers.json`), `.dat` values, buttons, requirements and the map. StarDraft builds it with euddraft. See [`../game/README.md`](../game/README.md) for the files.

## Players

| Player | Role |
| --- | --- |
| 1 | The hero |
| 6 | The Beacon, structures and companions |
| 7 | The horde |
| 8 | Guards, nests and bosses |
| 12 | Critters, rocks, crates, gates, trapped warriors |

## Trigger folders

| Folder | Work |
| --- | --- |
| Clock | Frame values of the hero and the Beacon, timers, no friendly fire |
| Day and night | Phases, dawn, events, light and dark, the Beacon, the end |
| Card | Buttons and keys, menus, draft, craft, build |
| Hero | Heal, Speed, spells, shots and passives, stasis, bleeding, death |
| Jungle | Rocks, critters, places, crates, gates, companions |
| Horde | Deaths and essence, packs, roamers, lurkers, queens, nests, elites |
| Bosses | Second weapon, calls, dash, target |
| Screen | Status lines, quests, prompts, news |

## Command card

The card is the menu of the game. Instant buttons train unit types that do not exist in the map; the trigger reads them from the hero's queue and clears it. Each button also has a key, so a menu works without a selection. Targeted spells are orders of the game with their own cursor.

## State

All state is in variables and arrays. Death counts are used only by the hooks of the test build.
