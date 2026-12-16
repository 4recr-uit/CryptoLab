"""A labeled text area with scrollbars and optional change callback."""

import tkinter as tk
from tkinter import ttk

from app.theme import COLORS


class TextPanel(ttk.Frame):
    def __init__(self, master, title, *, readonly=False, on_change=None, height=5):
        super().__init__(master)
        self.readonly = readonly
        self.on_change = on_change
        self._setting = False
        header = ttk.Frame(self)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        self.title = ttk.Label(header, text=title, style="Heading.TLabel")
        self.title.pack(side="left")
        self.count = ttk.Label(header, text="0 ký tự", style="Muted.TLabel")
        self.count.pack(side="right")
        self.text = tk.Text(self, width=1, height=height, wrap="word", font=("Consolas", 11),
                            background=COLORS["surface"], foreground=COLORS["text"],
                            relief="flat", borderwidth=0, padx=10, pady=8,
                            highlightthickness=1, highlightbackground=COLORS["border"],
                            highlightcolor=COLORS["accent"], undo=not readonly)
        self.text.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.text.configure(yscrollcommand=scrollbar.set)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.text.bind("<<Modified>>", self._modified)
        if readonly:
            self.text.configure(state="disabled")

    def get(self):
        return self.text.get("1.0", "end-1c")

    def set(self, value):
        self._setting = True
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)
        self.text.edit_modified(False)
        if self.readonly:
            self.text.configure(state="disabled")
        self.count.configure(text=f"{len(value):,} ký tự")
        self._setting = False
        if self.on_change:
            self.on_change()

    def _modified(self, _event=None):
        if self.text.edit_modified():
            self.text.edit_modified(False)
            self.count.configure(text=f"{len(self.get()):,} ký tự")
            if not self._setting and self.on_change:
                self.on_change()
