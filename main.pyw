import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json
import os
import threading
import sys
import re
import ctypes

# Windows API для відправки клавіш незалежно від розкладки
try:
    _user32 = ctypes.windll.user32

    # Virtual Key codes
    _VK_CONTROL = 0x11
    _VK_V       = 0x56
    _VK_C       = 0x43
    _VK_X       = 0x58
    _VK_Z       = 0x5A
    _VK_A       = 0x41
    _KEYEVENTF_KEYUP = 0x0002

    def _keybd_combo(*vk_codes):
        """Натиснути й відпустити комбінацію клавіш через keybd_event."""
        for vk in vk_codes:
            _user32.keybd_event(vk, 0, 0, 0)
        for vk in reversed(vk_codes):
            _user32.keybd_event(vk, 0, _KEYEVENTF_KEYUP, 0)

    def _send_ctrl_v(): _keybd_combo(_VK_CONTROL, _VK_V)
    def _send_ctrl_c(): _keybd_combo(_VK_CONTROL, _VK_C)
    def _send_ctrl_x(): _keybd_combo(_VK_CONTROL, _VK_X)
    def _send_ctrl_z(): _keybd_combo(_VK_CONTROL, _VK_Z)
    def _send_ctrl_a(): _keybd_combo(_VK_CONTROL, _VK_A)

    def _get_foreground_window():
        return _user32.GetForegroundWindow()

    def _set_foreground_window(hwnd):
        if hwnd:
            _user32.SetForegroundWindow(hwnd)

    WINAPI_AVAILABLE = True
except Exception:
    WINAPI_AVAILABLE = False
    def _send_ctrl_v(): pass
    def _send_ctrl_c(): pass
    def _send_ctrl_x(): pass
    def _send_ctrl_z(): pass
    def _send_ctrl_a(): pass
    def _get_foreground_window(): return None
    def _set_foreground_window(hwnd): pass


def bind_edit_keys(widget):
    """Прив'язати Ctrl+C/V/X/Z/A до віджета незалежно від розкладки клавіатури.

    Під Windows tkinter передає у event.keycode virtual key code (VK).
    VK-коди букв — це ASCII великої літери: C=67, V=86, X=88, Z=90, A=65.
    Вони стабільні і не залежать від розкладки (на відміну від event.keysym,
    який відображає символ поточної розкладки, напр. 'м' замість 'v').
    """
    IS_TEXT = isinstance(widget, tk.Text)

    # Windows Virtual Key codes — однакові при будь-якій розкладці
    VK = {
        67: "copy",        # C
        86: "paste",       # V
        88: "cut",         # X
        90: "undo",        # Z
        65: "select_all",  # A
    }

    def _copy():
        try:
            if IS_TEXT:
                if widget.tag_ranges("sel"):
                    widget.clipboard_clear()
                    widget.clipboard_append(widget.get("sel.first", "sel.last"))
            else:
                if widget.selection_present():
                    widget.clipboard_clear()
                    widget.clipboard_append(widget.selection_get())
        except Exception:
            pass

    def _cut():
        try:
            if IS_TEXT:
                if widget.tag_ranges("sel"):
                    widget.clipboard_clear()
                    widget.clipboard_append(widget.get("sel.first", "sel.last"))
                    widget.delete("sel.first", "sel.last")
            else:
                if widget.selection_present():
                    widget.clipboard_clear()
                    widget.clipboard_append(widget.selection_get())
                    widget.delete("sel.first", "sel.last")
        except Exception:
            pass

    def _paste():
        try:
            text = widget.clipboard_get()
            if IS_TEXT:
                if widget.tag_ranges("sel"):
                    widget.delete("sel.first", "sel.last")
                widget.insert("insert", text)
            else:
                if widget.selection_present():
                    widget.delete("sel.first", "sel.last")
                widget.insert("insert", text)
        except Exception:
            pass

    def _undo():
        try:
            widget.event_generate("<<Undo>>")
        except Exception:
            pass

    def _select_all():
        try:
            if IS_TEXT:
                widget.tag_add("sel", "1.0", "end-1c")
                widget.mark_set("insert", "end")
            else:
                widget.select_range(0, "end")
                widget.icursor("end")
        except Exception:
            pass

    ACTIONS = {
        "copy": _copy, "cut": _cut, "paste": _paste,
        "undo": _undo, "select_all": _select_all,
    }

    def on_key(event):
        # event.state біт 0x4 = Ctrl натиснутий
        if not (event.state & 0x4):
            return
        action = VK.get(event.keycode)
        if action:
            ACTIONS[action]()
            return "break"

    widget.bind("<KeyPress>", on_key, add=True)


def extract_variables(text):
    """Return ordered unique list of $variable names found in text."""
    return list(dict.fromkeys(re.findall(r'\$([A-Za-zА-Яа-яЄєІіЇїҐґ_][A-Za-zА-Яа-яЄєІіЇїҐґ_0-9]*)', text)))

# Try to import keyboard for hotkey support
try:
    import keyboard
    KEYBOARD_AVAILABLE = True
except ImportError:
    KEYBOARD_AVAILABLE = False

# Try to import pyperclip for clipboard
try:
    import pyperclip
    CLIPBOARD_AVAILABLE = True
except ImportError:
    CLIPBOARD_AVAILABLE = False

TEMPLATES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates.json")
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")

DARK_BG = "#1a1a2e"
PANEL_BG = "#16213e"
ACCENT = "#0f3460"
HIGHLIGHT = "#e94560"
TEXT_COLOR = "#eaeaea"
MUTED = "#8892a4"
BORDER = "#2a2a4a"
ROW_HOVER = "#1e2a4a"
ROW_SELECT = "#0f3460"


def load_templates():
    if os.path.exists(TEMPLATES_FILE):
        try:
            with open(TEMPLATES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return [
        {"alias": "Привіт", "description": "Вітання", "text": "Привіт! Як справи?"},
        {"alias": "Дякую", "description": "Подяка", "text": "Дякую за відповідь!"},
        {"alias": "Зустріч", "description": "Запит на зустріч", "text": "Можемо обговорити це на зустрічі?"},
    ]


def save_templates(templates):
    with open(TEMPLATES_FILE, "w", encoding="utf-8") as f:
        json.dump(templates, f, ensure_ascii=False, indent=2)


DEFAULT_HOTKEY = "ctrl+f12"


def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"hotkey": DEFAULT_HOTKEY}


def save_settings(settings):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)


class SettingsDialog(tk.Toplevel):
    """Діалог налаштувань: зміна гарячої клавіші."""

    def __init__(self, parent, current_hotkey, on_save):
        super().__init__(parent)
        self.on_save = on_save
        self.recorded_hotkey = current_hotkey
        self._pressed_keys = set()
        self._recording = False

        self.title("Налаштування")
        self.configure(bg=DARK_BG)
        self.resizable(False, False)
        self.grab_set()
        self.attributes("-topmost", True)

        self._build_ui(current_hotkey)

        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = 420
        h = max(260, self.winfo_reqheight() + 24)
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        self.bind("<Escape>", lambda e: self.destroy())

    def _build_ui(self, current_hotkey):
        # Header
        header = tk.Frame(self, bg=ACCENT, pady=10, padx=16)
        header.pack(fill="x")
        tk.Label(header, text="⚙️ Налаштування", font=("Segoe UI", 13, "bold"),
                 bg=ACCENT, fg=TEXT_COLOR).pack(side="left")

        content = tk.Frame(self, bg=DARK_BG, padx=24, pady=18)
        content.pack(fill="both", expand=True)

        tk.Label(content, text="Гаряча клавіша для виклику вікна шаблонів:",
                 font=("Segoe UI", 10), bg=DARK_BG, fg=MUTED).pack(anchor="w")

        key_row = tk.Frame(content, bg=DARK_BG)
        key_row.pack(fill="x", pady=(8, 0))

        self.hotkey_label = tk.Label(key_row, text=current_hotkey.upper(),
                                     font=("Segoe UI", 13, "bold"),
                                     bg=PANEL_BG, fg=HIGHLIGHT, padx=14, pady=8,
                                     relief="flat", bd=0,
                                     highlightthickness=1, highlightbackground=BORDER)
        self.hotkey_label.pack(side="left", padx=(0, 12))

        self.record_btn = tk.Button(key_row, text="🎹 Записати клавішу",
                                    font=("Segoe UI", 10), bg=ACCENT, fg=TEXT_COLOR,
                                    relief="flat", padx=12, pady=6, cursor="hand2",
                                    activebackground=ROW_SELECT, activeforeground=TEXT_COLOR,
                                    command=self._start_recording)
        self.record_btn.pack(side="left")

        self.hint_label = tk.Label(content, text="",
                                   font=("Segoe UI", 9), bg=DARK_BG, fg=MUTED)
        self.hint_label.pack(anchor="w", pady=(6, 0))

        # Footer
        footer = tk.Frame(self, bg=PANEL_BG, pady=12, padx=20)
        footer.pack(fill="x")
        footer.columnconfigure(0, weight=1)
        footer.columnconfigure(1, weight=1)
        tk.Button(footer, text="Скасувати", command=self.destroy,
                  font=("Segoe UI", 11), bg=BORDER, fg=TEXT_COLOR,
                  relief="flat", pady=10, cursor="hand2",
                  activebackground=ACCENT, activeforeground=TEXT_COLOR).grid(
                  row=0, column=0, sticky="ew", padx=(0, 6))
        tk.Button(footer, text="💾 Зберегти", command=self._confirm,
                  font=("Segoe UI", 11, "bold"), bg=HIGHLIGHT, fg="white",
                  relief="flat", pady=10, cursor="hand2",
                  activebackground="#c73652", activeforeground="white").grid(
                  row=0, column=1, sticky="ew")

    def _start_recording(self):
        self._recording = True
        self._pressed_keys = set()
        self.record_btn.config(text="⏹ Зупинити запис", command=self._stop_recording,
                               bg=HIGHLIGHT, fg="white", activebackground="#c73652")
        self.hotkey_label.config(text="...", fg=MUTED)
        self.hint_label.config(text="Натисніть бажану комбінацію клавіш…")
        self.bind("<KeyPress>", self._on_key_press)
        self.bind("<KeyRelease>", self._on_key_release)
        self.focus_force()

    def _stop_recording(self):
        self._recording = False
        self.unbind("<KeyPress>")
        self.unbind("<KeyRelease>")
        self.record_btn.config(text="🎹 Записати клавішу", command=self._start_recording,
                               bg=ACCENT, fg=TEXT_COLOR, activebackground=ROW_SELECT)
        self.hint_label.config(text="")

    def _on_key_press(self, event):
        if not self._recording:
            return
        parts = []
        if event.state & 0x4:
            parts.append("ctrl")
        if event.state & 0x1:
            parts.append("shift")
        if event.state & 0x20000:
            parts.append("alt")
        key = event.keysym.lower()
        if key not in ("control_l", "control_r", "shift_l", "shift_r",
                       "alt_l", "alt_r", "super_l", "super_r"):
            parts.append(key)
            combo = "+".join(parts)
            self.recorded_hotkey = combo
            self.hotkey_label.config(text=combo.upper(), fg=HIGHLIGHT)
            self._stop_recording()
        return "break"

    def _on_key_release(self, event):
        return "break"

    def _confirm(self):
        self.on_save(self.recorded_hotkey)
        self.destroy()


class VariablesDialog(tk.Toplevel):
    """Asks user to fill in all $variables found in a template text."""

    def __init__(self, parent, text, on_done):
        super().__init__(parent)
        self.text = text
        self.on_done = on_done
        self.variables = extract_variables(text)
        self.entries = {}

        self.title("Заповніть змінні")
        self.configure(bg=DARK_BG)
        self.resizable(True, True)
        self.grab_set()
        self.attributes("-topmost", True)

        self._build_ui()

        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = 460
        h = max(220, self.winfo_reqheight() + 40)
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        self.minsize(400, 180)
        self.bind("<Escape>", lambda e: self.destroy())

    def _build_ui(self):
        # Header
        header = tk.Frame(self, bg=ACCENT, pady=10, padx=16)
        header.pack(fill="x")
        tk.Label(header, text="✏️ Заповніть змінні шаблону",
                 font=("Segoe UI", 12, "bold"), bg=ACCENT, fg=TEXT_COLOR).pack(side="left")

        # Fields for each variable
        content = tk.Frame(self, bg=DARK_BG, padx=20, pady=14)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)

        for i, var in enumerate(self.variables):
            tk.Label(content, text=f"${var}", font=("Segoe UI", 10, "bold"),
                     bg=DARK_BG, fg=HIGHLIGHT).grid(row=i*2, column=0, sticky="w", pady=(8, 2))
            e = tk.Entry(content, font=("Segoe UI", 11), bg=PANEL_BG, fg=TEXT_COLOR,
                         insertbackground=TEXT_COLOR, relief="flat", bd=0,
                         highlightthickness=1, highlightbackground=BORDER,
                         highlightcolor=HIGHLIGHT)
            e.grid(row=i*2+1, column=0, sticky="ew", ipady=6)
            e.bind("<Tab>", lambda ev, idx=i: self._focus_next(idx))
            e.bind("<Return>", lambda ev, idx=i: self._focus_next(idx))
            bind_edit_keys(e)
            self.entries[var] = e

        # Focus first entry
        if self.entries:
            self.entries[self.variables[0]].focus_set()

        # Footer
        footer = tk.Frame(self, bg=PANEL_BG, pady=12, padx=20)
        footer.pack(fill="x")
        footer.columnconfigure(0, weight=1)
        footer.columnconfigure(1, weight=1)
        tk.Button(footer, text="Скасувати", command=self.destroy,
                  font=("Segoe UI", 11), bg=BORDER, fg=TEXT_COLOR,
                  relief="flat", pady=10, cursor="hand2",
                  activebackground=ACCENT, activeforeground=TEXT_COLOR).grid(
                  row=0, column=0, sticky="ew", padx=(0, 6))
        tk.Button(footer, text="✅ Вставити", command=self._confirm,
                  font=("Segoe UI", 11, "bold"), bg=HIGHLIGHT, fg="white",
                  relief="flat", pady=10, cursor="hand2",
                  activebackground="#c73652", activeforeground="white").grid(
                  row=0, column=1, sticky="ew")

    def _focus_next(self, current_idx):
        next_idx = current_idx + 1
        if next_idx < len(self.variables):
            self.entries[self.variables[next_idx]].focus_set()
        else:
            self._confirm()
        return "break"

    def _confirm(self):
        result = self.text
        for var in self.variables:
            value = self.entries[var].get()
            result = re.sub(r'\$' + re.escape(var) + r'(?![A-Za-zА-Яа-яЄєІіЇїҐґ_0-9])',
                            value, result)
        self.on_done(result)
        self.destroy()


class TemplatePickerWindow(tk.Toplevel):
    def __init__(self, parent, templates, on_select):
        super().__init__(parent)
        self.templates = templates
        self.on_select = on_select
        self.filtered = list(templates)

        self.title("Шаблони")
        self.configure(bg=DARK_BG)
        self.resizable(True, True)
        self.minsize(400, 300)

        self.attributes("-topmost", True)

        self._build_ui()

        # Center on screen after UI is built
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = max(560, self.winfo_reqwidth() + 20)
        h = max(420, self.winfo_reqheight() + 20)
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

        self.lift()
        self.focus_force()

        self.bind("<Escape>", lambda e: self.destroy())

    def _build_ui(self):
        # Header
        header = tk.Frame(self, bg=ACCENT, pady=10, padx=16)
        header.pack(fill="x")
        tk.Label(header, text="⚡ Виберіть шаблон", font=("Segoe UI", 13, "bold"),
                 bg=ACCENT, fg=TEXT_COLOR).pack(side="left")
        tk.Label(header, text="ESC — закрити", font=("Segoe UI", 9),
                 bg=ACCENT, fg=MUTED).pack(side="right")

        # Search
        search_frame = tk.Frame(self, bg=PANEL_BG, pady=10, padx=16)
        search_frame.pack(fill="x")
        tk.Label(search_frame, text="🔍", font=("Segoe UI", 12),
                 bg=PANEL_BG, fg=MUTED).pack(side="left", padx=(0, 6))
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self._filter)
        entry = tk.Entry(search_frame, textvariable=self.search_var,
                         font=("Segoe UI", 11), bg=ACCENT, fg=TEXT_COLOR,
                         insertbackground=TEXT_COLOR, relief="flat",
                         bd=0, highlightthickness=1, highlightbackground=BORDER,
                         highlightcolor=HIGHLIGHT)
        entry.pack(side="left", fill="x", expand=True, ipady=5)
        entry.focus_set()
        entry.bind("<Down>", self._focus_list)
        entry.bind("<Return>", self._on_enter_search)
        bind_edit_keys(entry)

        # Table
        table_frame = tk.Frame(self, bg=DARK_BG)
        table_frame.pack(fill="both", expand=True, padx=16, pady=(0, 10))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Custom.Treeview",
                        background=PANEL_BG,
                        foreground=TEXT_COLOR,
                        fieldbackground=PANEL_BG,
                        rowheight=32,
                        font=("Segoe UI", 10),
                        borderwidth=0)
        style.configure("Custom.Treeview.Heading",
                        background=ACCENT,
                        foreground=TEXT_COLOR,
                        font=("Segoe UI", 10, "bold"),
                        borderwidth=0,
                        relief="flat")
        style.map("Custom.Treeview",
                  background=[("selected", ROW_SELECT)],
                  foreground=[("selected", TEXT_COLOR)])

        self.tree = ttk.Treeview(table_frame, columns=("alias", "description"),
                                 show="headings", style="Custom.Treeview")
        self.tree.heading("alias", text="Псевдонім")
        self.tree.heading("description", text="Опис")
        self.tree.column("alias", width=160, minwidth=100)
        self.tree.column("description", width=320, minwidth=200)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Return>", self._on_tree_enter)

        self._populate()

        # Footer
        footer = tk.Frame(self, bg=PANEL_BG, pady=8, padx=16)
        footer.pack(fill="x")
        tk.Label(footer, text="✏ = є змінні  •  Двічі клікніть або Enter для вставки",
                 font=("Segoe UI", 9), bg=PANEL_BG, fg=MUTED).pack(side="left")
        tk.Button(footer, text="Гаразд", command=self._select_current,
                  font=("Segoe UI", 10, "bold"), bg=HIGHLIGHT, fg="white",
                  relief="flat", padx=16, pady=4, cursor="hand2",
                  activebackground="#c73652", activeforeground="white").pack(side="right", padx=(6, 0))
        tk.Button(footer, text="Відміна", command=self.destroy,
                  font=("Segoe UI", 10), bg=BORDER, fg=TEXT_COLOR,
                  relief="flat", padx=16, pady=4, cursor="hand2",
                  activebackground=ACCENT, activeforeground=TEXT_COLOR).pack(side="right")

    def _populate(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for t in self.filtered:
            has_vars = bool(extract_variables(t["text"]))
            alias = ("✏ " if has_vars else "") + t["alias"]
            self.tree.insert("", "end", values=(alias, t["description"]))
        if self.filtered:
            first = self.tree.get_children()[0]
            self.tree.selection_set(first)

    def _filter(self, *args):
        q = self.search_var.get().lower()
        self.filtered = [t for t in self.templates
                         if q in t["alias"].lower() or q in t["description"].lower() or q in t["text"].lower()]
        self._populate()

    def _focus_list(self, event):
        children = self.tree.get_children()
        if children:
            self.tree.focus(children[0])
            self.tree.selection_set(children[0])
            self.tree.focus_set()

    def _on_enter_search(self, event):
        self._select_current()

    def _on_double_click(self, event):
        self._select_current()

    def _on_tree_enter(self, event):
        self._select_current()

    def _select_current(self):
        sel = self.tree.selection()
        if not sel:
            return
        idx = self.tree.index(sel[0])
        if idx < len(self.filtered):
            text = self.filtered[idx]["text"]
            variables = extract_variables(text)
            if variables:
                # Hide picker, show variables dialog, then call on_select with filled text
                self.withdraw()
                def on_vars_done(filled_text):
                    self.on_select(filled_text)
                    self.destroy()
                def on_vars_cancel():
                    self.deiconify()
                    self.lift()
                    self.focus_force()
                dlg = VariablesDialog(self, text, on_vars_done)
                dlg.protocol("WM_DELETE_WINDOW", lambda: (dlg.destroy(), on_vars_cancel()))
                dlg.bind("<Escape>", lambda e: (dlg.destroy(), on_vars_cancel()))
            else:
                self.on_select(text)
                self.destroy()


class TemplateEditor(tk.Toplevel):
    def __init__(self, parent, template=None, on_save=None):
        super().__init__(parent)
        self.template = template or {"alias": "", "description": "", "text": ""}
        self.on_save = on_save
        self.result = None

        self.title("Редагувати шаблон" if template else "Новий шаблон")
        self.configure(bg=DARK_BG)
        self.resizable(True, True)
        self.minsize(480, 500)
        self.grab_set()

        self._build_ui()

        # Center on screen after build
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - 520) // 2
        y = (sh - 540) // 2
        self.geometry(f"520x540+{x}+{y}")

        self.bind("<Escape>", lambda e: self.destroy())

    def _build_ui(self):
        # Header
        header = tk.Frame(self, bg=ACCENT, pady=10, padx=16)
        header.pack(fill="x")
        title = "✏️ Редагувати шаблон" if self.template.get("alias") else "✨ Новий шаблон"
        tk.Label(header, text=title, font=("Segoe UI", 13, "bold"),
                 bg=ACCENT, fg=TEXT_COLOR).pack(side="left")

        content = tk.Frame(self, bg=DARK_BG, padx=20, pady=16)
        content.pack(fill="both", expand=True)

        def field(label, var_name, row):
            tk.Label(content, text=label, font=("Segoe UI", 10, "bold"),
                     bg=DARK_BG, fg=MUTED).grid(row=row*2, column=0, sticky="w", pady=(8, 2))
            e = tk.Entry(content, font=("Segoe UI", 11), bg=PANEL_BG, fg=TEXT_COLOR,
                         insertbackground=TEXT_COLOR, relief="flat", bd=0,
                         highlightthickness=1, highlightbackground=BORDER,
                         highlightcolor=HIGHLIGHT)
            e.grid(row=row*2+1, column=0, sticky="ew", ipady=6)
            e.insert(0, self.template.get(var_name, ""))
            bind_edit_keys(e)
            return e

        content.columnconfigure(0, weight=1)
        content.rowconfigure(5, weight=1)  # text area row expands

        self.alias_entry = field("Псевдонім (коротка назва)", "alias", 0)
        self.desc_entry = field("Опис", "description", 1)

        tk.Label(content, text="Текст шаблону", font=("Segoe UI", 10, "bold"),
                 bg=DARK_BG, fg=MUTED).grid(row=4, column=0, sticky="w", pady=(8, 2))
        self.text_area = tk.Text(content, font=("Segoe UI", 11), bg=PANEL_BG, fg=TEXT_COLOR,
                                 insertbackground=TEXT_COLOR, relief="flat", bd=0,
                                 highlightthickness=1, highlightbackground=BORDER,
                                 highlightcolor=HIGHLIGHT, height=6, wrap="word")
        self.text_area.grid(row=5, column=0, sticky="nsew")
        self.text_area.insert("1.0", self.template.get("text", ""))
        bind_edit_keys(self.text_area)

        # Footer — two full-width buttons side by side
        footer = tk.Frame(self, bg=PANEL_BG, pady=12, padx=20)
        footer.pack(fill="x")
        footer.columnconfigure(0, weight=1)
        footer.columnconfigure(1, weight=1)
        tk.Button(footer, text="Скасувати", command=self.destroy,
                  font=("Segoe UI", 11), bg=BORDER, fg=TEXT_COLOR,
                  relief="flat", pady=10, cursor="hand2",
                  activebackground=ACCENT, activeforeground=TEXT_COLOR).grid(
                  row=0, column=0, sticky="ew", padx=(0, 6))
        tk.Button(footer, text="💾 Зберегти", command=self._save,
                  font=("Segoe UI", 11, "bold"), bg=HIGHLIGHT, fg="white",
                  relief="flat", pady=10, cursor="hand2",
                  activebackground="#c73652", activeforeground="white").grid(
                  row=0, column=1, sticky="ew")

    def _save(self):
        alias = self.alias_entry.get().strip()
        desc = self.desc_entry.get().strip()
        text = self.text_area.get("1.0", "end-1c").strip()
        if not alias or not text:
            messagebox.showwarning("Помилка", "Псевдонім і текст обов'язкові!", parent=self)
            return
        self.result = {"alias": alias, "description": desc, "text": text}
        if self.on_save:
            self.on_save(self.result)
        self.destroy()


class MainApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.templates = load_templates()
        self.settings = load_settings()
        self.hotkey = self.settings.get("hotkey", DEFAULT_HOTKEY)
        self.hotkey_registered = False

        self.title("Hotkey snippet manager")
        self.configure(bg=DARK_BG)
        self.geometry("700x520")
        self.minsize(500, 380)

        # Center
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - 700) // 2
        y = (sh - 520) // 2
        self.geometry(f"700x520+{x}+{y}")

        self._build_ui()
        self._register_hotkey()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        # Title bar
        title_bar = tk.Frame(self, bg=ACCENT, pady=12, padx=20)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text="⚡ Hotkey snippet manager", font=("Segoe UI", 15, "bold"),
                 bg=ACCENT, fg=TEXT_COLOR).pack(side="left")

        hotkey_text = f"Гаряча клавіша: {self.hotkey.upper()}" if KEYBOARD_AVAILABLE else "⚠️ Встановіть: pip install keyboard"
        hotkey_color = MUTED if KEYBOARD_AVAILABLE else HIGHLIGHT
        self.hotkey_display_label = tk.Label(title_bar, text=hotkey_text, font=("Segoe UI", 10),
                 bg=ACCENT, fg=hotkey_color)
        self.hotkey_display_label.pack(side="right")

        # Toolbar
        toolbar = tk.Frame(self, bg=PANEL_BG, pady=8, padx=16)
        toolbar.pack(fill="x")

        btn_style = dict(font=("Segoe UI", 10), relief="flat", padx=14, pady=5, cursor="hand2")
        tk.Button(toolbar, text="➕ Новий", command=self._new_template,
                  bg=HIGHLIGHT, fg="white", activebackground="#c73652",
                  **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(toolbar, text="✏️ Редагувати", command=self._edit_template,
                  bg=ACCENT, fg=TEXT_COLOR, activebackground=ROW_SELECT,
                  **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(toolbar, text="🗑️ Видалити", command=self._delete_template,
                  bg=BORDER, fg=TEXT_COLOR, activebackground="#3a1a1a",
                  **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(toolbar, text="🔍 Тест вікна", command=self._show_picker,
                  bg="#1a3a2a", fg="#4ade80", activebackground="#2a4a3a",
                  **btn_style).pack(side="right")
        tk.Button(toolbar, text="⚙️ Налаштування", command=self._open_settings,
                  bg=ACCENT, fg=TEXT_COLOR, activebackground=ROW_SELECT,
                  **btn_style).pack(side="right", padx=(0, 6))

        # Search
        search_frame = tk.Frame(self, bg=DARK_BG, pady=8, padx=16)
        search_frame.pack(fill="x")
        tk.Label(search_frame, text="Пошук:", font=("Segoe UI", 10),
                 bg=DARK_BG, fg=MUTED).pack(side="left", padx=(0, 8))
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self._filter)
        _search_entry = tk.Entry(search_frame, textvariable=self.search_var,
                 font=("Segoe UI", 10), bg=PANEL_BG, fg=TEXT_COLOR,
                 insertbackground=TEXT_COLOR, relief="flat", bd=0,
                 highlightthickness=1, highlightbackground=BORDER,
                 highlightcolor=HIGHLIGHT)
        _search_entry.pack(side="left", fill="x", expand=True, ipady=5)
        bind_edit_keys(_search_entry)

        # Table
        table_frame = tk.Frame(self, bg=DARK_BG)
        table_frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Main.Treeview",
                        background=PANEL_BG, foreground=TEXT_COLOR,
                        fieldbackground=PANEL_BG, rowheight=34,
                        font=("Segoe UI", 10), borderwidth=0)
        style.configure("Main.Treeview.Heading",
                        background=ACCENT, foreground=TEXT_COLOR,
                        font=("Segoe UI", 10, "bold"), borderwidth=0, relief="flat")
        style.map("Main.Treeview",
                  background=[("selected", ROW_SELECT)],
                  foreground=[("selected", TEXT_COLOR)])

        self.tree = ttk.Treeview(table_frame,
                                 columns=("alias", "description", "text"),
                                 show="headings", style="Main.Treeview")
        self.tree.heading("alias", text="Псевдонім")
        self.tree.heading("description", text="Опис")
        self.tree.heading("text", text="Текст (початок)")
        self.tree.column("alias", width=150, minwidth=100)
        self.tree.column("description", width=200, minwidth=120)
        self.tree.column("text", width=280, minwidth=150)

        sb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", lambda e: self._edit_template())

        # Status bar
        self.status_var = tk.StringVar(value="Готово")
        status = tk.Label(self, textvariable=self.status_var, font=("Segoe UI", 9),
                          bg=ACCENT, fg=MUTED, pady=4, padx=16, anchor="w")
        status.pack(fill="x", side="bottom")

        self._populate()

    def _populate(self, templates=None):
        if templates is None:
            templates = self.templates
        for item in self.tree.get_children():
            self.tree.delete(item)
        for t in templates:
            preview = t["text"][:60] + ("…" if len(t["text"]) > 60 else "")
            self.tree.insert("", "end", values=(t["alias"], t["description"], preview))
        self.status_var.set(f"Шаблонів: {len(self.templates)}")

    def _filter(self, *args):
        q = self.search_var.get().lower()
        if not q:
            self._populate()
            return
        filtered = [t for t in self.templates
                    if q in t["alias"].lower() or q in t["description"].lower()]
        self._populate(filtered)

    def _open_editor(self, template=None, on_save=None):
        """Open TemplateEditor with hotkey paused so Ctrl+V works inside it."""
        self._pause_hotkey()
        editor = TemplateEditor(self, template=template, on_save=on_save)
        editor.bind("<Destroy>", lambda e: self._resume_hotkey() if e.widget is editor else None)

    def _pause_hotkey(self):
        if self.hotkey_registered and KEYBOARD_AVAILABLE:
            try:
                keyboard.remove_hotkey(self.hotkey)
            except Exception:
                pass

    def _resume_hotkey(self):
        if self.hotkey_registered and KEYBOARD_AVAILABLE:
            try:
                keyboard.add_hotkey(self.hotkey, self._hotkey_triggered)
            except Exception:
                pass

    def _new_template(self):
        self._open_editor(on_save=self._save_new)

    def _save_new(self, result):
        self.templates.append(result)
        save_templates(self.templates)
        self._populate()
        self.status_var.set(f"✅ Додано: {result['alias']}")

    def _get_selected_idx(self):
        sel = self.tree.selection()
        if not sel:
            return None
        alias_val = str(self.tree.item(sel[0])["values"][0]).lstrip("✏ ")
        for i, t in enumerate(self.templates):
            if t["alias"] == alias_val:
                return i
        return None

    def _edit_template(self):
        idx = self._get_selected_idx()
        if idx is None:
            messagebox.showinfo("Увага", "Виберіть шаблон для редагування.", parent=self)
            return
        original = self.templates[idx]

        def on_save(result):
            self.templates[idx] = result
            save_templates(self.templates)
            self._populate()
            self.status_var.set(f"✅ Збережено: {result['alias']}")

        self._open_editor(template=dict(original), on_save=on_save)

    def _delete_template(self):
        idx = self._get_selected_idx()
        if idx is None:
            messagebox.showinfo("Увага", "Виберіть шаблон для видалення.", parent=self)
            return
        alias = self.templates[idx]["alias"]
        if messagebox.askyesno("Підтвердження", f"Видалити шаблон «{alias}»?", parent=self):
            self.templates.pop(idx)
            save_templates(self.templates)
            self._populate()
            self.status_var.set(f"🗑️ Видалено: {alias}")

    def _show_picker(self):
        def on_select(text):
            if CLIPBOARD_AVAILABLE:
                pyperclip.copy(text)
                self.status_var.set(f"📋 Скопійовано в буфер: {text[:40]}…" if len(text) > 40 else f"📋 Скопійовано: {text}")
            else:
                self.clipboard_clear()
                self.clipboard_append(text)
                self.status_var.set(f"📋 Скопійовано: {text[:40]}")

        TemplatePickerWindow(self, self.templates, on_select)

    def _register_hotkey(self):
        if not KEYBOARD_AVAILABLE:
            self.status_var.set("⚠️ Встановіть 'keyboard' для гарячих клавіш: pip install keyboard pyperclip")
            return
        try:
            keyboard.add_hotkey(self.hotkey, self._hotkey_triggered)
            self.hotkey_registered = True
            self.status_var.set(f"✅ Гаряча клавіша {self.hotkey.upper()} активна")
        except Exception as e:
            self.status_var.set(f"⚠️ Не вдалося зареєструвати гарячу клавішу: {e}")

    def _hotkey_triggered(self):
        if getattr(self, "_picker_open", False):
            return
        # Запам'ятовуємо вікно яке зараз у фокусі (цільове) — ДО відкриття picker'а
        self._target_hwnd = _get_foreground_window()
        self.after(0, self._show_picker_hotkey)

    def _show_picker_hotkey(self):
        self._picker_open = True

        def on_select(text):
            self._picker_open = False
            self.after(0, lambda: self._paste_text(text))

        def on_close():
            self._picker_open = False

        picker = TemplatePickerWindow(self, self.templates, on_select)
        picker.bind("<Destroy>", lambda e: on_close() if e.widget is picker else None)

    def _paste_text(self, text):
        # Кладемо текст у буфер
        if CLIPBOARD_AVAILABLE:
            pyperclip.copy(text)
        else:
            self.clipboard_clear()
            self.clipboard_append(text)

        # Повертаємо фокус до цільового вікна і відправляємо Ctrl+V
        hwnd = getattr(self, "_target_hwnd", None)
        if WINAPI_AVAILABLE and hwnd:
            _set_foreground_window(hwnd)
            # Чекаємо поки фокус реально переключиться
            self.after(150, _send_ctrl_v)
        elif KEYBOARD_AVAILABLE:
            try:
                keyboard.send("ctrl+v")
            except Exception:
                pass

    def _open_settings(self):
        def on_save(new_hotkey):
            # Unregister old hotkey
            if self.hotkey_registered and KEYBOARD_AVAILABLE:
                try:
                    keyboard.remove_hotkey(self.hotkey)
                except Exception:
                    pass
                self.hotkey_registered = False
            # Apply new hotkey
            self.hotkey = new_hotkey
            self.settings["hotkey"] = new_hotkey
            save_settings(self.settings)
            # Re-register
            self._register_hotkey()
            # Update label in title bar
            if KEYBOARD_AVAILABLE:
                self.hotkey_display_label.config(text=f"Гаряча клавіша: {new_hotkey.upper()}")

        SettingsDialog(self, self.hotkey, on_save)

    def _on_close(self):
        if self.hotkey_registered and KEYBOARD_AVAILABLE:
            try:
                keyboard.unhook_all()
            except Exception:
                pass
        self.destroy()


if __name__ == "__main__":
    app = MainApp()
    app.mainloop()
