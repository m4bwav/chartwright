## [2026-12-22] update | cw.py build checked against known answers in every target; Mermaid host versions; refresh R-20261222-2

What changed: `CHANGELOG.md` (Unreleased), skills/chartwright/CHANGELOG.md C-20261222-2 and C-20261222-3.

- Of the open points in `ai-docs/notes/2026-12-20-wiki-run/2026-12-20-github-wiki.md` these are done: the lint that failed the plugin's own calendar and year bump (1), the relative `--in` (2), the order of quarters and weekdays (5), and the stale schedule in SKILL.md with the old log name in AGENTS.md and CLAUDE.md (6). Open: BrokenPipeError with `| head` on Linux (3), and 4, 7 and 8.
- Observable Plot draws nothing when a date axis is given a domain of strings.
- GitHub's Mermaid version stands in the script its viewer loads; no announcement names it.
- `soffice --version` on Windows opens the program and does not return; use `--headless` with an own `-env:UserInstallation`.
- LibreOffice stood in for Excel and PowerPoint. The Google Sheets request was read against the API reference and not sent.
