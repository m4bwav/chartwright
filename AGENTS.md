# AGENTS.md

Rules for any AI agent (Claude Code, Copilot, Cursor, Codex) working in this repository. `CLAUDE.md` and `.github/copilot-instructions.md` only point here.

## What this is

A plugin: two skills under `skills/`, a chart knowledge base under `kb/`, one CLI at `scripts/cw.py`, tests under `tests/`. The README has the layout and the CLI. Handoff notes, decisions and the log are under `ai-docs/` (start with `ai-docs/HANDOFF.md`).

## Rules

- The knowledge base is the product. Edit `kb/charts/*.md` and `kb/targets/*.md` by the schema in `kb/SCHEMA.md` and the standard in `ai-docs/notes/kb-authoring-brief.md`; then run `python scripts/cw.py --strict validate` and `python scripts/cw.py index`. Never edit `kb/INDEX.md` or `kb/index.json` by hand.
- `scripts/cw.py` stays standard-library Python that runs on Windows, macOS and Linux. Optional renderers are imported lazily and their absence is a message, not a crash.
- Every change to the CLI has a test in `tests/test_cw.py`; run `python -m unittest discover -s tests` before committing. Tests must pass on a machine with no optional renderer (they skip, not fail).
- Every change is logged: the skill's `CHANGELOG.md` for skill or knowledge changes, the root `CHANGELOG.md` for the plugin version, a file in `ai-docs/log/` for the session (see its README). Bump the version in `.claude-plugin/plugin.json` (semver: knowledge additions are minor, fixes are patch, schema or CLI breaking changes are major) and tag the repo to match, then publish a GitHub Release for the tag (`gh release create vX.Y.Z --title "chartwright X.Y.Z" --notes-file <changelog section>`); a pushed tag alone does not show under Releases.
- `directory/` is a built copy for a plugin directory that takes no scripts. After a change under `skills/` or `kb/`, to `README.md` or to the version, run `python dev/build_directory.py`; a test fails while the copy is behind. Research notes, lessons and the other upkeep records alone may wait for the next rebuild. `dev/directory_copy.py` is the same file in seven plugins: change it in unity-agent, which has its tests, then copy it.
- Research beats recall: chart library versions, syntax and host support change; the skills are evergreen units, so refresh through the evergreen plugin (`evergreen-refresh`) rather than editing versions from memory. Record sources with dates.
- No AI attribution anywhere: no Co-Authored-By trailers, no "generated with" lines in commits, PRs or files.
- Prose style in knowledge files: plain, short sentences, no em dashes, cite by author-year, say when something is unverified.
