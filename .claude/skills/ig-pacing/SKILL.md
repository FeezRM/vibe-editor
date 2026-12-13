---
name: ig-pacing
description: Smooth abrupt zooms, correct drifting framing, and time emphasis to a speaker across cuts.
---

# Pacing

Read the camera section of `docs/EDITING.md`. Review the source in motion with sound and mark where the viewer should notice a change.

- Use track for a single visible speaking face. Use locked for an intentionally composed shot, a screen recording or an unreliable subject match. Check the 9:16 center crop before accepting locked. For an off-axis speaker who leaves the crop, reframe the source or choose a better take.
- Start with no emphasis. Pick only major reveals or a final payoff. Put their timeline peak frames in emphasis, at least five seconds apart. Avoid a second cue where a panel change already carries the moment. Leave enough lead for a slow push. The renderer owns the easing and keeps the lens moving continuously over cuts.
- Run `python vibe.py check JOB`. After rendering read review.json, including tracking coverage, shot eyeline span, zoom step and warnings. Replay hard cuts, the lead-in and release around each peak, nods and the first and last second. Inspect eye height, headroom, mouth clearance and unwanted lateral slides.
- If movement distracts, remove the least justified peak. A framing warning calls for rechecking source and crop. Never chase the speaker with manual per-frame fixes or hide an awkward speech cut with a snap zoom.
