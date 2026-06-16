# Quest Notes

Quest Notes is a small ttkbootstrap desktop notes app inspired by Google Keep
and Notally. It supports quick notes, checklist notes, pinned notes, archived
notes, search, card view, list view, autosave, and exports.

## Current Version

The current release is `2.4.9`.

The app entry point is `quest_manager.py`; `Quest.py` remains as a compatibility
launcher for older habits and scripts.

Notes autosave to `~/.quest-manager/notes.json`. If an older
`~/.quest-manager/quests.json` file exists and no notes file exists yet, the app
imports those quests as notes.

## Run

```bash
python quest_manager.py
```

or:

```bash
python Quest.py
```

## Test

```bash
python -m unittest test_notes.py
```

## Export

Use `Export Selected` or `Export All` in the app. Supported export formats:

- Markdown: `.md`
- JSON: `.json`
- Plain text: `.txt`
- HTML: `.html`
- PDF: `.pdf`

## Build

```bash
pyinstaller Quest_Manager.exe.spec
```
