"""Main window and navigation."""

import tkinter as tk
from tkinter import messagebox, ttk

from app.theme import configure_theme
from app.views.aes_tab import AESTab
from app.views.des_tab import DESTab
from app.views.playfair_tab import PlayfairTab
from app.views.rsa_tab import RSATab


class CryptoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Phòng thực hành mật mã | NT101 · Nhóm 11")
        self.geometry("1180x860")
        self.minsize(1000, 650)
        configure_theme(self)
        self.status = tk.StringVar(value="Sẵn sàng")
        header = ttk.Frame(self, padding=(24, 18, 24, 12))
        header.pack(fill="x")
        ttk.Button(header, text="Hướng dẫn", command=self.show_help).pack(side="right")
        ttk.Label(header, text="Phòng thực hành mật mã", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="NT101 · Nhóm 11    /    Mã hóa, giải mã và khám phá từng bước",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 0))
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

    def show_help(self):
        messagebox.showinfo(
            "Hướng dẫn sử dụng",
            "1. Mở một tab thuật toán và chọn Nạp ví dụ để thử nhanh.\n"
            "2. Với RSA tự nhập: điền p, q, e rồi Tạo khóa trước khi Mã hóa/Giải mã.\n"
            "3. Dùng Bước trước / Bước sau để theo dõi phép tính.\n"
            "4. Chọn Dùng làm đầu vào để thử thao tác ngược lại.\n\n"
            "PlayFair chỉ nhận chữ Latin A–Z không dấu và khoảng trắng. "
            "Giải mã giữ ký tự đệm X/Q, không khôi phục khoảng trắng hay phân biệt I/J.\n\n"
            "RSA nhận số nguyên thập phân từ 0 đến n−1. Đây là RSA số nhỏ để học tập, "
            "không padding, chưa hỗ trợ mã hóa văn bản/tệp.\n\n"
            "DES có Một khối (16 ký tự Hex) và Văn bản (UTF-8, CBC/PKCS#7). "
            "AES-128 tương tự, với khóa và khối 32 ký tự Hex. "
            "Giải mã văn bản: dán đầy đủ gói JSON và nhập khóa. IV được lấy từ gói.\n\n"
            "Cuộn xuống nếu màn hình không hiển thị đủ nội dung.",
            parent=self,
        )
