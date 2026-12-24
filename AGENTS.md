# AGENTS.md - Aiur Survival Map

## Repository Workflow

- This repo is `nyx371/jungle-survival-map`. The website is the Claude artifact "Aiur Survival", <https://claude.ai/artifact/FASUKoKV6HhHh7N4Aug3xx> (slug `72b15511-5e8e-4571-b9e5-317ca937322d`). The HTML, CSS, JS, JSON and MD files here are its source.
- Push changes directly to `main` immediately.
- To update the website: `python game/make_site.py`, `python game/pack_site.py`, then publish the changed files of `dist/site` to the artifact (publish_files, with its slug). Keep the site's design.
- Ignore the old GitHub Pages site: it stays as it was, and a push does not deploy it.
- Do not open PRs for this repo unless K explicitly asks for one.
- After code/UI/content changes, run the smallest meaningful validation before pushing, for example:
  - `node --check app.js`
  - parse/check `index.html`
  - validate JSON files in `data/`
  - serve locally and fetch `/`, `styles.css`, and `app.js` when practical
- Include the current Discord/thread context in commit messages or notes when it helps explain the change.

## Product Notes

- For epScript/eudplib implementation, prefer `EUDVariable`/array-backed state over death counters for new gameplay state; reserve death counters for native trigger interoperability or API-specific needs.
- The site is both a design/planning page and source browser for the Aiur Survival StarCraft map.
- Keep Home/System visuals mobile-friendly and readable.
- Prefer concrete gameplay diagrams, symbols, and visual callouts over plain text when explaining key systems.
- The map is generated: edit `game/*.py`, build with `game/build.py`, test with `game/test_game.py`, and then copy the release build to `map/`. See `game/README.md`.
