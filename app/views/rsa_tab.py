"""Integer RSA workspace, with key generation and arithmetic traces."""

import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from app.algorithms.rsa import RSAError, generate_example, generate_key, transform
from app.utils.validation import parse_decimal
from app.widgets.step_viewer import StepViewer
from app.widgets.workspace import Workspace, InlineMessage, WrappedLabel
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

        self.workspace = Workspace(self, "RSA · Mật mã khóa công khai", self.load_example, self.clear)
        settings = self.workspace.settings
        inputs = ttk.Frame(settings)
        inputs.pack(fill="x")
        self.key_entries = {}
        for index, name in enumerate(("p", "q", "e")):
            inputs.columnconfigure(index, weight=1, uniform="parameter")
            ttk.Label(inputs, text=name, style="Muted.TLabel").grid(row=0, column=index, sticky="w", padx=3)
            entry = ttk.Entry(inputs, textvariable=self.parameters[name], width=8, font=("Consolas", 11))
            entry.grid(row=1, column=index, sticky="ew", padx=3, pady=3)
            self.key_entries[name] = entry
        key_actions = ttk.Frame(settings)
        key_actions.pack(fill="x", pady=4)
        ttk.Button(key_actions, text="Tạo khóa", command=self.create_key).pack(side="left")
        ttk.Button(key_actions, text="Sinh ví dụ", style="Quiet.TButton", command=self.random_example).pack(side="left", padx=6)
        InlineMessage(settings, self.key_error).pack(fill="x")
        self.workspace.add_io(self, self._input_changed, title="SỐ NGUYÊN ĐẦU VÀO", height=2)
        WrappedLabel(settings, textvariable=self.domain, style="Muted.TLabel").pack(fill="x", pady=4)
        WrappedLabel(settings, text="p, q: nguyên tố khác nhau, 2…1.000.000. e: nguyên tố cùng nhau với φ(n).",
                     style="Muted.TLabel").pack(fill="x", pady=4)
        self.details = self.workspace.details
        self.key_page = self.workspace.page("Tạo khóa")
        self.operation_page = self.workspace.page("Mã hóa / Giải mã")
        theory_page = self.workspace.page("Lý thuyết")
        key_trace, operation_trace, theory = self.key_page.body, self.operation_page.body, theory_page.body
        metrics = ttk.Frame(key_trace)
        metrics.pack(fill="x", pady=(0, 8))
        for index, (name, label) in enumerate((("n", "n = p × q"), ("phi", "φ(n)"), ("d", "d"))):
            metrics.columnconfigure(index, weight=1, uniform="metric")
            ttk.Label(metrics, text=label, style="Muted.TLabel").grid(row=0, column=index, sticky="w", padx=3)
            ttk.Entry(metrics, textvariable=self.metrics[name], state="readonly", width=10).grid(
                row=1, column=index, sticky="ew", padx=3, pady=3)
        self._key_summary(key_trace)
        self.key_step_title = WrappedLabel(key_trace, text="Chưa có khóa", style="Heading.TLabel")
        self.key_step_title.pack(fill="x", pady=(10, 8))
        self.key_step_text = TextPanel(key_trace, "DIỄN GIẢI", readonly=True, height=5)
        self.key_step_text.pack(fill="x")
        self.key_steps = StepViewer(self.key_page.navigation, self._show_key_step, unit="Bước")
        self.key_steps.pack(fill="x")
        self._key_summary(operation_trace)
        self.operation_title = WrappedLabel(operation_trace, text="Chưa có phép tính", style="Heading.TLabel")
        self.operation_title.pack(fill="x", pady=(10, 8))
        self.operation_text = TextPanel(operation_trace, "BÌNH PHƯƠNG – NHÂN", readonly=True, height=8)
        self.operation_text.pack(fill="x")
        self.operation_steps = StepViewer(self.operation_page.navigation, self._show_operation_step, unit="Bước")
        self.operation_steps.pack(fill="x")
        theory_text = TextPanel(theory, "RSA SỐ NGUYÊN · QUY ƯỚC", readonly=True, height=22)
        theory_text.pack(fill="x")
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

    def _key_summary(self, parent):
        for label, variable in (("Khóa công khai (e, n)", self.public_key), ("Khóa bí mật (d, n)", self.private_key)):
            ttk.Label(parent, text=label, style="Muted.TLabel").pack(anchor="w")
            ttk.Entry(parent, textvariable=variable, state="readonly", font=("Consolas", 11)).pack(fill="x", pady=(3, 6))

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
                self.workspace.editor.reveal(self.key_entries[error.field])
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
            self.workspace.editor.reveal(self.input_panel)
            self.set_status("RSA: cần sửa dữ liệu đầu vào.")
            return
        self.result = result
        self.output_panel.title.configure(text="BẢN MÃ · SỐ NGUYÊN" if mode == "encrypt" else "BẢN RÕ · SỐ NGUYÊN")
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
