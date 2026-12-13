---
name: ig-show
description: Choose and time real visual evidence, examples, screen inserts and instruction cards for a vertical edit.
---

# Show

Read the panels section of `docs/EDITING.md`. Watch the full source. Write a short list in review/decisions.md with the claim, timeline frame, asset and origin for each insert.

- Show the outcome as it is mentioned. If the speaker names three examples, cue the matching asset on each name. Use actual footage for demonstrations, a legible crop of the real interface for a specific control, and a card for a short instruction. Never present a fabricated screenshot, testimonial or number as proof.
- Keep all media licensed or supplied and project-local. Select a meaningful moving interval, check its last frame, and use contain for evidence with important edges. Use cover only if the cropped result preserves meaning. A card gets a short title, one focus and up to two detail lines. Leave the panel absent when the speaker is enough. Flag missing proof.
- Put ordered, non-overlapping panels in vibe.json. Adjacent panels share a boundary and dissolve inside the same centered window. Avoid rapid alternation, unreadable walls of text or cards repeating captions word for word.
- Run `python vibe.py check JOB`. Watch at phone size, including transitions and overlays near the right controls. Shorten the copy or recrop the asset when it fails. Keep the frame stationary.
