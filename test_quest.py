import unittest
from quest_manager import QuestModel, QuestController

class TestQuestModel(unittest.TestCase):
    def test_to_dict(self):
        quest = QuestModel("Test Quest", "Test Description", "01-01-2025", 1, False, "Work")
        expected = {
            "title": "Test Quest",
            "description": "Test Description",
            "due_date": "01-01-2025",
            "priority": 1,
            "complete": False,
            "category": "Work",
        }
        self.assertEqual(quest.to_dict(), expected)

    def test_from_dict(self):
        data = {
            "title": "Test Quest",
            "description": "Test Description",
            "due_date": "01-01-2025",
            "priority": 1,
            "complete": False,
            "category": "Work",
        }
        quest = QuestModel.from_dict(data)
        self.assertEqual(quest.title, "Test Quest")
        self.assertEqual(quest.description, "Test Description")
        self.assertEqual(quest.due_date, "01-01-2025")
        self.assertEqual(quest.priority, 1)
        self.assertFalse(quest.complete)
        self.assertEqual(quest.category, "Work")


class TestQuestController(unittest.TestCase):
    def setUp(self):
        """Initialize the controller for each test."""
        self.controller = QuestController()

    def test_add_quest(self):
        quest = QuestModel("Test Quest", "Test Description", "01-01-2025", 1)
        result = self.controller.add_quest(quest)
        self.assertTrue(result)
        self.assertEqual(len(self.controller.get_quests()), 1)

    def test_duplicate_priority(self):
        quest1 = QuestModel("Quest 1", "Description 1", "01-01-2025", 1)
        quest2 = QuestModel("Quest 2", "Description 2", "01-02-2025", 1)
        self.controller.add_quest(quest1)
        result = self.controller.add_quest(quest2)
        self.assertFalse(result)  # Should not allow duplicate priority
        self.assertEqual(len(self.controller.get_quests()), 1)

    def test_delete_quest(self):
        quest = QuestModel("Test Quest", "Test Description", "01-01-2025", 1)
        self.controller.add_quest(quest)
        deleted_quest = self.controller.delete_quest(0)
        self.assertIsNotNone(deleted_quest)
        self.assertEqual(deleted_quest.title, "Test Quest")
        self.assertEqual(len(self.controller.get_quests()), 0)

    def test_edit_quest(self):
        quest = QuestModel("Original Quest", "Original Description", "01-01-2025", 1)
        self.controller.add_quest(quest)
        result = self.controller.edit_quest(0, "Updated Quest", "Updated Description", 2, "Work", "01-02-2025")
        self.assertTrue(result)
        updated_quest = self.controller.get_quests()[0]
        self.assertEqual(updated_quest.title, "Updated Quest")
        self.assertEqual(updated_quest.priority, 2)

    def test_mark_complete(self):
        quest = QuestModel("Test Quest", "Test Description", "01-01-2025", 1)
        self.controller.add_quest(quest)
        self.controller.mark_complete(0)
        self.assertTrue(self.controller.get_quests()[0].complete)
        self.controller.mark_complete(0)
        self.assertFalse(self.controller.get_quests()[0].complete)

    def test_save_and_load_quests(self):
        quest1 = QuestModel("Quest 1", "Description 1", "01-01-2025", 1)
        quest2 = QuestModel("Quest 2", "Description 2", "01-02-2025", 2)
        self.controller.add_quest(quest1)
        self.controller.add_quest(quest2)

        # Save quests
        self.controller.save_quests("test_quests.json")
        self.controller.quests = []  # Clear quests to ensure load works

        # Load quests
        self.controller.load_quests("test_quests.json")
        loaded_quests = self.controller.get_quests()
        self.assertEqual(len(loaded_quests), 2)
        self.assertEqual(loaded_quests[0].title, "Quest 1")
        self.assertEqual(loaded_quests[1].title, "Quest 2")

    def test_is_valid_date(self):
        self.assertTrue(self.controller.is_valid_date("01-01-2025"))
        self.assertFalse(self.controller.is_valid_date("31-02-2025"))  # Invalid date

    def test_is_valid_priority(self):
        self.assertTrue(self.controller.is_valid_priority(1))
        self.assertFalse(self.controller.is_valid_priority(0))  # Priority must be >= 1


if __name__ == "__main__":
    unittest.main()
