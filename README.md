# Sponsor Scout

A small tool for MorTorq that turns a messy list of prospective sponsor
leads into a prioritized outreach list, so whoever is doing sponsorship
outreach (currently: our sponsorship lead / mentor coordinating fundraising)
doesn't have to guess which lead to chase first.

**Try it without installing anything:** [demo website](https://benhacker36.github.io/mortorq-sponsor-scout/demo/)

**Demo videos:**
[Raphael's demo](https://drive.google.com/file/d/1FEDvo7qkcsBRpzzg0mIiIK6kNl63Id15/view?usp=drivesdk) ·
[Ben's demo](https://drive.google.com/file/d/1_NS5hiuAfTjDL3dY-DGMtXkaOBlMfQnJ/view?usp=drivesdk)

**New here? Start with [`HOW_TO_RUN.md`](HOW_TO_RUN.md).**

Scope and acceptance criteria are in the
[kickoff issue (#4)](https://github.com/benhacker36/mortorq-sponsor-scout/issues/4).

Built for MorTorq (FRC Team 1515) by Ben and Raphael Ferrand, working
with Claude, an AI assistant. Much of it was done side by side on Ben's
computer, so the commits are under Ben's account. Ben came up with the idea
and the type of project; Raphael proposed the daily-updating live sponsor list and the demo
website. Claude wrote nearly all
of the code. `CONTRIBUTING.md` says who did what, and `AI_LOG.md` has the
full AI breakdown.

## What it does

1. Loads a CSV of prospective sponsors (company name, industry, location,
   rough size, whether they've supported FRC/STEM before, whether we have
   an existing contact there).
2. Scores each one 0-100 on fit, using five weighted factors (see
   `DESIGN.md` for why these five and why weighted-sum).
3. Writes a Word report that opens in Google Docs, with sections for best,
   good, maybe and weak matches, plus the full ranking as a CSV.

It can rank a list you typed yourself, or build the list from the sponsors
of every FRC team on The Blue Alliance. GitHub refreshes that second list
once a day.

## Demo website

[`demo/index.html`](demo/index.html), hosted with GitHub Pages at
https://benhacker36.github.io/mortorq-sponsor-scout/demo/

It runs the project's real Python scoring code (`loader.py`, `scoring.py`,
`models.py`) in the browser using Pyodide, so there's no second copy of the
scoring logic and no server. You can rank the sample list, the live Blue
Alliance list, or upload your own CSV, then click any sponsor to see how
its score adds up. It needs internet the first time it loads. The Word
report is still made by the command-line tool.

## Who uses it

Whoever on the team is running sponsor outreach this season. Feed it
whatever lead list exists (even a rough one from a Google Sheet export) and
get back a prioritized call/email list instead of working the spreadsheet
top to bottom.

## Setup

Requires Python 3.10+.

```bash
git clone <this repo>
cd mortorq-sponsor-scout
pip install -r requirements.txt
```

Ranking your own CSV needs no API key. The live list needs a Blue Alliance
key (see below).

## Running it

```bash
python -m sponsor_scout.cli data/sample_sponsors.csv
```

This prints the top 3 to the terminal, writes the report to
`sponsor_report.docx`, and writes the full list to `ranked_sponsors.csv`.
To read the report as a Google Doc, upload it to Google Drive and open it.

To rank your own list, use the same columns as `data/sample_sponsors.csv`:

| column | required? | notes |
|---|---|---|
| `name` | yes | rows without this are skipped |
| `industry` | no | lowercase, e.g. `aerospace`, `software` |
| `city` | no | not currently scored, kept for reference |
| `distance_tier` | no | `local`, `regional`, `national`, or `international` |
| `employee_count` | no | integer |
| `prior_frc_or_stem_support` | no | `true`/`false` |
| `existing_relationship` | no | `true`/`false` |
| `notes` | no | free text, carried through but not scored |

Missing columns are fine — see `DESIGN.md` for how missing data is
handled (short version: neutral score, not zero, and it's called out in
the rationale).

## Live data from The Blue Alliance

1. Log in at [thebluealliance.com](https://www.thebluealliance.com), open
   your Account Dashboard, and add a key under "Read API Keys".
2. In this GitHub repo, go to Settings > Secrets and variables > Actions,
   and save it as a secret named `TBA_API_KEY`. Never put it in the code.
3. The "Daily sponsor update" job in the Actions tab then runs once a day.
   It saves `data/live_sponsors.csv`, `data/live_ranked.csv` and
   `reports/sponsor_report.docx`.

To run it on your own computer:

```bash
export TBA_API_KEY=your_key
python -m sponsor_scout.live
python -m sponsor_scout.cli data/live_sponsors.csv
```

The Blue Alliance doesn't say what a company does or how big it is. Type
what you find into `data/known_companies.csv` (`industry`,
`employee_count`, `existing_relationship`, `website`). Put `true` under
`current_sponsor` for anyone already supporting us, so the report thanks
them instead of pitching them. The "About MorTorq" section of the report
comes from `data/about_mortorq.txt`; both files were filled in from
[team1515.com](https://team1515.com/) on Dec 10, 2026, so update them when
the site changes.

Don't edit `data/live_sponsors.csv`, because the next update replaces it.

Powered by [The Blue Alliance](https://www.thebluealliance.com).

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
  live.py      - downloads FRC teams and builds the live sponsor list
  names.py     - pulls company names out of official team names
  distance.py  - miles from MorTorq to a team, works offline
  scoring.py   - the actual ranking logic
  report.py    - writes the Word report
  cli.py       - ties it together, command-line entry point
tests/         - pytest suite
data/          - sample list, live list, and facts we looked up by hand
.github/       - the job that updates everything once a day
```

## Demo

Two demo videos are linked at the top of this README
([Raphael's](https://drive.google.com/file/d/1FEDvo7qkcsBRpzzg0mIiIK6kNl63Id15/view?usp=drivesdk)
and [Ben's](https://drive.google.com/file/d/1_NS5hiuAfTjDL3dY-DGMtXkaOBlMfQnJ/view?usp=drivesdk)),
showing an end-to-end run, including the rationale bug that was found and
fixed along the way (details in `TESTING.md`). You can also try it yourself
on the [demo website](https://benhacker36.github.io/mortorq-sponsor-scout/demo/).

## Known limitations

See `DESIGN.md` for the full list. The main ones:

- Company size is only a rough hint at how much they could give.
- Most live companies have no industry or size until someone looks them up.
- Some names on the live list aren't companies, so read before you email.
- Distance is to the nearest team a company sponsors, not to its office.
