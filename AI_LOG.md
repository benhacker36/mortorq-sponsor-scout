# AI Log

Tool used throughout: Claude (claude.ai app, voice and text, with code
execution).

Team: Ben and Raphael Ferrand. This log is written by Ben. A lot of the
Claude sessions were done with both of us side by side on my computer. The idea was mine: our team needs sponsors, and I wanted a
tool that helps us go after them in a smarter way. Raphael proposed the
daily-updating live sponsor list and a demo website for the tool. I told
Claude what we wanted at each step. See `CONTRIBUTING.md`.

**What I decided:**
- The problem, the scope, and the sponsor focus
- (Raphael) That the data should come from online and update daily
- To save the old version before rebuilding
- To include every FRC team and make distance part of the score
- That the output should be a real document with best, good and bad sections
- To use team1515.com for our team's information
- To fill in company sizes, and to put links to big and small companies first

**What Claude did:** it wrote nearly all of the code, tests and docs. It
proposed the five scoring factors, their weights and cutoffs, and how
missing data is handled. It also found The Blue Alliance as the data source.

I've gone through those details so I can explain and defend every one of
them, and any changes I make after reviewing get logged below.

---

## 2026-12-08: Choosing the project

**My idea:** a tool on the business side of robotics, to help connect
the team with investors and sponsors, because finding sponsors is a real
problem for us.

**What Claude added:** the assignment rewards tools that help the team
compete, so a pure business tool could lose points on Team Relevance.
It suggested shaping my idea into a sponsor-ranking script, modeled on
the assignment's own scouting example ("a script that loads match data
and ranks teams by one metric").

**What I kept:** the sponsor focus stayed mine; I took the "ranking
script" shape from Claude because it fit solo scope.

---

## 2026-12-08: Workflow plan

**Asked for:** a step-by-step plan covering every deliverable in the
assignment PDF, then a cleaner PDF version.

**Kept:** the plan. **Rejected:** the AI's advice to post the kickoff
issue first; I'd already talked with Nick about it.

---

## 2026-12-08: Scoring approach

**Asked for:** the full build.

**AI proposed:** weighted-sum scoring over five factors, with rules-based
tiering and a trained model as the alternatives (reasoning in
`DESIGN.md`).

**Kept:** weighted-sum. The deciding reason: we have no historical data
on which leads became sponsors, so a model would be fitting noise.

---

## 2026-12-08: Code and tests

**AI wrote:** `models.py`, `loader.py`, `scoring.py`, `cli.py`, the sample
CSV, and 18 tests.

**What went wrong and got fixed:** running the CLI on the sample data
showed a sponsor with a perfect score described as having a "weakest
factor" of 10/10. The AI had picked strongest/weakest by weighted
contribution instead of raw score. It switched to raw score and added
two regression tests. Its first version of one regression test was
itself wrong (used a company size that only scores 8/10) and had to be
fixed too. Full story in `TESTING.md`.

---

## 2026-12-08: Docs, and correcting the AI's own docs

**AI wrote:** `README.md`, `DESIGN.md`, `TESTING.md`, `CONTRIBUTING.md`.

**Rejected / corrected:** the first drafts contained claims that weren't
true:
- `TESTING.md` described a float-comparison bug "found on the first run."
  It never happened; the code was written with the tolerance check from
  the start. Removed, and reworded as a guard rather than a found bug.
- `DESIGN.md` said the weights were "based on what mentors said." No
  mentor was asked. Changed to say the weights are a judgment call that
  still needs a mentor check.
- `CONTRIBUTING.md` said I built everything myself, with no mention of
  AI. Rewritten to be upfront about it.

**Why it matters:** anything in the repo is something I might get asked
about in review, so it has to be true.

---

## 2026-12-08: Publishing to GitHub

**Asked for:** getting the repo onto GitHub. I created the empty repo
together with Claude in my browser, and Claude pushed the local commits.
The first push used a placeholder email, so GitHub didn't link the
commits to my account; Claude rewrote them to my GitHub email.
I also had Claude remove CONTRIBUTING.md, since my teacher said a solo
project doesn't need one.

---

## 2026-12-08: Future-work ideas

**My ideas:** a chatbot connected to our future team website, a command
that pulls up contact or background info for a sponsor, and an AI agent
that keeps the spreadsheet updated every couple of days.

**What Claude said:** building them now would add a lot of new code
(API keys, a server, new tests) for a solo project that already meets
scope, and an auto-updating agent could fill the sheet with wrong info.
It suggested writing them up as future work instead, with a human
approving any AI-suggested sponsor.

**What I kept:** I agreed to put them in DESIGN.md as future work and
check with Nick before building any of them.

---

## 2026-12-10: Live data and a real report

**My ideas:** make the data update daily from something online, save the old
version first in case the new one doesn't work, include every team instead
of only California and make distance part of the score, and output a real
document with best, good and bad sections instead of a plain CSV.

**What Claude added:** it found The Blue Alliance as the source and talked me
out of scraping random reports, because scraping breaks easily and can feed
in wrong facts. It chose the distance cutoffs, the points for how many teams
a company sponsors, and the score cutoffs for each section.

**How this fits the earlier plan:** this is the auto-updating idea from the
"Future-work ideas" entry above. It pulls from a public database instead of
using an AI agent, so nothing in the list is written by AI.

**What I changed:** Claude wanted to start with California teams only. I
told it to include everyone and let distance handle it.

**What went wrong and got fixed:** Raytheon's industry was ignored because
of a name mismatch. Details in `TESTING.md`.

**What I pointed out:** I pointed Claude to team1515.com for our team's info.
That showed the report was telling us to pitch Gene Haas Foundation, who
already sponsors us. Claude gave current sponsors their own section.

**First full run:** 3,842 teams came through, but the list had pets and
families in it, and Haas showed up as a new lead under other spellings.
Claude tightened the name cleanup and added tests from those real names.

**Company sizes:** I told Claude to stop listing giants like Boeing as
"Unknown." It looked up about 30 sizes and noted each source instead of
guessing. Walt Disney Imagineering and REV Robotics are only estimates.

**Links at the top:** I asked for links to the top big and small companies at
the start of the report. Claude made three lists (big, smaller, and nearby
with unknown size) and chose the cutoffs of 1,000 employees and 50 miles.

**Docs check:** I asked if the logs were up to date. Claude reread them and
found mistakes, like `DESIGN.md` calling company size the lowest-weighted
factor when existing relationship is lower (10% vs. 15%). Fixed.

**AI wrote:** `live.py`, `names.py`, `distance.py`, `report.py`, the daily
GitHub job, the new tests and these doc updates.

---

## 2026-12-10: Testing it myself

**What I did:** I set up a GitHub codespace on the `live-data` branch and ran
the tool. I added a fake company to the sample list, changed it from `local`
to `national`, and ran it again to check that distance affects the ranking.
It worked.

**Asked for:** steps for running it, in the repo and in a separate doc. Claude
wrote `HOW_TO_RUN.md` from the steps I had just used.

---

## 2026-12-10: Switching to the new version

**My call:** after testing it, I had Claude make the live version the main
one. The original is still saved on the `backup/csv-version` branch.

---

## 2026-12-16: Correcting who gets credit

Earlier entries in this log were written as if this were a solo project
and credit me with the idea for the live, daily-updating sponsor list
(Dec 8 and Dec 10 entries). That idea was Raphael Ferrand's, and he is my
teammate on this project. I'm leaving those entries as they were written
and correcting them here instead of rewriting them.

**Asked Claude for:** updating the README, this log's intro, DESIGN.md
and the kickoff issue to list both of us, and adding CONTRIBUTING.md
(required for teams).

---

## 2026-12-16: Demo website

**Asked for (Raphael's idea):** a website where someone can try the tool
without installing anything.

**What Claude built:** `demo/index.html`, hosted on GitHub Pages. It
runs our real Python files in the browser with Pyodide instead of
rewriting the scoring in JavaScript, so the website and the tests can't
disagree. Claude checked it in a headless browser: same scores as the
command line, the live list loads, and an empty CSV gives a clear error.

**What we changed:** the first version showed Python's raw error text
(class name and a temp file path) when a bad file was uploaded. Changed
it to a plain message.

---

## 2026-12-16: Raphael's CONTRIBUTING section

**Asked for:** help writing Raphael's "hardest problem" for CONTRIBUTING.md.
Claude drafted it from what the repo shows about the live data (the name
cleanup and the Raytheon mismatch, both in TESTING.md). Raphael read it
and approved it as his hardest problem.

---

## (Add entries here)

Add an entry for anything you change after reviewing, e.g. if you adjust
the weights, rewrite a section in your own words, or find something the
AI got wrong.
