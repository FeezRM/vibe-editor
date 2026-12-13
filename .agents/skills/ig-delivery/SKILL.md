---
name: ig-delivery
description: Validate, render, review and hand off a new vibe-editor variant without overwriting the original.
---

# Delivery

Read the release checklist in `docs/EDITING.md`.

1. Confirm JOB/vibe.json reflects the intended cut. Inspect any vibe.next.json before proceeding. Run `python vibe.py check JOB` then `python vibe.py render JOB --name v1` with an unused simple name. Fix invalid plans at the reported cue or asset. Never weaken the checks.
2. Open JOB/variants/v1/review.json. Review every warning against playback. Confirm expected duration and frames, visible caption coverage, camera statistics where tracked, loudness and offsets. A failed render publishes no new variant. Keep the former version for comparison.
3. Play the exported MP4 end to end with audio. Compare to the brief and prior cut at matching spoken beats. Check opening typography, cut intelligibility, eye height, panel placement and proof timing, music balance and ending. Correct the plan and use a new name for each revision.
4. Record observations and playback limitations in review/decisions.md. Give the user a direct playable file link, comparison link if requested, concise change list and unresolved concerns. Distinguish automated checks from actual viewing. Never post a reel, commit media or push a branch as part of delivery.
