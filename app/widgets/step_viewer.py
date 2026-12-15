"""Navigation shared by algorithm explanations."""

from tkinter import ttk


class StepViewer(ttk.Frame):
    def __init__(self, master, on_step, *, unit="Cặp"):
        super().__init__(master)
        self.on_step = on_step
        self.unit = unit
        self.index = 0
        self.total = 0
        self.previous = ttk.Button(self, text="← Bước trước", command=lambda: self.move(-1))
        self.previous.pack(side="left")
        self.next = ttk.Button(self, text="Bước sau →", command=lambda: self.move(1))
        self.next.pack(side="right")
        self.label = ttk.Label(self, text="Chưa có bước", anchor="center")
        self.label.pack(fill="x", expand=True, padx=12)
        self.reset(0)

    def reset(self, total):
        self.total = total
        self.index = 0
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
        if self.total:
            self.on_step(self.index)
