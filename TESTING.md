# Testing

## How to run the tests

```bash
pip install -r requirements.txt
python -m pytest tests/ -v
```

18 tests, all passing as of this writeup. No network access, no API keys,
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

## What's NOT covered / manual verification

- The CLI's printed top-3 summary and exit codes aren't unit tested
  directly, but running `python -m sponsor_scout.cli data/sample_sponsors.csv`
  and eyeballing the output against `data/ranked_sample_output.csv` is
  part of the demo video.
- No live network/API involved, so there's no "no wifi at the venue"
  failure mode to simulate for this particular tool — it's a pure
  offline CSV-in, CSV-out pipeline, which is itself a deliberate
  real-world-constraint choice (no dependency on connectivity at an
  event). That tradeoff is also noted in DESIGN.md.
