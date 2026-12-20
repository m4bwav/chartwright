---
title: Chart gallery added and the GitHub wiki updated from 0.8.4 to 1.7.0
kind: note
date: 2026-12-20
verified: 2026-12-20
stale_after: 2027-06-20
tags: [wiki, gallery, docs, 1.7.0, 1.7.1, github]
summary: "the wiki's Gallery (83 chart types on 11 pages), how its pictures and pages are generated, the update of the other pages for 1.7.0, how every example was verified on Linux, what was found wrong, and how to update the wiki next time"
---

# Chart gallery and wiki update, 2026-12-20

Follows `ai-docs/notes/2026-10-03-wiki-run/2026-10-03-github-wiki.md` (the first wiki, for 0.8.4). Written by wikiwright's rules (skill 1.4.0: gallery items carry a description before and the command after, long galleries split into category pages).

## Summary

- Gallery: `Gallery.md` (index with a thumbnail per group and an A to Z list) and 11 group pages, 83 chart types, one picture each in the wiki's `images/` folder (6.0 MB). Every item has the chart's question and "excels at" line, what the picture shows, the picture, the command that made it, a formula, and notes from the kb entry (family, first "when not to use" line, first substitute, evidence, limits, target support, dated notes).
- The pages and pictures are generated: `python dev/build_gallery.py images --out <wiki>/images` and `python dev/build_gallery.py pages --wiki <wiki>` from `examples/gallery/gallery.json`. 29 pictures come from `cw.py build` (Vega-Lite), 8 from hand-written Vega-Lite specs taken from the kb recipes, 46 from hand-written matplotlib scripts. All sample data is invented and each picture carries a source line saying so; `tile-grid-map.py` uses the US Census Bureau regions.
- Other pages: Home, sidebar, footer, Commands, Recipes, Getting-Started, Development, Versions-and-Upgrading, How-Charts-Are-Picked-And-Built, How-The-Skills-Work, Render-Targets, Install-Python and Install-Node were updated from 0.8.4 to 1.7.0.
- While the `chart-gallery` branch is unmerged, the gallery pages were generated with `--ref chart-gallery`, so their source links and clone command name the branch. After the merge run `pages` again without `--ref`, update the footer, Home and the last line of the Versions table note, and push the wiki.

## Where the pages are

`../chartwright.wiki`, branch `master`, remote https://github.com/m4bwav/chartwright.wiki.git. LF, no BOM.

The session that wrote the pages could not push to the wiki repository (its git access covered `m4bwav/chartwright` only). The finished wiki commit (81ed1c6, on top of the wiki's 77c866c) is parked on the branch `wiki-chart-gallery` of the main repository. To publish it: in a clone of the wiki, `git pull https://github.com/m4bwav/chartwright.git wiki-chart-gallery`, then `git push`. Delete the holding branch afterwards. Until then the README's gallery thumbnails, which load from the wiki, show nothing, and `wikiwright.py live` has not been run.

## How the examples were verified

`2026-12-20-wiki-verify.py` is the 2026-10-03 script with the tag bumped to v1.7.0, `examples/` and `dev/` added to the copied folders, and new cases: `cmd-pick-caution`, `cmd-data-warnings`, `cmd-lint`, `cmd-build-story`, `cmd-build-log`, `cmd-dot-plot`, `gallery-check`, `gallery-built`, `gallery-hand-written`, `gallery-all`. It ran on Linux (Python 3.13.18; vl-convert 1.9.0, matplotlib 3.11.2, python-pptx 1.0.2, openpyxl 3.1.5, python-docx 1.2.0) against a fresh clone of the `chart-gallery` branch at 71491be; later commits on the branch change formula wording in the manifest and these notes only. Saved output: `2026-12-20-wiki-verify.out.txt`.

`wikiwright.py check --version 1.7.0`: 0 errors, 1 warning (Commands is 427 lines; it already drew the warning at 319). `outputs`: 114 checked, 0 missing, 15 skipped. `snippets`: 0 missing. Unit tests: 69 pass (62 before; 6 new in `tests/test_gallery.py`, 1 for the `dot-plot` slug). `--strict validate` clean. Every Vega-Lite spec of the gallery went through `cw.py lint`.

Not run this time: the Python 3.9 pass (no 3.9 interpreter on the machine; the two no-renderer transcripts on Commands and the `advice` block on Getting-Started are kept from 2026-10-03 and marked), `gh skill install` (the gh here has no `skill` command; transcript kept and marked), the Claude Code install and update transcripts, everwrite's `tells.py`, and `wikiwright.py live` is recorded in the session report, not here. `build-and-verify.md` was not re-read against How-The-Skills-Work line by line.

## Found while building the gallery

Fixed in this change:

1. `cw.py build --target vega-lite` did not know the kb slug `dot-plot` (only `dot`).
2. kb recipe, sparkline (vega-lite): `"config": {"axis": null}` leaves both axes drawn; `"axis": null` per channel removes them.
3. kb recipe, density (vega-lite): the coloured areas stack unless y has `"stack": null`.
4. kb recipe, error bars (vega-lite): `"sort": "-x"` gives alphabetical order across the two layers; sort by the mean field.
5. README: "about 80 chart types" (83); the `new-chart horizon` example fails because the file exists; `python-docx` was missing from the renderer lists; `lint` and the 1.4.0 and 1.7.0 build flags were not in the CLI block.
6. The root `plugin.json` said 1.6.0 while `.claude-plugin/plugin.json` said 1.7.0. `directory/` had not been rebuilt since some skill and kb changes; `dev/build_directory.py` was run.

Not fixed, for the maintainer:

1. `cw.py lint` fails the builder's own calendar heatmap (`uneven-time` on both axes, which are week and weekday time units typed ordinal), and fails a bump chart whose periods look like years (`2022` to `2026`): the gallery's bump uses "Round 1" to "Round 5" for that reason.
2. `render` for matplotlib, pptx, xlsx and docx runs the script from the output's folder, so a relative `--in` is not found when `--out` is in another folder (`can't open file`). The Recipes page says to give a full path.
3. On Linux, `cw.py ... | head -N` can end with a `BrokenPipeError` traceback after the lines asked for (seen with `validate | head -3` and `build | head -1`). The verify script now uses `grep` and `tail`.
4. On Linux, `cw.py note`, `tested`, `index` and the unit tests rewrite the kb's CRLF files with LF, which shows every line as changed. The changed files were converted back before committing.
5. The Vega-Lite builder sorts a nominal axis alphabetically where it does not sort by value: "Q1 2025" labels come out as Q1, Q1, Q2, Q2 (the gallery uses "2025 Q1"), and weekday rows of a heatmap lose their order. Box plot and strip labels are drawn rotated for three categories. The waterfall has no total bar.
6. `skills/chartwright/SKILL.md` says "currently every 6 days, next due 2026-11-10"; `evergreen.json` says 3 days and 2026-12-21. `AGENTS.md` and CLAUDE.md still name `ai-docs/log.md`; the log is the `ai-docs/log/` folder.
7. No Linux result is in any target's `tested:` record. The run here would support `cw.py tested vega-lite --platform Linux ...` and the same for matplotlib, pptx, xlsx and docx (files written, none opened in their programs).
8. Commands is long enough for wikiwright's page-length warning; `lint` could move to its own page.

## Gotchas

- The wiki pages' console blocks were refreshed from the new output by matching each block's commands, in order, inside one case of the output. A repeated command (`echo $?`, `--strict validate`) matches several places; the nearest to the page's current text was taken, and the two Python 3.9 blocks had to be restored by hand.
- Pictures are PNG at `--scale 1.2` (Vega-Lite) and 720 by 420 pixels (matplotlib) to keep the wiki's `images/` folder near 6 MB.
- `.gitignore` ignores `*.png` and `*.svg` in the main repository, so a picture left in the root by a gallery command does not show in `git status`.

## Updating the wiki later

1. `git -C ../chartwright.wiki pull --ff-only`.
2. Fresh clone, then `python 2026-12-20-wiki-verify.py <clone> > new.txt` and `wikiwright.py diffout 2026-12-20-wiki-verify.out.txt new.txt`. Expect noise in the pptx, xlsx and docx byte counts, the test timing and the dates in the authoring case. Bump `v1.7.0` in the gs-copy-route case.
3. After a kb or manifest change: `python dev/build_gallery.py check`, `images --out ../chartwright.wiki/images`, `pages --wiki ../chartwright.wiki`.
4. `wikiwright.py outputs`, `snippets`, `check --version <v>`; commit, push, `wikiwright.py live m4bwav/chartwright ../chartwright.wiki`.

Pages naming the version, commit or counts: _Footer, Home (last line, 83 chart types), Gallery (83, 29 and 54), Getting-Started (`--branch v1.7.0`, the dated 0.8.4 transcripts), Versions-and-Upgrading (table and the note under it), How-The-Skills-Work (due date, intervals), Render-Targets (tested records, the two run dates), Commands and Recipes (run date, Python and renderer versions), Development (69 tests, eval run T-20261014-1).
