# Contributing to Vibe Editor

A small reproducible example is the most useful starting point. For a bug, first try `uv run vibe.py demo` and [report the result](https://github.com/FeezRM/vibe-editor/issues/new/choose). Remove identifying details and private paths from logs.

## Work locally

Fork the repository, clone your fork and create a branch. Install [uv](docs/SETUP.md), then run the same checks as the renderer workflow.

```sh
uv run --locked vibe.py doctor
uv run --locked python -m unittest discover -s tests -v
```

The tests generate their own media. You can work on rendering without speech models. To test transcription on authorized local footage, see [Make a cut](docs/SETUP.md#make-a-cut).

| Area | Start here |
| --- | --- |
| Commands and onboarding | [vibe.py](vibe.py) and [setup guide](docs/SETUP.md) |
| Plan validation and rendering | [workflows/_polish.py](workflows/_polish.py) |
| Framing, captions and sound | [Camera](workflows/_motion.py), [layout](workflows/_layout.py), [mix](workflows/_mix.py) |
| Agent behavior | Edit the eight first-party skills under [Claude skills](.claude/skills), then run `uv run python scripts/sync-skills.py` |
| Dependencies | Update [pyproject.toml](pyproject.toml), the corresponding manual requirements and `uv.lock` together |

## Before a pull request

- Explain what changed and add a regression test for changed behavior. Include synthetic timing examples for visual changes.
- Use only synthetic or redistributable examples. Keep recordings, personal transcripts, model weights, local paths and private fonts out of the repository.
- Stage intended files individually. Run `uv run python scripts/check-release.py` and review `git diff --cached` yourself.
- Open a focused pull request explaining how to reproduce and verify the change. Mention any platform you could not test.

For suspected vulnerabilities, use the repository's private reporting option if available. Do not post credentials or sensitive details in a public issue.
