# Learnings: chartwright

Procedural lessons for [SKILL.md](SKILL.md). Research findings live in [RESEARCH.md](RESEARCH.md); every change is logged in [CHANGELOG.md](CHANGELOG.md); test runs in [TESTS.md](TESTS.md); state in `evergreen.json`. Format and write-time gate: ../../protocol/PROTOCOL.md (LEARNINGS-FORMAT). Retired entries go to LEARNINGS-ARCHIVE.md with a reason.

Write an entry the moment a real signal happens: a user correction, the same error twice, a discovered workaround, an environment fact, a stated preference, a failed test or a failure in use. Check existing entries first (add / update / retire / none). Trigger and Hypothesis are required. Promote after three confirmations; retire when harmful > helpful.

## Active

### L-008 `temp-file-named-after-the-source` · 2026-12-22 · A temporary file named after the source can be the user's own file
- Trigger: `render --in x.mmd` unpacked the fenced block into `x.mmd` and deleted it; `render --in notes.md` did the same to a `notes.mmd` beside it. The comment in the code said "not the user's file".
- Hypothesis: the name was made with `with_suffix`, which looks new for `.md` sources, and the builder writes fenced blocks into `.mmd` files. No test looked at the folder after a render.
- Rule: write intermediate files into a temporary folder. A test of a command that writes files compares every other file in the folder before and after.
- Evidence: C-20261222-4; `test_render_leaves_the_users_files_alone` fails on 1.8.0.
- Scope: skill
- Status: active · helpful 0 · harmful 0 · last_confirmed 2026-12-22

### L-007 `known-answers-and-pictures` · 2026-12-22 · A builder that runs is not a builder that draws the data
- Trigger: 85 tests passed while pies dropped rows, months ran from April to September and every bar of a million was a syntax error.
- Hypothesis: the tests asked whether a string stood in the output, mostly for one tidy file; no test knew what the right chart was.
- Rule: for each builder, use small files whose right answer is known by hand (repeated rows, an empty cell, a negative value, a million, month names, ISO dates, labels such as 10-11, a comma in a name), check the numbers in the output, then draw it with the real library and look at the picture.
- Evidence: the number check found 258 odd results on 1.8.0; order, colour direction, invisible first series, hidden bars and time shifts showed only in the pictures.
- Apply: `RightNumbersTests` in tests/test_cw.py; a new builder or target gets a case in each of its loops and one look at a picture.
- Status: active · helpful 0 · harmful 0 · last_confirmed 2026-12-22

### L-002 · 2026-09-18 · A real README and a Word destination exposed CLI and reference gaps the fixtures never hit
- Former ID: date-style 20260918-3 (renumbered 2026-10-03, C-20261003-2)
- Trigger: two fresh-context runs on 2026-09-18 (another project's README; a .docx in a scratch folder), both passing on evidence but each hitting friction.
- Hypothesis: fixtures written inside the repo match what the builder already handles, so only an outside document with its own layout, flags in a natural order and an unplanned destination exposes the gaps.
- Evidence: `cw.py pick ... --json` failed (flag was global-only); `pick` scored beeswarm above bar because "each" matched "each country"; Mermaid bars autoscaled from 130, not 0; `render --target mermaid` left `.mmd.mmd` files; the references said "PNG path for documents" with no Word route, so the tester bridged to python-docx alone.
- Rule: eval the skill on a real document in another folder after every builder or reference change; fixtures inside the repo only prove the happy path. The full-suite rerun (T-20260918-4) added one more: monthly dates got fortnightly Vega-Lite ticks, now fixed with a month tickCount.
- Apply: fixed in C-20260918-8 (flags hoisted, GENERIC words, zero baseline, cleanup) and C-20260918-7 (`docx` target). Next real-document runs: a Google Sheet through the Sheets API and a PlantUML document.

### L-003 · 2026-09-27 · `pick --shape interval` found nothing; the shape from `cw data` found the timeline
- Former ID: date-style 20260927-1 (renumbered 2026-10-03, C-20261003-2)
- Trigger: a personal site's "first release to 2026 rebuild per package" chart. `cw.py pick --shape interval` returned no picks; `cw.py data` guessed `n,time,time`, and the same question with that shape ranked `timeline` first (13.75), then `gantt`.
- Hypothesis: `--shape` takes the knowledge base's shape strings only; an invented word silently matches nothing.
- Rule: run `cw.py data` first and pass its `shape_guess` to `pick`, as Step 2 says; never invent a shape name. The render target for a site with a strict CSP and theme tokens was server-rendered HTML and CSS, which is not a `cw.py build` target yet: a candidate for chartwright-curate.
- Evidence: markdavidrogers-web PR #14, `Pages/Shared/_KeptAlive.cshtml`.
- Scope: skill (Step 2) and the build targets
- Status: active · helpful 0 · harmful 0 · last_confirmed 2026-09-27

### L-001 · 2026-09-18 · A plugin installed mid-session is invisible to that session's Skill tool
- Former ID: date-style 20260918-1 (renumbered 2026-10-03, C-20261003-2)
- Trigger: every eval run in the creating session got "Unknown skill: chartwright" although `claude plugin install` had succeeded; testers fell back to reading SKILL.md and running cw.py by hand.
- Hypothesis: the skill registry is built at session start; subagents inherit it.
- Evidence: six tester runs on 2026-09-18, each with the Skill call failing and the skill absent from the available-skills list, while `claude plugin install` had reported success and the folder existed.
- Rule: trigger evals run from a session started after the install; same-session trigger results are recorded as inconclusive.
- Apply: after installing or renaming a skill, run evergreen-test from a fresh session; treat same-session trigger results as inconclusive, not failing.

### L-006 · 2026-11-19 · `cw.py` returns a non-zero exit only with --strict
- Trigger: a test expected `cw.main(["lint", spec])` to return 1 on a lie-factor fail and got 0.
- Hypothesis: a lint is expected to fail through its exit code; here one global flag decides that for every command.
- Rule: `main` returns 0 unless `--strict` is given, for every subcommand; scripts and CI that gate on lint call `cw.py --strict lint spec.json`.
- Evidence: C-20261119-1, the lint test of that day
- Apply: the build-and-verify Verify line and the test use `--strict`.

### L-004 · 2026-11-21 · `adjacent-contrast` fires on the recommended blue and orange pair
- Trigger: Abbott's 3:1 rule between touching segments flags #1f77b4 against #ff7f0e (about 1.9:1), the pair other checks recommend.
- Hypothesis: the two colours differ in hue and hardly in luminance, and the rule measures luminance.
- Rule: the fix is a 1-2 px white stroke between segments, not a new palette; the check stays a warning and fires only when the colour field exists in the data (a real stack).
- Evidence: about 1.9:1 measured for the pair, 2026-11-21; test_adjacent_contrast_needs_a_real_stack
- Apply: `lint_round7`, test_adjacent_contrast_needs_a_real_stack.

### L-005 · 2026-11-21 · Four-digit numbers pass `_is_time`
- Trigger: `CW data` called a users column (12000, 3100, 1450) mixed text, because 3100 and 1450 match the year pattern.
- Hypothesis: a pattern for years cannot tell a year from a count with four digits.
- Rule: in data checks, a value counts as a number whenever it parses, and a column is a date column only when every value is a date or the non-dates are not numbers.
- Evidence: the users column 12000, 3100, 1450 in `CW data`, 2026-11-21
- Apply: `data_checks`.
