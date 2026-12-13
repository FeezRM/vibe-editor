# Portable reel release

## Getting started

Run `uv run vibe.py demo` to generate and render a four-second sunset locally. Repeat runs use new folders. The [setup guide](SETUP.md) covers the locked environment, manual installation, the `new` command, optional speech packages and common errors. GitHub Actions tests the renderer on Linux, macOS and Windows.

## Eight first-party editing skills

| Skill | Editing decisions and handoff |
| --- | --- |
| ig-reel | Routes raw, imported and revision jobs through one plan. Requires preserving previous versions and recording limits. |
| ig-cut | Makes the editor read the proposed takes, listen to edge cases, preserve missed speech, and check each assembled clip for repeated words. |
| ig-captions | Uses aligned times, phrase-level overrides, one measured face, centered ink, fixed baseline and selective color. |
| ig-pacing | Selects a tracked or locked crop, sparse programme-wide pushes and a review of eyeline motion at cuts. |
| ig-show | Pairs spoken claims with licensed evidence and timed examples inside a fixed frame. Limits instruction cards and protects legibility. |
| ig-sound | Chooses between approved AAC and a new dialogue mix with optional ducked music and timed effects. Requires listening for sync, masking and clipped edges. |
| ig-study | Compares equivalent video moments with sound, records timecoded evidence privately and declares missing playback capability. |
| ig-delivery | Requires a fresh named variant, export checks, warning review, full playback when possible and a direct handoff. |

Claude and Codex receive identical files. Edit .claude/skills/ig-* and run `python scripts/sync-skills.py`. The shared AGENTS.md and CLAUDE.md route to [the same guide](EDITING.md). Other models can read that guide and the same skill files. The external watch and Premiere integration skills remain separate.

## Tool and workflow changes

- `vibe.py` provides doctor, demo, prepare, plan, check and render. The portable path uses Python 3.11 and FFmpeg. Renderer and optional transcription packages have separate requirements files. A synthetic demo exercises the bundled font without private references.
- Intake validates simple slugs and writes UTF-8. The cut workflow protects reviewed keeps, uses editor-supplied words for missed speech, handles short same-take trims, and checks frame rounding. Verification reads the active clip list, runs individual speech recognition and flags possible acoustic restarts. Review raw-versus-spine differences by listening.
- Local recognition corrections, persistent respelling, phrase breaks and accents survive planning. A conflicting import produces a separate draft. Existing creative decisions stay in vibe.json. The portable renderer consumes this one file. Classic run.sh remains separate and its final verification also reports freezes and missing music decisions.
- `_motion.py` smooths eye positions, constrains the crop and eases emphasis across edits. `_layout.py` measures text and composites a centered, stationary proof window with cards, stills and video. `_mix.py` uses frame-counted voice excerpts or a supplied mix.
- `_polish.py` validates content and timing, then publishes a new variant only after checks. `_render_check.py` decodes the finished export, measures sound and compares it with the voice. Reports include track and caption metrics, warnings and file hashes. Creative choices and subjective playback still need review.
- The shared preset has no personal recognition dictionary. Sample guidance is generic. A loose photo was removed from tracking. Ignore rules cover more local output, media, settings and weights. This change does not rewrite earlier commits.

## Local release checks

Use a checkout based directly on the intended public main branch. Inspect any existing outgoing commits before publication. Keep projects and private assets out of the candidate.

```sh
python scripts/sync-skills.py --check
python -m unittest discover -s tests
python vibe.py doctor
python vibe.py demo projects/release-smoke
git status --short
git diff --cached --stat
python scripts/check-release.py
git log --oneline origin/main..HEAD
```

Run the smoke test in a fresh export of the index too. Use a new job name for every demo. Inspect the complete staged diff and all outgoing history. The release script checks staged text for suspicious paths, common credentials, unexpected file types, sizes and whitespace. It cannot verify rights, spot every secret or remove earlier history. The tests exercise the portable workflow. Separate legacy integrations need their own environment.
