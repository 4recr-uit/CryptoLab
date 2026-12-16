"""Small letter/byte matrices with input and output highlighting."""

import tkinter as tk
from tkinter import ttk

from app.theme import COLORS


class MatrixView(ttk.Frame):
    def __init__(self, master, size=5):
        super().__init__(master)
        self.cells = {}
        for row in range(size):
            for col in range(size):
                cell = tk.Label(self, text="·", width=3, height=1,
                                font=("Consolas", 16, "bold"),
                                bg=COLORS["surface"], fg=COLORS["text"],
                                relief="flat", borderwidth=0, padx=4, pady=5,
                                highlightthickness=1, highlightbackground=COLORS["border"])
                cell.grid(row=row, column=col, padx=2, pady=2)
                self.cells[row, col] = cell

    def show(self, matrix=None, source=(), target=()):
        for (row, col), cell in self.cells.items():
            position = (row, col)
            color = "surface"
            if position in source and position in target:
                color = "both"
            elif position in source:
                color = "input"
            elif position in target:
                color = "output"
            cell.configure(text=matrix[row][col] if matrix else "·", bg=COLORS[color])
