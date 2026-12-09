# Design

## The problem

MorTorq needs sponsors every season, and outreach effort is limited
(mentors and students doing this on top of everything else). Leads
accumulate in a spreadsheet with no consistent way to decide who to
contact first — it tends to default to "whoever we thought of most
recently" rather than "whoever is the best fit." The team has also never
systematically tracked *why* a lead is or isn't promising, so the same
weak leads get re-chased season after season.

## Who it's for

Whoever runs sponsorship outreach for the team this season. The output is
meant to be handed to a person who is not a programmer — a ranked list
with a plain-English reason, not a dump of raw numbers.

## Approaches considered

### 1. Weighted-sum scoring (chosen)

Each sponsor is scored 0-10 on five factors (industry fit, prior
FRC/STEM support, geographic proximity, giving capacity, existing
relationship), each factor is multiplied by a fixed weight, and the
weighted scores are summed to a 0-100 total.

**Why this one:** every score can be explained as a sum of named,
inspectable parts ("this sponsor ranked low mainly because of geographic
proximity"). The weights are a single, easy-to-point-at place to tune if
the team's priorities change next season (e.g. if we suddenly care a lot
more about proximity because we can't travel far for pickups/drop-offs).
It also degrades gracefully with missing data (see below), which matters
a lot here because real lead lists are never fully filled in.

### 2. Rules-based tiering (e.g. if/else into Tier A/B/C)

A sponsor would be sorted into a tier based on a chain of conditions
(e.g. "local AND prior STEM support AND aligned industry -> Tier A").

**Why not:** tiering is fine for a small number of hard rules, but gets
unreadable fast once more than two or three factors interact, and it's
genuinely harder to explain *why* two sponsors in the same tier are
ordered relative to each other (tiering doesn't produce a continuous
score, so breaking ties within a tier needs yet another rule). It's also
more brittle to tune — moving a condition's threshold can jump a sponsor
two tiers at once in a way that's hard to predict without re-running
everything.

### 3. A trained model (e.g. logistic regression on past sponsor outcomes)

Score sponsors using a model trained on historical data: which past leads
actually became sponsors.

**Why not:** we don't have the data this needs. MorTorq doesn't have
years of labeled "did this lead convert" data, and with only ~20-50 leads
in a typical season, a model would be fitting noise, not learning a real
pattern. This might become viable in a few seasons once there's a real
historical record (the tool could log outcomes toward that), but it's the
wrong choice for this season specifically.

## Why weighted-sum, concretely

The five factors and their weights (in `scoring.py`, `DEFAULT_WEIGHTS`):

| Factor | Weight | Why this weight |
|---|---|---|
| Industry fit | 0.30 | Strongest actual predictor of interest in an FRC team specifically |
| Prior FRC/STEM support | 0.25 | A company that's already given to STEM/robotics is a known-warm audience |
| Geographic proximity | 0.20 | Local sponsors are easier to maintain relationships with, invite to events, etc. |
| Giving capacity (company size) | 0.15 | Matters, but it's a weak proxy (see limitations) so it's not weighted heavily |
| Existing relationship | 0.10 | Valuable but rare in a cold lead list; low weight so it doesn't dominate when absent |

These weights are a judgment call, not derived from data, and they
haven't been checked with the team's mentors yet (that's a good next
step before using this at the start of a season). They're intentionally a single
named constant (`DEFAULT_WEIGHTS`) rather than scattered through the
code, specifically so they're easy to question and change.

## Handling missing data

Real sponsor-lead CSVs are never fully filled in. Rather than:
- crashing on missing fields, or
- scoring a missing field as 0 (which would unfairly tank a sponsor just
  because we haven't researched them yet),

a missing field gets a neutral score (5/10) for that factor, and the
sponsor's rationale explicitly says which fields were defaulted
("Scored with neutral defaults for missing: employee_count"). This keeps
a thin lead from being unfairly buried, while still being transparent
that the score is less certain.

## Known limitations

- **Giving capacity is a size proxy, not real budget data.** A 40-person
  engineering firm that loves STEM outreach can out-give a 2,000-person
  company with no local ties. This is why it's weighted lowest (0.15),
  but it's still a real limitation worth fixing if better data (e.g.
  actual past-giving amounts) becomes available.
- **Industry alignment lists are hand-picked** (`ALIGNED_INDUSTRIES` /
  `ADJACENT_INDUSTRIES` in `models.py`) and could miss how a real sponsor
  describes their own industry (e.g. "advanced manufacturing" vs.
  "manufacturing"). Worth normalizing/fuzzy-matching in a future version.
- **No feedback loop yet.** The tool doesn't currently record whether a
  highly-ranked sponsor actually converted, so there's no way yet to
  check the weights against real outcomes. Logging outcomes is the
  natural next step and would also make approach #3 (a trained model)
  viable down the line.
- **It doesn't find new sponsors, it only ranks the ones we've found.**
  The ranking is only as fresh as the spreadsheet. If a new company
  shows up or an old one changes, someone on the team has to add or edit
  that row and rerun the tool. Rerunning reshuffles the ranking right
  away, but nothing updates on its own.
- **`city` is collected but not scored** — only `distance_tier` is. Kept
  `city` in the data model for human reference and potential future use
  (e.g. actually computing distance), not scoring.

## Future work (ideas for next season)

These came up while building v1.0. They're deliberately left out of this
version, with the reason for each.

- **Sponsor lookup command.** Type something like `info Cascade
  Manufacturing` and get that sponsor's full row, notes and contact
  details back from the spreadsheet. Small, offline, and easy to test;
  the most realistic next addition.
- **Auto-suggesting new sponsors.** An AI agent that searches for new
  potential sponsors every few days and proposes rows to add. A
  teammate approves each suggestion before it gets scored, because AI
  tools can get facts wrong (made-up contacts or giving history) and a
  bad row would quietly skew the whole ranking. Needs a server to run on
  a schedule and a paid API key, which is why it isn't in v1.0.
- **Chatbot on the team website.** Once MorTorq has its own site, put a
  chat box on it so someone can ask "who should we contact first?" and
  get the ranked list in plain English. Depends on the website existing
  first.
- **Web lookups for background info.** Pulling company background from
  the web. Left out because it needs an API key, breaks without wifi at
  an event, and returns messy results.
