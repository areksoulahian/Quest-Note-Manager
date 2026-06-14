# Importing necessary libraries and modules
import ttkbootstrap as ttk  # Import ttkbootstrap for enhanced UI styling
from ttkbootstrap.constants import *  # Import constants for ttkbootstrap styles
from tkinter import messagebox, Scrollbar, Frame  # Import tkinter components for message boxes and layout
from ttkbootstrap import Style, PhotoImage  # Import Style and PhotoImage for UI customization
import json  # Import JSON module for saving and loading quests
import datetime  # Import datetime module for handling dates
from pathlib import Path
import sys

from version import __version__


APP_NAME = "Quest Manager"


def resource_path(relative_path):
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / relative_path

# Function to validate date format
def is_valid_date(date_str):
    try:
        # Try to parse the date string into a datetime object
        datetime.datetime.strptime(date_str, "%m-%d-%Y")
        return True
    except ValueError:
        # Return False if parsing fails
        return False

# Function to validate priority (must be greater than or equal to 1)
def is_valid_priority(priority):
    return priority is not None and priority >= 1

# Model class representing a single quest
class QuestModel:
    def __init__(self, title, description, due_date=None, priority=1, complete=False, category="General"):
        # Initialize quest attributes
        self.title = title
        self.description = description
        self.due_date = due_date
        self.priority = priority
        self.complete = complete
        self.category = category

    def __str__(self):
        # Return a string representation of the quest
        status = "Yes" if self.complete else "No"
        return f"[{status}] (Priority: {self.priority}) [{self.category}] {self.title}: {self.description}, Due: {self.due_date}"

    def to_dict(self):
        # Convert quest attributes to a dictionary for JSON serialization
        return {
            "title": self.title,
            "description": self.description,
            "due_date": self.due_date,
            "priority": self.priority,
            "complete": self.complete,
            "category": self.category,
        }

    @staticmethod
    def from_dict(data):
        # Create a QuestModel instance from a dictionary
        return QuestModel(
            title=data["title"],
            description=data["description"],
            due_date=data.get("due_date"),
            priority=data["priority"],
            complete=data["complete"],
            category=data["category"],
        )

# Controller class to manage quests
class QuestController:
    def __init__(self):
        # Initialize an empty list to hold quests
        self.quests = []

    def add_quest(self, quest):
        # Add a quest to the list if its priority is not duplicated
        if self.is_duplicate_priority(quest.priority):
            return False
        self.quests.append(quest)
        self.sort_quests()  # Sort quests after adding
        return True

    def edit_quest(self, index, title, description, priority, category, due_date):
        # Edit an existing quest by index
        if 0 <= index < len(self.quests):
            if self.is_duplicate_priority(priority, exclude_index=index):
                return False
            # Update quest attributes
            self.quests[index].title = title
            self.quests[index].description = description
            self.quests[index].priority = priority
            self.quests[index].category = category
            self.quests[index].due_date = due_date
            self.sort_quests()  # Sort quests after editing
            return True
        return False

    def delete_quest(self, index):
        # Delete a quest by index
        if 0 <= index < len(self.quests):
            return self.quests.pop(index)
        return None

    def mark_complete(self, index):
        # Toggle the completion status of a quest
        if 0 <= index < len(self.quests):
            self.quests[index].complete = not self.quests[index].complete

    def sort_quests(self):
        # Sort quests by category and priority
        self.quests.sort(key=lambda quest: (quest.category, quest.priority))

    def get_quests(self):
        # Return the list of quests
        return self.quests

    def save_quests(self, filename="quests.json"):
        # Save the quests to a JSON file
        with open(filename, "w") as file:
            quests_data = [quest.to_dict() for quest in self.quests]
            json.dump(quests_data, file)

    def load_quests(self, filename="quests.json"):
        # Load quests from a JSON file
        try:
            with open(filename, "r") as file:
                quests_data = json.load(file)
                self.quests = [QuestModel.from_dict(data) for data in quests_data]
        except FileNotFoundError:
            # Handle case where file does not exist
            pass

    def is_duplicate_priority(self, priority, exclude_index=None):
        # Check if a priority already exists, optionally excluding a specific index
        for idx, quest in enumerate(self.quests):
            if idx != exclude_index and quest.priority == priority:
                return True
        return False

    def is_valid_date(self, date_str):
        return is_valid_date(date_str)

    def is_valid_priority(self, priority):
        return is_valid_priority(priority)

# View class to handle the graphical user interface
class QuestView:
    def __init__(self, root, controller):
        self.controller = controller  # Reference to the controller
        self.root = root  # Reference to the root window
        self.root.title(f"{APP_NAME} v{__version__}")  # Set window title

        # Set the window icon
        icon = PhotoImage(file=str(resource_path("shaqqqIcon.png")))  # Use a custom image file for the icon
        self.root.iconphoto(True, icon)

        # Create main layout frames
        self.main_frame = Frame(root)
        self.main_frame.pack(fill='both', expand=True)

        self.left_frame = Frame(self.main_frame)
        self.left_frame.grid(row=0, column=0, sticky='nsew', padx=2, pady=2)

        self.right_frame = Frame(self.main_frame)
        self.right_frame.grid(row=0, column=1, sticky='nsew', padx=2, pady=2)

        # Configure grid weights for resizing
        self.main_frame.grid_columnconfigure(0, weight=3)
        self.main_frame.grid_columnconfigure(1, weight=1)

        # Create Treeview for displaying quests
        self.tree = ttk.Treeview(self.left_frame, columns=("Title", "Priority", "Category", "Complete", "Description", "Due Date"), show="headings")
        # Set column headers and their properties
        self.tree.heading("Title", text="Title", anchor="w")
        self.tree.heading("Priority", text="Priority", anchor="w")
        self.tree.heading("Category", text="Category", anchor="w")
        self.tree.heading("Complete", text="Done?", anchor="w")
        self.tree.heading("Description", text="Description", anchor="w")
        self.tree.heading("Due Date", text="Due Date", anchor="w")
        self.tree.column("Title", width=150, anchor="w")
        self.tree.column("Priority", width=60, anchor="w")
        self.tree.column("Category", width=100, anchor="w")
        self.tree.column("Complete", width=40, anchor="w")
        self.tree.column("Description", width=300, anchor="w")
        self.tree.column("Due Date", width=80, anchor="w")
        self.tree.pack(pady=5, fill='x', expand=True)

        # Frame for buttons below the Treeview
        button_frame = Frame(self.left_frame)
        button_frame.pack(pady=5, fill='x')

        # Create buttons for actions and their commands
        self.add_button = ttk.Button(button_frame, text="Add", command=self.show_add_quest_fields, bootstyle=PRIMARY, width=12)
        self.add_button.pack(side=LEFT, padx=5, pady=5)

        self.edit_button = ttk.Button(button_frame, text="Edit", command=self.show_edit_quest_fields, bootstyle=WARNING, width=12)
        self.edit_button.pack(side=LEFT, padx=5, pady=5)

        self.complete_button = ttk.Button(button_frame, text="Complete", command=self.mark_complete, bootstyle=SUCCESS, width=12)
        self.complete_button.pack(side=LEFT, padx=5, pady=5)

        self.delete_button = ttk.Button(button_frame, text="Delete", command=self.delete_quest, bootstyle=DANGER, width=12)
        self.delete_button.pack(side=LEFT, padx=5, pady=5)

        self.save_button = ttk.Button(button_frame, text="Save", command=self.save_quests, bootstyle=SUCCESS, width=12)
        self.save_button.pack(side=LEFT, padx=5, pady=5)

        self.load_button = ttk.Button(button_frame, text="Load", command=self.load_quests, bootstyle=INFO, width=12)
        self.load_button.pack(side=LEFT, padx=5, pady=5)

        # Refresh the quests displayed in the Treeview
        self.refresh_quests()

        # Initialize form for adding/editing quests
        self.quest_form_frame = Frame(self.right_frame)
        self.quest_form_frame.pack(pady=5, fill='x')

        # Placeholder variables for form fields
        self.title_entry = None
        self.description_entry = None
        self.category_entry = None
        self.priority_entry = None
        self.due_date_entry = None
        self.cancel_button = None
        self.submit_button = None
        self.title_label = None
        self.description_label = None
        self.category_label = None
        self.priority_label = None
        self.due_date_label = None

        self.selected_quest_index = None  # Index of the selected quest for editing

        # Label for displaying messages
        self.message_label = ttk.Label(self.right_frame, text="", bootstyle=INFO)
        self.message_label.pack(pady=5)

    # Method to refresh the Treeview with updated quests
    def refresh_quests(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for idx, quest in enumerate(self.controller.get_quests()):
            status = "Yes" if quest.complete else "No"
            self.tree.insert("", "end", iid=idx, values=(
                quest.title, quest.priority, quest.category, status, quest.description, quest.due_date
            ))

    # More methods are defined below to handle actions like adding, editing, completing, deleting, and saving quests.
    # Method to display the form fields for adding a new quest
    def show_add_quest_fields(self):
        if self.title_entry is not None:  # Prevent multiple forms from being shown
            return

        # Create and display form fields for title, description, category, priority, and due date
        self.title_label = ttk.Label(self.quest_form_frame, text="Title:")
        self.title_label.pack(pady=3, padx=5)
        self.title_entry = ttk.Entry(self.quest_form_frame, width=30)
        self.title_entry.pack(pady=3, padx=5)

        self.description_label = ttk.Label(self.quest_form_frame, text="Description:")
        self.description_label.pack(pady=3, padx=5)
        self.description_entry = ttk.Entry(self.quest_form_frame, width=30)
        self.description_entry.pack(pady=3, padx=5)

        self.category_label = ttk.Label(self.quest_form_frame, text="Category:")
        self.category_label.pack(pady=3, padx=5)
        self.category_entry = ttk.Entry(self.quest_form_frame, width=30)
        self.category_entry.insert(0, "General")  # Default category
        self.category_entry.pack(pady=3, padx=5)

        self.priority_label = ttk.Label(self.quest_form_frame, text="Priority:")
        self.priority_label.pack(pady=3, padx=5)
        self.priority_entry = ttk.Entry(self.quest_form_frame, width=30)
        self.priority_entry.pack(pady=3, padx=5)

        self.due_date_label = ttk.Label(self.quest_form_frame, text="Due Date (MM-DD-YYYY):")
        self.due_date_label.pack(pady=3, padx=5)
        self.due_date_entry = ttk.Entry(self.quest_form_frame, width=30)
        self.due_date_entry.pack(pady=3, padx=5)

        # Buttons for submitting or canceling the quest addition
        self.submit_button = ttk.Button(self.quest_form_frame, text="Add Quest", command=self.submit_add_quest, bootstyle=PRIMARY, width=12)
        self.submit_button.pack(side=LEFT, padx=3, pady=3)

        self.cancel_button = ttk.Button(self.quest_form_frame, text="Cancel", command=self.cancel_add_quest, bootstyle=SECONDARY, width=12)
        self.cancel_button.pack(side=LEFT, padx=3, pady=3)

    # Method to handle the submission of a new quest
    def submit_add_quest(self):
        # Collect input values from the form
        title = self.title_entry.get()
        description = self.description_entry.get()
        category = self.category_entry.get()
        priority = self.priority_entry.get()
        due_date = self.due_date_entry.get()

        # Validate that all fields are filled
        if not title or not description or not priority or not due_date:
            self.show_message("All fields are required.", "warning")
            return

        try:
            # Convert priority to an integer
            priority = int(priority)
        except ValueError:
            self.show_message("Priority must be a valid integer.", "warning")
            return

        # Validate priority and date formats
        if not is_valid_priority(priority):
            self.show_message("Priority must be an integer greater than or equal to 1.", "warning")
            return

        if not is_valid_date(due_date):
            self.show_message("Please enter a valid date in the format MM-DD-YYYY.", "warning")
            return

        # Attempt to add the new quest to the controller
        if not self.controller.add_quest(QuestModel(title, description, due_date, priority, category=category)):
            self.show_message(f"Priority {priority} already exists. Please choose another priority.", "warning")
            return

        # Refresh the view and reset the form
        self.refresh_quests()
        self.cancel_add_quest()
        self.show_message(f"Quest '{title}' added.", "success")

    # Method to show feedback messages
    def show_message(self, message, style):
        self.message_label.config(text=message, bootstyle=style)
        # Automatically clear the message after 3 seconds
        self.root.after(3000, lambda: self.message_label.config(text=""))

    # Method to cancel the addition of a quest and clear the form fields
    def cancel_add_quest(self):
        if self.title_entry:
            # Destroy all form fields and labels
            self.title_label.destroy()
            self.title_entry.destroy()
            self.description_label.destroy()
            self.description_entry.destroy()
            self.category_label.destroy()
            self.category_entry.destroy()
            self.priority_label.destroy()
            self.priority_entry.destroy()
            self.due_date_label.destroy()
            self.due_date_entry.destroy()
            self.submit_button.destroy()
            self.cancel_button.destroy()

        # Reset form field references to None
        self.title_label = self.title_entry = self.description_label = self.description_entry = \
            self.category_label = self.category_entry = self.priority_label = self.priority_entry = \
            self.due_date_label = self.due_date_entry = self.submit_button = self.cancel_button = None

    # Method to display the form fields for editing a quest
    def show_edit_quest_fields(self):
        # Check if a quest is selected in the Treeview
        selected_item = self.tree.selection()
        if not selected_item:
            self.show_message("Please select a quest to edit.", "warning")
            return

        # Get the index of the selected quest
        self.selected_quest_index = int(selected_item[0])
        quest = self.controller.get_quests()[self.selected_quest_index]

        # Clear any existing form fields
        self.cancel_add_quest()

        # Populate the form with the selected quest's data
        self.title_label = ttk.Label(self.quest_form_frame, text="Title:")
        self.title_label.pack(pady=3, padx=5)
        self.title_entry = ttk.Entry(self.quest_form_frame, width=30)
        self.title_entry.insert(0, quest.title)
        self.title_entry.pack(pady=3, padx=5)

        self.description_label = ttk.Label(self.quest_form_frame, text="Description:")
        self.description_label.pack(pady=3, padx=5)
        self.description_entry = ttk.Entry(self.quest_form_frame, width=30)
        self.description_entry.insert(0, quest.description)
        self.description_entry.pack(pady=3, padx=5)

        self.category_label = ttk.Label(self.quest_form_frame, text="Category:")
        self.category_label.pack(pady=3, padx=5)
        self.category_entry = ttk.Entry(self.quest_form_frame, width=30)
        self.category_entry.insert(0, quest.category)
        self.category_entry.pack(pady=3, padx=5)

        self.priority_label = ttk.Label(self.quest_form_frame, text="Priority:")
        self.priority_label.pack(pady=3, padx=5)
        self.priority_entry = ttk.Entry(self.quest_form_frame, width=30)
        self.priority_entry.insert(0, str(quest.priority))
        self.priority_entry.pack(pady=3, padx=5)

        self.due_date_label = ttk.Label(self.quest_form_frame, text="Due Date (MM-DD-YYYY):")
        self.due_date_label.pack(pady=3, padx=5)
        self.due_date_entry = ttk.Entry(self.quest_form_frame, width=30)
        self.due_date_entry.insert(0, quest.due_date)
        self.due_date_entry.pack(pady=3, padx=5)

        # Buttons for saving changes or canceling the edit
        self.submit_button = ttk.Button(self.quest_form_frame, text="Save Changes", command=self.submit_edit_quest, bootstyle=PRIMARY, width=12)
        self.submit_button.pack(side=LEFT, padx=3, pady=3)

        self.cancel_button = ttk.Button(self.quest_form_frame, text="Cancel", command=self.cancel_edit_quest, bootstyle=SECONDARY, width=12)
        self.cancel_button.pack(side=LEFT, padx=3, pady=3)

    # Method to handle the submission of edited quest data
    def submit_edit_quest(self):
        # Collect updated values from the form
        title = self.title_entry.get()
        description = self.description_entry.get()
        category = self.category_entry.get()
        priority = self.priority_entry.get()
        due_date = self.due_date_entry.get()

        # Validate input fields
        if not title or not description or not priority or not due_date:
            self.show_message("All fields are required.", "warning")
            return

        try:
            priority = int(priority)  # Convert priority to an integer
        except ValueError:
            self.show_message("Priority must be a valid integer.", "warning")
            return

        if not is_valid_priority(priority):
            self.show_message("Priority must be an integer greater than or equal to 1.", "warning")
            return

        if not is_valid_date(due_date):
            self.show_message("Please enter a valid date in the format MM-DD-YYYY.", "warning")
            return

        # Attempt to save changes to the quest
        if not self.controller.edit_quest(self.selected_quest_index, title, description, priority, category, due_date):
            self.show_message(f"Priority {priority} already exists. Please choose another priority.", "warning")
            return

        # Refresh the view and clear the form
        self.refresh_quests()
        self.cancel_edit_quest()
        self.show_message("Quest updated.", "success")

    # Method to cancel quest editing and reset the form
    def cancel_edit_quest(self):
        self.cancel_add_quest()
        self.selected_quest_index = None

    # Method to toggle a quest's completion status
    def mark_complete(self):
        selected_item = self.tree.selection()
        if not selected_item:
            self.show_message("Please select a quest to mark as complete.", "warning")
            return
        index = int(selected_item[0])
        quest = self.controller.get_quests()[index]
        if quest.complete:
            message = "Quest marked as incomplete."
        else:
            message = "Quest marked as complete."
        self.controller.mark_complete(index)
        self.refresh_quests()
        self.cancel_add_quest()
        self.show_message(message, "success")

    # Method to delete a selected quest
    def delete_quest(self):
        selected_item = self.tree.selection()
        if not selected_item:
            self.show_message("Please select a quest to delete.", "warning")
            return
        index = int(selected_item[0])
        self.controller.delete_quest(index)
        self.refresh_quests()
        self.cancel_add_quest()
        self.show_message("Quest deleted.", "success")

    # Method to save all quests to a JSON file
    def save_quests(self):
        self.controller.save_quests()
        self.show_message("Quests saved.", "success")
        self.cancel_add_quest()

    # Method to load quests from a JSON file
    def load_quests(self):
        self.controller.load_quests()
        self.refresh_quests()
        self.show_message("Quests loaded.", "success")
        self.cancel_add_quest()

def main():
    # Create the root window with a dark theme
    root = ttk.Window(themename="darkly")
    controller = QuestController()  # Create the controller
    view = QuestView(root, controller)  # Create the view and link it to the controller
    root.mainloop()  # Start the main event loop


# Main entry point for the application
if __name__ == "__main__":
    main()
