"""Shared DES/AES settings; CBC-only options stay out of block mode."""

from tkinter import ttk

from app.widgets.workspace import Disclosure, InlineMessage, WrappedLabel


class BlockControls(ttk.Frame):
    def __init__(self, master, owner, modes):
        super().__init__(master)
        self.owner = owner
        self.text_mode = modes[1]
        self.pack(fill="x")
        mode_row = ttk.Frame(self)
        mode_row.pack(fill="x", pady=(0, 6))
        ttk.Label(mode_row, text="Chế độ", style="Muted.TLabel").pack(side="left", padx=(0, 10))
        ttk.Combobox(mode_row, textvariable=owner.work_mode, values=modes, width=18,
                     state="readonly").pack(side="left", fill="x", expand=True)
        key_row = ttk.Frame(self)
        key_row.pack(fill="x")
        ttk.Label(key_row, text="Khóa Hex").pack(side="left")
        ttk.Button(key_row, text="Sinh khóa", style="Quiet.TButton", command=owner.new_key).pack(side="right")
        owner.key_entry = ttk.Entry(self, textvariable=owner.key, font=("Consolas", 11))
        owner.key_entry.pack(fill="x", pady=3)
        InlineMessage(self, owner.key_error).pack(fill="x")
        WrappedLabel(self, textvariable=owner.key_note, style="Muted.TLabel").pack(fill="x")
        self.cbc = ttk.Frame(self)
        format_row = ttk.Frame(self.cbc)
        format_row.pack(fill="x", pady=(6, 0))
        ttk.Label(format_row, text="Bản mã trong gói").pack(side="left")
        owner.encoding_box = ttk.Combobox(format_row, textvariable=owner.cipher_encoding,
                                         values=("Hex", "Base64"), width=9, state="readonly")
        owner.encoding_box.pack(side="right")
        owner.auto_checkbox = ttk.Checkbutton(self.cbc, text="IV mới mỗi lần mã hóa", variable=owner.auto_iv)
        owner.auto_checkbox.pack(anchor="w", pady=4)
        self.advanced = Disclosure(self.cbc, "IV đang dùng / nhập thủ công")
        self.advanced.pack(fill="x")
        iv_row = ttk.Frame(self.advanced.body)
        iv_row.pack(fill="x")
        owner.iv_entry = ttk.Entry(iv_row, textvariable=owner.iv, font=("Consolas", 10))
        owner.iv_entry.pack(side="left", fill="x", expand=True)
        owner.iv_button = ttk.Button(iv_row, text="Sinh IV", command=owner.new_iv)
        owner.iv_button.pack(side="right", padx=(6, 0))
        WrappedLabel(self.advanced.body, text="Bỏ chọn IV mới để nhập thủ công. Khi giải mã, IV lấy từ gói JSON.",
                     style="Muted.TLabel").pack(fill="x", pady=(4, 0))

    def sync(self):
        if self.owner.work_mode.get() == self.text_mode:
            self.cbc.pack(fill="x")
        else:
            self.cbc.pack_forget()

    def reveal_iv(self):
        if not self.advanced.expanded:
            self.advanced.toggle()
        self.owner.iv_entry.focus_set()
        self.owner.workspace.editor.reveal(self.owner.iv_entry)
