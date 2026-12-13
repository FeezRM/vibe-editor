---
name: ig-cut
description: Review retakes, tighten pauses, fix clipped speech or convert a reviewed cut into a timed vibe-editor plan.
---

# Cut

Read the cut section of `docs/EDITING.md`. JOB is the project directory.

- Run `python vibe.py prepare JOB --rough-only`. Read review/takes.md in full. Listen across all proposed cuts, especially the first and last syllables, restarts and short calls to action. Compare adjacent versions of the same sentence. Prefer the clearest complete one and keep the setup for its payoff.
- Record source seconds in cuts.overrides.json. Give each removed aside or protected phrase a reason. Example `{"remove":[{"in":2.14,"out":3.92,"why":"abandoned take"}],"keep":[{"in":5.2,"out":5.9,"words":"try it","why":"audible closer missed by ASR"}]}`. Only supply words you heard. Use exact edges only for a listened-to boundary between joined words. Never trim a stop consonant to meet a pace metric.
- Run `python vibe.py prepare JOB`. Repair the first failing check and repeat. Read review/cut-script.md, replay flagged timestamps and compare the spoken cut to the intended meaning. If deliberate repetition is flagged, list the exact normalized phrase in said_twice_ok only after listening. Document why.
- For existing reviewed cuts with timed captions run `python vibe.py plan JOB`. If a draft lands in vibe.next.json, reconcile changes with vibe.json before rendering. Re-time every downstream event after timing changes. Leave all previous variants intact.
