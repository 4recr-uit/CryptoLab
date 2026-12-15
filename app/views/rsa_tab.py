"""Integer RSA workspace, with key generation and arithmetic traces."""

import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from app.algorithms.rsa import RSAError, generate_example, generate_key, transform
from app.theme import COLORS
from app.utils.validation import parse_decimal
from app.widgets.step_viewer import StepViewer
from app.widgets.text_panel import TextPanel


class RSATab(ttk.Frame):
    def __init__(self, master, set_status):
        super().__init__(master)
        self.set_status = set_status
        self.key_result = None
        self.result = None
        self._suspended = True
        self.parameters = {name: tk.StringVar() for name in ("p", "q", "e")}
        self.metrics = {name: tk.StringVar() for name in ("n", "phi", "d")}
        self.public_key = tk.StringVar(value="Chưa tạo khóa")
        self.private_key = tk.StringVar(value="Chưa tạo khóa")
        self.key_error = tk.StringVar()
        self.data_error = tk.StringVar()
        self.domain = tk.StringVar(value="Tạo khóa trước khi nhập dữ liệu để mã hóa/giải mã.")
        self.result_note = tk.StringVar(value="Kết quả sẽ xuất hiện ở đây.")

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
        ttk.Label(intro, text="RSA  /  Mật mã khóa công khai với số nguyên", style="Heading.TLabel").pack(side="left")
        ttk.Button(intro, text="Sinh ví dụ", command=self.random_example).pack(side="right", padx=(6, 0))
        ttk.Button(intro, text="Nạp ví dụ", command=self.load_example).pack(side="right")

        key_frame = ttk.LabelFrame(body, text="Tạo khóa", padding=12)
        key_frame.grid(row=1, column=0, sticky="ew")
        inputs = ttk.Frame(key_frame)
        inputs.pack(fill="x")
        self.key_entries = {}
        for index, name in enumerate(("p", "q", "e")):
            ttk.Label(inputs, text=name).grid(row=0, column=index * 2, padx=(0 if index == 0 else 16, 8))
            entry = ttk.Entry(inputs, textvariable=self.parameters[name], width=14)
            entry.grid(row=0, column=index * 2 + 1, sticky="ew")
            inputs.columnconfigure(index * 2 + 1, weight=1)
            self.key_entries[name] = entry
        ttk.Button(inputs, text="Tạo khóa", style="Primary.TButton", command=self.create_key).grid(
            row=0, column=6, padx=(16, 0))
        ttk.Label(key_frame, textvariable=self.key_error, style="Error.TLabel", wraplength=850).pack(anchor="w")
        ttk.Label(key_frame, text="p, q: số nguyên tố khác nhau, từ 2 đến 1.000.000.  e: 1 < e < φ(n), gcd(e, φ(n)) = 1.",
                  style="Muted.TLabel").pack(anchor="w", pady=(3, 8))
        metrics = ttk.Frame(key_frame)
        metrics.pack(fill="x")
        for index, (name, label) in enumerate((("n", "n = p × q"), ("phi", "φ(n)"), ("d", "d"))):
            ttk.Label(metrics, text=label).grid(row=0, column=index * 2, padx=(0 if index == 0 else 16, 8))
            ttk.Entry(metrics, textvariable=self.metrics[name], state="readonly", width=16).grid(
                row=0, column=index * 2 + 1, sticky="ew")
            metrics.columnconfigure(index * 2 + 1, weight=1)

        key_summary = ttk.Frame(body)
        key_summary.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        for col, (label, variable) in enumerate((("KHÓA CÔNG KHAI (e, n)", self.public_key),
                                                ("KHÓA BÍ MẬT (d, n)", self.private_key))):
            frame = ttk.LabelFrame(key_summary, text=label, padding=(10, 5))
            frame.grid(row=0, column=col, sticky="ew", padx=(0, 6) if col == 0 else (6, 0))
            ttk.Entry(frame, textvariable=variable, state="readonly", font=("Consolas", 11)).pack(fill="x")
            key_summary.columnconfigure(col, weight=1, uniform="keys")

        io = ttk.Frame(body)
        io.grid(row=3, column=0, sticky="ew", pady=(14, 0))
        for col in (0, 1):
            io.columnconfigure(col, weight=1, uniform="io")
        self.input_panel = TextPanel(io, "SỐ NGUYÊN ĐẦU VÀO", height=2, on_change=self._input_changed)
        self.input_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        self.output_panel = TextPanel(io, "KẾT QUẢ", readonly=True, height=2)
        self.output_panel.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
        ttk.Label(io, textvariable=self.domain, style="Muted.TLabel", wraplength=430).grid(
            row=1, column=0, sticky="w", pady=(5, 0))
        ttk.Label(io, textvariable=self.result_note, style="Muted.TLabel", wraplength=430).grid(
            row=1, column=1, sticky="w", padx=(9, 0), pady=(5, 0))
        actions = ttk.Frame(io)
        actions.grid(row=2, column=0, sticky="w", pady=8)
        self.encrypt_button = ttk.Button(actions, text="Mã hóa", style="Primary.TButton",
                                         command=lambda: self.run("encrypt"), state="disabled")
        self.encrypt_button.pack(side="left")
        self.decrypt_button = ttk.Button(actions, text="Giải mã", command=lambda: self.run("decrypt"), state="disabled")
        self.decrypt_button.pack(side="left", padx=6)
        ttk.Button(actions, text="Xóa", command=self.clear).pack(side="left")
        output_actions = ttk.Frame(io)
        output_actions.grid(row=2, column=1, sticky="w", padx=(9, 0), pady=8)
        self.copy_button = ttk.Button(output_actions, text="Sao chép", command=self.copy_result, state="disabled")
        self.copy_button.pack(side="left")
        self.reuse_button = ttk.Button(output_actions, text="Dùng làm đầu vào", command=self.reuse_result,
                                       state="disabled")
        self.reuse_button.pack(side="left", padx=6)
        ttk.Label(io, textvariable=self.data_error, style="Error.TLabel", wraplength=850).grid(
            row=3, column=0, columnspan=2, sticky="w")

        self.details = ttk.Notebook(body)
        self.details.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        key_trace = ttk.Frame(self.details, padding=12)
        operation_trace = ttk.Frame(self.details, padding=12)
        theory = ttk.Frame(self.details, padding=12)
        self.details.add(key_trace, text="Các bước tạo khóa")
        self.details.add(operation_trace, text="Mã hóa / Giải mã")
        self.details.add(theory, text="Lý thuyết & quy ước")
        self.key_step_title = ttk.Label(key_trace, text="Chưa có khóa", style="Heading.TLabel")
        self.key_step_title.pack(anchor="w", pady=(0, 8))
        self.key_step_text = TextPanel(key_trace, "DIỄN GIẢI", readonly=True, height=5)
        self.key_step_text.pack(fill="both", expand=True)
        self.key_steps = StepViewer(key_trace, self._show_key_step, unit="Bước")
        self.key_steps.pack(fill="x", pady=(10, 0))
        self.operation_title = ttk.Label(operation_trace, text="Chưa có phép tính", style="Heading.TLabel")
        self.operation_title.pack(anchor="w", pady=(0, 8))
        self.operation_text = TextPanel(operation_trace, "DIỄN GIẢI", readonly=True, height=5)
        self.operation_text.pack(fill="both", expand=True)
        self.operation_steps = StepViewer(operation_trace, self._show_operation_step, unit="Bước")
        self.operation_steps.pack(fill="x", pady=(10, 0))
        theory_text = TextPanel(theory, "RSA SỐ NGUYÊN — CHẾ ĐỘ HỌC TẬP", readonly=True, height=9)
        theory_text.pack(fill="both", expand=True)
        theory_text.set(
            "1. Tạo khóa\n"
            "Chọn hai số nguyên tố khác nhau p, q. Tính n = p×q và φ(n) = (p−1)(q−1). "
            "Chọn e sao cho 1 < e < φ(n), gcd(e, φ(n)) = 1. "
            "Euclid mở rộng tìm d thỏa e×d ≡ 1 (mod φ(n)).\n\n"
            "2. Mã hóa và giải mã\n"
            "Khóa công khai: (e, n); khóa bí mật: (d, n). Mã hóa c = m^e mod n. "
            "Giải mã m = c^d mod n. Dữ liệu m hoặc c phải là số nguyên từ 0 đến n−1; "
            "không bắt buộc nguyên tố cùng nhau với n.\n\n"
            "3. Bình phương–nhân\n"
            "Viết số mũ ở dạng nhị phân. Bắt đầu R = 1, đọc từ bit trái nhất: bình phương R "
            "theo modulo n; nếu bit bằng 1, nhân thêm cơ số theo modulo n.\n\n"
            "4. Quy ước ứng dụng\n"
            "Chỉ nhận số nguyên thập phân không âm, tối đa 13 chữ số, không dấu phân cách. "
            "p và q không vượt quá 1.000.000. Nạp ví dụ dùng bộ 61, 53, 17 với m = 65; "
            "Sinh ví dụ chọn ngẫu nhiên các số nguyên tố nhỏ.\n\n"
            "Đây là RSA giáo khoa với số nhỏ, không padding; dùng để giải thích thuật toán, "
            "không dùng bảo vệ dữ liệu thực tế. Mã hóa văn bản/tệp chưa nằm trong phiên bản này."
        )
        for variable in self.parameters.values():
            variable.trace_add("write", self._key_changed)
        self._suspended = False
        self.load_example()

    def _scroll(self, event):
        if (str(event.widget).startswith(str(self)) and not isinstance(event.widget, tk.Text)
                and self.canvas.bbox("all")
                and self.canvas.bbox("all")[3] > self.canvas.winfo_height()):
            self.canvas.yview_scroll(-int(event.delta / 120), "units")

    def _input_changed(self, *_args):
        if self._suspended:
            return
        self.result = None
        self.data_error.set("")
        self.copy_button.configure(state="disabled")
        self.reuse_button.configure(state="disabled")
        self.operation_steps.reset(0)
        self.operation_title.configure(text="Chưa có phép tính")
        self.operation_text.set("Chọn Mã hóa hoặc Giải mã để xem các bước bình phương–nhân.")
        self.result_note.set("Kết quả cũ — hãy thực hiện lại với dữ liệu/khóa hiện tại."
                             if self.output_panel.get() else "Kết quả sẽ xuất hiện ở đây.")
        self.set_status("RSA: dữ liệu đã thay đổi; kết quả cần tính lại.")

    def _key_changed(self, *_args):
        if self._suspended:
            return
        self.key_result = None
        self.key_error.set("")
        for variable in self.metrics.values():
            variable.set("")
        self.public_key.set("Chưa tạo khóa")
        self.private_key.set("Chưa tạo khóa")
        self.domain.set("Tạo khóa trước khi mã hóa/giải mã.")
        self.encrypt_button.configure(state="disabled")
        self.decrypt_button.configure(state="disabled")
        self.key_steps.reset(0)
        self.key_step_title.configure(text="Chưa có khóa")
        self.key_step_text.set("Nhập p, q, e rồi chọn Tạo khóa.")
        self._input_changed()
        self.set_status("RSA: thông số khóa đã thay đổi. Hãy tạo lại khóa.")

    def create_key(self):
        self._key_changed()
        try:
            values = {}
            for name, variable in self.parameters.items():
                try:
                    values[name] = parse_decimal(variable.get(), label=name)
                except ValueError as error:
                    raise RSAError(str(error), name) from error
            generated = generate_key(**values)
        except RSAError as error:
            self.key_error.set(str(error))
            if error.field in self.key_entries:
                self.key_entries[error.field].focus_set()
            self.set_status("RSA: cần sửa thông số khóa.")
            return
        self._accept_key(generated)

    def _accept_key(self, generated):
        self.key_result = generated
        key = generated.key
        for name, variable in self.metrics.items():
            variable.set(str(getattr(key, name)))
        self.public_key.set(f"({key.e}, {key.n})")
        self.private_key.set(f"({key.d}, {key.n})")
        self.domain.set(f"Nhập m để mã hóa hoặc c để giải mã: 0 ≤ giá trị < {key.n}.")
        self.encrypt_button.configure(state="normal")
        self.decrypt_button.configure(state="normal")
        self.key_steps.reset(len(generated.steps))
        self.details.select(0)
        self.set_status(f"RSA: đã tạo khóa với n = {key.n}, e = {key.e}, d = {key.d}.")

    def run(self, mode):
        self._input_changed()
        if self.key_result is None:
            self.key_error.set("Hãy tạo khóa hợp lệ trước khi mã hóa/giải mã.")
            self.set_status("RSA: chưa có khóa hợp lệ.")
            return
        try:
            value = parse_decimal(self.input_panel.get(), label="Dữ liệu")
            result = transform(value, self.key_result.key, mode)
        except ValueError as error:
            self.data_error.set(str(error))
            self.input_panel.text.focus_set()
            self.set_status("RSA: cần sửa dữ liệu đầu vào.")
            return
        self.result = result
        self.output_panel.set(str(result.output))
        self.result_note.set(f"{'c' if mode == 'encrypt' else 'm'} = "
                             f"{result.value}^{result.exponent} mod {result.modulus} = {result.output}")
        self.copy_button.configure(state="normal")
        self.reuse_button.configure(state="normal")
        self.operation_steps.reset(len(result.steps))
        self.details.select(1)
        self.set_status(f"RSA: {'mã hóa' if mode == 'encrypt' else 'giải mã'} thành công.")

    def _show_key_step(self, index):
        if self.key_result:
            step = self.key_result.steps[index]
            self.key_step_title.configure(text=step.title)
            self.key_step_text.set(step.detail)

    def _show_operation_step(self, index):
        if self.result:
            step = self.result.steps[index]
            self.operation_title.configure(text=step.title)
            self.operation_text.set(step.detail)

    def _fill_example(self, p, q, e, value):
        self._suspended = True
        for name, number in (("p", p), ("q", q), ("e", e)):
            self.parameters[name].set(str(number))
        self.input_panel.set(str(value))
        self.output_panel.set("")
        self._suspended = False
        self._key_changed()

    def load_example(self):
        path = Path(__file__).resolve().parents[2] / "examples" / "rsa.json"
        example = json.loads(path.read_text(encoding="utf-8"))
        self._fill_example(example["p"], example["q"], example["e"], example["plaintext"])
        self.create_key()
        self.set_status("RSA: đã nạp ví dụ p = 61, q = 53, e = 17, m = 65. Chọn Mã hóa để bắt đầu.")

    def random_example(self):
        generated, value = generate_example()
        key = generated.key
        self._fill_example(key.p, key.q, key.e, value)
        self._accept_key(generated)
        self.set_status("RSA: đã sinh ví dụ với khóa và dữ liệu hợp lệ.")

    def clear(self):
        self._suspended = True
        for variable in self.parameters.values():
            variable.set("")
        self.input_panel.set("")
        self.output_panel.set("")
        self._suspended = False
        self._key_changed()
        self.key_entries["p"].focus_set()
        self.set_status("RSA: đã xóa khóa, dữ liệu và kết quả.")

    def copy_result(self):
        if self.result is not None:
            self.clipboard_clear()
            self.clipboard_append(str(self.result.output))
            self.set_status("RSA: đã sao chép kết quả.")

    def reuse_result(self):
        if self.result is not None:
            output = str(self.result.output)
            self.input_panel.set(output)
            self.set_status("RSA: đã đưa kết quả vào ô nhập. Chọn thao tác tiếp theo.")
