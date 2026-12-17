# Contributing

Team: **Ben** (GitHub: benhacker36) and **Raphael Ferrand**.

## How we worked

A lot of this project was built side by side on Ben's computer: one of us
typing into Claude, both of us deciding what to build. That's why every
commit is under Ben's account. The sections below say whose idea and
decision each part was, not just whose keyboard it came from.

Claude (an AI assistant) wrote nearly all of the code. `AI_LOG.md` covers
what we asked for and what we kept, changed or rejected.

## Ben

**Owned:** the original idea and type of project (a sponsor-ranking tool
for MorTorq), the scoring core, the CSV loader, the tests and the docs.

**Main commits:**
- [`e2e3bf5`](https://github.com/benhacker36/mortorq-sponsor-scout/commit/e2e3bf5) Sponsor model and CSV loader that handles missing or bad fields, with tests
- [`3e1a97a`](https://github.com/benhacker36/mortorq-sponsor-scout/commit/3e1a97a) Weighted-sum scoring, weight validation and rationale text
- [`35f9eca`](https://github.com/benhacker36/mortorq-sponsor-scout/commit/35f9eca) Command-line entry point and sample data
- [`af6b907`](https://github.com/benhacker36/mortorq-sponsor-scout/commit/af6b907) README, DESIGN and TESTING docs

**Hardest problem:** the "weakest factor" bug. The rationale labeled a
sponsor with a perfect 10/10 on every factor as having a "weakest factor"
of 10/10, because it compared weighted points instead of raw scores. All
the unit tests passed. It only showed up when running the tool on the
sample data. Fixed by comparing raw scores and skipping the line when
every factor ties, with two regression tests. Full write-up in TESTING.md.

## Raphael Ferrand

**Owned:** the idea and direction for the live, daily-updating sponsor
list (built from The Blue Alliance), and the demo website
(`demo/index.html`).

**Main commits** (made on Ben's computer and account while working
together):
- [`03e6dc2`](https://github.com/benhacker36/mortorq-sponsor-scout/commit/03e6dc2) Daily live sponsor data, distance scoring and a Word report
- [`db9d68e`](https://github.com/benhacker36/mortorq-sponsor-scout/commit/db9d68e) Current sponsors kept separate from leads
- [`26bc6da`](https://github.com/benhacker36/mortorq-sponsor-scout/commit/26bc6da) Cleaned up company names from the first full run

**Hardest problem:** turning The Blue Alliance's team names into a clean
list of companies. FIRST lists a team's sponsors inside one long official
name (sponsors split by slashes, then "&" and the school). On our first
full run (3,842 teams), the "companies" included pets, families, schools
and FIRST itself, and the same company showed up as separate leads under
different spellings (Haas appeared several times). Raytheon lost its
industry info because the tool spelled it "RTX (Raytheon)" and our facts
file didn't, which dropped it from Best to Good matches. No unit test
caught either one; we found them by reading the real output. We fixed the
worst cases and turned those real bad names into tests. A perfect filter
isn't possible with thousands of names, so some junk still gets through,
which is listed as a known limitation in DESIGN.md.
