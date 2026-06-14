# Quest Manager

Quest Manager is a small ttkbootstrap desktop todo app for tracking quests by
title, description, category, priority, due date, and completion status.

Version 1.5.0 adds autosave, search, status filters, duplicate priorities, and
safer save-file handling.

## Current Version

The current release is `1.5.0`.

Versioning now lives in one place: `version.py`. The canonical app entry point
is `quest_manager.py`; `Quest.py` remains as a compatibility launcher.

Quest data autosaves to `~/.quest-manager/quests.json`.

## Run

```bash
python quest_manager.py
```

or, for older scripts:

```bash
python Quest.py
```

## Test

```bash
python -m unittest test_quest.py
```

## Build

```bash
pyinstaller Quest_Manager.exe.spec
```

## Historical Files

The newest full app source found in this workspace was `quest_v1_4_1.py`.
Earlier files such as `Quest.py`, `Quest_v1_4.py`, and generated HTML/PDF
exports are retained as historical artifacts, but new changes should happen in
`quest_manager.py`.
