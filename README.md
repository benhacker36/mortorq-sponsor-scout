# Sponsor Scout

A small tool for MorTorq that turns a messy list of prospective sponsor
leads into a prioritized outreach list, so whoever is doing sponsorship
outreach (currently: our sponsorship lead / mentor coordinating fundraising)
doesn't have to guess which lead to chase first.

## What it does

1. Loads a CSV of prospective sponsors (company name, industry, location,
   rough size, whether they've supported FRC/STEM before, whether we have
   an existing contact there).
2. Scores each one 0-100 on fit, using five weighted factors (see
   `DESIGN.md` for why these five and why weighted-sum).
3. Writes out a ranked CSV with a one-line plain-English rationale per
   sponsor, so you don't have to reverse-engineer *why* something ranked
   where it did.

## Who uses it

Whoever on the team is running sponsor outreach this season. Feed it
whatever lead list exists (even a rough one from a Google Sheet export) and
get back a prioritized call/email list instead of working the spreadsheet
top to bottom.

## Setup

Requires Python 3.9+.

```bash
git clone <this repo>
cd mortorq-sponsor-scout
pip install -r requirements.txt
```

No API keys or secrets are required to run this (see `.env.example` for
why that file still exists).

## Running it

```bash
python -m sponsor_scout.cli data/sample_sponsors.csv --out ranked_sponsors.csv
```

This prints the top 3 to the terminal and writes the full ranked list to
`ranked_sponsors.csv`. Point it at your own CSV once you have real lead
data — same column format as `data/sample_sponsors.csv`:

| column | required? | notes |
|---|---|---|
| `name` | yes | rows without this are skipped |
| `industry` | no | lowercase, e.g. `aerospace`, `software` |
| `city` | no | not currently scored, kept for reference |
| `distance_tier` | no | `local`, `regional`, or `national` |
| `employee_count` | no | integer |
| `prior_frc_or_stem_support` | no | `true`/`false` |
| `existing_relationship` | no | `true`/`false` |
| `notes` | no | free text, carried through but not scored |

Missing columns are fine — see `DESIGN.md` for how missing data is
handled (short version: neutral score, not zero, and it's called out in
the rationale).

## Running the tests

```bash
python -m pytest tests/ -v
```

See `TESTING.md` for what's covered and how to verify it by hand too.

## Repo layout

```
sponsor_scout/
  models.py    - the Sponsor data shape
  loader.py    - CSV -> Sponsor objects, handles messy/missing data
  scoring.py   - the actual ranking logic
  cli.py       - ties it together, command-line entry point
tests/         - pytest suite
data/          - sample input + example output
```

## Demo

See the linked demo video (to be added before submission) for an
end-to-end run against the sample data, including the rationale bug that
was found and fixed along the way (details in `TESTING.md`).

## Known limitations

See `DESIGN.md` — short version: `giving_capacity` is a rough proxy from
headcount, not real budget data, and the industry/adjacency lists are
hand-picked and could miss a real sponsor's industry label.
