import os
import shutil
from pathlib import Path

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex


BG = get_color_from_hex("#10131B")
PANEL = get_color_from_hex("#191F2B")
ACCENT = get_color_from_hex("#6C8CFF")
TEXT = get_color_from_hex("#F2F4FA")
MUTED = get_color_from_hex("#AAB3C5")


class PrimeFileManager(App):
    title = "Prime File Manager"

    def build(self):
        self.root_dir = Path(self.user_data_dir) / "workspace"
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.current_dir = self.root_dir

        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        root.canvas.before.clear()
        with root.canvas.before:
            from kivy.graphics import Color, Rectangle
            Color(*BG)
            self.bg_rect = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=self._update_bg, size=self._update_bg)

        header = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        header.add_widget(Label(text="[b]PRIME FILE MANAGER[/b]", markup=True,
                                color=TEXT, halign="left"))
        self.path_label = Label(text="", color=MUTED, font_size="11sp",
                                size_hint_x=1.5, halign="right")
        header.add_widget(self.path_label)
        root.add_widget(header)

        self.chooser = FileChooserListView(
            path=str(self.current_dir), filters=["*.py", "*.html", "*.htm", "*.txt", "*.css", "*.js"],
            dirselect=False, multiselect=False
        )
        root.add_widget(self.chooser)

        actions = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        for title, callback in [
            ("OPEN / EDIT", self.open_selected),
            ("NEW FILE", self.new_file),
            ("NEW FOLDER", self.new_folder),
            ("DELETE", self.delete_selected),
        ]:
            btn = Button(text=title, font_size="11sp", background_normal="",
                         background_color=ACCENT if title == "OPEN / EDIT" else PANEL,
                         color=TEXT)
            btn.bind(on_release=lambda _btn, fn=callback: fn())
            actions.add_widget(btn)
        root.add_widget(actions)

        nav = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        for title, callback in [("⬅ UP", self.go_up), ("REFRESH", self.refresh),
                                ("WORKSPACE INFO", self.show_info)]:
            btn = Button(text=title, background_normal="", background_color=PANEL,
                         color=TEXT, font_size="12sp")
            btn.bind(on_release=lambda _btn, fn=callback: fn())
            nav.add_widget(btn)
        root.add_widget(nav)

        self.refresh()
        return root

    def _update_bg(self, widget, *_):
        self.bg_rect.pos = widget.pos
        self.bg_rect.size = widget.size

    def refresh(self):
        self.chooser.path = str(self.current_dir)
        self.path_label.text = str(self.current_dir.relative_to(self.root_dir)) or "Workspace"
        self.chooser._update_files()

    def selected_path(self):
        if not self.chooser.selection:
            return None
        path = Path(self.chooser.selection[0]).resolve()
        try:
            path.relative_to(self.root_dir.resolve())
        except ValueError:
            return None
        return path

    def popup_message(self, title, message):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(Label(text=message, color=TEXT))
        close = Button(text="OK", size_hint_y=None, height=dp(42),
                       background_normal="", background_color=ACCENT)
        box.add_widget(close)
        popup = Popup(title=title, content=box, size_hint=(0.85, 0.35))
        close.bind(on_release=popup.dismiss)
        popup.open()

    def name_popup(self, title, hint, on_submit):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        field = TextInput(hint_text=hint, multiline=False, size_hint_y=None, height=dp(44))
        box.add_widget(field)
        row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        popup = Popup(title=title, content=box, size_hint=(0.88, 0.32))
        cancel = Button(text="CANCEL", background_normal="", background_color=PANEL)
        create = Button(text="CREATE", background_normal="", background_color=ACCENT)
        row.add_widget(cancel)
        row.add_widget(create)
        box.add_widget(row)
        cancel.bind(on_release=popup.dismiss)
        create.bind(on_release=lambda *_: self._submit_name(field.text, on_submit, popup))
        popup.open()

    def _submit_name(self, name, callback, popup):
        name = name.strip()
        if not name or name in (".", "..") or "/" in name or "\\" in name:
            self.popup_message("Invalid name", "Enter a simple file or folder name.")
            return
        popup.dismiss()
        callback(name)

    def new_file(self):
        self.name_popup("Create file", "example.py or page.html",
                        lambda name: self._create_file(name))

    def _create_file(self, name):
        path = self.current_dir / name
        if path.exists():
            self.popup_message("Already exists", "A file or folder with this name exists.")
            return
        if Path(name).suffix.lower() not in (".py", ".html", ".htm", ".txt", ".css", ".js"):
            self.popup_message("File type", "Use .py, .html, .htm, .txt, .css or .js")
            return
        path.write_text("", encoding="utf-8")
        self.refresh()
        self.edit_file(path)

    def new_folder(self):
        self.name_popup("Create folder", "Folder name",
                        lambda name: self._create_folder(name))

    def _create_folder(self, name):
        path = self.current_dir / name
        if path.exists():
            self.popup_message("Already exists", "A file or folder with this name exists.")
            return
        path.mkdir()
        self.refresh()

    def open_selected(self):
        path = self.selected_path()
        if path is None:
            self.popup_message("Select a file", "Choose a file first.")
        elif path.is_dir():
            self.current_dir = path
            self.refresh()
        else:
            self.edit_file(path)

    def edit_file(self, path):
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            self.popup_message("Cannot edit", "This file is not a readable text file.")
            return
        box = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(8))
        editor = TextInput(text=content, multiline=True, font_size="14sp",
                           background_color=get_color_from_hex("#0C1018"),
                           foreground_color=TEXT, cursor_color=ACCENT,
                           selection_color=ACCENT)
        box.add_widget(Label(text=path.name, size_hint_y=None, height=dp(28), color=MUTED))
        box.add_widget(editor)
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        save = Button(text="SAVE", background_normal="", background_color=ACCENT)
        close = Button(text="CLOSE", background_normal="", background_color=PANEL)
        row.add_widget(save)
        row.add_widget(close)
        box.add_widget(row)
        popup = Popup(title="Code / Text Editor", content=box, size_hint=(0.96, 0.92))
        save.bind(on_release=lambda *_: self.save_file(path, editor.text, popup))
        close.bind(on_release=popup.dismiss)
        popup.open()

    def save_file(self, path, content, popup):
        try:
            path.write_text(content, encoding="utf-8")
            popup.dismiss()
            self.refresh()
            self.popup_message("Saved", "Your changes were saved.")
        except OSError as exc:
            self.popup_message("Save failed", str(exc))

    def delete_selected(self):
        path = self.selected_path()
        if path is None:
            self.popup_message("Select item", "Choose a file or folder first.")
            return
        # Keep deletion inside this app's private workspace.
        try:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
            self.refresh()
        except OSError as exc:
            self.popup_message("Delete failed", str(exc))

    def go_up(self):
        if self.current_dir != self.root_dir:
            self.current_dir = self.current_dir.parent
            self.refresh()

    def show_info(self):
        self.popup_message("Workspace", "This starter app manages files inside its own private workspace. It does not access Android system folders or other apps' private data.")


if __name__ == "__main__":
    PrimeFileManager().run()
