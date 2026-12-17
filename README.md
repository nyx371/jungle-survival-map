# Jungle Commandos

A StarCraft: Remastered survival map. You are one Ghost with one Beacon in a hostile jungle. Keep the Beacon lit for ten nights.

- Site: <https://nyx371.github.io/jungle-survival-map/>
- Map: [`map/Jungle Commandos.scx`](map/Jungle%20Commandos.scx). Put it in the StarCraft maps folder and start it with Use Map Settings.

The map is for one player now. Co-op for up to five is planned.

## What is in the repository

| Path | What it is |
| --- | --- |
| `map/Jungle Commandos.scx` | The built map, ready to play |
| `map/Jungle Commandos/` | The StarDraft project: open `project.stardraft` to see and edit the triggers |
| `game/` | The Python files that write the project, its tests and the playing bot: see [`game/README.md`](game/README.md) |
| `docs/` | Design and system notes |
| `snd/`, `assets/`, `data/`, `index.html` | Sounds and the site |

`map/` is written by `game/build.py`. A change made in StarDraft is lost at the next build, so a lasting change belongs in `game/`.

## Docs

- [`docs/gameplay-loop.md`](docs/gameplay-loop.md): how the game plays
- [`docs/code-systems-map.md`](docs/code-systems-map.md): how it is built

## Local preview of the site

```bash
python -m http.server 8000
```
