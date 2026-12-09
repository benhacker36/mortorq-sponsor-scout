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

- Project setup: [d3e8cb0](https://github.com/benhacker36/mortorq-sponsor-scout/commit/d3e8cb0c77668a19bece144efa871e50bc2ce6b2)
- CSV loader and its tests: [72d4000](https://github.com/benhacker36/mortorq-sponsor-scout/commit/72d40004e9f9beb9eb1c4a277d7f596495151b4e)
- Scoring logic, rationale bug fix and tests: [716422a](https://github.com/benhacker36/mortorq-sponsor-scout/commit/716422a6cf51ae0e6f7fd926d71af1e5b24f0c7f)
- CLI and sample data: [038d1aa](https://github.com/benhacker36/mortorq-sponsor-scout/commit/038d1aa5bb1b40ab44f882c6bb298b314bb661aa)
- README, DESIGN, TESTING: [83d88d3](https://github.com/benhacker36/mortorq-sponsor-scout/commit/83d88d315b1cacd3059663a5620877b847092da2)
- CONTRIBUTING and AI_LOG: [631023d](https://github.com/benhacker36/mortorq-sponsor-scout/commit/631023d0f47a7766d267b245ffc04b4a00ae7392)
