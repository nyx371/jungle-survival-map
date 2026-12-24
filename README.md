# Aiur Survival

A StarCraft: Remastered survival map. Aiur, after the Overmind fell: a dropship with a squad of Terran Ghosts is down in the jungle, the Zerg that were left behind are feral, and the Tal'darim of Aiur watch from the dark. Keep the Beacon lit for ten nights.

- Site: <https://claude.ai/artifact/FASUKoKV6HhHh7N4Aug3xx> (private to its owner until shared)
- Map: [`map/Aiur Survival.scx`](map/Aiur%20Survival.scx). Put it in the StarCraft maps folder and start it with Use Map Settings.

The map is for one player now. Co-op for up to five is planned.

## What is in the repository

| Path | What it is |
| --- | --- |
| `map/Aiur Survival.scx` | The built map, ready to play |
| `map/Aiur Survival/` | The StarDraft project: open `project.stardraft` to see and edit the triggers |
| `game/` | The Python files that write the project, its tests and the playing bot: see [`game/README.md`](game/README.md) |
| `docs/` | Design and system notes |
| `snd/`, `assets/`, `data/`, `index.html` | Sounds and the site |

`map/` is written by `game/build.py`. A change made in StarDraft is lost at the next build, so a lasting change belongs in `game/`.

## Docs

- [`docs/gameplay-loop.md`](docs/gameplay-loop.md): how the game plays
- [`docs/design-rules.md`](docs/design-rules.md): the rules every feature follows: controls, where text goes, sound, and when a feature counts as done
- [`docs/code-systems-map.md`](docs/code-systems-map.md): how it is built
- [`docs/testing-loop.md`](docs/testing-loop.md): how a change is made and tested: build, tests in the headless game, screenshots, bots, install, commit
- [`game/README.md`](game/README.md): the source files, balance goals, and traps of the engine

## Local preview of the site

```bash
python -m http.server 8000
```
