import os
import datetime as dt
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ---------------- Paths ----------------
APP_DIR = os.path.join(os.path.expanduser("~"), ".JamOS")
NOTEPAD_DIR = os.path.join(APP_DIR, "NotepadFiles")
os.makedirs(NOTEPAD_DIR, exist_ok=True)

# ---------------- Taskbar Button ----------------
class TaskbarButton(ttk.Button):
    def __init__(self, master, text, on_click):
        super().__init__(master, text=text, command=on_click)
        self._active = False
        self._refresh()

    def set_active(self, active=True):
        self._active = active
        self._refresh()

    def _refresh(self):
        style = "TaskbarButton.Active.TButton" if self._active else "TaskbarButton.Inactive.TButton"
        self.configure(style=style)

# ---------------- Mini Window ----------------
class MiniWindow(tk.Frame):
    def __init__(self, master, wm, title="Window", size=(400, 300)):
        super().__init__(master, bd=2, relief="raised", bg="#2b2b2b")
        self.wm = wm
        self.title = title
        self.width, self.height = size

        # top bar
        self.bar = tk.Frame(self, bg="#1e1e1e", bd=1, relief="raised")
        self.bar.pack(fill="x")

        self.label = tk.Label(self.bar, text=title, fg="white", bg="#1e1e1e")
        self.label.pack(side="left", padx=4)

        self.btn_close = tk.Button(self.bar, text="X", bg="#aa3333", fg="white",
                                   command=self.close, bd=0, padx=6, pady=0)
        self.btn_close.pack(side="right")

        self.btn_min = tk.Button(self.bar, text="_", bg="#444", fg="white",
                                 command=self._toggle_minimize, bd=0, padx=6, pady=0)
        self.btn_min.pack(side="right")

        # content
        self.body = tk.Frame(self, bg="#2b2b2b")
        self.body.pack(expand=True, fill="both")

        # state
        self._minimized = False
        self._drag_offset = (0, 0)

        # events
        self.bar.bind("<Button-1>", self._start_drag, add="+")
        self.bar.bind("<B1-Motion>", self._on_drag, add="+")
        self.bar.bind("<Button-1>", lambda e: self.focus_to_front(), add="+")

        # place
        self.place(x=30, y=30, width=self.width, height=self.height)

    def _start_drag(self, event):
        self._drag_offset = (event.x, event.y)

    def _on_drag(self, event):
        dx, dy = self._drag_offset
        new_x = event.x_root - dx - self.master.winfo_rootx()
        new_y = event.y_root - dy - self.master.winfo_rooty()
        self.place(x=new_x, y=new_y)

    def _toggle_minimize(self):
        if self._minimized:
            self.body.pack(expand=True, fill="both")
            self._minimized = False
        else:
            self.body.forget()
            self._minimized = True

    def focus_to_front(self):
        self.lift()
        self.wm.set_active(self)

    def close(self):
        self.wm.unregister(self)
        self.destroy()
        self.wm.workspace_root.update_idletasks()

# ---------------- Window Manager ----------------
class WindowManager:
    def __init__(self, taskbar, workspace_root):
        self.windows = []
        self.taskbar = taskbar
        self.workspace_root = workspace_root

    def create_window(self, title):
        w = MiniWindow(self.workspace_root, self, title=title)
        self.register(w)
        return w

    def register(self, w):
        self.windows.append(w)
        btn = TaskbarButton(self.taskbar, text=w.title, on_click=w._toggle_minimize)
        btn.pack(side="left", padx=2)
        w.taskbar_button = btn
        self.set_active(w)

    def unregister(self, w):
        if w in self.windows:
            self.windows.remove(w)
            w.taskbar_button.destroy()

    def set_active(self, w):
        for win in self.windows:
            win.taskbar_button.set_active(win == w)

# ---------------- Notepad ----------------
def create_notepad(parent):
    frame = tk.Frame(parent, bg="white")
    text = tk.Text(frame, wrap="word", bg="white", fg="black")
    text.pack(expand=True, fill="both")

    # Buttons
    btn_frame = tk.Frame(frame, bg="#ccc")
    btn_frame.pack(fill="x")

    def save_file():
        file_path = filedialog.asksaveasfilename(initialdir=NOTEPAD_DIR,
                                                 defaultextension=".txt",
                                                 filetypes=[("All Files", "*.*")])
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(text.get("1.0", "end-1c"))
                messagebox.showinfo("Saved", f"File saved to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def open_file():
        file_path = filedialog.askopenfilename(initialdir=NOTEPAD_DIR,
                                               filetypes=[("All Files", "*.*")])
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    text.delete("1.0", "end")
                    text.insert("1.0", f.read())
            except Exception as e:
                messagebox.showerror("Error", str(e))

    tk.Button(btn_frame, text="Open", command=open_file).pack(side="left", padx=5, pady=2)
    tk.Button(btn_frame, text="Save", command=save_file).pack(side="left", padx=5, pady=2)

    return frame

# ---------------- Desktop ----------------
class Desktop(tk.Frame):
    def __init__(self, master, wm):
        super().__init__(master, bg="#004488")
        self.wm = wm
        self.build_shortcuts()

    def build_shortcuts(self):
        btn = tk.Button(self, text="Notepad", width=10, height=4, command=self.open_notepad)
        btn.grid(row=0, column=0, padx=20, pady=20)

    def open_notepad(self):
        w = self.wm.create_window("Notepad")
        for child in w.body.winfo_children():
            child.destroy()
        frame = create_notepad(w.body)
        frame.pack(expand=True, fill="both")

# ---------------- Start Menu ----------------
class StartMenu(tk.Frame):
    def __init__(self, master, wm, **kwargs):
        super().__init__(master, bg="#222844", bd=2, relief="raised", **kwargs)
        self.wm = wm
        self.visible = False
        self.build_menu()

    def build_menu(self):
        for child in self.winfo_children():
            child.destroy()
        tk.Label(self, text="Start Menu", bg="#222844", fg="white", anchor="w").pack(fill="x")
        tk.Button(self, text="Notepad", anchor="w", command=self.launch_notepad).pack(fill="x")
        tk.Button(self, text="Exit", bg="#aa3333", fg="white",
                  command=self.quit_app).pack(fill="x", pady=5)

    def launch_notepad(self):
        w = self.wm.create_window("Notepad")
        for child in w.body.winfo_children():
            child.destroy()
        frame = create_notepad(w.body)
        frame.pack(expand=True, fill="both")
        self.hide()

    def toggle(self):
        if self.visible:
            self.hide()
        else:
            self.build_menu()
            self.place(x=0, y=self.master.winfo_height()-200, width=200, height=200)
            self.visible = True

    def hide(self):
        self.place_forget()
        self.visible = False

    def quit_app(self):
        self.master.destroy()

# ---------------- Logon UI ----------------
class LogonUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("JamOS Logon")
        self.geometry("400x250")
        self.configure(bg="#222244")

        tk.Label(self, text="Welcome to JamOS", font=("Arial", 16), fg="white", bg="#222244").pack(pady=20)
        tk.Label(self, text="Username:", fg="white", bg="#222244").pack()
        self.username_entry = tk.Entry(self)
        self.username_entry.pack(pady=5)

        tk.Label(self, text="Password:", fg="white", bg="#222244").pack()
        self.password_entry = tk.Entry(self, show="*")
        self.password_entry.pack(pady=5)

        tk.Button(self, text="Login", command=self.login).pack(pady=20)

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        # Simple check for demonstration; you can replace with real auth
        if username == "admin" and password == "1234":
            self.destroy()
            app = App()
            app.mainloop()
        else:
            messagebox.showerror("Login Failed", "Incorrect username or password")

# ---------------- Main App ----------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("JamOS")
        self.geometry("800x600")
        self.configure(bg="black")

        # styles
        style = ttk.Style(self)
        style.configure("TaskbarButton.Active.TButton", background="#4444aa", foreground="white")
        style.configure("TaskbarButton.Inactive.TButton", background="#333333", foreground="white")

        # workspace
        self.workspace = tk.Frame(self, bg="#004488")
        self.workspace.pack(expand=True, fill="both")

        # taskbar
        self.taskbar = tk.Frame(self, bg="#222844", height=30)
        self.taskbar.pack(side="bottom", fill="x")

        self.wm = WindowManager(self.taskbar, self.workspace)
        self.desktop = Desktop(self.workspace, self.wm)
        self.desktop.pack(expand=True, fill="both")

        # start menu
        self.start_btn = tk.Button(self.taskbar, text="Start", bg="#222844", fg="white")
        self.start_btn.pack(side="left", padx=4)
        self.start_menu = StartMenu(self, self.wm)
        self.start_btn.config(command=self.start_menu.toggle)

        # clock
        self.clock_lbl = tk.Label(self.taskbar, fg="white", bg="#222844")
        self.clock_lbl.pack(side="right", padx=8)
        self.update_clock()

    def update_clock(self):
        now = dt.datetime.now().strftime("%H:%M:%S")
        self.clock_lbl.config(text=now)
        self.after(1000, self.update_clock)

# ---------------- Run Logon ----------------
if __name__ == "__main__":
    logon = LogonUI()
    logon.mainloop()

