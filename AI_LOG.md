# AI Log

Tool used throughout: Claude (claude.ai app, voice and text, with code
execution). Honest summary: the AI wrote nearly all of the code, tests,
and docs. My job was picking the project, steering scope, and making sure
I can explain every part of it.

---

## 2026-12-08: Choosing the project

**Asked for:** help picking a final project. My first idea was a tool
to help link the team with investors.

**What the AI said:** the assignment rewards tools that help the team
compete, so a pure business tool could lose points on Team Relevance. It
suggested reframing it as a sponsor-ranking script, modeled on the
assignment's own scouting example ("a script that loads match data and
ranks teams by one metric").

**Kept / changed:** kept the reframe. The topic (sponsors) is still mine
because our team actually needs sponsors; the "ranking script" shape came
from the AI.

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

## (Add entries here)

Add an entry for anything you change after reviewing, e.g. if you adjust
the weights, rewrite a section in your own words, or find something the
AI got wrong.
