import tkinter as tk
from tkinter import ttk, messagebox  # Added messagebox for confirm dialogs
from client import APIClient


class LoginFrame(tk.Frame):
    def __init__(self, parent, on_login_success):
        super().__init__(parent)
        self.on_login_success = on_login_success

        tk.Label(self, text="Username:").pack(pady=5)
        self.username_entry = tk.Entry(self)
        self.username_entry.pack(pady=5)

        tk.Label(self, text="Password:").pack(pady=5)
        self.password_entry = tk.Entry(self, show="*")
        self.password_entry.pack(pady=5)

        tk.Button(self, text="Login", command=self.attempt_login).pack(pady=10)

    def attempt_login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        self.on_login_success(username, password)


class NotesApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.api = APIClient("http://127.0.0.1:8002")
        self.current_note_id = None
        self.notes_cache = {}

        self.title("Notes API Client")
        self.geometry("800x600")

        self.main_container = tk.Frame(self)
        self.main_container.pack(fill="both", expand=True)

        self.show_login()
        self.mainloop()

    def show_login(self):
        self.login_frame = LoginFrame(
            self.main_container, lambda u, p: self.handle_login(u, p)
        )
        self.login_frame.pack(pady=50)

    def handle_login(self, username, password):
        success, error = self.api.login(username, password)
        if success:
            self.login_frame.destroy()
            self.show_dashboard()
        else:
            print(f"Login failed: {error}")

    def show_dashboard(self):
        self.paned = tk.PanedWindow(self.main_container, orient="horizontal")
        self.paned.pack(fill="both", expand=True)

        # LEFT PANE (Navigation / List)
        self.left_frame = tk.Frame(self.paned)
        self.paned.add(self.left_frame)

        tk.Button(
            self.left_frame, text="New Note", command=self.prepare_new_note
        ).pack(fill="x")

        self.tree = ttk.Treeview(
            self.left_frame, columns=("ID", "Title"), show="headings"
        )
        self.tree.heading("Title", text="My Notes")
        self.tree.column("ID", width=0, stretch=tk.NO)
        self.tree.pack(fill="both", expand=True)

        # Style tag to identify completed notes in gray text
        self.tree.tag_configure("completed", foreground="gray")

        self.tree.bind("<<TreeviewSelect>>", self.on_note_selected)

        # RIGHT PANE (Editor)
        self.right_frame = tk.Frame(self.paned)
        self.paned.add(self.right_frame)

        # Title Field
        self.title_entry = tk.Entry(self.right_frame)
        self.title_entry.pack(fill="x", padx=10, pady=5)

        # Completion Toggle Checkbox
        self.completed_var = tk.BooleanVar()
        self.completed_check = ttk.Checkbutton(
            self.right_frame, text="Mark as Completed", variable=self.completed_var
        )
        self.completed_check.pack(anchor="w", padx=10, pady=2)

        # Content Text Editor
        self.content_text = tk.Text(self.right_frame, height=20)
        self.content_text.pack(fill="both", expand=True, padx=10, pady=5)

        # Action Buttons Layout (Side-by-side)
        btn_frame = tk.Frame(self.right_frame)
        btn_frame.pack(fill="x", padx=10, pady=5)

        tk.Button(
            btn_frame,
            text="Save Note",
            command=lambda: self.save_note(),
            bg="#2ecc71",
            fg="white" if tk.TkVersion >= 8.6 else "black"
        ).pack(side="left", padx=5)

        tk.Button(
            btn_frame,
            text="Delete Note",
            command=lambda: self.delete_note(),
            bg="#e74c3c",
            fg="white" if tk.TkVersion >= 8.6 else "black"
        ).pack(side="left", padx=5)

        # Add a status label at the bottom for non-intrusive feedback
        self.status_label = tk.Label(self.right_frame, text="", fg="#402ecc", font=("TkDefaultFont", 10, "italic"))
        self.status_label.pack(side="bottom", fill="x", pady=5)

        self.load_notes()

    def show_status(self, message, color="#402ecc"):
        self.status_label.config(text=message, fg=color)
        # Automatically clear the message after 3000 milliseconds (3 seconds)
        self.after(3000, lambda: self.status_label.config(text=""))

    def load_notes(self):
        self.notes_cache = {}
        notes, error = self.api.get_notes()
        if error:
            print(f"Error: {error}")
            return

        for i in self.tree.get_children():
            self.tree.delete(i)

        for note in notes:
            self.notes_cache[str(note["id"])] = note
            is_comp = note.get("is_completed", False)
            
            # Identify visually in list: gray text and prefix
            if is_comp:
                display_title = f"[✓] {note['title']}"
                self.tree.insert("", "end", values=(note["id"], display_title), tags=("completed",))
            else:
                display_title = note['title']
                self.tree.insert("", "end", values=(note["id"], display_title))

    def on_note_selected(self, event):
        selected = self.tree.selection()
        if not selected:
            return

        selected_item = selected[0]
        self.current_note_id = str(self.tree.item(selected_item, "values")[0])

        note = self.notes_cache.get(self.current_note_id)
        if note:
            self.title_entry.delete(0, tk.END)
            self.content_text.delete("1.0", tk.END)
            
            self.title_entry.insert(0, note["title"])
            self.content_text.insert("1.0", note.get("content", ""))
            
            # Sync our Checkbutton variable
            self.completed_var.set(note.get("is_completed", False))

    def prepare_new_note(self):
        self.current_note_id = None
        self.title_entry.delete(0, tk.END)
        self.content_text.delete("1.0", tk.END)
        self.completed_var.set(False)

        for item in self.tree.selection():
            self.tree.selection_remove(item)

        self.title_entry.focus()

    def save_note(self):
        title = self.title_entry.get()
        content = self.content_text.get("1.0", tk.END).strip()
        is_completed = self.completed_var.get()

        if not title.strip():
            self.show_status("Warning: Title cannot be empty", color="#e74c3c")
            return

        if self.current_note_id:
            # UPDATE LOGIC
            success, data = self.api.update_note(
                self.current_note_id, title, content, is_completed
            )
            if success:
                self.load_notes()
                self.show_status("Note updated successfully!")
            else:
                self.show_status("Failed to update note", color="#e74c3c")
        else:
            # CREATE LOGIC
            success, data = self.api.create_note(title, content)
            if success:
                self.title_entry.delete(0, tk.END)
                self.content_text.delete("1.0", tk.END)
                self.completed_var.set(False)
                self.load_notes()
                self.show_status("Note created successfully!")
            else:
                self.show_status("Failed to create note", color="#e74c3c")

    def delete_note(self):
        if not self.current_note_id:
            messagebox.showwarning("Warning", "No note selected to delete.")
            return

        # Pop standard Tkinter confirmation dialog
        confirm = messagebox.askyesno(
            "Confirm Delete", 
            "Are you absolutely sure you want to delete this note?"
        )
        if confirm:
            success, error = self.api.delete_note(self.current_note_id)
            if success:
                self.prepare_new_note()
                self.load_notes()
            else:
                messagebox.showerror("Error", f"Failed to delete note: {error}")


if __name__ == "__main__":
    app = NotesApp()