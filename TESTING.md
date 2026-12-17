# Testing

## How to run the tests

```bash
pip install -r requirements.txt
python -m pytest tests/ -v
```

55 tests, all passing as of this writeup. No network access, no API keys,
no robot/hardware required — everything runs against in-memory data or
small temp CSV files the tests create themselves.

## What's covered

**`tests/test_loader.py`** (7 tests) — the messy-data-handling part:
- Well-formed rows load correctly
- A row missing `name` is skipped, not crashed on
- A non-numeric `employee_count` (e.g. a typo) becomes "missing" instead
  of raising
- A completely empty CSV raises a clear `EmptySponsorFileError`
- A CSV where every row is missing a name also raises that error (no
  silent empty output)
- Duplicate sponsor names get merged, keeping whichever row has more
  fields filled in
- A missing input file path raises `FileNotFoundError` (not some other
  unrelated error)

**`tests/test_scoring.py`** (11 tests) — the actual ranking logic:
- Default weights are valid (sum to 1.0). This guards a float-precision
  trap: the five default weights add up to `0.9999999999999999`, not
  exactly `1.0`, so the check uses a tolerance instead of `==`
- Weight validation rejects wrong keys and totals that don't sum to 1.0
- A strong-fit sponsor scores high, a weak-fit one scores low
- A sponsor with everything missing gets exactly 50.0 (neutral on every
  factor), not 0 — missing data shouldn't look like "actively bad"
- The rationale text correctly calls out missing fields
- Ranking sorts descending by score
- Changing the weights measurably changes the outcome (proves the
  weights are actually wired up, not just decorative)
- Two regression tests for the rationale bug below

**`tests/test_live.py`** (29 tests) — the live data:
- Company names are pulled out of messy team names correctly, including
  "Loza & Loza LLP", which has an "&" of its own
- One company spelled different ways counts once
- Distance works, and falls back to the city when a ZIP code is missing
- Closer companies and companies with more teams score higher
- A bad download, a missing key or a crash never replaces the last good list

**`tests/test_report.py`** (8 tests) — the Word report:
- Every section and company shows up, and the score cutoffs are right
- Every link inside the report lands on a real spot
- Unknown facts are listed as things to look up, never made up
- Long lists are cut off so the document stays readable

## A real bug that was found and fixed

**Found while running the CLI against the sample data (the unit tests
all passed and missed it):** the rationale text picked
"strongest factor" and "weakest factor" by *weighted contribution*
(`score * weight`) rather than by raw score. For a sponsor that scored a
perfect 10/10 on every single factor, this produced:
`"Weakest factor: Existing relationship (10/10)"` — describing a
perfect score as the weakest thing about the sponsor, just because that
factor happens to have the lowest weight (0.10). This only showed up
because `Cascade Manufacturing Co` in the sample data happens to score
perfectly across the board — none of the unit tests used an all-perfect
sponsor, so it slipped through. Fixed by ranking factors on raw 0-10
score instead of weighted contribution, and by omitting the "weakest"
line entirely when every factor is tied. Two regression tests cover
this: `test_rationale_has_no_weakest_factor_when_all_scores_tied` and
`test_rationale_weakest_factor_uses_raw_score_not_weight`.

While writing the regression test, the first version of the test itself
was wrong: it used `employee_count=200`, which only scores 8/10 on giving
capacity, so the sponsor wasn't actually all-10s and the test failed.
Fixed the fixture to `300` (which scores 10/10). Worth knowing: a failing
test can mean the test is wrong, not the code.

**Takeaway:** this bug is a reminder
that unit tests on synthetic data aren't a substitute for running the
tool against something resembling real input — the sample CSV surfaced a
case the hand-picked test fixtures didn't.

## Second bug: a company's facts were ignored

**Found by running the live code on real team names, not by a test.**
Raytheon came out with a blank industry even though
`data/known_companies.csv` said "defense". The tool shows the company as
"RTX (Raytheon)", but that spelling wasn't in its own list of nicknames, so
the two never matched. That dropped Raytheon from 87.5 to 72.5, which moved
it from "Best matches" to "Good matches". Fixed by adding the spelling.
`test_every_hand_entered_company_matches_its_live_name` covers it.

## Third bug: pitching our own sponsor

**Found by checking the report against team1515.com.** Gene Haas Foundation
already sponsors us, but the report put it under "Who to contact first".
The tool had no way to know who our sponsors are. Fixed by marking them in
`data/known_companies.csv` and giving them their own section with no rank.
`test_current_sponsors_are_not_pitched` covers it.

## What's NOT covered / manual verification

- The CLI's printed top-3 summary and exit codes aren't unit tested
  directly, but running `python -m sponsor_scout.cli data/sample_sponsors.csv`
  and checking that Cascade Manufacturing Co comes out first with a
  perfect 100 is part of the demo video.
- **Cleaning was checked by hand on the first full run** (Dec 10, 2026:
  3,842 teams). Reading the results turned up pets, families and FIRST
  itself listed as companies, and Haas split into several spellings. The
  worst ones are fixed and tested. With thousands of names, some junk is
  still in there.
- **The real Blue Alliance download isn't covered by the tests.** They use
  made-up teams whose names copy real formatting, so they run without
  wifi or a key. The real check is the "Daily sponsor update" job in the
  Actions tab: open a run and read how many companies and teams it found.
- Ranking a CSV you already have still works with no internet.
- **The demo website isn't unit tested; it was checked in a headless
  browser (Dec 16, 2026).** It runs the same `loader.py` and `scoring.py`
  the tests cover, so the scores can't drift from the command line. To
  check it yourself: open the demo, confirm Cascade Manufacturing Co is
  first with 100 and Apex Aerospace second with 90 (same as the CLI),
  click Apex to see 30 + 25 + 20 + 12 + 3 = 90, load the live list
  (about 9,450 sponsors), and upload a CSV with only a header row to see
  the "No usable sponsor rows" message instead of a crash. On a phone
  the page fits the screen without sideways scrolling.
