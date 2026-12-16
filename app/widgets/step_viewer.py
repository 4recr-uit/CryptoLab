"""Navigation shared by algorithm explanations."""

import tkinter as tk
from tkinter import ttk


class StepViewer(ttk.Frame):
    def __init__(self, master, on_step, *, unit="Cặp"):
        super().__init__(master)
        self.on_step = on_step
        self.unit = unit
        self.index = 0
        self.total = 0
        self.previous = ttk.Button(self, text="← Trước", command=lambda: self.move(-1))
        self.previous.pack(side="left")
        self.next = ttk.Button(self, text="Sau →", command=lambda: self.move(1))
        self.next.pack(side="right")
        center = ttk.Frame(self)
        center.pack(expand=True)
        self.label = ttk.Label(center, text="Chưa có bước", anchor="center")
        self.label.pack(side="left", padx=(0, 6))
        self.selection = tk.StringVar()
        self.selector = ttk.Combobox(center, textvariable=self.selection, width=5, state="disabled")
        self.selector.pack(side="left")
        self.selector.bind("<<ComboboxSelected>>", self._select)
        self.reset(0)

    def reset(self, total):
        self.total = total
        self.index = 0
        self.selector.configure(values=tuple(str(i) for i in range(1, total + 1)),
                                state="readonly" if total else "disabled")
        self._update()

    def _select(self, _event=None):
        if self.total:
            self.go_to(int(self.selection.get()) - 1)

    def go_to(self, index):
        if 0 <= index < self.total:
            self.index = index
            self._update()

    def move(self, amount):
        new_index = self.index + amount
        if 0 <= new_index < self.total:
            self.index = new_index
            self._update()

    def _update(self):
        self.previous.configure(state="normal" if self.index > 0 else "disabled")
        self.next.configure(state="normal" if self.index + 1 < self.total else "disabled")
        self.label.configure(text=f"{self.unit} {self.index + 1} / {self.total}" if self.total
                             else "Chưa có bước")
        self.selection.set(str(self.index + 1) if self.total else "")
        if self.total:
            self.on_step(self.index)
