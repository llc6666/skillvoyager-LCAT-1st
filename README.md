# SkillVoyager

SkillVoyager is a local browser dashboard for browsing agent `SKILL.md` folders. It scans skills, deduplicates them, extracts tools and workflows, groups them into capability categories, and renders them as an interactive capability tree.

It is intentionally simple: one Python file, standard library only, no build step.

![SkillVoyager preview](docs/assets/preview.png)

## Features

- Zero-dependency Python server.
- Interactive full-screen capability tree.
- Click a branch to zoom into a relationship-map view.
- Search by skill name, description, path, tools, workflows, and generated Chinese explanations.
- Category filters, including a dedicated celebrity-perspective group.
- Favorite skills, stored locally in the browser.
- Detail drawer with metadata, source excerpt, copy buttons, and original description.
- Chinese, English, and bilingual display modes.
- Markdown and JSON export.
- Sample skills included for first-time users.

## Quick Start

```bash
python skillvoyager.py
```

Open:

```text
http://127.0.0.1:8765
```

On Windows, double-click:

```text
start-skillvoyager.bat
```

To start on a custom port:

```bash
python serve-current.py 8818
```

## What It Scans

By default, SkillVoyager scans folders that exist on your machine:

- `~/.agents/skills`
- `~/.claude/skills`
- `~/.codex/skills`
- `./sample-skills`

You can add or remove folders in the UI. The generated local config file is `skillvoyager.json`, which is intentionally ignored by Git.

## Repository Layout

```text
skillvoyager.py          Main server and embedded web UI
serve-current.py         Small helper for starting a chosen port
skillmgr.py              Utility script
start-skillvoyager.bat   Windows launcher that opens the browser
run-server.bat           Windows server-only launcher
sample-skills/           Minimal demo skills for new users
docs/assets/preview.png  README preview image
```

## API

```text
GET  /                 HTML dashboard
GET  /api/scan         JSON payload with skills, folders, and stats
POST /api/folders      Add, remove, or restore preset scan folders
GET  /api/export       Export Markdown or JSON index
```

Folder API body:

```json
{ "action": "add", "path": "C:\\Users\\you\\.agents\\skills" }
```

Supported actions:

- `add`
- `remove`
- `presets`

## Requirements

Python 3.8 or newer.

No external Python packages are required.

## Notes

SkillVoyager does not upload skill files anywhere. It runs on `127.0.0.1` and reads local folders from your machine.

The Chinese explanations are heuristic summaries generated from `SKILL.md` metadata and body excerpts. They are meant to improve scanning, not replace the original skill instructions.
