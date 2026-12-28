# Get started with Vibe Editor

[Quickstart](../README.md#quickstart) · [Make a cut](#make-a-cut) · [Troubleshooting](#troubleshooting) · [Manual installation](#manual-installation)

## Install uv

The simplest path uses [uv](https://docs.astral.sh/uv/getting-started/installation/) to manage Python 3.11 and a private environment in this folder. Pick one installation method and reopen the terminal after installing.

| System | Install |
| --- | --- |
| Windows with WinGet | `winget install --id astral-sh.uv -e` |
| macOS with Homebrew | `brew install uv` |
| Linux or other package managers | [Official uv installers and downloads](https://docs.astral.sh/uv/getting-started/installation/) |

On a Mac with Apple Silicon (M1 or later), also run `brew install ffmpeg`. Other supported systems get FFmpeg automatically.

Run `uv --version`. Then clone the repo or [download the ZIP](https://github.com/FeezRM/vibe-editor/archive/refs/heads/main.zip) and extract it. In the folder containing `vibe.py`, run the demo.

```sh
uv run vibe.py demo
```

The first run downloads the renderer dependencies. Windows, Intel Mac and x86-64 Linux builds get FFmpeg and FFprobe via [ffmpeg-binaries-compat](https://pypi.org/project/ffmpeg-binaries-compat/). Its Mac build is Intel-only, so Apple Silicon uses the FFmpeg on your PATH. No system-wide Python changes or environment activation are needed. Rendering uses your CPU. The demo uses generated artwork and a synthetic tone. Turn down playback volume if necessary.

The first output is `projects/vibe-demo/variants/demo/vibe-demo.demo.mp4`. Subsequent demos use numbered folders. The terminal always prints the actual path. For a quick environment check run `uv run vibe.py doctor`. A locked camera and optional WhisperX are normal for the demo.

## Make a cut

From the repo root, enable English speech recognition and tracking. The first run requires internet access for packages and model weights. Use a vertical SDR video with a clear voice and one visible speaker. Quote paths containing spaces.

```sh
uv run --extra speech vibe.py doctor --fetch-model
uv run vibe.py new "input.mov" --slug first-reel
uv run --extra speech vibe.py prepare projects/first-reel --rough-only
```

Skip the first two commands if you already ran them in the README. The intake copies your recording to `projects/first-reel/raw/`. Use a fresh slug for another source.

1. Read `projects/first-reel/review/takes.md`. Bracketed words are proposed removals. Play the source and check for missing syllables and repeated attempts.
2. If necessary, write `projects/first-reel/cuts.overrides.json` using the [cut instructions](EDITING.md#cut). Run the full preparation pass.

```sh
uv run --extra speech vibe.py prepare projects/first-reel
```

3. Play `preview/spine.mp4` and read `review/cut-script.md` inside the project. Resolve any flagged joins. Then open `vibe.json` and check the captions. Add matching examples from your assets folder or leave panels empty. See the [plan example](EDITING.md#plan).
4. Validate the plan and export a new variant.

```sh
uv run vibe.py check projects/first-reel
uv run vibe.py render projects/first-reel --name v1
```

Open `projects/first-reel/variants/v1/first-reel.v1.mp4`. Listen through the entire movie and check the accompanying `review.json`. Revise the working plan and render with `--name v2` to compare versions.

### What stays on your machine

The editor reads local footage and writes local output. Optional model setup downloads [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) and speech model weights. Third-party agents have their own data handling. Keep footage, model caches, licensed media, private fonts, transcripts and local settings out of commits. Back up the project folder with its source files to preserve the edit.

## Troubleshooting

| Symptom | Next step |
| --- | --- |
| Command not found | Reopen the terminal. Confirm `uv --version` works and the current directory contains `vibe.py`. |
| Missing FFmpeg, FFprobe or libx264 | Install a [full FFmpeg build](https://ffmpeg.org/download.html) on PATH. For an incompatible packaged build use the manual path below. |
| `Bad CPU type in executable` on a Mac | An earlier run installed the Intel FFmpeg. Update the repo, run `brew install ffmpeg` and `uv sync`, then try again. |
| WhisperX is missing | Include `--extra speech` immediately after `uv run` for both preparation commands. |
| Tracker unavailable | Run `uv run vibe.py doctor --fetch-model`. For a static center crop choose `"camera": "locked"` with `"emphasis": []`. |
| The cut fails a speech check | Replay the reported time. Protect complete words or remove the abandoned take in the overrides file. Repeat preparation. |
| An old plan is still rendering | Inspect `vibe.next.json`. Merge the desired changes into `vibe.json`, which is the active plan. |
| Variant already exists | Choose another name. The previous movie and its plan stay intact. |

If you get stuck, [open an issue](https://github.com/FeezRM/vibe-editor/issues/new/choose) with the command and a redacted error message.

## Manual installation

For a system FFmpeg install, put FFmpeg with libx264 and FFprobe on PATH. Create an environment with Python 3.11.

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv-whisperx
.\.venv-whisperx\Scripts\Activate.ps1
```

**macOS or Linux**

```sh
python3.11 -m venv .venv-whisperx
source .venv-whisperx/bin/activate
```

**All platforms**

```sh
python -m pip install -r requirements.txt
python vibe.py doctor
python vibe.py demo
```

For raw speech install `python -m pip install -r requirements-transcribe.txt` and run `python vibe.py doctor --fetch-model`. Use `python` in place of `uv run` or `uv run --extra speech` in the commands above. If activation is unavailable, run the environment's Python executable directly.
