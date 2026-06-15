import datetime
import json
import sys
from pathlib import Path
from tkinter import PhotoImage

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from version import __version__


APP_NAME = "Quest Manager"
DATE_FORMAT = "%m-%d-%Y"
FILTERS = ("All", "Active", "Completed", "Due Today", "Overdue")


def resource_path(relative_path):
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / relative_path


def default_data_path():
    return Path.home() / ".quest-manager" / "quests.json"


def parse_due_date(date_str):
    return datetime.datetime.strptime(date_str, DATE_FORMAT).date()


def is_valid_date(date_str):
    try:
        parse_due_date(date_str)
        return True
    except (TypeError, ValueError):
        return False


def is_valid_priority(priority):
    return priority is not None and 1 <= priority <= 5


class QuestModel:
    def __init__(self, title, description, due_date=None, priority=1, complete=False, category="General"):
        self.title = title
        self.description = description
        self.due_date = due_date
        self.priority = priority
        self.complete = complete
        self.category = category or "General"

    def __str__(self):
        status = "Yes" if self.complete else "No"
        return f"[{status}] (Priority: {self.priority}) [{self.category}] {self.title}: {self.description}, Due: {self.due_date}"

    def to_dict(self):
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
        return QuestModel(
            title=data["title"],
            description=data["description"],
            due_date=data.get("due_date"),
            priority=int(data.get("priority", 1)),
            complete=bool(data.get("complete", False)),
            category=data.get("category", "General"),
        )


class QuestController:
    def __init__(self, storage_path=None):
        self.quests = []
        self.storage_path = Path(storage_path) if storage_path else default_data_path()

    def add_quest(self, quest):
        self.quests.append(quest)
        self.sort_quests()
        return True

    def edit_quest(self, index, title, description, priority, category, due_date):
        if 0 <= index < len(self.quests):
            self.quests[index].title = title
            self.quests[index].description = description
            self.quests[index].priority = priority
            self.quests[index].category = category or "General"
            self.quests[index].due_date = due_date
            self.sort_quests()
            return True
        return False

    def delete_quest(self, index):
        if 0 <= index < len(self.quests):
            return self.quests.pop(index)
        return None

    def mark_complete(self, index):
        if 0 <= index < len(self.quests):
            self.quests[index].complete = not self.quests[index].complete
            return True
        return False

    def sort_quests(self):
        self.quests.sort(key=lambda quest: (
            quest.complete,
            quest.priority,
            parse_due_date(quest.due_date) if is_valid_date(quest.due_date) else datetime.date.max,
            quest.category.lower(),
            quest.title.lower(),
        ))

    def get_quests(self):
        return self.quests

    def get_filtered_quests(self, filter_name="All", search_text=""):
        search_text = search_text.strip().lower()
        today = datetime.date.today()
        results = []

        for index, quest in enumerate(self.quests):
            due_date = parse_due_date(quest.due_date) if is_valid_date(quest.due_date) else None
            matches_filter = (
                filter_name == "All"
                or (filter_name == "Active" and not quest.complete)
                or (filter_name == "Completed" and quest.complete)
                or (filter_name == "Due Today" and due_date == today)
                or (filter_name == "Overdue" and due_date is not None and due_date < today and not quest.complete)
            )
            haystack = " ".join([quest.title, quest.description, quest.category]).lower()
            matches_search = not search_text or search_text in haystack

            if matches_filter and matches_search:
                results.append((index, quest))

        return results

    def save_quests(self, filename=None):
        path = Path(filename) if filename else self.storage_path
        path.parent.mkdir(parents=True, exist_ok=True)
        quests_data = [quest.to_dict() for quest in self.quests]
        with path.open("w", encoding="utf-8") as file:
            json.dump(quests_data, file, indent=2)
        return path

    def load_quests(self, filename=None):
        path = Path(filename) if filename else self.storage_path
        try:
            with path.open("r", encoding="utf-8") as file:
                quests_data = json.load(file)
        except FileNotFoundError:
            self.quests = []
            return True, "No saved quests yet."
        except (json.JSONDecodeError, OSError) as error:
            return False, f"Could not load quests: {error}"

        if not isinstance(quests_data, list):
            return False, "Could not load quests: save file must contain a list."

        try:
            self.quests = [QuestModel.from_dict(data) for data in quests_data]
        except (KeyError, TypeError, ValueError) as error:
            return False, f"Could not load quests: {error}"

        self.sort_quests()
        return True, f"Loaded {len(self.quests)} quest(s)."

    def is_duplicate_priority(self, priority, exclude_index=None):
        return False

    def is_valid_date(self, date_str):
        return is_valid_date(date_str)

    def is_valid_priority(self, priority):
        return is_valid_priority(priority)


class QuestView:
    def __init__(self, root, controller):
        self.controller = controller
        self.root = root
        self.visible_indices = {}
        self.selected_quest_index = None
        self.root.title(f"{APP_NAME} v{__version__}")

        icon_path = resource_path("shaqqqIcon.png")
        if icon_path.exists():
            self.icon = PhotoImage(file=str(icon_path))
            self.root.iconphoto(True, self.icon)

        self.main_frame = ttk.Frame(root, padding=8)
        self.main_frame.pack(fill=BOTH, expand=True)
        self.main_frame.grid_columnconfigure(0, weight=3)
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=1)

        self.create_filters()
        self.create_quest_table()
        self.create_buttons()
        self.create_form()

        ok, message = self.controller.load_quests()
        self.refresh_quests()
        self.show_message(message, "success" if ok else "warning")

    def create_filters(self):
        filter_frame = ttk.Frame(self.main_frame)
        filter_frame.grid(row=0, column=0, columnspan=2, sticky=EW, pady=(0, 8))
        filter_frame.grid_columnconfigure(1, weight=1)

        ttk.Label(filter_frame, text="Search").grid(row=0, column=0, sticky=W, padx=(0, 6))
        self.search_var = ttk.StringVar()
        self.search_entry = ttk.Entry(filter_frame, textvariable=self.search_var)
        self.search_entry.grid(row=0, column=1, sticky=EW, padx=(0, 8))
        self.search_entry.bind("<KeyRelease>", lambda event: self.refresh_quests())

        self.filter_var = ttk.StringVar(value="All")
        self.filter_menu = ttk.Combobox(filter_frame, textvariable=self.filter_var, values=FILTERS, state="readonly", width=14)
        self.filter_menu.grid(row=0, column=2, sticky=E)
        self.filter_menu.bind("<<ComboboxSelected>>", lambda event: self.refresh_quests())

    def create_quest_table(self):
        self.left_frame = ttk.Frame(self.main_frame)
        self.left_frame.grid(row=1, column=0, sticky=NSEW, padx=(0, 8))
        self.left_frame.grid_rowconfigure(0, weight=1)
        self.left_frame.grid_columnconfigure(0, weight=1)

        columns = ("Title", "Priority", "Category", "Complete", "Description", "Due Date")
        self.tree = ttk.Treeview(self.left_frame, columns=columns, show="headings")
        for column in columns:
            self.tree.heading(column, text=column if column != "Complete" else "Done?", anchor=W)

        self.tree.column("Title", width=150, anchor=W)
        self.tree.column("Priority", width=60, anchor=W)
        self.tree.column("Category", width=100, anchor=W)
        self.tree.column("Complete", width=50, anchor=W)
        self.tree.column("Description", width=300, anchor=W)
        self.tree.column("Due Date", width=90, anchor=W)
        self.tree.grid(row=0, column=0, sticky=NSEW)

        scrollbar = ttk.Scrollbar(self.left_frame, orient=VERTICAL, command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky=NS)
        self.tree.configure(yscrollcommand=scrollbar.set)

    def create_buttons(self):
        button_frame = ttk.Frame(self.left_frame)
        button_frame.grid(row=1, column=0, columnspan=2, sticky=EW, pady=(8, 0))

        ttk.Button(button_frame, text="Edit", command=self.show_edit_quest_fields, bootstyle=WARNING, width=12).pack(side=LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="Complete", command=self.mark_complete, bootstyle=SUCCESS, width=12).pack(side=LEFT, padx=5)
        ttk.Button(button_frame, text="Delete", command=self.delete_quest, bootstyle=DANGER, width=12).pack(side=LEFT, padx=5)
        ttk.Button(button_frame, text="Reload", command=self.load_quests, bootstyle=INFO, width=12).pack(side=LEFT, padx=5)

    def create_form(self):
        self.right_frame = ttk.Frame(self.main_frame)
        self.right_frame.grid(row=1, column=1, sticky=NSEW)

        self.form_title = ttk.Label(self.right_frame, text="New Quest", font=("", 14, "bold"))
        self.form_title.pack(anchor=W, pady=(0, 8))

        self.title_entry = self.add_form_field("Title")
        self.description_entry = self.add_form_field("Description")
        self.category_entry = self.add_form_field("Category")
        self.category_entry.insert(0, "General")
        self.priority_entry = self.add_form_field("Priority (1-5)")
        ttk.Label(self.right_frame, text="Due Date").pack(anchor=W, pady=(4, 2))
        self.due_date_entry = ttk.DateEntry(self.right_frame, dateformat=DATE_FORMAT, firstweekday=6, bootstyle=PRIMARY)
        self.due_date_entry.pack(fill=X)

        form_buttons = ttk.Frame(self.right_frame)
        form_buttons.pack(fill=X, pady=(8, 0))
        self.submit_button = ttk.Button(form_buttons, text="Add Quest", command=self.submit_form, bootstyle=PRIMARY)
        self.submit_button.pack(side=LEFT, padx=(0, 5))
        ttk.Button(form_buttons, text="Clear", command=self.clear_form, bootstyle=SECONDARY).pack(side=LEFT)

        self.message_label = ttk.Label(self.right_frame, text="", bootstyle=INFO, wraplength=260)
        self.message_label.pack(anchor=W, pady=(12, 0))

    def add_form_field(self, label):
        ttk.Label(self.right_frame, text=label).pack(anchor=W, pady=(4, 2))
        entry = ttk.Entry(self.right_frame, width=32)
        entry.pack(fill=X)
        return entry

    def refresh_quests(self):
        selected_index = self.get_selected_index()
        self.visible_indices = {}
        for row in self.tree.get_children():
            self.tree.delete(row)

        for row_id, (index, quest) in enumerate(self.controller.get_filtered_quests(self.filter_var.get(), self.search_var.get())):
            iid = str(row_id)
            self.visible_indices[iid] = index
            status = "Yes" if quest.complete else "No"
            self.tree.insert("", END, iid=iid, values=(
                quest.title, quest.priority, quest.category, status, quest.description, quest.due_date
            ))
            if selected_index == index:
                self.tree.selection_set(iid)

    def submit_form(self):
        title = self.title_entry.get().strip()
        description = self.description_entry.get().strip()
        category = self.category_entry.get().strip() or "General"
        priority_text = self.priority_entry.get().strip()
        due_date = self.get_entry_text(self.due_date_entry)

        if not title or not description or not priority_text or not due_date:
            self.show_message("Title, description, priority, and due date are required.", "warning")
            return

        try:
            priority = int(priority_text)
        except ValueError:
            self.show_message("Priority must be a number from 1 to 5.", "warning")
            return

        if not is_valid_priority(priority):
            self.show_message("Priority must be a number from 1 to 5.", "warning")
            return

        if not is_valid_date(due_date):
            self.show_message("Please enter a valid date in MM-DD-YYYY format.", "warning")
            return

        if self.selected_quest_index is None:
            self.controller.add_quest(QuestModel(title, description, due_date, priority, category=category))
            message = f"Quest '{title}' added."
        else:
            self.controller.edit_quest(self.selected_quest_index, title, description, priority, category, due_date)
            message = f"Quest '{title}' updated."

        self.autosave()
        self.clear_form()
        self.refresh_quests()
        self.show_message(message, "success")

    def show_edit_quest_fields(self):
        index = self.get_selected_index()
        if index is None:
            self.show_message("Please select a quest to edit.", "warning")
            return

        quest = self.controller.get_quests()[index]
        self.selected_quest_index = index
        self.form_title.config(text="Editing Quest")
        self.submit_button.config(text="Save Changes")

        self.clear_entries()
        self.title_entry.insert(0, quest.title)
        self.description_entry.insert(0, quest.description)
        self.category_entry.insert(0, quest.category)
        self.priority_entry.insert(0, str(quest.priority))
        self.set_entry_text(self.due_date_entry, quest.due_date)

    def clear_form(self):
        self.selected_quest_index = None
        self.form_title.config(text="New Quest")
        self.submit_button.config(text="Add Quest")
        self.clear_entries()
        self.category_entry.insert(0, "General")
        self.set_entry_text(self.due_date_entry, datetime.date.today().strftime(DATE_FORMAT))

    def clear_entries(self):
        for entry in (self.title_entry, self.description_entry, self.category_entry, self.priority_entry, self.due_date_entry):
            self.set_entry_text(entry, "")

    def get_entry_text(self, entry):
        widget = getattr(entry, "entry", entry)
        return widget.get().strip()

    def set_entry_text(self, entry, value):
        widget = getattr(entry, "entry", entry)
        widget.delete(0, END)
        widget.insert(0, value)

    def get_selected_index(self):
        selected_item = self.tree.selection()
        if not selected_item:
            return None
        return self.visible_indices.get(selected_item[0])

    def mark_complete(self):
        index = self.get_selected_index()
        if index is None:
            self.show_message("Please select a quest to mark complete.", "warning")
            return

        self.controller.mark_complete(index)
        self.autosave()
        self.refresh_quests()
        self.clear_form()
        self.show_message("Quest status updated.", "success")

    def delete_quest(self):
        index = self.get_selected_index()
        if index is None:
            self.show_message("Please select a quest to delete.", "warning")
            return

        removed_quest = self.controller.delete_quest(index)
        self.autosave()
        self.refresh_quests()
        self.clear_form()
        self.show_message(f"Quest '{removed_quest.title}' deleted.", "success")

    def autosave(self):
        try:
            self.controller.save_quests()
        except OSError as error:
            self.show_message(f"Autosave failed: {error}", "danger")

    def load_quests(self):
        ok, message = self.controller.load_quests()
        self.refresh_quests()
        self.clear_form()
        self.show_message(message, "success" if ok else "warning")

    def show_message(self, message, style):
        self.message_label.config(text=message, bootstyle=style)
        self.root.after(3000, lambda: self.message_label.config(text=""))


def main():
    root = ttk.Window(themename="darkly")
    root.geometry("1100x560")
    controller = QuestController()
    QuestView(root, controller)
    root.mainloop()


if __name__ == "__main__":
    main()
