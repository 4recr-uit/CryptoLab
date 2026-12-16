"""Main window and navigation."""

import tkinter as tk
from tkinter import ttk

from app.theme import configure_theme
from app.views.aes_tab import AESTab
from app.views.des_tab import DESTab
from app.views.playfair_tab import PlayfairTab
from app.views.rsa_tab import RSATab


class CryptoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CryptoLab")
        self.geometry("1240x820")
        self.minsize(1000, 650)
        configure_theme(self)
        self.status = tk.StringVar(value="Sẵn sàng")
        header = ttk.Frame(self, padding=(18, 10, 18, 8))
        header.pack(fill="x")
        ttk.Label(header, text="CryptoLab", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="Mã hóa, giải mã và khám phá từng bước",
                  style="Muted.TLabel").pack(side="left", padx=18)
        footer = ttk.Frame(self, padding=(24, 8))
        footer.pack(side="bottom", fill="x")
        ttk.Label(footer, textvariable=self.status, style="Muted.TLabel").pack(anchor="w")
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=18)
        self.playfair_tab = PlayfairTab(self.notebook, self.status.set)
        self.rsa_tab = RSATab(self.notebook, self.status.set)
        self.des_tab = DESTab(self.notebook, self.status.set)
        self.aes_tab = AESTab(self.notebook, self.status.set)
        self.tabs = (self.playfair_tab, self.rsa_tab, self.des_tab, self.aes_tab)
        for name, tab in zip(("PlayFair", "RSA", "DES", "AES-128"), self.tabs):
            self.notebook.add(tab, text=name)
        self.notebook.bind("<<NotebookTabChanged>>", self._tab_changed)

    def _tab_changed(self, _event=None):
        index = self.notebook.index("current")
        if index == 3:
            self.status.set("AES-128: một khối hoặc văn bản CBC; xem ma trận trạng thái và khóa vòng.")
        elif index == 2:
            self.status.set("DES: xử lý một khối hoặc văn bản CBC; xem 16 vòng và lịch sinh khóa.")
        elif index == 1:
            self.status.set("RSA: tạo khóa, mã hóa/giải mã số nguyên và xem các bước tính toán.")
        else:
            self.status.set("PlayFair: sẵn sàng mã hóa, giải mã và xem từng cặp ký tự.")
