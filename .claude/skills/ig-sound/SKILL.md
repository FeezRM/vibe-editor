---
name: ig-sound
description: Build, retain or check reel dialogue, music ducking, accent effects, audio sync and loudness.
---

# Sound

Read the sound section of `docs/EDITING.md`. Always listen to the cut before adding sound.

- Preserve an approved, matching AAC mix for picture-only changes via audio.mix. Check every join and the ending for drift. A changed cut usually requires rebuilding the mix.
- With no supplied music, use the built-in dialogue path. For a licensed bed place it under JOB/audio and set audio.music. Spot effects only on motivated events, e.g. `{"music":"audio/bed.wav","effects":[{"frame":52,"file":"audio/click.wav"}]}`. Enter this object as audio in vibe.json. Never point at a global library or assume a machine-specific file exists.
- Check the source at the edit boundaries for breaths, doubled words and clicks. Ensure the opening line is clear and effect tails do not distract from the next line. Listen at low volume as well.
- Run `python vibe.py check JOB` and review the rendered movie. Read lufs, true_peak and audio_offsets_ms in the variant review.json. Resolve full-scale peaks, wrong mixes or sync failures at the source. If the bed fights the speech, remove it or prepare a better aligned mix. Record what was heard and any unverified audio.
