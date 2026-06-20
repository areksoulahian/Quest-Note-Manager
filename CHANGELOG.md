# Changelog

## 2.4.13

- Changed the New Note flow into a single-window screen toggle: the editor now
  replaces the notes list, and the toolbar button switches back to All Notes.

## 2.4.12

- Changed New Note to open the inline editor in the main window instead of a
  modal pop-up.

## 2.4.11

- Removed the color dropdown from note creation and editing while preserving
  existing stored note colors for compatibility.

## 2.4.10

- Replaced card action letters with compact icon-style controls.
- Moved export actions into a bottom `☰ Export` menu.

## 2.4.9

- Added an Archive control to each card.
- Made card action buttons smaller and removed View, Pin, and Archive from the
  bottom action bar.

## 2.4.8

- Added Edit and Delete controls directly to each card next to the pin control.
- Removed the bottom Edit and Delete buttons to reduce repeated controls.

## 2.4.7

- Replaced the custom card-view canvas scroll handling with ttkbootstrap's
  built-in `ScrolledFrame` to keep scrolling simpler and less fragile.

## 2.4.6

- Moved card-view mouse-wheel handling into a custom tkinter bind tag so the
  app catches trackpad scrolling before default widget bindings can swallow it.

## 2.4.5

- Bound trackpad and mouse-wheel scrolling directly to the main window, toolbar,
  action area, and cards so card view scrolls from the app body.

## 2.4.4

- Expanded trackpad and mouse-wheel scrolling so card view scrolls from the
  main app window, not only while hovering over cards.

## 2.4.3

- Added trackpad and mouse-wheel scrolling for card view.
- Added keyboard navigation in card view: arrow keys move between cards and
  Enter opens the selected card.

## 2.4.2

- Restored two-column card view while keeping the narrower app window.
- Added a pin control directly on each card for quick pinning and unpinning.

## 2.4.1

- Narrowed the default app window and changed card view to a single full-width
  column to remove empty space on the right side.
- Tightened list column widths so list view fits the narrower window better.

## 2.4.0

- Added created and modified dates to notes in list view, cards, modal view,
  and exports.
- Added dependency-free PDF export alongside Markdown, JSON, plain text, and
  HTML export.

## 2.3.2

- Fixed a list-view crash caused by refreshing the list while processing row
  selection events.

## 2.3.1

- Moved New Note to the left of Search and narrowed the default window.
- Routed New Note and Edit through modal editors instead of the side editor.
- Improved Edit selection handling so it opens the selected note by stable ID.

## 2.3.0

- Made the modal detail window editable.
- The modal Edit action now switches the same window into an editor with Save
  and Cancel controls.
- Checklist editing in the modal supports Enter-to-new-item behavior.

## 2.2.0

- Added a modal note viewer for card clicks, list double-clicks, and the View
  action.
- Added clickable checklist checkboxes in the modal viewer.
- Checklist item changes now autosave and refresh the board.

## 2.1.1

- Reduced the default window width.
- Removed the redundant New Checklist toolbar button.
- Made checklist mode create a new unchecked item when pressing Enter.

## 2.1.0

- Hid the editor by default so the app opens as a notes board.
- Added New Note, New Checklist, and Edit actions that open the editor only
  when needed.
- Added checklist note support with persistence, search, card previews, and
  Markdown, plain text, HTML, and JSON export.

## 2.0.0

- Redesigned the app from a quest/task table into a Keep/Notally-style notes
  app.
- Added card view and list view.
- Added note title, body, tags, color, pinned, and archived fields.
- Added search and filters for All, Pinned, Active, and Archived notes.
- Added export support for Markdown, JSON, plain text, and HTML.
- Added migration from older `quests.json` data into `notes.json`.

## 1.5.1

- Replaced the typed due-date field with a calendar date picker.

## 1.5.0

- Added autosave to `~/.quest-manager/quests.json`.
- Added search plus All, Active, Completed, Due Today, and Overdue filters.
- Allowed multiple quests to share the same priority.
- Updated sorting to use completion status, priority, due date, category, and
  title.
- Added safer load handling for missing, malformed, or invalid save files.
- Changed the right panel into a persistent add/edit form.

## 1.4.1

- Established `quest_manager.py` as the canonical app module based on the
  newest full source file, `quest_v1_4_1.py`.
- Added `version.py` as the single source of truth for the app version.
- Updated `Quest.py` to act as a compatibility launcher.
- Updated tests and the PyInstaller spec to point at the canonical module.
- Cleaned `.gitignore` so virtualenvs, caches, local quest data, and build
  outputs stay out of git.
