---
name: ig-reel
description: Edit raw talking-head footage into a vertical reel, refresh an existing cut, or create a comparable new variant in vibe-editor.
---

# Reel

Read `docs/EDITING.md` from the repo root. Use the portable workflow unless a different lane is requested. Work autonomously through review. Use the same Python environment for every step.

1. Locate the actual source, brief, and existing plan. Preserve originals and past variants. For a new job run `python workflows/new-job.py "input.mov" --slug demo-cut`. Use its printed folder as JOB. For an existing approved plan copy its saved JSON to a working plan only after preserving any different edits.
2. Study the moving source with audio. Use ig-study for references. Run ig-cut for new footage. With approved timing, use the existing plan or import the reviewed cut. Keep fixed cuts for a polish-only comparison.
3. Review every line at programme speed. Map each concrete claim to the corresponding local evidence. Apply ig-captions, ig-show, ig-pacing and ig-sound to the same JOB/vibe.json. These are editing passes, each with one owner file. Read the sibling SKILL.md files directly if skills cannot be invoked.
4. Use ig-delivery. Inspect the resulting movie, fix the plan and render a fresh variant if needed. Tell the user what changed and which checks were actually performed.

Never substitute a one-off renderer, install a different typeface per cue or invent examples to fill time. A second model can resume from the job files and the latest review note.
