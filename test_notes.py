import json
import tempfile
import unittest
from pathlib import Path

from quest_manager import NoteModel, NotesController, checklist_items_from_text


class TestNoteModel(unittest.TestCase):
    def test_to_dict_round_trip(self):
        note = NoteModel("Idea", "Build card view", "app,ui", "Yellow", True)

        loaded = NoteModel.from_dict(note.to_dict())

        self.assertEqual(loaded.title, "Idea")
        self.assertEqual(loaded.body, "Build card view")
        self.assertEqual(loaded.tags, "app,ui")
        self.assertEqual(loaded.color, "Yellow")
        self.assertTrue(loaded.pinned)

    def test_checklist_round_trip(self):
        note = NoteModel(
            "Groceries",
            "",
            note_type="checklist",
            checklist_items=[
                {"text": "Milk", "checked": True},
                {"text": "Coffee", "checked": False},
            ],
        )

        loaded = NoteModel.from_dict(note.to_dict())

        self.assertEqual(loaded.note_type, "checklist")
        self.assertEqual(loaded.checklist_items[0]["text"], "Milk")
        self.assertTrue(loaded.checklist_items[0]["checked"])
        self.assertIn("Coffee", loaded.preview)

    def test_checklist_items_from_text(self):
        items = checklist_items_from_text("[x] Milk\n[ ] Coffee\nTea")

        self.assertEqual(items, [
            {"text": "Milk", "checked": True},
            {"text": "Coffee", "checked": False},
            {"text": "Tea", "checked": False},
        ])

    def test_migrates_quest_dict_to_note(self):
        note = NoteModel.from_dict({
            "title": "Old quest",
            "description": "Finish the UI",
            "due_date": "01-01-2027",
            "priority": 2,
            "category": "Work",
            "complete": True,
        })

        self.assertEqual(note.title, "Old quest")
        self.assertIn("Finish the UI", note.body)
        self.assertEqual(note.tags, "Work")
        self.assertTrue(note.archived)


class TestNotesController(unittest.TestCase):
    def test_add_update_delete_note(self):
        controller = NotesController()
        controller.add_note(NoteModel("Draft", "Body"))

        self.assertEqual(len(controller.get_notes()), 1)
        self.assertTrue(controller.update_note(0, "Final", "Updated body", "tag", "Blue", True, False))
        self.assertEqual(controller.get_notes()[0].title, "Final")
        self.assertTrue(controller.get_notes()[0].pinned)

        removed = controller.delete_note(0)
        self.assertEqual(removed.title, "Final")
        self.assertEqual(controller.get_notes(), [])

    def test_filter_and_search_notes(self):
        controller = NotesController()
        controller.add_note(NoteModel("Groceries", "Buy milk", "home", pinned=True))
        controller.add_note(NoteModel("Release", "Export markdown", "work", archived=True))

        pinned = controller.get_filtered_notes("Pinned")
        active_home = controller.get_filtered_notes("Active", "milk")
        archived = controller.get_filtered_notes("Archived")

        self.assertEqual([note.title for _, note in pinned], ["Groceries"])
        self.assertEqual([note.title for _, note in active_home], ["Groceries"])
        self.assertEqual([note.title for _, note in archived], ["Release"])

    def test_save_load_and_export(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            save_path = temp_path / "notes.json"
            export_path = temp_path / "notes.md"
            controller = NotesController(save_path)
            controller.add_note(NoteModel("Export me", "Hello export", "demo"))
            controller.save_notes()

            loaded = NotesController(save_path)
            ok, message = loaded.load_notes()
            self.assertTrue(ok, message)
            self.assertEqual(loaded.get_notes()[0].title, "Export me")

            loaded.export_notes(export_path)
            self.assertIn("Hello export", export_path.read_text(encoding="utf-8"))

    def test_json_export(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "notes.json"
            controller = NotesController()
            controller.add_note(NoteModel("JSON note", "Serializable"))

            controller.export_notes(export_path)

            data = json.loads(export_path.read_text(encoding="utf-8"))
            self.assertEqual(data[0]["title"], "JSON note")

    def test_checklist_markdown_export(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "checklist.md"
            controller = NotesController()
            controller.add_note(NoteModel(
                "Packing",
                "",
                note_type="checklist",
                checklist_items=[
                    {"text": "Laptop", "checked": True},
                    {"text": "Charger", "checked": False},
                ],
            ))

            controller.export_notes(export_path)
            content = export_path.read_text(encoding="utf-8")

            self.assertIn("- [x] Laptop", content)
            self.assertIn("- [ ] Charger", content)

    def test_export_includes_created_and_modified_dates(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "notes.txt"
            controller = NotesController()
            controller.add_note(NoteModel(
                "Timed note",
                "Has metadata",
                created_at="2026-01-01T12:00:00",
                updated_at="2026-01-02T13:30:00",
            ))

            controller.export_notes(export_path)
            content = export_path.read_text(encoding="utf-8")

            self.assertIn("Created: 2026-01-01 12:00", content)
            self.assertIn("Modified: 2026-01-02 13:30", content)

    def test_pdf_export(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "notes.pdf"
            controller = NotesController()
            controller.add_note(NoteModel(
                "PDF note",
                "Printable body",
                created_at="2026-01-01T12:00:00",
                updated_at="2026-01-02T13:30:00",
            ))

            controller.export_notes(export_path)
            content = export_path.read_bytes()

            self.assertTrue(content.startswith(b"%PDF-1.4"))
            self.assertIn(b"%%EOF", content)

    def test_set_checklist_item(self):
        controller = NotesController()
        note = controller.add_note(NoteModel(
            "Packing",
            "",
            note_type="checklist",
            checklist_items=[
                {"text": "Laptop", "checked": False},
            ],
        ))

        new_index = controller.set_checklist_item(note.id, 0, True)

        self.assertIsNotNone(new_index)
        updated = controller.get_notes()[new_index]
        self.assertTrue(updated.checklist_items[0]["checked"])
        self.assertIn("[x] Laptop", updated.body)


if __name__ == "__main__":
    unittest.main()
