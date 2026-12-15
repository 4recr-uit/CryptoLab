"""DES block/CBC classroom screen using traces from the algorithm itself."""

import json
from pathlib import Path
from secrets import token_bytes
import tkinter as tk
from tkinter import ttk

from app.algorithms.des import (
    BLOCK_SIZE, MAX_PLAINTEXT_BYTES, CBCResult, DESError, decrypt_cbc, encrypt_cbc,
    generate_key, has_odd_parity, transform_block,
)
from app.theme import COLORS
from app.utils.des_envelope import pack_ciphertext, unpack_ciphertext
from app.utils.encoding import decode_hex
from app.widgets.step_viewer import StepViewer
from app.widgets.text_panel import TextPanel


BLOCK_MODE = "Một khối (Hex)"
TEXT_MODE = "Văn bản (CBC)"


class DESTab(ttk.Frame):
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
        self.show_sboxes = tk.BooleanVar(value=False)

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
        ttk.Label(intro, text="DES  /  Khối 64 bit · 16 vòng Feistel", style="Heading.TLabel").pack(side="left")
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
        self.details.add(rounds, text="Các vòng DES")
        self.details.add(keys, text="Lịch sinh khóa")
        self.details.add(theory, text="Lý thuyết & quy ước")
        block_controls = ttk.Frame(rounds)
        block_controls.pack(fill="x", pady=(0, 6))
        ttk.Label(block_controls, text="Khối đang xem:").pack(side="left", padx=(0, 8))
        self.block_selector = ttk.Combobox(block_controls, textvariable=self.block_number,
                                           state="disabled", width=7)
        self.block_selector.pack(side="left")
        self.block_selector.bind("<<ComboboxSelected>>", self._select_block)
        ttk.Checkbutton(block_controls, text="Chi tiết 8 S-box", variable=self.show_sboxes,
                         command=lambda: self.show_step(self.steps.index)).pack(side="right")
        ttk.Label(rounds, textvariable=self.block_summary, wraplength=850, style="Muted.TLabel").pack(anchor="w", pady=(0, 8))
        self.step_title = ttk.Label(rounds, text="Chưa có phép tính", style="Heading.TLabel")
        self.step_title.pack(anchor="w", pady=(0, 6))
        self.step_text = TextPanel(rounds, "TRẠNG THÁI & HÀM F", readonly=True, height=8)
        self.step_text.pack(fill="both", expand=True)
        self.steps = StepViewer(rounds, self.show_step, unit="Bước")
        self.steps.pack(fill="x", pady=(10, 0))
        self.key_title = ttk.Label(keys, text="Chưa có lịch khóa", style="Heading.TLabel")
        self.key_title.pack(anchor="w", pady=(0, 6))
        self.key_text = TextPanel(keys, "PC-1 → DỊCH VÒNG → PC-2", readonly=True, height=8)
        self.key_text.pack(fill="both", expand=True)
        self.key_steps = StepViewer(keys, self.show_key_step, unit="Bước")
        self.key_steps.pack(fill="x", pady=(10, 0))
        theory_text = TextPanel(theory, "DES — CHẾ ĐỘ HỌC TẬP", readonly=True, height=13)
        theory_text.pack(fill="both", expand=True)
        theory_text.set(
            "1. Một khối\n"
            "Nhập đúng 8 byte (16 ký tự Hex), không padding và không dùng IV. "
            "IP hoán vị 64 bit đầu vào thành L0/R0. Mỗi vòng: Li = Ri−1; Ri = Li−1 XOR F(Ri−1, Ki). "
            "Sau vòng 16, ghép R16||L16 rồi áp dụng IP⁻¹. Giải mã dùng khóa con K16 → K1.\n\n"
            "2. Hàm F và lịch khóa\n"
            "F: mở rộng E từ 32 lên 48 bit → XOR khóa con → 8 S-box, mỗi hộp 6 bit thành 4 bit → P. "
            "S-box lấy hai bit ngoài làm hàng, bốn bit giữa làm cột. PC-1 bỏ 8 bit parity của khóa, "
            "chia C0/D0 (28 bit), dịch vòng rồi PC-2 lấy khóa con 48 bit.\n\n"
            "3. Văn bản\n"
            "Văn bản được mã hóa UTF-8, giữ nguyên khoảng trắng và xuống dòng, tối đa 4096 byte. "
            "CBC XOR bản rõ với IV/khối bản mã trước trước khi mã hóa; khi giải mã XOR kết quả DES "
            "với IV/khối bản mã trước. PKCS#7 thêm 1–8 byte; nếu đủ khối vẫn thêm 8 byte đệm.\n\n"
            "4. Gói bản mã\n"
            "Kết quả mã hóa văn bản là JSON gồm phiên bản, thuật toán, chế độ, padding, định dạng, IV "
            "và bản mã. Khóa không nằm trong gói. Giải mã lấy IV và định dạng từ gói; nhập khóa riêng. "
            "Mặc định mỗi lần mã hóa sinh IV mới; bỏ chọn tự động để thử IV cụ thể.\n\n"
            "5. Giới hạn\n"
            "DES dùng cho học tập, không bảo vệ dữ liệu thực tế. CBC không xác thực tính toàn vẹn. "
            "Khóa sai hoặc bản mã bị sửa có thể gây lỗi padding/UTF-8, nhưng không phải lúc nào cũng "
            "phát hiện được. Parity không ảnh hưởng kết quả; khóa tự sinh có parity lẻ."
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
                            if text_mode else "Nhập đúng 16 ký tự Hex (8 byte); không padding, không dùng IV.")
        try:
            key = decode_hex(self.key.get(), label="Khóa", length=8, max_bytes=8)
            parity = "Parity lẻ hợp lệ." if has_odd_parity(key) else "Parity chưa lẻ ở mọi byte; vẫn xử lý được."
            self.key_note.set(f"Khóa 64 bit gồm 56 bit hiệu dụng và 8 bit parity. {parity}")
        except ValueError:
            self.key_note.set("Khóa: 16 ký tự Hex, gồm 56 bit hiệu dụng và 8 bit parity.")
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
        self.step_title.configure(text="Chưa có phép tính")
        self.step_text.set("Chọn Mã hóa hoặc Giải mã để xem quá trình DES.")
        self.key_title.configure(text="Chưa có lịch khóa")
        self.key_text.set("Lịch sinh khóa sẽ xuất hiện sau khi xử lý dữ liệu thành công.")
        self.result_note.set("Kết quả cũ — hãy thực hiện lại với dữ liệu và cấu hình hiện tại."
                             if self.output_panel.get() else "Kết quả sẽ xuất hiện ở đây.")
        self.set_status("DES: dữ liệu hoặc cấu hình đã thay đổi; cần thực hiện lại.")

    def run(self, mode):
        self._changed()
        try:
            key = decode_hex(self.key.get(), label="Khóa DES", length=8, max_bytes=8)
        except ValueError as error:
            self.key_error.set(str(error))
            self.key_entry.focus_set()
            self.set_status("DES: cần sửa khóa.")
            return
        try:
            text = self.input_panel.get()
            if self.work_mode.get() == BLOCK_MODE:
                block = decode_hex(text, label="Khối dữ liệu", length=8, max_bytes=8)
                result = transform_block(block, key, mode)
                display = result.output.hex().upper()
                blocks = (result,)
                note = "Kết quả một khối 8 byte, dạng Hex."
            else:
                if mode == "encrypt":
                    if len(text) > MAX_PLAINTEXT_BYTES:
                        raise DESError("Văn bản vượt giới hạn 4096 byte UTF-8.")
                    iv = token_bytes(BLOCK_SIZE) if self.auto_iv.get() else decode_hex(
                        self.iv.get(), label="IV", length=8, max_bytes=8)
                    result = encrypt_cbc(text.encode("utf-8"), key, iv)
                    encoding = self.cipher_encoding.get()
                    display = pack_ciphertext(result.output, iv, encoding)
                    note = f"Gói DES-CBC / PKCS#7 • {len(result.blocks)} khối • {result.padding_size} byte đệm."
                else:
                    packet = unpack_ciphertext(text)
                    iv, encoding = packet.iv, packet.encoding
                    result = decrypt_cbc(packet.ciphertext, key, iv)
                    try:
                        display = result.output.decode("utf-8")
                    except UnicodeDecodeError as error:
                        raise DESError("Bản rõ không phải UTF-8 hợp lệ; kiểm tra khóa và gói bản mã.") from error
                    note = f"Văn bản UTF-8 • Đã bỏ {result.padding_size} byte đệm PKCS#7."
                blocks = tuple(block.des for block in result.blocks)
                self._suspended = True
                self.iv.set(iv.hex().upper())
                self.cipher_encoding.set(encoding)
                self._suspended = False
        except ValueError as error:
            self.data_error.set(str(error))
            self.set_status("DES: cần kiểm tra dữ liệu, IV hoặc bản mã.")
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
        self.key_steps.reset(17)
        self.details.select(0)
        self.set_status(f"DES: {'mã hóa' if mode == 'encrypt' else 'giải mã'} thành công, {len(blocks)} khối.")

    def _select_block(self, _event=None):
        if not self.block_results:
            return
        index = int(self.block_number.get()) - 1
        if isinstance(self.result, CBCResult):
            block = self.result.blocks[index]
            if self.result.mode == "encrypt":
                summary = (f"CBC: {block.source.hex().upper()} XOR {block.previous.hex().upper()} "
                           f"→ DES({block.des.source.hex().upper()}) → {block.output.hex().upper()}")
            else:
                summary = (f"CBC: DES⁻¹({block.source.hex().upper()}) = {block.des.output.hex().upper()}; "
                           f"XOR {block.previous.hex().upper()} → {block.output.hex().upper()}")
            self.block_summary.set(f"Khối {index + 1}/{len(self.block_results)}. {summary}")
        else:
            self.block_summary.set("Một khối độc lập; giá trị bên dưới dùng Hex trừ khi ghi rõ nhị phân.")
        self.steps.reset(18)

    def show_step(self, index):
        if not self.block_results:
            return
        result = self.block_results[int(self.block_number.get()) - 1]
        if index == 0:
            title = "Hoán vị đầu IP"
            detail = (f"Đầu vào DES: {result.source.hex().upper()}\nIP: {result.initial:016X}\n"
                      f"L0 = {result.initial >> 32:08X}; R0 = {result.initial & 0xFFFFFFFF:08X}.\n"
                      f"Thứ tự khóa con: {'K1 → K16' if result.mode == 'encrypt' else 'K16 → K1'}.")
        elif index == 17:
            title = "Đổi nửa và hoán vị cuối IP⁻¹"
            detail = (f"R16 || L16 = {result.preoutput:016X}\n"
                      f"Đầu ra DES = IP⁻¹(R16 || L16) = {result.output.hex().upper()}.\n"
                      "Với giải mã CBC, đầu ra DES còn được XOR với IV/khối bản mã trước.")
        else:
            step = result.rounds[index - 1]
            title = f"Vòng {step.index}/16 · Dùng khóa con K{step.key_index}"
            detail = (f"L vào = {step.left_in:08X}         R vào = {step.right_in:08X}\n"
                      f"E(R)  = {step.expanded:012X}     K{step.key_index} = {step.subkey:012X}\n"
                      f"E(R) XOR K = {step.mixed:012X}\n"
                      f"Sau 8 S-box = {step.substituted:08X}; sau P: F = {step.f_output:08X}\n"
                      f"L ra = R vào = {step.left_out:08X}\n"
                      f"R ra = L vào XOR F = {step.left_in:08X} XOR {step.f_output:08X} = {step.right_out:08X}")
            if self.show_sboxes.get():
                detail += "\n\nS-box: đầu vào 6 bit; hàng/cột thập phân; đầu ra 4 bit.\n"
                detail += "\n".join(f"S{s.index}: {s.value:06b} → hàng {s.row}, cột {s.column:2d} → {s.output:04b}"
                                    for s in step.sboxes)
        self.step_title.configure(text=title)
        self.step_text.set(detail)

    def show_key_step(self, index):
        if not self.block_results:
            return
        schedule = self.block_results[0].schedule
        if index == 0:
            title = "PC-1: từ 64 bit xuống 56 bit"
            detail = (f"Khóa nhập: {schedule.key.hex().upper()}\nPC-1: {schedule.pc1:014X}\n"
                      f"C0 = {schedule.pc1 >> 28:07X}; D0 = {schedule.pc1 & 0xFFFFFFF:07X}.\n"
                      "PC-1 bỏ 8 bit parity (vị trí 8, 16, …, 64).")
        else:
            step = schedule.rounds[index - 1]
            title = f"Tạo khóa con K{index}"
            detail = (f"Dịch vòng trái C và D: {step.shift} bit, mỗi nửa dài 28 bit.\n"
                      f"C{index} = {step.c:07X}; D{index} = {step.d:07X}\n"
                      f"K{index} = PC-2(C{index} || D{index}) = {step.subkey:012X} (48 bit).\n"
                      "Mã hóa dùng K1 → K16; giải mã dùng K16 → K1.")
        self.key_title.configure(text=title)
        self.key_text.set(detail)

    def new_key(self):
        self.key.set(generate_key().hex().upper())
        self.set_status("DES: đã sinh khóa mới có parity lẻ.")

    def new_iv(self):
        self._suspended = True
        self.iv.set(token_bytes(BLOCK_SIZE).hex().upper())
        self.auto_iv.set(False)
        self._suspended = False
        self._settings_changed()
        self.set_status("DES: đã sinh IV; dùng IV này cho lần mã hóa kế tiếp.")

    def load_example(self):
        path = Path(__file__).resolve().parents[2] / "examples/des.json"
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
        self.set_status("DES: đã nạp ví dụ. Chọn Mã hóa để bắt đầu.")

    def clear(self):
        self._suspended = True
        self.key.set("")
        self.iv.set("")
        self.input_panel.set("")
        self.output_panel.set("")
        self._suspended = False
        self._settings_changed()
        self.key_entry.focus_set()
        self.set_status("DES: đã xóa khóa, IV, dữ liệu và kết quả.")

    def copy_result(self):
        if self.result is not None:
            self.clipboard_clear()
            self.clipboard_append(self.output_panel.get())
            self.set_status("DES: đã sao chép kết quả.")

    def reuse_result(self):
        if self.result is not None:
            output = self.output_panel.get()
            self.input_panel.set(output)
            self.set_status("DES: đã đưa kết quả vào ô nhập. Chọn thao tác tiếp theo.")
