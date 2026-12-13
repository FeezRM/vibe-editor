# vibe-editor

Turn a speaking take into a 1080 × 1920 reel. The editor chooses the takes, proof and timing. A local renderer reads one versioned plan for the camera, captions, examples and sound. Use Claude Code, Codex, another agent, or edit the JSON directly.

## Try it without footage

Start in the repository root with Python 3.11 and FFmpeg plus FFprobe on PATH. FFmpeg must include libx264. Create the environment using one of these commands.

**PowerShell**

```powershell
py -3.11 -m venv .venv-whisperx
.\.venv-whisperx\Scripts\Activate.ps1
```

**macOS or Linux**

```sh
python3.11 -m venv .venv-whisperx
source .venv-whisperx/bin/activate
```

**Then on either platform**

```sh
python -m pip install -r requirements.txt
python vibe.py doctor
python vibe.py demo
```

The demo creates `projects/vibe-demo/vibe.json`, a moving test pattern with a synthetic tone, and [a four-second export](projects/vibe-demo/variants/demo/vibe-demo.demo.mp4). A second run needs a new location, e.g. `python vibe.py demo projects/another-demo`. All programme files stay local. The synthetic test needs no downloads after installation.

## Edit a speaking take

```sh
python -m pip install -r requirements-transcribe.txt
python vibe.py doctor --fetch-model
python -X utf8 workflows/new-job.py "input.mov" --slug first-reel
python vibe.py prepare projects/first-reel --rough-only
```

The camera uses [OpenCV YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet). The download is checksum-verified. English speech recognition runs locally on CPU with WhisperX and faster-whisper. Allow time, disk space and internet for first-use model downloads. For a hand-authored plan, only tracking needs the detector. The included [TikTok Sans face](presets/vertical/default/fonts/OFL-TikTokSans.txt) avoids machine-specific font lookup.

Read the proposed takes in `review/takes.md`, listen to the source and save necessary edits in the job. Continue with the [editing guide](docs/EDITING.md).

```sh
python vibe.py prepare projects/first-reel
# Review cut-script.md and edit projects/first-reel/vibe.json here.
python vibe.py check projects/first-reel
python vibe.py render projects/first-reel --name v1
```

Each successful render creates a movie, exact plan and review report under `projects/first-reel/variants/v1/`. Watch the result with sound. For revisions keep the prior version and choose a new name. A previously reviewed `cuts.json` and `captions.json` can be imported with `python vibe.py plan projects/first-reel`.

## Give this to Sonnet or another editor

> Read docs/EDITING.md and ig-reel. Edit projects/first-reel using the portable workflow. Review the takes, use local evidence on the spoken cues, keep one typeface and a stationary panel, and reserve gentle pushes for key reveals. Render a fresh variant, inspect the report, play the actual movie with audio if possible, and provide the file and any limitations.

[Claude instructions](CLAUDE.md) and [other agent instructions](AGENTS.md) use the same eight skills. Saving the same plan and assets locks the timing and layout. Different editors can still pick different takes or visuals. Keep a private copy of the working project including the input media. A JSON snapshot alone cannot restore missing files.

## Other workflows and maintenance

The [classic lanes](LANES.md) remain available through `run.sh` for legacy compositions, HyperFrames and Premiere. Those use separate dependencies and settings. The portable workflow does not require a brand scaffold, npm, Adobe or a sample reel library. It targets a single speaking subject in portrait, SDR, with English speech for automatic transcription.

See [what changed and how to test](docs/CHANGES.md). Keep original footage, local corrections, credentials, model weights, licensed fonts and exports outside the tracked tree. Share the tool separately from your jobs.
