# Editing in vibe-editor

For a fresh clone follow [setup](docs/SETUP.md). Run `uv run vibe.py demo` for a synthetic example. With uv, prefix Python commands in skills with `uv run` or `uv run --extra speech` when preparing raw footage. Existing manual Python 3.11 environments remain supported.

When editing a vertical talking-head reel, read [the workflow](docs/EDITING.md) and the [ig-reel skill](.claude/skills/ig-reel/SKILL.md). Follow the linked specialist passes even if the host does not discover skills. Use the active Python 3.11 environment. Default to `python vibe.py` for these edits. The same plan works in any agent that can edit JSON and run local commands.

- Read the user brief and protect existing sources, decisions and variants. Review moving footage with audio when available. State any playback limitations.
- Make editorial decisions in the project files. The renderer owns geometry, typography, easing, audio sync checks and publication. Do not improvise a renderer or copy project-specific scripts into the tool.
- Use classic lane instructions only for an explicit legacy, composition or Premiere workflow. Keep machine paths, media, private fonts, transcripts, brand details and credentials out of version control.
- When maintaining the tool, edit the eight `.claude/skills/ig-*/SKILL.md` sources, run `python scripts/sync-skills.py`, then `python -m unittest discover -s tests`. See [release checks](docs/CHANGES.md).
