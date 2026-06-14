# Changelog

## 1.4.1

- Established `quest_manager.py` as the canonical app module based on the
  newest full source file, `quest_v1_4_1.py`.
- Added `version.py` as the single source of truth for the app version.
- Updated `Quest.py` to act as a compatibility launcher.
- Updated tests and the PyInstaller spec to point at the canonical module.
- Cleaned `.gitignore` so virtualenvs, caches, local quest data, and build
  outputs stay out of git.
