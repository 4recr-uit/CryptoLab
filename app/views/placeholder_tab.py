"""Honest placeholder for algorithms not implemented yet."""

from tkinter import ttk


class PlaceholderTab(ttk.Frame):
    def __init__(self, master, title, description, planned):
        super().__init__(master, padding=32)
        ttk.Label(self, text=title, style="Title.TLabel").pack(anchor="w", pady=(16, 10))
        ttk.Label(self, text=description, wraplength=850).pack(anchor="w")
        ttk.Label(self, text="Chưa triển khai", style="Heading.TLabel").pack(anchor="w", pady=(28, 10))
        ttk.Label(self, text=planned, wraplength=850, justify="left",
                  style="Muted.TLabel").pack(anchor="w")
        ttk.Label(self, text="Hiện có thể sử dụng PlayFair, RSA số nguyên và DES.",
                  style="Muted.TLabel").pack(anchor="w", pady=24)
