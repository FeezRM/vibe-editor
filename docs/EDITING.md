# Portable reel workflow

Run commands from the repo root. With [uv setup](SETUP.md), replace `python` in the commands below with `uv run --extra speech python` for transcription or preparation, and `uv run python` for everything else. For manual setup, activate the Python environment first. Substitute the project directory for JOB, e.g. `projects/first-reel`. Read the brief and preserve requested formats and approved choices.

## Cut

1. For raw footage run `python -X utf8 workflows/new-job.py "input.mov" --slug first-reel` once. This copies the file to raw/ and records RUN.md. Never force intake over another job. Use a fresh slug for changed sources.
2. Play the video with sound. Run `python vibe.py prepare JOB --rough-only`. Read review/takes.md. Compare repeated attempts, protect intentional pauses and the last word, and remove crew talk and partial restarts. In cuts.overrides.json, keep and remove accept arrays of objects with in, out and why in **source seconds**. A keep can include words for genuinely audible speech missed by ASR. Use exact true only for a reviewed boundary that must survive snapping. The isolated-clip check can flag deliberate repetition. Confirm by ear before adding an exact phrase to said_twice_ok.
3. Run `python vibe.py prepare JOB`. This validates the raw transcript and cut edges, assembles preview/spine.mp4, tests pauses, transcribes the cut and checks each active clip for repetition. Read review/cut-script.md and replay every suspect join. Repair the underlying overrides and rerun if a check fails. Raw versus cut transcript differences are advisory. A missed or doubled word still needs a decision. The spine is a timing preview. Final framing is rebuilt from the original.
4. For recognition errors add a local transcript-corrections.json such as `{"bee roll":"B-roll"}` and use `python vibe.py prepare JOB --refresh`. The file supplements the shared preset. For display-only changes use captions.overrides.json with respell, lines and accents. Regenerate with `python -X utf8 workflows/plan-captions.py JOB` and `python vibe.py plan JOB`.
5. A new draft becomes vibe.json. When it differs from an existing plan, the draft goes to vibe.next.json. Preserve any edits to the draft before regenerating it. Review and merge deliberately. Only vibe.json is checked and rendered. After any change to shots, realign captions, examples, audio and emphasis. For an already edited source a single shot and hand-timed plan can skip the entire ASR path.

## Plan

Use UTF-8 JSON. Start with `python vibe.py demo` for a runnable example. This illustration expects a six-second speaking clip called raw/input.mov with a visible face and an authorized recording under assets/.

```json
{
  "version": 1,
  "source": "raw/input.mov",
  "fps": 24,
  "shots": [[0, 144]],
  "camera": "track",
  "emphasis": [72],
  "captions": [
    [0, "Start with", false],
    [22, "one clip.", true],
    [48, "Pick the", false],
    [72, "best take.", true],
    [96, "Play it back.", false],
    [138, "", false]
  ],
  "panels": [
    {"kind":"video", "start":0, "end":72, "file":"assets/demo.mp4", "offset":1, "fit":"contain"},
    {"kind":"card", "start":72, "end":144, "title":"Review", "focus":"One clean take", "lines":["Check the ending."]}
  ]
}
```

- The version is 1. Use job-relative regular files with forward slashes. No links or external URLs. Use 24, 25, 30 or 60 integer fps. Each shot is [source start in seconds, number of frames]. Shot order is playback order. Source must include usable audio. Frozen holds require the classic lane.
- Everything on the programme uses **zero-based output frames**. At 24 fps, 1.5 seconds is frame 36. An exclusive end of 72 shows through frame 71. For continuous panels, begin the next at 72. The final frame is sum of shot lengths minus one.
- Each caption is [first frame, text, highlight boolean] and stays until the next cue or end. Use a blank string to clear a gap. Match the spoken words and break on phrase boundaries. Prefer one to four words. Use emphasis sparingly. Check long names, numbers and negation against audio. A word that has no glyph in the chosen face requires another suitable font for the whole job.
- Defaults are 88 px TikTok Sans Black with the same face from frame zero, white or lemon, visible ink centered at x 540 on baseline 938. The line limit is 760 px. Project-wide font and font_size are optional. The font must be a local licensed file and size must be 72–96. The importer measures words with the default face. Check again after changing fonts. Split overflow instead of shrinking individual lines.

## Camera

Use track for one speaker who stays within the portrait crop. Install the detector once with `python vibe.py doctor --fetch-model`. The tracker smooths eye positions within takes, targets (540, 505), and bounds the camera to available picture. Under 55% valid detections in a shot fails. Review interpolations, headroom and any constrained framing. A center crop can lose a subject near the edge of a landscape source.

Use a few emphasis peak frames, at least five seconds apart. Each adds 0.065 to the scale with a 2.35 s eased approach, 0.4 s hold and 2.6 s release in continuous output time. Leave room for a full approach where possible. Use locked with an empty emphasis list for a static portrait crop. The lens never drives caption or panel placement.

## Panels

Use actual examples on the spoken nouns. Record the claim, origin and cue time in review/decisions.md. Omit unhelpful inserts. Avoid decorative screenshots that imply unverified results. Panel geometry stays at (100, 990), 880 × 495 with a rounded edge. Only the contents dissolve for roughly 0.21 seconds between adjacent examples. Keep essential details clear of the right-hand player controls.

- video uses file and an optional source offset in seconds. Image panels use kind image and file. Both support fit contain (default) or cover. Insert audio is ignored. Prepare a legible crop of a real interface if full-screen text is too small.
- card requires title and focus, plus zero to two short strings in lines. Use a card for an instruction, never to simulate evidence.
- Check screen order, spelling, reading time, crop, panel gaps and synchrony at normal speed. Do not use per-panel transforms. For an elaborate custom sequence, pre-render licensed motion as a video insert.

## Sound

Omit audio for automatic mono dialogue with edge fades, level adjustment and limiting. An optional audio object can include music (file) and effects (list of objects with frame and file). Beds loop and duck under speech. Hits are trimmed to two seconds or the remaining programme. For an already approved mix use only `"audio":{"mix":"audio/approved.m4a"}`. The AAC track must match the cut within one frame and still contain the aligned voice. It is copied unchanged. Check sync across joins and balance at phone volume.

## Release checklist

1. Run `python vibe.py check JOB`. Fix unknown fields, missing assets, overlaps, bad offsets and overflow. Supply the intended files for the plan. This preflight cannot judge the editorial choices or guarantee full media decodability.
2. Run `python vibe.py render JOB --name v1` with an unused name. CPU rendering decodes the source, reconstructs the sound, composites the plan, encodes H.264/AAC BT.709 and checks the exported movie. A failing export does not publish a variant.
3. Read variants/v1/review.json. Check frame count, audio offsets, caption ink coverage, tracking and all warnings. Black intervals, clipping and voice mismatches can block export. Freeze, silence and loudness outside −17 to −10 LUFS need review. Caption coverage measures expected bright pixels, not meaning or spelling. Input and output hashes help identify changed files. For a repeat render use the saved plan with matching assets and tool versions.
4. Watch and listen end to end, especially the opening, cut boundaries, long lines, visual transitions and the closing word. Compare the prior variant at equivalent spoken beats. Record fixes and playback limitations. Give the user the actual movie path and review notes. A successful render alone cannot establish editorial quality.

Use the eight ig-* skills as focused checklists. The portable profile takes precedence over the classic lane's sample-specific notes, brand settings and presets. Keep project decisions local.
