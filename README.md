<p align="center">
  <img src="docs/assets/cover.svg" width="100%" alt="Vibe Editor — turn raw takes into vertical reels">
</p>

<p align="center">
  <a href="https://github.com/FeezRM/vibe-editor/actions/workflows/test.yml"><img alt="Tests" src="https://github.com/FeezRM/vibe-editor/actions/workflows/test.yml/badge.svg?branch=main"></a>
  <a href="pyproject.toml"><img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-9985ff?style=flat-square&amp;labelColor=262536"></a>
  <a href="LICENSE"><img alt="License GPL v3" src="https://img.shields.io/badge/License-GPLv3-d6fa70?style=flat-square&amp;labelColor=262536"></a>
</p>

<p align="center">
  <b><a href="#quickstart">Quickstart</a></b> &nbsp; · &nbsp;
  <a href="#edit-your-first-reel">First reel</a> &nbsp; · &nbsp;
  <a href="docs/EDITING.md">Editing guide</a> &nbsp; · &nbsp;
  <a href="docs/SETUP.md">Setup help</a> &nbsp; · &nbsp;
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

**Vibe Editor** is a local video editor for talking-head reels. Give Claude Code or Codex a recording and a brief, or edit the timeline yourself in `vibe.json`. Each render gives you a 1080 × 1920 MP4, the exact edit plan, and a quality report.

<p align="center">
  <img src="docs/assets/demo.gif" width="612" alt="The same sunset before and after editing. The edited reel adds timed captions and a card that fades into a close-up of the moving hills.">
  <br>
  <sub>Four seconds from the built-in demo · Original on the left, Vibe Editor export on the right</sub>
</p>

## Quickstart

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands in PowerShell or a terminal.

On a Mac with Apple Silicon (M1 or later), first run `brew install ffmpeg` with [Homebrew](https://brew.sh).

```sh
git clone https://github.com/FeezRM/vibe-editor.git
cd vibe-editor
uv run vibe.py demo
```

**No footage, AI account, or API key required.** The first run sets up Python and the rendering tools, then generates a four-second animated sunset. Open the MP4 path printed in your terminal.

<details>
<summary><b>Prefer a ZIP, need uv, or already have Python?</b></summary>

[Download the source ZIP](https://github.com/FeezRM/vibe-editor/archive/refs/heads/main.zip), extract it, and open a terminal in the folder containing <code>vibe.py</code>. Run <code>uv run vibe.py demo</code>.

See the [platform instructions](docs/SETUP.md) for Windows, macOS, Linux and manual Python setup.
</details>

<details>
<summary><b>Make your first change to the demo</b></summary>

Open <code>projects/vibe-demo/vibe.json</code>. Change “Look closer.” to “Watch this.”, save, and run the following command.

```sh
uv run vibe.py render projects/vibe-demo --name remix
```

Compare the two movies under <code>projects/vibe-demo/variants/</code>. Each variant keeps its own copy of the plan.
</details>

## Edit your first reel

Start with a portrait recording of one person speaking English. The first command installs the optional speech tools and downloads the face tracker. Speech models download on first use and can take several GB. Replace `input.mov` with your video path.

```sh
uv run --extra speech vibe.py doctor --fetch-model
uv run vibe.py new "input.mov" --slug first-reel
```

**With an agent** — open this folder in Claude Code or Codex and paste the following prompt.

> Edit `projects/first-reel` with the ig-reel skill. Use `uv run --extra speech` for the Python commands. Review retakes and preserve the speaker’s meaning. Add short captions and gentle camera moves. Use only supplied visuals for evidence. Render v1, review the export with sound if possible, and give me the MP4 path and any remaining concerns.

**By hand** — follow the [first edit walkthrough](docs/SETUP.md#make-a-cut) to review takes, refine the plan and render.

## What you can control

| Step | What happens |
| --- | --- |
| **Cut** | Local transcription proposes a rough cut. Review repeated lines and protect words at the edges. |
| **Frame** | Smooth tracking follows the speaker. Choose a few words where a slow push should land. |
| **Caption** | Timed phrases share one font, size and baseline. Highlight the words that matter. |
| **Illustrate** | Switch between clips, screenshots and short instruction cards in a fixed window. |
| **Mix** | Keep an approved mix or add a music bed that ducks under speech. |
| **Review** | Check the exported frames, subtitle visibility, voice alignment, loudness and tracking before delivery. |

The renderer and speech recognition run locally. If you use a hosted agent, check what files it can access before sharing footage. Keep projects, recordings, transcripts and private fonts out of Git.

## Explore

- [Edit plan reference](docs/EDITING.md) · Timing, camera, captions, panels and audio
- [Eight editing skills](.claude/skills/ig-reel/SKILL.md) · [Claude instructions](CLAUDE.md) · [Codex instructions](AGENTS.md)
- [Classic workflows](LANES.md) · Premiere Pro, HyperFrames and existing projects
- [Changes](docs/CHANGES.md) · [Report a bug](https://github.com/FeezRM/vibe-editor/issues/new/choose) · [GPLv3](LICENSE)

Built with [FFmpeg](https://ffmpeg.org/), [OpenCV](https://opencv.org/), [WhisperX](https://github.com/m-bain/whisperX) and [TikTok Sans](presets/vertical/default/fonts/OFL-TikTokSans.txt).
