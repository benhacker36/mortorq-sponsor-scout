# Contributing

Solo project by Ben, built with heavy AI assistance (Claude). See
`AI_LOG.md` for exactly what the AI wrote and what was decided or changed.

## What's in the project

- `sponsor_scout/models.py`: the `Sponsor` data shape and the
  hand-picked industry alignment lists
- `sponsor_scout/loader.py`: CSV loading with defensive handling of
  missing names, malformed numbers, empty files, and duplicate entries
- `sponsor_scout/scoring.py`: the weighted-sum scoring logic, weight
  validation, and rationale generation
- `sponsor_scout/cli.py`: command-line entry point tying it together
- `tests/`: 18 pytest tests across loader and scoring
- `data/sample_sponsors.csv`: realistic-looking sample lead data used
  for both testing and the demo
- `README.md`, `DESIGN.md`, `TESTING.md`, `AI_LOG.md`: the doc set

## Hardest problem

Handling missing data without either crashing or quietly lying about
it. Requiring every field is unrealistic (real lead spreadsheets are
never fully filled in), and scoring a missing field as 0 unfairly tanks
a sponsor just because nobody has researched them yet. The answer was a
neutral 5/10 default plus calling out the defaulted fields in the
rationale text, so the score stays fair and stays honest about what it
doesn't know.

The rationale bug in `TESTING.md` (a perfect 10/10 score labeled as the
sponsor's "weakest factor") was the main bug found and fixed.

## Links to main work

(Add commit/PR links here after pushing to GitHub.)
