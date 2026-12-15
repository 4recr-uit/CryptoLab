"""AES block/CBC classroom screen using traces from the algorithm itself."""

import json
from pathlib import Path
from secrets import token_bytes
import tkinter as tk
from tkinter import ttk

from app.algorithms.aes import (
    BLOCK_SIZE, MAX_PLAINTEXT_BYTES, CBCResult, AESError, decrypt_cbc, encrypt_cbc,
    generate_key, state_matrix, transform_block,
)
from app.theme import COLORS
from app.utils.aes_envelope import pack_ciphertext, unpack_ciphertext
from app.utils.encoding import decode_hex
from app.widgets.matrix_view import MatrixView
from app.widgets.step_viewer import StepViewer
from app.widgets.text_panel import TextPanel


BLOCK_MODE = "Một khối (Hex)"
TEXT_MODE = "Văn bản (CBC)"


class AESTab(ttk.Frame):
    def __init__(self, master, set_status):
        super().__init__(master)
        self.set_status = set_status
        self.result = None
        self.block_results = ()
        self._suspended = True
        self.work_mode = tk.StringVar(value=BLOCK_MODE)
        self.key = tk.StringVar()
        self.iv = tk.StringVar()
        self.auto_iv = tk.BooleanVar(value=True)
        self.cipher_encoding = tk.StringVar(value="Hex")
        self.key_error = tk.StringVar()
        self.data_error = tk.StringVar()
        self.key_note = tk.StringVar()
        self.input_hint = tk.StringVar()
        self.result_note = tk.StringVar(value="Kết quả sẽ xuất hiện ở đây.")
        self.block_number = tk.StringVar()
        self.block_summary = tk.StringVar(value="Chưa có khối dữ liệu.")


        self.canvas = tk.Canvas(self, background=COLORS["background"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        body = ttk.Frame(self.canvas, padding=18)
        window_id = self.canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(window_id, width=event.width))
        self.winfo_toplevel().bind("<MouseWheel>", self._scroll, add="+")
        body.columnconfigure(0, weight=1)

        intro = ttk.Frame(body)
        intro.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(intro, text="AES-128  /  Khối 128 bit · 10 vòng", style="Heading.TLabel").pack(side="left")
        ttk.Button(intro, text="Nạp ví dụ", command=self.load_example).pack(side="right")
        settings = ttk.LabelFrame(body, text="Khóa & chế độ", padding=12)
        settings.grid(row=1, column=0, sticky="ew")
        settings.columnconfigure(1, weight=1)
        ttk.Label(settings, text="Cách chạy").grid(row=0, column=0, sticky="w", padx=(0, 10))
        choices = ttk.Frame(settings)
        choices.grid(row=0, column=1, columnspan=2, sticky="ew", pady=(0, 8))
        ttk.Combobox(choices, textvariable=self.work_mode, values=(BLOCK_MODE, TEXT_MODE),
                     state="readonly", width=23).pack(side="left")
        ttk.Label(choices, text="Bản mã trong gói:").pack(side="left", padx=(18, 8))
        self.encoding_box = ttk.Combobox(choices, textvariable=self.cipher_encoding,
                                         values=("Hex", "Base64"), state="disabled", width=10)
        self.encoding_box.pack(side="left")
        ttk.Label(settings, text="Khóa Hex").grid(row=1, column=0, sticky="w", padx=(0, 10))
        self.key_entry = ttk.Entry(settings, textvariable=self.key, font=("Consolas", 11))
        self.key_entry.grid(row=1, column=1, sticky="ew", pady=3)
        ttk.Button(settings, text="Sinh khóa", command=self.new_key).grid(row=1, column=2, padx=(10, 0))
        ttk.Label(settings, text="IV Hex").grid(row=2, column=0, sticky="w", padx=(0, 10))
        self.iv_entry = ttk.Entry(settings, textvariable=self.iv, font=("Consolas", 11))
        self.iv_entry.grid(row=2, column=1, sticky="ew", pady=3)
        self.iv_button = ttk.Button(settings, text="Sinh IV", command=self.new_iv)
        self.iv_button.grid(row=2, column=2, padx=(10, 0))
        self.auto_checkbox = ttk.Checkbutton(settings, text="IV ngẫu nhiên mới mỗi lần mã hóa văn bản",
                                             variable=self.auto_iv)
        self.auto_checkbox.grid(row=3, column=1, columnspan=2, sticky="w", pady=(4, 0))
        ttk.Label(settings, textvariable=self.key_note, style="Muted.TLabel", wraplength=850).grid(
            row=4, column=0, columnspan=3, sticky="w", pady=(6, 0))
        ttk.Label(settings, textvariable=self.key_error, style="Error.TLabel", wraplength=850).grid(
            row=5, column=0, columnspan=3, sticky="w")

        io = ttk.Frame(body)
        io.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        for col in (0, 1):
            io.columnconfigure(col, weight=1, uniform="io")
        self.input_panel = TextPanel(io, "DỮ LIỆU ĐẦU VÀO", height=4, on_change=self._changed)
        self.input_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        self.output_panel = TextPanel(io, "KẾT QUẢ", readonly=True, height=4)
        self.output_panel.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
        ttk.Label(io, textvariable=self.input_hint, style="Muted.TLabel", wraplength=430).grid(
            row=1, column=0, sticky="w", pady=(5, 0))
        ttk.Label(io, textvariable=self.result_note, style="Muted.TLabel", wraplength=430).grid(
            row=1, column=1, sticky="w", padx=(9, 0), pady=(5, 0))
        actions = ttk.Frame(io)
        actions.grid(row=2, column=0, sticky="w", pady=8)
        ttk.Button(actions, text="Mã hóa", style="Primary.TButton", command=lambda: self.run("encrypt")).pack(side="left")
        ttk.Button(actions, text="Giải mã", command=lambda: self.run("decrypt")).pack(side="left", padx=6)
        ttk.Button(actions, text="Xóa", command=self.clear).pack(side="left")
        output_actions = ttk.Frame(io)
        output_actions.grid(row=2, column=1, sticky="w", padx=(9, 0), pady=8)
        self.copy_button = ttk.Button(output_actions, text="Sao chép", command=self.copy_result, state="disabled")
        self.copy_button.pack(side="left")
        self.reuse_button = ttk.Button(output_actions, text="Dùng làm đầu vào", command=self.reuse_result, state="disabled")
        self.reuse_button.pack(side="left", padx=6)
        ttk.Label(io, textvariable=self.data_error, style="Error.TLabel", wraplength=850).grid(
            row=3, column=0, columnspan=2, sticky="w")

        self.details = ttk.Notebook(body)
        self.details.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        rounds = ttk.Frame(self.details, padding=12)
        keys = ttk.Frame(self.details, padding=12)
        theory = ttk.Frame(self.details, padding=12)
        self.details.add(rounds, text="Các vòng AES")
        self.details.add(keys, text="Lịch sinh khóa")
        self.details.add(theory, text="Lý thuyết & quy ước")
        block_controls = ttk.Frame(rounds)
        block_controls.pack(fill="x", pady=(0, 6))
        ttk.Label(block_controls, text="Khối đang xem:").pack(side="left", padx=(0, 8))
        self.block_selector = ttk.Combobox(block_controls, textvariable=self.block_number,
                                           state="disabled", width=7)
        self.block_selector.pack(side="left")
        self.block_selector.bind("<<ComboboxSelected>>", self._select_block)
        ttk.Label(rounds, textvariable=self.block_summary, wraplength=850,
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 8))
        self.step_title = ttk.Label(rounds, text="Chưa có phép tính", style="Heading.TLabel")
        self.step_title.pack(anchor="w", pady=(0, 6))
        matrices = ttk.Frame(rounds)
        matrices.pack(fill="x")
        self.before_matrix = self._matrix(matrices, "TRƯỚC", 0)
        self.after_matrix = self._matrix(matrices, "SAU", 1)
        self.round_key_matrix = self._matrix(matrices, "KHÓA VÒNG (khi XOR)", 2)
        ttk.Label(rounds, text="Byte xếp theo cột: state[r, c] = input[4c + r]. "
                  "Ô xanh dương/xanh lá: giá trị trước/sau có thay đổi.",
                  style="Muted.TLabel", wraplength=850).pack(anchor="w", pady=6)
        self.step_text = TextPanel(rounds, "PHÉP BIẾN ĐỔI · GIÁ TRỊ HEX", readonly=True, height=5)
        self.step_text.pack(fill="x")
        self.steps = StepViewer(rounds, self.show_step, unit="Bước")
        self.steps.pack(fill="x", pady=(10, 0))
        self.key_title = ttk.Label(keys, text="Chưa có lịch khóa", style="Heading.TLabel")
        self.key_title.pack(anchor="w", pady=(0, 6))
        self.key_matrix = MatrixView(keys, size=4)
        self.key_matrix.pack(anchor="w", pady=(0, 8))
        self.key_text = TextPanel(keys, "ROTWORD → SUBWORD → RCON → XOR", readonly=True, height=9)
        self.key_text.pack(fill="both", expand=True)
        self.key_steps = StepViewer(keys, self.show_key_step, unit="Bước")
        self.key_steps.pack(fill="x", pady=(10, 0))
        theory_text = TextPanel(theory, "AES — CHẾ ĐỘ HỌC TẬP", readonly=True, height=13)
        theory_text.pack(fill="both", expand=True)
        theory_text.set(
            "1. AES-128: khóa 16 byte, khối 16 byte, ma trận 4×4 xếp theo cột.\n"
            "Một khối nhận 32 ký tự Hex, không IV/padding. AddRoundKey với K0 trước vòng 1. "
            "Vòng 1–9: SubBytes → ShiftRows → MixColumns → AddRoundKey. "
            "Vòng 10 bỏ MixColumns. Tổng cộng 40 bước biến đổi.\n\n"
            "2. SubBytes tra S-box từng byte. ShiftRows dịch trái hàng 0/1/2/3 tương ứng "
            "0/1/2/3 ô. MixColumns nhân từng cột trong GF(2⁸), modulo đa thức 0x11B. "
            "AddRoundKey XOR trạng thái với khóa vòng.\n\n"
            "3. Lịch khóa mở rộng 4 word ban đầu thành 44 word (mỗi word 4 byte), "
            "tạo K0…K10. Mỗi word thứ tư dùng RotWord, SubWord, XOR Rcon trước khi "
            "XOR word cách nó 4 vị trí; các word còn lại XOR trực tiếp.\n\n"
            "4. Giải mã: XOR K10 trước; rồi InvShiftRows → InvSubBytes → AddRoundKey "
            "→ InvMixColumns, dùng khóa K9…K0. Vòng cuối bỏ InvMixColumns. "
            "Số vòng trên giao diện đếm theo thứ tự thực hiện.\n\n"
            "5. Văn bản UTF-8 tối đa 4096 byte, giữ khoảng trắng/xuống dòng, cho phép rỗng. "
            "CBC dùng IV 16 byte và PKCS#7 thêm 1–16 byte; đủ khối vẫn thêm khối đệm. "
            "Mặc định sinh IV mới mỗi lần mã hóa. Gói JSON chứa IV và bản mã Hex/Base64, "
            "không chứa khóa. Giải mã lấy IV và định dạng từ gói.\n\n"
            "6. Bản triển khai phục vụ học tập. CBC không xác thực tính toàn vẹn; lỗi "
            "padding/UTF-8 không bảo đảm phát hiện mọi khóa sai hay sửa bản mã."
        )
        for variable in (self.key, self.iv, self.work_mode, self.auto_iv, self.cipher_encoding):
            variable.trace_add("write", self._settings_changed)
        self._suspended = False
        self.load_example()

    def _scroll(self, event):
        if (str(event.widget).startswith(str(self)) and not isinstance(event.widget, tk.Text)
                and self.canvas.bbox("all")
                and self.canvas.bbox("all")[3] > self.canvas.winfo_height()):
            self.canvas.yview_scroll(-int(event.delta / 120), "units")

    def _settings_changed(self, *_args):
        if self._suspended:
            return
        text_mode = self.work_mode.get() == TEXT_MODE
        self.encoding_box.configure(state="readonly" if text_mode else "disabled")
        self.iv_entry.configure(state="normal" if text_mode and not self.auto_iv.get() else "disabled")
        self.iv_button.configure(state="normal" if text_mode else "disabled")
        self.auto_checkbox.configure(state="normal" if text_mode else "disabled")
        self.input_hint.set("Mã hóa: văn bản UTF-8. Giải mã: dán đầy đủ gói JSON; IV lấy từ gói."
                            if text_mode else "Nhập đúng 32 ký tự Hex (16 byte); không padding, không dùng IV.")
        self.key_note.set("Khóa AES-128: đúng 32 ký tự Hex (16 byte). IV văn bản cũng dài 16 byte.")
        self._changed()

    def _changed(self, *_args):
        if self._suspended:
            return
        self.result = None
        self.block_results = ()
        self.key_error.set("")
        self.data_error.set("")
        self.copy_button.configure(state="disabled")
        self.reuse_button.configure(state="disabled")
        self.steps.reset(0)
        self.key_steps.reset(0)
        self.block_selector.configure(values=(), state="disabled")
        self.block_number.set("")
        self.block_summary.set("Chưa có khối dữ liệu.")
        for matrix in (self.before_matrix, self.after_matrix, self.round_key_matrix, self.key_matrix):
            matrix.show()
        self.step_title.configure(text="Chưa có phép tính")
        self.step_text.set("Chọn Mã hóa hoặc Giải mã để xem quá trình AES.")
        self.key_title.configure(text="Chưa có lịch khóa")
        self.key_text.set("Lịch sinh khóa sẽ xuất hiện sau khi xử lý dữ liệu thành công.")
        self.result_note.set("Kết quả cũ — hãy thực hiện lại với dữ liệu và cấu hình hiện tại."
                             if self.output_panel.get() else "Kết quả sẽ xuất hiện ở đây.")
        self.set_status("AES-128: dữ liệu hoặc cấu hình đã thay đổi; cần thực hiện lại.")

    def run(self, mode):
        self._changed()
        try:
            key = decode_hex(self.key.get(), label="Khóa AES", length=16, max_bytes=16)
        except ValueError as error:
            self.key_error.set(str(error))
            self.key_entry.focus_set()
            self.set_status("AES-128: cần sửa khóa.")
            return
        try:
            text = self.input_panel.get()
            if self.work_mode.get() == BLOCK_MODE:
                block = decode_hex(text, label="Khối dữ liệu", length=16, max_bytes=16)
                result = transform_block(block, key, mode)
                display = result.output.hex().upper()
                blocks = (result,)
                note = "Kết quả một khối 16 byte, dạng Hex."
            else:
                if mode == "encrypt":
                    if len(text) > MAX_PLAINTEXT_BYTES:
                        raise AESError("Văn bản vượt giới hạn 4096 byte UTF-8.")
                    iv = token_bytes(BLOCK_SIZE) if self.auto_iv.get() else decode_hex(
                        self.iv.get(), label="IV", length=16, max_bytes=16)
                    result = encrypt_cbc(text.encode("utf-8"), key, iv)
                    encoding = self.cipher_encoding.get()
                    display = pack_ciphertext(result.output, iv, encoding)
                    note = f"Gói AES-128-CBC / PKCS#7 • {len(result.blocks)} khối • {result.padding_size} byte đệm."
                else:
                    packet = unpack_ciphertext(text)
                    iv, encoding = packet.iv, packet.encoding
                    result = decrypt_cbc(packet.ciphertext, key, iv)
                    try:
                        display = result.output.decode("utf-8")
                    except UnicodeDecodeError as error:
                        raise AESError("Bản rõ không phải UTF-8 hợp lệ; kiểm tra khóa và gói bản mã.") from error
                    note = f"Văn bản UTF-8 • Đã bỏ {result.padding_size} byte đệm PKCS#7."
                blocks = tuple(block.aes for block in result.blocks)
                self._suspended = True
                self.iv.set(iv.hex().upper())
                self.cipher_encoding.set(encoding)
                self._suspended = False
        except ValueError as error:
            self.data_error.set(str(error))
            self.set_status("AES-128: cần kiểm tra dữ liệu, IV hoặc bản mã.")
            return
        self.result = result
        self.block_results = blocks
        self.output_panel.set(display)
        self.result_note.set(note)
        self.copy_button.configure(state="normal")
        self.reuse_button.configure(state="normal")
        self.block_selector.configure(values=tuple(str(i) for i in range(1, len(blocks) + 1)), state="readonly")
        self.block_number.set("1")
        self._select_block()
        self.key_steps.reset(11)
        self.details.select(0)
        self.set_status(f"AES-128: {'mã hóa' if mode == 'encrypt' else 'giải mã'} thành công, {len(blocks)} khối.")

    def _select_block(self, _event=None):
        if not self.block_results:
            return
        index = int(self.block_number.get()) - 1
        if isinstance(self.result, CBCResult):
            block = self.result.blocks[index]
            if self.result.mode == "encrypt":
                summary = (f"CBC: {block.source.hex().upper()} XOR {block.previous.hex().upper()} "
                           f"→ AES({block.aes.source.hex().upper()}) → {block.output.hex().upper()}")
            else:
                summary = (f"CBC: AES⁻¹({block.source.hex().upper()}) = {block.aes.output.hex().upper()}; "
                           f"XOR {block.previous.hex().upper()} → {block.output.hex().upper()}")
            self.block_summary.set(f"Khối {index + 1}/{len(self.block_results)}. {summary}")
        else:
            self.block_summary.set("Một khối độc lập; giá trị bên dưới dùng Hex trừ khi ghi rõ nhị phân.")
        self.steps.reset(40)

    @staticmethod
    def _matrix(parent, title, column):
        parent.columnconfigure(column, weight=1, uniform="matrix")
        frame = ttk.Frame(parent)
        frame.grid(row=0, column=column, sticky="n", padx=8)
        ttk.Label(frame, text=title, style="Muted.TLabel").pack(pady=(0, 5))
        matrix = MatrixView(frame, size=4)
        matrix.pack()
        return matrix

    def show_step(self, index):
        if not self.block_results:
            return
        result = self.block_results[int(self.block_number.get()) - 1]
        step = result.steps[index]
        changed = tuple((i % 4, i // 4) for i in range(16) if step.before[i] != step.after[i])
        self.before_matrix.show(state_matrix(step.before), source=changed)
        self.after_matrix.show(state_matrix(step.after), target=changed)
        self.round_key_matrix.show(state_matrix(step.round_key) if step.round_key is not None else None)
        explanations = {
            "SubBytes": "Tra S-box cho mỗi byte: nibble cao chọn hàng, nibble thấp chọn cột.",
            "InvSubBytes": "Tra S-box nghịch đảo cho từng byte.",
            "ShiftRows": "Dịch vòng trái các hàng 0, 1, 2, 3 lần lượt 0, 1, 2, 3 ô.",
            "InvShiftRows": "Dịch vòng phải các hàng 0, 1, 2, 3 lần lượt 0, 1, 2, 3 ô.",
            "MixColumns": "Nhân từng cột trong GF(2⁸), modulo 0x11B. Ma trận hệ số (Hex):\n"
                          "02 03 01 01 / 01 02 03 01 / 01 01 02 03 / 03 01 01 02.",
            "InvMixColumns": "Nhân từng cột trong GF(2⁸), modulo 0x11B. Ma trận hệ số (Hex):\n"
                             "0E 0B 0D 09 / 09 0E 0B 0D / 0D 09 0E 0B / 0B 0D 09 0E.",
            "AddRoundKey": f"XOR từng byte với K{step.key_index}.",
        }
        direction = "Mã hóa" if result.mode == "encrypt" else "Giải mã"
        self.step_title.configure(text=f"{direction} · Vòng {step.round_number} · {step.operation}")
        detail = explanations[step.operation]
        if step.round_number == 10:
            detail += "\nVòng cuối không có MixColumns/InvMixColumns."
        detail += f"\nTrước: {step.before.hex().upper()}\nSau:   {step.after.hex().upper()}"
        if step.round_key is not None:
            detail += f"\nK{step.key_index}: {step.round_key.hex().upper()}"
        self.step_text.set(detail)

    def show_key_step(self, index):
        if not self.block_results:
            return
        schedule = self.block_results[0].schedule
        key = schedule.round_keys[index]
        self.key_title.configure(text=f"Khóa vòng K{index} · word w{index * 4}…w{index * 4 + 3}")
        self.key_matrix.show(state_matrix(key))
        lines = [f"K{index} = {key.hex().upper()}"]
        if index == 0:
            lines.append("K0 là khóa nhập ban đầu, chia thành 4 word, mỗi word 4 byte.")
            lines.extend(f"w{i} = {word.hex().upper()}" for i, word in enumerate(schedule.words[:4]))
        else:
            for step in schedule.steps[(index - 1) * 4:index * 4]:
                if step.rotated is not None:
                    lines.append(f"w{step.index - 1}={step.previous.hex().upper()} → "
                                 f"RotWord={step.rotated.hex().upper()} → SubWord={step.substituted.hex().upper()}")
                    lines.append(f"XOR Rcon={step.rcon.hex().upper()} → temp={step.temp.hex().upper()}")
                lines.append(f"w{step.index} = w{step.index - 4} XOR "
                             f"{'temp' if step.rotated is not None else 'w' + str(step.index - 1)} = "
                             f"{step.ancestor.hex().upper()} XOR {step.temp.hex().upper()} = {step.output.hex().upper()}")
        lines.append("Mã hóa dùng K0 → K10; giải mã dùng K10 → K0.")
        self.key_text.set("\n".join(lines))

    def new_key(self):
        self.key.set(generate_key().hex().upper())
        self.set_status("AES-128: đã sinh khóa ngẫu nhiên 128 bit.")

    def new_iv(self):
        self._suspended = True
        self.iv.set(token_bytes(BLOCK_SIZE).hex().upper())
        self.auto_iv.set(False)
        self._suspended = False
        self._settings_changed()
        self.set_status("AES-128: đã sinh IV; dùng IV này cho lần mã hóa kế tiếp.")

    def load_example(self):
        path = Path(__file__).resolve().parents[2] / "examples/aes.json"
        example = json.loads(path.read_text(encoding="utf-8"))
        data = example["block" if self.work_mode.get() == BLOCK_MODE else "text"]
        self._suspended = True
        self.key.set(data["key"])
        self.iv.set("")
        self.auto_iv.set(True)
        self.cipher_encoding.set("Hex")
        self.input_panel.set(data["plaintext"])
        self.output_panel.set("")
        self._suspended = False
        self._settings_changed()
        self.set_status("AES-128: đã nạp ví dụ. Chọn Mã hóa để bắt đầu.")

    def clear(self):
        self._suspended = True
        self.key.set("")
        self.iv.set("")
        self.input_panel.set("")
        self.output_panel.set("")
        self._suspended = False
        self._settings_changed()
        self.key_entry.focus_set()
        self.set_status("AES-128: đã xóa khóa, IV, dữ liệu và kết quả.")

    def copy_result(self):
        if self.result is not None:
            self.clipboard_clear()
            self.clipboard_append(self.output_panel.get())
            self.set_status("AES-128: đã sao chép kết quả.")

    def reuse_result(self):
        if self.result is not None:
            output = self.output_panel.get()
            self.input_panel.set(output)
            self.set_status("AES-128: đã đưa kết quả vào ô nhập. Chọn thao tác tiếp theo.")
