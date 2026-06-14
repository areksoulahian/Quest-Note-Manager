import unittest
from quest_manager import QuestModel, QuestController


class TestQuestModel(unittest.TestCase):
    def test_to_dict(self):
        print("\nTest Case: QuestModel.to_dict()")
        # Arrange
        quest = QuestModel("Test Quest", "Test Description", "01-01-2025", 1, False, "Work")
        expected_dict = {
            "title": "Test Quest",
            "description": "Test Description",
            "due_date": "01-01-2025",
            "priority": 1,
            "complete": False,
            "category": "Work",
        }

        # Act
        result_dict = quest.to_dict()

        # Assert
        print(f"a) Test case: Convert QuestModel to dictionary")
        print(f"b) Expected Value: {expected_dict}")
        print(f"c) Test Results: {result_dict}")
        if result_dict == expected_dict:
            print("d) Conclusion: Passed")
        else:
            print("d) Conclusion: Not Passed")
        self.assertEqual(result_dict, expected_dict)

    def test_from_dict(self):
        print("\nTest Case: QuestModel.from_dict()")
        # Arrange
        data = {
            "title": "Test Quest",
            "description": "Test Description",
            "due_date": "01-01-2025",
            "priority": 1,
            "complete": False,
            "category": "Work",
        }

        # Act
        quest = QuestModel.from_dict(data)

        # Assert
        print(f"a) Test case: Convert dictionary to QuestModel")
        print(f"b) Expected Value: Title = {data['title']}, Description = {data['description']}")
        print(f"c) Test Results: Title = {quest.title}, Description = {quest.description}")
        if quest.title == data["title"] and quest.description == data["description"]:
            print("d) Conclusion: Passed")
        else:
            print("d) Conclusion: Not Passed")
        self.assertEqual(quest.title, data["title"])
        self.assertEqual(quest.description, data["description"])


class TestQuestController(unittest.TestCase):
    def setUp(self):
        """Initialize the controller for each test."""
        self.controller = QuestController()

    def test_add_quest(self):
        print("\nTest Case: Add a quest to QuestController")
        # Arrange
        quest = QuestModel("Test Quest", "Test Description", "01-01-2025", 1)
        expected_length = 1

        # Act
        result = self.controller.add_quest(quest)
        actual_length = len(self.controller.get_quests())

        # Assert
        print(f"a) Test case: Add quest with title '{quest.title}'")
        print(f"b) Expected Value: Number of quests = {expected_length}")
        print(f"c) Test Results: Number of quests = {actual_length}")
        if result and actual_length == expected_length:
            print("d) Conclusion: Passed")
        else:
            print("d) Conclusion: Not Passed")
        self.assertTrue(result)
        self.assertEqual(actual_length, expected_length)

    def test_duplicate_priority(self):
        print("\nTest Case: Prevent duplicate priority in QuestController")
        # Arrange
        quest1 = QuestModel("Quest 1", "Description 1", "01-01-2025", 1)
        quest2 = QuestModel("Quest 2", "Description 2", "01-02-2025", 1)
        self.controller.add_quest(quest1)
        expected_length = 1

        # Act
        result = self.controller.add_quest(quest2)
        actual_length = len(self.controller.get_quests())

        # Assert
        print(f"a) Test case: Add two quests with priority {quest1.priority}")
        print(f"b) Expected Value: Number of quests = {expected_length}")
        print(f"c) Test Results: Number of quests = {actual_length}")
        if not result and actual_length == expected_length:
            print("d) Conclusion: Passed")
        else:
            print("d) Conclusion: Not Passed")
        self.assertFalse(result)
        self.assertEqual(actual_length, expected_length)

    def test_delete_quest(self):
        print("\nTest Case: Delete a quest from QuestController")
        # Arrange
        quest = QuestModel("Test Quest", "Test Description", "01-01-2025", 1)
        self.controller.add_quest(quest)
        expected_length = 0

        # Act
        deleted_quest = self.controller.delete_quest(0)
        actual_length = len(self.controller.get_quests())

        # Assert
        print(f"a) Test case: Delete quest with title '{quest.title}'")
        print(f"b) Expected Value: Number of quests = {expected_length}")
        print(f"c) Test Results: Number of quests = {actual_length}")
        if deleted_quest and actual_length == expected_length:
            print("d) Conclusion: Passed")
        else:
            print("d) Conclusion: Not Passed")
        self.assertIsNotNone(deleted_quest)
        self.assertEqual(actual_length, expected_length)

    def test_edit_quest(self):
        print("\nTest Case: Edit an existing quest")
        # Arrange
        quest = QuestModel("Original Quest", "Original Description", "01-01-2025", 1)
        self.controller.add_quest(quest)
        expected_title = "Updated Quest"

        # Act
        result = self.controller.edit_quest(0, expected_title, "Updated Description", 2, "Work", "01-02-2025")
        updated_quest = self.controller.get_quests()[0]

        # Assert
        print(f"a) Test case: Edit quest at index 0 to update title to '{expected_title}'")
        print(f"b) Expected Value: Title = {expected_title}")
        print(f"c) Test Results: Title = {updated_quest.title}")
        if result and updated_quest.title == expected_title:
            print("d) Conclusion: Passed")
        else:
            print("d) Conclusion: Not Passed")
        self.assertTrue(result)
        self.assertEqual(updated_quest.title, expected_title)

    def test_mark_complete(self):
        print("\nTest Case: Mark a quest as complete/incomplete")
        # Arrange
        quest = QuestModel("Test Quest", "Test Description", "01-01-2025", 1)
        self.controller.add_quest(quest)
        expected_status_after_first_toggle = True
        expected_status_after_second_toggle = False

        # Act
        self.controller.mark_complete(0)
        first_toggle_status = self.controller.get_quests()[0].complete
        self.controller.mark_complete(0)
        second_toggle_status = self.controller.get_quests()[0].complete

        # Assert
        print(f"a) Test case: Toggle quest completion status twice")
        print(f"b) Expected Value: Status after first toggle = {expected_status_after_first_toggle}, after second toggle = {expected_status_after_second_toggle}")
        print(f"c) Test Results: Status after first toggle = {first_toggle_status}, after second toggle = {second_toggle_status}")
        if first_toggle_status == expected_status_after_first_toggle and second_toggle_status == expected_status_after_second_toggle:
            print("d) Conclusion: Passed")
        else:
            print("d) Conclusion: Not Passed")
        self.assertEqual(first_toggle_status, expected_status_after_first_toggle)
        self.assertEqual(second_toggle_status, expected_status_after_second_toggle)

    def test_is_valid_date(self):
        print("\nTest Case: Validate a date format")
        # Arrange
        valid_date = "01-01-2025"
        invalid_date = "31-02-2025"

        # Act
        valid_result = self.controller.is_valid_date(valid_date)
        invalid_result = self.controller.is_valid_date(invalid_date)

        # Assert
        print(f"a) Test case: Validate '{valid_date}' and '{invalid_date}'")
        print(f"b) Expected Value: Valid = True, Invalid = False")
        print(f"c) Test Results: Valid = {valid_result}, Invalid = {invalid_result}")
        if valid_result and not invalid_result:
            print("d) Conclusion: Passed")
        else:
            print("d) Conclusion: Not Passed")
        self.assertTrue(valid_result)
        self.assertFalse(invalid_result)


if __name__ == "__main__":
    unittest.main()
