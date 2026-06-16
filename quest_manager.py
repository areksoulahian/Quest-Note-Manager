import datetime
import html
import json
import sys
import textwrap
import uuid
from pathlib import Path
from tkinter import PhotoImage, Toplevel, filedialog

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from version import __version__


APP_NAME = "Quest Notes"
SCROLL_BINDTAG = "QuestNotesScroll"
NOTE_COLORS = ("Default", "Yellow", "Green", "Blue", "Pink", "Purple")
NOTE_FILTERS = ("All", "Pinned", "Active", "Archived")
NOTE_TYPES = ("note", "checklist")
EXPORT_FORMATS = {
    ".json": "json",
    ".md": "markdown",
    ".txt": "text",
    ".html": "html",
    ".pdf": "pdf",
}


def resource_path(relative_path):
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / relative_path


def data_dir():
    return Path.home() / ".quest-manager"


def default_data_path():
    return data_dir() / "notes.json"


def legacy_data_path():
    return data_dir() / "quests.json"


def timestamp_now():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


def format_timestamp(value):
    if not value:
        return "Unknown"
    try:
        return datetime.datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return value


def note_metadata_parts(note):
    parts = [
        f"Created: {format_timestamp(note.created_at)}",
        f"Modified: {format_timestamp(note.updated_at)}",
    ]
    if note.tags:
        parts.append(f"Tags: {note.tags}")
    if note.pinned:
        parts.append("Pinned")
    if note.archived:
        parts.append("Archived")
    return parts


def normalize_checklist_items(items):
    normalized = []
    for item in items or []:
        if isinstance(item, dict):
            text = str(item.get("text", "")).strip()
            checked = bool(item.get("checked", False))
        else:
            text = str(item).strip()
            checked = False
        if text:
            normalized.append({"text": text, "checked": checked})
    return normalized


def checklist_items_from_text(text):
    items = []
    for line in text.splitlines():
        value = line.strip()
        if not value:
            continue
        checked = False
        lower_value = value.lower()
        for prefix in ("[x]", "x ", "- [x]", "* [x]"):
            if lower_value.startswith(prefix):
                checked = True
                value = value[len(prefix):].strip()
                break
        for prefix in ("[ ]", "- [ ]", "* [ ]"):
            if value.startswith(prefix):
                value = value[len(prefix):].strip()
                break
        if value:
            items.append({"text": value, "checked": checked})
    return items


def checklist_items_to_text(items):
    return "\n".join(
        f"{'[x]' if item.get('checked') else '[ ]'} {item.get('text', '')}"
        for item in normalize_checklist_items(items)
    )


class NoteModel:
    def __init__(
        self,
        title,
        body,
        tags="",
        color="Default",
        pinned=False,
        archived=False,
        created_at=None,
        updated_at=None,
        note_id=None,
        note_type="note",
        checklist_items=None,
    ):
        self.id = note_id or str(uuid.uuid4())
        self.title = title.strip()
        self.body = body.strip()
        self.tags = tags.strip()
        self.color = color if color in NOTE_COLORS else "Default"
        self.pinned = bool(pinned)
        self.archived = bool(archived)
        self.note_type = note_type if note_type in NOTE_TYPES else "note"
        self.checklist_items = normalize_checklist_items(checklist_items)
        self.created_at = created_at or timestamp_now()
        self.updated_at = updated_at or self.created_at

    @property
    def preview(self):
        if self.note_type == "checklist":
            text = " ".join(
                f"{'[x]' if item.get('checked') else '[ ]'} {item.get('text', '')}"
                for item in self.checklist_items
            )
        else:
            text = " ".join(self.body.split())
        return text[:120] + ("..." if len(text) > 120 else "")

    def touch(self):
        self.updated_at = timestamp_now()

    def matches(self, search_text):
        search_text = search_text.strip().lower()
        if not search_text:
            return True
        checklist_text = " ".join(item["text"] for item in self.checklist_items)
        haystack = " ".join([self.title, self.body, checklist_text, self.tags]).lower()
        return search_text in haystack

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "body": self.body,
            "tags": self.tags,
            "color": self.color,
            "pinned": self.pinned,
            "archived": self.archived,
            "note_type": self.note_type,
            "checklist_items": self.checklist_items,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @staticmethod
    def from_dict(data):
        if "body" in data:
            return NoteModel(
                title=data.get("title", "Untitled"),
                body=data.get("body", ""),
                tags=data.get("tags", ""),
                color=data.get("color", "Default"),
                pinned=data.get("pinned", False),
                archived=data.get("archived", False),
                created_at=data.get("created_at"),
                updated_at=data.get("updated_at"),
                note_id=data.get("id"),
                note_type=data.get("note_type", "note"),
                checklist_items=data.get("checklist_items", []),
            )

        # v1.x quest migration
        title = data.get("title") or data.get("description") or "Untitled quest"
        body_parts = []
        if data.get("description") and data.get("description") != title:
            body_parts.append(data["description"])
        if data.get("due_date"):
            body_parts.append(f"Due: {data['due_date']}")
        if data.get("priority"):
            body_parts.append(f"Priority: {data['priority']}")
        if data.get("complete"):
            body_parts.append("Completed")

        return NoteModel(
            title=title,
            body="\n".join(body_parts),
            tags=data.get("category", "Imported"),
            archived=bool(data.get("complete", False)),
        )


class NotesController:
    def __init__(self, storage_path=None):
        self.notes = []
        self.storage_path = Path(storage_path) if storage_path else default_data_path()

    def add_note(self, note):
        self.notes.append(note)
        self.sort_notes()
        return note

    def update_note(
        self,
        index,
        title,
        body,
        tags="",
        color="Default",
        pinned=False,
        archived=False,
        note_type="note",
        checklist_items=None,
    ):
        if not 0 <= index < len(self.notes):
            return False

        note = self.notes[index]
        note.title = title.strip()
        note.body = body.strip()
        note.tags = tags.strip()
        note.color = color if color in NOTE_COLORS else "Default"
        note.pinned = bool(pinned)
        note.archived = bool(archived)
        note.note_type = note_type if note_type in NOTE_TYPES else "note"
        note.checklist_items = normalize_checklist_items(checklist_items)
        note.touch()
        self.sort_notes()
        return True

    def delete_note(self, index):
        if 0 <= index < len(self.notes):
            return self.notes.pop(index)
        return None

    def toggle_archive(self, index):
        if 0 <= index < len(self.notes):
            self.notes[index].archived = not self.notes[index].archived
            self.notes[index].touch()
            self.sort_notes()
            return True
        return False

    def toggle_pin(self, index):
        if 0 <= index < len(self.notes):
            self.notes[index].pinned = not self.notes[index].pinned
            self.notes[index].touch()
            self.sort_notes()
            return True
        return False

    def set_checklist_item(self, note_id, item_index, checked):
        index = self.find_note_index(note_id)
        if index is None:
            return None

        note = self.notes[index]
        if note.note_type != "checklist" or not 0 <= item_index < len(note.checklist_items):
            return index

        note.checklist_items[item_index]["checked"] = bool(checked)
        note.body = checklist_items_to_text(note.checklist_items)
        note.touch()
        self.sort_notes()
        return self.find_note_index(note_id)

    def sort_notes(self):
        def updated_at_value(note):
            try:
                return datetime.datetime.fromisoformat(note.updated_at)
            except ValueError:
                return datetime.datetime.min

        self.notes.sort(key=lambda note: (
            not note.pinned,
            note.archived,
            -updated_at_value(note).timestamp(),
            note.title.lower(),
        ))

    def get_notes(self):
        return self.notes

    def find_note_index(self, note_id):
        for index, note in enumerate(self.notes):
            if note.id == note_id:
                return index
        return None

    def get_filtered_notes(self, filter_name="All", search_text=""):
        results = []
        for index, note in enumerate(self.notes):
            matches_filter = (
                filter_name == "All"
                or (filter_name == "Pinned" and note.pinned)
                or (filter_name == "Active" and not note.archived)
                or (filter_name == "Archived" and note.archived)
            )
            if matches_filter and note.matches(search_text):
                results.append((index, note))
        return results

    def save_notes(self, filename=None):
        path = Path(filename) if filename else self.storage_path
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as file:
            json.dump([note.to_dict() for note in self.notes], file, indent=2)
        return path

    def load_notes(self, filename=None):
        path = Path(filename) if filename else self.storage_path
        source_path = path
        if not source_path.exists() and filename is None and legacy_data_path().exists():
            source_path = legacy_data_path()

        try:
            with source_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            self.notes = []
            return True, "No saved notes yet."
        except (json.JSONDecodeError, OSError) as error:
            return False, f"Could not load notes: {error}"

        if not isinstance(data, list):
            return False, "Could not load notes: save file must contain a list."

        try:
            self.notes = [NoteModel.from_dict(item) for item in data]
        except (AttributeError, TypeError, ValueError) as error:
            return False, f"Could not load notes: {error}"

        self.sort_notes()
        if source_path != path:
            self.save_notes(path)
            return True, f"Imported {len(self.notes)} quest(s) as notes."
        return True, f"Loaded {len(self.notes)} note(s)."

    def export_notes(self, filename, notes=None):
        path = Path(filename)
        export_format = EXPORT_FORMATS.get(path.suffix.lower(), "markdown")
        notes = list(notes if notes is not None else self.notes)

        if export_format == "json":
            content = json.dumps([note.to_dict() for note in notes], indent=2)
        elif export_format == "pdf":
            self.export_pdf(path, notes)
            return path
        elif export_format == "html":
            content = self.export_html(notes)
        elif export_format == "text":
            content = self.export_text(notes)
        else:
            content = self.export_markdown(notes)

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def export_markdown(self, notes):
        sections = ["# Quest Notes Export", ""]
        for note in notes:
            sections.append(f"## {note.title or 'Untitled'}")
            meta = note_metadata_parts(note)
            if meta:
                sections.append("_" + " | ".join(meta) + "_")
            if note.note_type == "checklist":
                sections.append("")
                sections.extend(
                    f"- [{'x' if item.get('checked') else ' '}] {item.get('text', '')}"
                    for item in note.checklist_items
                )
                sections.append("")
            else:
                sections.extend(["", note.body, ""])
        return "\n".join(sections).strip() + "\n"

    def export_text(self, notes):
        blocks = []
        for note in notes:
            meta = " | ".join(note_metadata_parts(note))
            if note.note_type == "checklist":
                body = "\n".join(
                    f"{'[x]' if item.get('checked') else '[ ]'} {item.get('text', '')}"
                    for item in note.checklist_items
                )
            else:
                body = note.body
            blocks.append(f"{note.title or 'Untitled'}\n{'=' * max(8, len(note.title))}\n{meta}\n\n{body}")
        return "\n\n".join(blocks).strip() + "\n"

    def export_html(self, notes):
        cards = []
        for note in notes:
            meta = "<p><strong>Details:</strong> " + html.escape(" | ".join(note_metadata_parts(note))) + "</p>"
            if note.note_type == "checklist":
                body = "<ul>" + "".join(
                    f"<li><input type='checkbox' {'checked' if item.get('checked') else ''} disabled> "
                    f"{html.escape(item.get('text', ''))}</li>"
                    for item in note.checklist_items
                ) + "</ul>"
            else:
                body = "<p>" + html.escape(note.body).replace("\n", "<br>") + "</p>"
            cards.append(
                f"<article class='card {html.escape(note.color.lower())}'>"
                f"<h2>{html.escape(note.title or 'Untitled')}</h2>"
                f"{meta}{body}</article>"
            )
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>Quest Notes Export</title>"
            "<style>body{font-family:Arial,sans-serif;margin:32px;background:#f6f7f9;}"
            ".card{background:white;border:1px solid #ddd;border-radius:8px;padding:16px;margin:0 0 16px;}"
            ".yellow{background:#fff8c5}.green{background:#dcf8df}.blue{background:#dcecff}"
            ".pink{background:#ffe0ec}.purple{background:#eee2ff}</style></head><body>"
            "<h1>Quest Notes Export</h1>"
            + "".join(cards)
            + "</body></html>"
        )

    def export_pdf(self, path, notes):
        lines = ["Quest Notes Export", ""]
        for note in notes:
            lines.append(note.title or "Untitled")
            lines.append("-" * max(8, len(note.title or "Untitled")))
            lines.append(" | ".join(note_metadata_parts(note)))
            lines.append("")
            if note.note_type == "checklist":
                lines.extend(
                    f"{'[x]' if item.get('checked') else '[ ]'} {item.get('text', '')}"
                    for item in note.checklist_items
                )
            else:
                lines.extend(note.body.splitlines() or ["Empty note"])
            lines.extend(["", ""])

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.build_pdf(lines))

    def build_pdf(self, lines):
        wrapped_lines = []
        for line in lines:
            if not line:
                wrapped_lines.append("")
                continue
            wrapped_lines.extend(textwrap.wrap(line, width=88) or [""])

        lines_per_page = 48
        pages = [wrapped_lines[index:index + lines_per_page] for index in range(0, len(wrapped_lines), lines_per_page)] or [[]]

        objects = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            None,
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        ]
        page_refs = []

        for page_lines in pages:
            content = self.build_pdf_page_content(page_lines)
            content_object_number = len(objects) + 1
            objects.append(b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n" + content + b"\nendstream")
            page_object_number = len(objects) + 1
            page_refs.append(f"{page_object_number} 0 R".encode("ascii"))
            objects.append(
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                b"/Resources << /Font << /F1 3 0 R >> >> /Contents "
                + f"{content_object_number} 0 R".encode("ascii")
                + b" >>"
            )

        objects[1] = (
            b"<< /Type /Pages /Kids ["
            + b" ".join(page_refs)
            + b"] /Count "
            + str(len(page_refs)).encode("ascii")
            + b" >>"
        )

        output = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for index, obj in enumerate(objects, start=1):
            offsets.append(len(output))
            output.extend(f"{index} 0 obj\n".encode("ascii"))
            output.extend(obj)
            output.extend(b"\nendobj\n")

        xref_offset = len(output)
        output.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        output.extend(b"0000000000 65535 f \n")
        for offset in offsets[1:]:
            output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
        output.extend(
            b"trailer\n<< /Size "
            + str(len(objects) + 1).encode("ascii")
            + b" /Root 1 0 R >>\nstartxref\n"
            + str(xref_offset).encode("ascii")
            + b"\n%%EOF\n"
        )
        return bytes(output)

    def build_pdf_page_content(self, lines):
        commands = ["BT", "/F1 11 Tf", "14 TL", "50 742 Td"]
        for line in lines:
            commands.append(f"({self.escape_pdf_text(line)}) Tj")
            commands.append("T*")
        commands.append("ET")
        return "\n".join(commands).encode("latin-1", errors="replace")

    def escape_pdf_text(self, text):
        return str(text).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


# Backward-compatible aliases for older imports and launch scripts.
QuestModel = NoteModel
QuestController = NotesController


class NotesView:
    def __init__(self, root, controller):
        self.controller = controller
        self.root = root
        self.visible_indices = {}
        self.selected_note_index = None
        self.editor_visible = False
        self.view_mode = ttk.StringVar(value="Cards")
        self.root.title(f"{APP_NAME} v{__version__}")

        icon_path = resource_path("shaqqqIcon.png")
        if icon_path.exists():
            self.icon = PhotoImage(file=str(icon_path))
            self.root.iconphoto(True, self.icon)

        self.main_frame = ttk.Frame(root, padding=10)
        self.main_frame.pack(fill=BOTH, expand=True)
        self.main_frame.grid_columnconfigure(0, weight=3)
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=1)

        self.create_toolbar()
        self.create_content_area()
        self.create_editor()
        self.bind_app_shortcuts()
        self.hide_editor()

        ok, message = self.controller.load_notes()
        self.refresh_notes()
        self.show_message(message, "success" if ok else "warning")

    def create_toolbar(self):
        toolbar = ttk.Frame(self.main_frame)
        toolbar.grid(row=0, column=0, columnspan=2, sticky=EW, pady=(0, 8))
        toolbar.grid_columnconfigure(2, weight=1)

        ttk.Button(toolbar, text="New Note", command=self.begin_new_note, bootstyle=PRIMARY).grid(row=0, column=0, padx=(0, 8))
        ttk.Label(toolbar, text="Search").grid(row=0, column=1, sticky=W, padx=(0, 6))
        self.search_var = ttk.StringVar()
        search_entry = ttk.Entry(toolbar, textvariable=self.search_var)
        search_entry.grid(row=0, column=2, sticky=EW, padx=(0, 8))
        search_entry.bind("<KeyRelease>", lambda event: self.refresh_notes())

        self.filter_var = ttk.StringVar(value="Active")
        filter_menu = ttk.Combobox(toolbar, textvariable=self.filter_var, values=NOTE_FILTERS, state="readonly", width=6)
        filter_menu.grid(row=0, column=3, sticky=E, padx=(0, 8))
        filter_menu.bind("<<ComboboxSelected>>", lambda event: self.refresh_notes())

        ttk.Radiobutton(toolbar, text="Cards", variable=self.view_mode, value="Cards", command=self.refresh_notes).grid(row=0, column=4)
        ttk.Radiobutton(toolbar, text="List", variable=self.view_mode, value="List", command=self.refresh_notes).grid(row=0, column=5, padx=(4, 0))

        self.message_label = ttk.Label(toolbar, text="", bootstyle=INFO)
        self.message_label.grid(row=1, column=0, columnspan=6, sticky=W, pady=(8, 0))

    def create_content_area(self):
        self.left_frame = ttk.Frame(self.main_frame)
        self.left_frame.grid(row=1, column=0, sticky=NSEW, padx=(0, 10))
        self.left_frame.grid_columnconfigure(0, weight=1)
        self.left_frame.grid_rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            self.left_frame,
            columns=("Title", "Tags", "Created", "Modified", "Pinned", "Archived"),
            show="headings",
        )
        for column in ("Title", "Tags", "Created", "Modified", "Pinned", "Archived"):
            self.tree.heading(column, text=column, anchor=W)
        self.tree.column("Title", width=155, anchor=W)
        self.tree.column("Tags", width=85, anchor=W)
        self.tree.column("Created", width=112, anchor=W)
        self.tree.column("Modified", width=112, anchor=W)
        self.tree.column("Pinned", width=55, anchor=W)
        self.tree.column("Archived", width=65, anchor=W)
        self.tree.bind("<<TreeviewSelect>>", self.on_list_select)
        self.tree.bind("<Double-1>", lambda event: self.view_selected())

        self.card_canvas = ttk.Canvas(self.left_frame, highlightthickness=0)
        self.card_scrollbar = ttk.Scrollbar(self.left_frame, orient=VERTICAL, command=self.card_canvas.yview)
        self.card_frame = ttk.Frame(self.card_canvas)
        self.card_frame.grid_columnconfigure(0, weight=1)
        self.card_frame.grid_columnconfigure(1, weight=1)
        self.card_frame.bind("<Configure>", lambda event: self.card_canvas.configure(scrollregion=self.card_canvas.bbox("all")))
        self.card_window = self.card_canvas.create_window((0, 0), window=self.card_frame, anchor=NW)
        self.card_canvas.configure(yscrollcommand=self.card_scrollbar.set)
        self.card_canvas.bind("<Configure>", lambda event: self.card_canvas.itemconfigure(self.card_window, width=event.width))
        self.card_canvas.bind("<Enter>", lambda event: self.card_canvas.focus_set())
        self.card_frame.bind("<Enter>", lambda event: self.card_canvas.focus_set())

        self.action_frame = ttk.Frame(self.left_frame)
        self.action_frame.grid(row=1, column=0, columnspan=2, sticky=EW, pady=(8, 0))
        ttk.Button(self.action_frame, text="View", command=self.view_selected, bootstyle=INFO).pack(side=LEFT, padx=(0, 5))
        ttk.Button(self.action_frame, text="Edit", command=self.edit_selected, bootstyle=PRIMARY).pack(side=LEFT, padx=(0, 5))
        ttk.Button(self.action_frame, text="Pin", command=self.pin_selected, bootstyle=SECONDARY).pack(side=LEFT, padx=(0, 5))
        ttk.Button(self.action_frame, text="Archive", command=self.archive_selected, bootstyle=WARNING).pack(side=LEFT, padx=5)
        ttk.Button(self.action_frame, text="Delete", command=self.delete_selected, bootstyle=DANGER).pack(side=LEFT, padx=5)
        ttk.Button(self.action_frame, text="Export Selected", command=self.export_selected, bootstyle=INFO).pack(side=LEFT, padx=5)
        ttk.Button(self.action_frame, text="Export All", command=self.export_all, bootstyle=INFO).pack(side=LEFT, padx=5)

    def create_editor(self):
        self.editor_frame = ttk.Frame(self.main_frame)
        self.editor_frame.grid(row=1, column=1, sticky=NSEW)
        self.editor_frame.grid_columnconfigure(0, weight=1)

        self.editor_title = ttk.Label(self.editor_frame, text="New Note", font=("", 15, "bold"))
        self.editor_title.grid(row=0, column=0, sticky=W, pady=(0, 8))

        ttk.Label(self.editor_frame, text="Title").grid(row=1, column=0, sticky=W)
        self.title_entry = ttk.Entry(self.editor_frame)
        self.title_entry.grid(row=2, column=0, sticky=EW, pady=(2, 8))

        type_frame = ttk.Frame(self.editor_frame)
        type_frame.grid(row=3, column=0, sticky=W, pady=(0, 8))
        self.note_type_var = ttk.StringVar(value="note")
        ttk.Radiobutton(type_frame, text="Note", variable=self.note_type_var, value="note", command=self.update_editor_type_labels).pack(side=LEFT)
        ttk.Radiobutton(type_frame, text="Checklist", variable=self.note_type_var, value="checklist", command=self.update_editor_type_labels).pack(side=LEFT, padx=(8, 0))

        self.body_label = ttk.Label(self.editor_frame, text="Note")
        self.body_label.grid(row=4, column=0, sticky=W)
        self.body_text = ttk.Text(self.editor_frame, height=12, wrap=WORD)
        self.body_text.grid(row=5, column=0, sticky=NSEW, pady=(2, 8))
        self.body_text.bind("<Return>", self.handle_body_enter)

        ttk.Label(self.editor_frame, text="Tags").grid(row=6, column=0, sticky=W)
        self.tags_entry = ttk.Entry(self.editor_frame)
        self.tags_entry.grid(row=7, column=0, sticky=EW, pady=(2, 8))

        ttk.Label(self.editor_frame, text="Color").grid(row=8, column=0, sticky=W)
        self.color_var = ttk.StringVar(value="Default")
        self.color_menu = ttk.Combobox(self.editor_frame, textvariable=self.color_var, values=NOTE_COLORS, state="readonly")
        self.color_menu.grid(row=9, column=0, sticky=EW, pady=(2, 8))

        self.pinned_var = ttk.BooleanVar(value=False)
        self.archived_var = ttk.BooleanVar(value=False)
        ttk.Checkbutton(self.editor_frame, text="Pinned", variable=self.pinned_var).grid(row=10, column=0, sticky=W)
        ttk.Checkbutton(self.editor_frame, text="Archived", variable=self.archived_var).grid(row=11, column=0, sticky=W, pady=(0, 8))

        buttons = ttk.Frame(self.editor_frame)
        buttons.grid(row=12, column=0, sticky=EW)
        ttk.Button(buttons, text="Save Note", command=self.save_note, bootstyle=PRIMARY).pack(side=LEFT, padx=(0, 5))
        ttk.Button(buttons, text="Close", command=self.hide_editor, bootstyle=SECONDARY).pack(side=LEFT)

    def refresh_notes(self):
        selected_index = self.selected_note_index
        self.visible_indices = {}
        rows = self.controller.get_filtered_notes(self.filter_var.get(), self.search_var.get())

        self.tree.grid_remove()
        self.card_canvas.grid_remove()
        self.card_scrollbar.grid_remove()

        if self.view_mode.get() == "List":
            self.refresh_list(rows, selected_index)
            self.tree.grid(row=0, column=0, columnspan=2, sticky=NSEW)
        else:
            self.refresh_cards(rows, selected_index)
            self.card_canvas.grid(row=0, column=0, sticky=NSEW)
            self.card_scrollbar.grid(row=0, column=1, sticky=NS)

    def refresh_list(self, rows, selected_index):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for row_id, (index, note) in enumerate(rows):
            iid = str(row_id)
            self.visible_indices[iid] = index
            self.tree.insert("", END, iid=iid, values=(
                note.title or "Untitled",
                note.tags,
                format_timestamp(note.created_at),
                format_timestamp(note.updated_at),
                "Yes" if note.pinned else "No",
                "Yes" if note.archived else "No",
            ))
            if selected_index == index:
                self.tree.selection_set(iid)

    def refresh_cards(self, rows, selected_index):
        for child in self.card_frame.winfo_children():
            child.destroy()
        for row_id, (index, note) in enumerate(rows):
            iid = str(row_id)
            self.visible_indices[iid] = index
            card = ttk.Frame(self.card_frame, padding=10, bootstyle=SECONDARY if selected_index == index else DEFAULT)
            card.grid(row=row_id // 2, column=row_id % 2, sticky=NSEW, padx=5, pady=5)
            card.grid_columnconfigure(0, weight=1)
            title = note.title or "Untitled"
            ttk.Label(card, text=title, font=("", 12, "bold"), wraplength=230).grid(row=0, column=0, sticky=EW)
            pin_button = ttk.Button(
                card,
                text="📌",
                width=3,
                command=lambda note_id=note.id: self.pin_card(note_id),
                bootstyle=WARNING if note.pinned else SECONDARY,
            )
            pin_button.grid(row=0, column=1, sticky=NE, padx=(8, 0))
            ttk.Label(card, text=note.preview or "Empty note", wraplength=230).grid(row=1, column=0, columnspan=2, sticky=EW, pady=(6, 4))
            color = note.color if note.color != "Default" else ""
            meta = " | ".join(part for part in [color, *note_metadata_parts(note)] if part)
            ttk.Label(card, text=meta, bootstyle=SECONDARY, wraplength=230).grid(row=2, column=0, columnspan=2, sticky=EW)
            card.bind("<Button-1>", lambda event, idx=index: self.select_card(idx))
            for child in card.winfo_children():
                if child == pin_button:
                    continue
                child.bind("<Button-1>", lambda event, idx=index: self.select_card(idx))
            self.bind_mousewheel_tree(card)

        if selected_index is not None:
            self.root.after_idle(lambda: self.scroll_selected_card_into_view(selected_index))

    def bind_app_shortcuts(self):
        self.bind_mousewheel_tree(self.root)
        self.root.bind_class(SCROLL_BINDTAG, "<MouseWheel>", self.handle_card_mousewheel)
        self.root.bind_class(SCROLL_BINDTAG, "<Button-4>", self.handle_card_mousewheel)
        self.root.bind_class(SCROLL_BINDTAG, "<Button-5>", self.handle_card_mousewheel)
        self.root.bind_all("<MouseWheel>", self.handle_card_mousewheel)
        self.root.bind_all("<Button-4>", self.handle_card_mousewheel)
        self.root.bind_all("<Button-5>", self.handle_card_mousewheel)
        self.root.bind_all("<Up>", self.handle_card_arrow)
        self.root.bind_all("<Down>", self.handle_card_arrow)
        self.root.bind_all("<Left>", self.handle_card_arrow)
        self.root.bind_all("<Right>", self.handle_card_arrow)
        self.root.bind_all("<Return>", self.handle_card_enter)

    def bind_mousewheel_tree(self, widget):
        bindtags = widget.bindtags()
        if SCROLL_BINDTAG not in bindtags:
            widget.bindtags((SCROLL_BINDTAG, *bindtags))
        for child in widget.winfo_children():
            self.bind_mousewheel_tree(child)

    def select_card(self, index):
        self.selected_note_index = index
        self.refresh_notes()
        self.open_note_modal(index)

    def select_card_without_opening(self, index):
        self.selected_note_index = index
        self.refresh_notes()

    def handle_card_mousewheel(self, event):
        if self.view_mode.get() != "Cards" or not self.is_main_window_event(event) or self.event_is_typing_target(event):
            return None

        if getattr(event, "num", None) == 4:
            units = -3
        elif getattr(event, "num", None) == 5:
            units = 3
        else:
            delta = getattr(event, "delta", 0)
            if delta == 0:
                return None
            units = -1 if delta > 0 else 1

        self.card_canvas.yview_scroll(units, "units")
        return "break"

    def handle_card_arrow(self, event):
        if self.view_mode.get() != "Cards" or not self.focus_allows_card_shortcuts():
            return None

        visible_note_indices = list(self.visible_indices.values())
        if not visible_note_indices:
            return "break"

        if self.selected_note_index not in visible_note_indices:
            self.select_card_without_opening(visible_note_indices[0])
            return "break"

        position = visible_note_indices.index(self.selected_note_index)
        column_count = 2
        if event.keysym == "Left":
            new_position = max(0, position - 1)
        elif event.keysym == "Right":
            new_position = min(len(visible_note_indices) - 1, position + 1)
        elif event.keysym == "Up":
            new_position = max(0, position - column_count)
        elif event.keysym == "Down":
            new_position = min(len(visible_note_indices) - 1, position + column_count)
        else:
            return None

        self.select_card_without_opening(visible_note_indices[new_position])
        return "break"

    def handle_card_enter(self, event):
        if self.view_mode.get() != "Cards" or not self.focus_allows_card_shortcuts():
            return None
        if self.selected_note_index is not None:
            self.view_selected()
        return "break"

    def is_main_window_event(self, event):
        return event.widget.winfo_toplevel() == self.root

    def is_descendant(self, widget, ancestor):
        while widget is not None:
            if widget == ancestor:
                return True
            widget = getattr(widget, "master", None)
        return False

    def focus_is_typing_target(self):
        focus = self.root.focus_get()
        if focus is None:
            return False
        return focus.winfo_class() in {"Entry", "TEntry", "Text", "TCombobox", "Spinbox", "TSpinbox"}

    def event_is_typing_target(self, event):
        return event.widget.winfo_class() in {"Entry", "TEntry", "Text", "TCombobox", "Spinbox", "TSpinbox"}

    def focus_allows_card_shortcuts(self):
        if self.focus_is_typing_target():
            return False
        focus = self.root.focus_get()
        return (
            focus is None
            or focus == self.root
            or self.is_descendant(focus, self.left_frame)
            or self.is_descendant(focus, self.card_canvas)
            or self.is_descendant(focus, self.card_frame)
        )

    def scroll_selected_card_into_view(self, selected_index):
        if self.view_mode.get() != "Cards":
            return
        visible_note_indices = list(self.visible_indices.values())
        if selected_index not in visible_note_indices:
            return

        position = visible_note_indices.index(selected_index)
        row = position // 2
        widgets = self.card_frame.grid_slaves(row=row)
        if not widgets:
            return

        card = widgets[0]
        self.card_canvas.update_idletasks()
        canvas_height = self.card_canvas.winfo_height()
        content_height = max(self.card_frame.winfo_height(), 1)
        card_top = card.winfo_y()
        card_bottom = card_top + card.winfo_height()
        view_top = self.card_canvas.canvasy(0)
        view_bottom = view_top + canvas_height

        if card_top < view_top:
            self.card_canvas.yview_moveto(card_top / content_height)
        elif card_bottom > view_bottom:
            self.card_canvas.yview_moveto(max(0, (card_bottom - canvas_height) / content_height))

    def pin_card(self, note_id):
        index = self.controller.find_note_index(note_id)
        if index is None:
            return

        self.controller.toggle_pin(index)
        self.selected_note_index = self.controller.find_note_index(note_id)
        self.autosave()
        self.refresh_notes()

    def on_list_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        index = self.visible_indices.get(selected[0])
        if index is not None:
            self.selected_note_index = index

    def load_note_into_editor(self, index):
        note = self.controller.get_notes()[index]
        self.editor_title.config(text="Editing Note")
        self.show_editor(note.note_type)
        self.clear_editor_fields()
        self.title_entry.insert(0, note.title)
        if note.note_type == "checklist":
            self.body_text.insert("1.0", checklist_items_to_text(note.checklist_items))
        else:
            self.body_text.insert("1.0", note.body)
        self.tags_entry.insert(0, note.tags)
        self.color_var.set(note.color)
        self.pinned_var.set(note.pinned)
        self.archived_var.set(note.archived)

    def save_note(self):
        title = self.title_entry.get().strip()
        raw_body = self.body_text.get("1.0", "end-1c").strip()
        note_type = self.note_type_var.get()
        checklist_items = checklist_items_from_text(raw_body) if note_type == "checklist" else []
        body = checklist_items_to_text(checklist_items) if note_type == "checklist" else raw_body
        tags = self.tags_entry.get().strip()
        color = self.color_var.get()
        pinned = self.pinned_var.get()
        archived = self.archived_var.get()

        if not title and not body and not checklist_items:
            self.show_message("Add a title or note before saving.", "warning")
            return

        if self.selected_note_index is None:
            note = self.controller.add_note(
                NoteModel(
                    title or "Untitled",
                    body,
                    tags,
                    color,
                    pinned,
                    archived,
                    note_type=note_type,
                    checklist_items=checklist_items,
                )
            )
            self.selected_note_index = self.controller.get_notes().index(note)
            message = "Note added."
        else:
            note_id = self.controller.get_notes()[self.selected_note_index].id
            self.controller.update_note(
                self.selected_note_index,
                title or "Untitled",
                body,
                tags,
                color,
                pinned,
                archived,
                note_type,
                checklist_items,
            )
            self.selected_note_index = self.controller.find_note_index(note_id)
            message = "Note updated."

        self.autosave()
        self.refresh_notes()
        self.hide_editor()
        self.show_message(message, "success")

    def clear_editor(self):
        self.selected_note_index = None
        self.editor_title.config(text="New Note")
        self.note_type_var.set("note")
        self.update_editor_type_labels()
        self.clear_editor_fields()
        self.refresh_notes()

    def clear_editor_fields(self):
        self.title_entry.delete(0, END)
        self.body_text.delete("1.0", END)
        self.tags_entry.delete(0, END)
        self.color_var.set("Default")
        self.pinned_var.set(False)
        self.archived_var.set(False)

    def begin_new_note(self):
        self.open_new_note_modal()

    def edit_selected(self):
        note = self.get_selected_note()
        if note is not None:
            self.open_note_editor_modal(note.id)

    def view_selected(self):
        if self.require_selection():
            self.open_note_modal(self.selected_note_index)

    def open_note_modal(self, index):
        if index is None or not 0 <= index < len(self.controller.get_notes()):
            return

        note = self.controller.get_notes()[index]
        modal = Toplevel(self.root)
        modal.title(note.title or "Untitled")
        modal.transient(self.root)
        modal.grab_set()
        modal.geometry("520x420")

        container = ttk.Frame(modal, padding=14)
        container.pack(fill=BOTH, expand=True)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(2, weight=1)

        title = ("* " if note.pinned else "") + (note.title or "Untitled")
        ttk.Label(container, text=title, font=("", 16, "bold"), wraplength=470).grid(row=0, column=0, sticky=EW)

        color = note.color if note.color != "Default" else ""
        meta = " | ".join(part for part in [color, *note_metadata_parts(note)] if part)
        ttk.Label(container, text=meta, bootstyle=SECONDARY, wraplength=470).grid(row=1, column=0, sticky=EW, pady=(4, 12))

        body_frame = ttk.Frame(container)
        body_frame.grid(row=2, column=0, sticky=NSEW)
        body_frame.grid_columnconfigure(0, weight=1)
        body_frame.grid_rowconfigure(0, weight=1)

        if note.note_type == "checklist":
            body_canvas = ttk.Canvas(body_frame, highlightthickness=0)
            body_scrollbar = ttk.Scrollbar(body_frame, orient=VERTICAL, command=body_canvas.yview)
            checklist_frame = ttk.Frame(body_canvas)
            checklist_frame.bind("<Configure>", lambda event: body_canvas.configure(scrollregion=body_canvas.bbox("all")))
            window_id = body_canvas.create_window((0, 0), window=checklist_frame, anchor=NW)
            body_canvas.configure(yscrollcommand=body_scrollbar.set)
            body_canvas.bind("<Configure>", lambda event: body_canvas.itemconfigure(window_id, width=event.width))
            body_canvas.grid(row=0, column=0, sticky=NSEW)
            body_scrollbar.grid(row=0, column=1, sticky=NS)
            self.populate_checklist_modal(checklist_frame, note.id, note.checklist_items)
        else:
            text = ttk.Text(body_frame, wrap=WORD, height=12)
            text.grid(row=0, column=0, sticky=NSEW)
            text.insert("1.0", note.body or "Empty note")
            text.configure(state=DISABLED)
            text_scrollbar = ttk.Scrollbar(body_frame, orient=VERTICAL, command=text.yview)
            text_scrollbar.grid(row=0, column=1, sticky=NS)
            text.configure(yscrollcommand=text_scrollbar.set)

        buttons = ttk.Frame(container)
        buttons.grid(row=3, column=0, sticky=EW, pady=(12, 0))
        ttk.Button(buttons, text="Edit", command=lambda: self.edit_from_modal(modal, note.id), bootstyle=PRIMARY).pack(side=LEFT)
        ttk.Button(buttons, text="Close", command=modal.destroy, bootstyle=SECONDARY).pack(side=RIGHT)

    def get_selected_note(self):
        if self.selected_note_index is None:
            self.show_message("Select a note first.", "warning")
            return None
        if not 0 <= self.selected_note_index < len(self.controller.get_notes()):
            self.selected_note_index = None
            self.show_message("Select a note first.", "warning")
            return None
        return self.controller.get_notes()[self.selected_note_index]

    def populate_checklist_modal(self, parent, note_id, checklist_items):
        for row, item in enumerate(checklist_items):
            checked_var = ttk.BooleanVar(value=item.get("checked", False))
            checkbox = ttk.Checkbutton(
                parent,
                text=item.get("text", ""),
                variable=checked_var,
                command=lambda idx=row, var=checked_var: self.checklist_item_clicked(note_id, idx, var.get()),
            )
            checkbox.grid(row=row, column=0, sticky=W, pady=3)
        if not checklist_items:
            ttk.Label(parent, text="Empty checklist", bootstyle=SECONDARY).grid(row=0, column=0, sticky=W)

    def checklist_item_clicked(self, note_id, item_index, checked):
        self.selected_note_index = self.controller.set_checklist_item(note_id, item_index, checked)
        self.autosave()
        self.refresh_notes()

    def edit_from_modal(self, modal, note_id):
        index = self.controller.find_note_index(note_id)
        if index is not None:
            self.selected_note_index = index
            self.open_modal_editor(modal, note_id)

    def open_note_editor_modal(self, note_id):
        modal = Toplevel(self.root)
        modal.transient(self.root)
        modal.grab_set()
        self.open_modal_editor(modal, note_id)

    def open_new_note_modal(self):
        modal = Toplevel(self.root)
        modal.title("New Note")
        modal.transient(self.root)
        modal.grab_set()
        self.open_modal_editor(modal, None)

    def open_modal_editor(self, modal, note_id):
        index = self.controller.find_note_index(note_id) if note_id is not None else None
        if note_id is not None and index is None:
            modal.destroy()
            return

        note = self.controller.get_notes()[index] if index is not None else NoteModel("", "")
        for child in modal.winfo_children():
            child.destroy()

        modal.title(f"Edit - {note.title or 'Untitled'}" if note_id else "New Note")
        modal.geometry("560x520")

        container = ttk.Frame(modal, padding=14)
        container.pack(fill=BOTH, expand=True)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(5, weight=1)

        ttk.Label(container, text="Edit Note", font=("", 16, "bold")).grid(row=0, column=0, sticky=W, pady=(0, 10))

        ttk.Label(container, text="Title").grid(row=1, column=0, sticky=W)
        title_entry = ttk.Entry(container)
        title_entry.grid(row=2, column=0, sticky=EW, pady=(2, 8))
        title_entry.insert(0, note.title)

        type_var = ttk.StringVar(value=note.note_type)
        type_frame = ttk.Frame(container)
        type_frame.grid(row=3, column=0, sticky=W, pady=(0, 8))
        ttk.Radiobutton(type_frame, text="Note", variable=type_var, value="note").pack(side=LEFT)
        ttk.Radiobutton(type_frame, text="Checklist", variable=type_var, value="checklist").pack(side=LEFT, padx=(8, 0))

        ttk.Label(container, text="Content").grid(row=4, column=0, sticky=W)
        body_text = ttk.Text(container, wrap=WORD, height=12)
        body_text.grid(row=5, column=0, sticky=NSEW, pady=(2, 8))
        if note.note_type == "checklist":
            body_text.insert("1.0", checklist_items_to_text(note.checklist_items))
        else:
            body_text.insert("1.0", note.body)

        body_text.bind("<Return>", lambda event: self.modal_handle_enter(event, type_var, body_text))

        ttk.Label(container, text="Tags").grid(row=6, column=0, sticky=W)
        tags_entry = ttk.Entry(container)
        tags_entry.grid(row=7, column=0, sticky=EW, pady=(2, 8))
        tags_entry.insert(0, note.tags)

        options = ttk.Frame(container)
        options.grid(row=8, column=0, sticky=EW, pady=(0, 8))
        color_var = ttk.StringVar(value=note.color)
        ttk.Combobox(options, textvariable=color_var, values=NOTE_COLORS, state="readonly", width=12).pack(side=LEFT)
        pinned_var = ttk.BooleanVar(value=note.pinned)
        archived_var = ttk.BooleanVar(value=note.archived)
        ttk.Checkbutton(options, text="Pinned", variable=pinned_var).pack(side=LEFT, padx=(10, 0))
        ttk.Checkbutton(options, text="Archived", variable=archived_var).pack(side=LEFT, padx=(10, 0))

        buttons = ttk.Frame(container)
        buttons.grid(row=9, column=0, sticky=EW)
        ttk.Button(
            buttons,
            text="Save",
            command=lambda: self.save_modal_note(
                modal,
                note_id,
                title_entry,
                body_text,
                tags_entry,
                color_var,
                pinned_var,
                archived_var,
                type_var,
            ),
            bootstyle=PRIMARY,
        ).pack(side=LEFT)
        ttk.Button(buttons, text="Cancel", command=modal.destroy, bootstyle=SECONDARY).pack(side=RIGHT)

    def modal_handle_enter(self, event, type_var, body_text):
        if type_var.get() != "checklist":
            return None
        body_text.insert(INSERT, "\n[ ] ")
        return "break"

    def save_modal_note(self, modal, note_id, title_entry, body_text, tags_entry, color_var, pinned_var, archived_var, type_var):
        index = self.controller.find_note_index(note_id) if note_id is not None else None
        if note_id is not None and index is None:
            modal.destroy()
            return

        title = title_entry.get().strip() or "Untitled"
        raw_body = body_text.get("1.0", "end-1c").strip()
        note_type = type_var.get()
        checklist_items = checklist_items_from_text(raw_body) if note_type == "checklist" else []
        body = checklist_items_to_text(checklist_items) if note_type == "checklist" else raw_body

        if not title and not body and not checklist_items:
            return

        if note_id is None:
            note = self.controller.add_note(
                NoteModel(
                    title,
                    body,
                    tags_entry.get().strip(),
                    color_var.get(),
                    pinned_var.get(),
                    archived_var.get(),
                    note_type=note_type,
                    checklist_items=checklist_items,
                )
            )
            note_id = note.id
            message = "Note added."
        else:
            self.controller.update_note(
                index,
                title,
                body,
                tags_entry.get().strip(),
                color_var.get(),
                pinned_var.get(),
                archived_var.get(),
                note_type,
                checklist_items,
            )
            message = "Note updated."

        self.selected_note_index = self.controller.find_note_index(note_id)
        self.autosave()
        self.refresh_notes()
        modal.destroy()
        self.show_message(message, "success")

    def show_editor(self, note_type="note"):
        self.editor_visible = True
        self.note_type_var.set(note_type if note_type in NOTE_TYPES else "note")
        self.update_editor_type_labels()
        self.editor_frame.grid(row=1, column=1, sticky=NSEW)
        self.main_frame.grid_columnconfigure(0, weight=3)
        self.main_frame.grid_columnconfigure(1, weight=1)

    def hide_editor(self):
        self.editor_visible = False
        self.editor_frame.grid_remove()
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(1, weight=0)

    def update_editor_type_labels(self):
        if self.note_type_var.get() == "checklist":
            self.body_label.config(text="Checklist Items")
            if not self.body_text.get("1.0", "end-1c").strip():
                self.body_text.insert("1.0", "[ ] ")
        else:
            self.body_label.config(text="Note")

    def handle_body_enter(self, event):
        if self.note_type_var.get() != "checklist":
            return None

        self.body_text.insert(INSERT, "\n[ ] ")
        return "break"

    def pin_selected(self):
        if self.require_selection():
            note_id = self.controller.get_notes()[self.selected_note_index].id
            self.controller.toggle_pin(self.selected_note_index)
            self.selected_note_index = self.controller.find_note_index(note_id)
            self.autosave()
            self.refresh_notes()
            if self.editor_visible:
                self.load_note_into_editor(self.selected_note_index)

    def archive_selected(self):
        if self.require_selection():
            note_id = self.controller.get_notes()[self.selected_note_index].id
            self.controller.toggle_archive(self.selected_note_index)
            self.selected_note_index = self.controller.find_note_index(note_id)
            self.autosave()
            self.refresh_notes()
            if self.editor_visible:
                self.load_note_into_editor(self.selected_note_index)

    def delete_selected(self):
        if self.require_selection():
            removed = self.controller.delete_note(self.selected_note_index)
            self.autosave()
            self.hide_editor()
            self.clear_editor()
            self.refresh_notes()
            self.show_message(f"Deleted '{removed.title}'.", "success")

    def export_selected(self):
        if not self.require_selection():
            return
        self.export_notes([self.controller.get_notes()[self.selected_note_index]])

    def export_all(self):
        self.export_notes(self.controller.get_notes())

    def export_notes(self, notes):
        if not notes:
            self.show_message("No notes to export.", "warning")
            return
        filename = filedialog.asksaveasfilename(
            title="Export notes",
            defaultextension=".md",
            filetypes=[
                ("Markdown", "*.md"),
                ("JSON", "*.json"),
                ("Text", "*.txt"),
                ("HTML", "*.html"),
                ("PDF", "*.pdf"),
            ],
        )
        if filename:
            path = self.controller.export_notes(filename, notes)
            self.show_message(f"Exported to {path.name}.", "success")

    def require_selection(self):
        if self.selected_note_index is None:
            self.show_message("Select a note first.", "warning")
            return False
        return True

    def autosave(self):
        try:
            self.controller.save_notes()
        except OSError as error:
            self.show_message(f"Autosave failed: {error}", "danger")

    def show_message(self, message, style):
        self.message_label.config(text=message, bootstyle=style)
        self.root.after(3000, lambda: self.message_label.config(text=""))


def main():
    root = ttk.Window(themename="darkly")
    root.geometry("680x620")
    controller = NotesController()
    NotesView(root, controller)
    root.mainloop()


if __name__ == "__main__":
    main()
