---
name: ig-captions
description: Create and repair word-synced reel captions, including font changes, off-center copy, line breaks and emphasis.
---

# Captions

Read the plan section in `docs/EDITING.md`. Compare transcript/spine-words.json with the actual cut. Input words use timeline seconds. Output cues in vibe.json are [first frame, text, accent boolean].

- Fix a genuine ASR spelling in captions.overrides.json with respell. Put phrases that should stand alone in lines. Example `{"respell":{"bee roll":"B-roll"},"lines":["B-roll"],"accents":{"B-roll":"hot"}}`. Run `python workflows/plan-captions.py JOB` then `python vibe.py plan JOB` and reconcile the draft. For a manual plan edit the cue list directly.
- Start on the spoken beat. Prefer short, complete thought units. Preserve names, articles with their nouns, amounts and negation. Use an empty string for a real gap. Highlight a few meaning-bearing phrases in lemon. No alternating rainbow, per-word bounce, or separate hook font.
- Use one font and size for the whole programme, including frame zero. If a line overflows, split at a real word onset. For a single long word, use a faithful shorter spelling or choose one smaller global size and recheck all lines.
- Run `python vibe.py check JOB`. Verify the first line, descenders, longest line and every handoff in motion. If a caption covers the mouth, repair framing or choose a different take. Never nudge an individual caption.
