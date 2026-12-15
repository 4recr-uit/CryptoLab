"""Interactive Playfair workspace."""

import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from app.algorithms.playfair import PlayfairError, build_matrix, transform
from app.theme import COLORS
from app.widgets.matrix_view import MatrixView
from app.widgets.step_viewer import StepViewer
from app.widgets.text_panel import TextPanel


MAX_INPUT_LENGTH = 10_000


class PlayfairTab(ttk.Frame):
    def __init__(self, master, set_status):
        super().__init__(master)
        self.set_status = set_status
        self.result = None
        self._suspended = True
        self.key = tk.StringVar()
        self.key_error = tk.StringVar()
        self.data_error = tk.StringVar()
        self.result_note = tk.StringVar(value="Kết quả sẽ xuất hiện ở đây.")
        self.normalized = tk.StringVar()
        self.prepared = tk.StringVar()
        self.partial = tk.StringVar()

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
        ttk.Label(intro, text="PLAYFAIR  /  Mật mã thay thế theo cặp", style="Heading.TLabel").pack(side="left")
        ttk.Button(intro, text="Nạp ví dụ", command=self.load_example).pack(side="right")

        key_frame = ttk.LabelFrame(body, text="Khóa & quy ước", padding=12)
        key_frame.grid(row=1, column=0, sticky="ew")
        key_frame.columnconfigure(1, weight=1)
        ttk.Label(key_frame, text="Từ khóa").grid(row=0, column=0, padx=(0, 12))
        self.key_entry = ttk.Entry(key_frame, textvariable=self.key)
        self.key_entry.grid(row=0, column=1, sticky="ew")
        ttk.Label(key_frame, textvariable=self.key_error, style="Error.TLabel", wraplength=900).grid(
            row=1, column=0, columnspan=2, sticky="w")
        ttk.Label(key_frame, text="A–Z không dấu • Gộp J → I • Bỏ khoảng trắng • Đệm X, riêng cặp XX dùng Q",
                  style="Muted.TLabel").grid(row=2, column=0, columnspan=2, sticky="w", pady=(3, 0))

        io = ttk.Frame(body)
        io.grid(row=2, column=0, sticky="ew", pady=(16, 0))
        io.columnconfigure(0, weight=1, uniform="io")
        io.columnconfigure(1, weight=1, uniform="io")
        self.input_panel = TextPanel(io, "DỮ LIỆU ĐẦU VÀO", on_change=self._changed)
        self.input_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        self.output_panel = TextPanel(io, "KẾT QUẢ", readonly=True)
        self.output_panel.grid(row=0, column=1, sticky="nsew", padx=(9, 0))
        input_actions = ttk.Frame(io)
        input_actions.grid(row=1, column=0, sticky="w", pady=8)
        self.encrypt_button = ttk.Button(input_actions, text="Mã hóa", style="Primary.TButton",
                                         command=lambda: self.run("encrypt"))
        self.encrypt_button.pack(side="left")
        ttk.Button(input_actions, text="Giải mã", command=lambda: self.run("decrypt")).pack(side="left", padx=6)
        ttk.Button(input_actions, text="Xóa", command=self.clear).pack(side="left")
        output_actions = ttk.Frame(io)
        output_actions.grid(row=1, column=1, sticky="w", padx=(9, 0), pady=8)
        self.copy_button = ttk.Button(output_actions, text="Sao chép", command=self.copy_result, state="disabled")
        self.copy_button.pack(side="left")
        self.reuse_button = ttk.Button(output_actions, text="Dùng làm đầu vào", command=self.reuse_result,
                                       state="disabled")
        self.reuse_button.pack(side="left", padx=6)
        ttk.Label(io, textvariable=self.data_error, style="Error.TLabel", wraplength=460).grid(
            row=2, column=0, sticky="w")
        ttk.Label(io, textvariable=self.result_note, style="Muted.TLabel", wraplength=460).grid(
            row=2, column=1, sticky="w", padx=(9, 0))

        details = ttk.Notebook(body)
        details.grid(row=3, column=0, sticky="ew", pady=(14, 0))
        steps = ttk.Frame(details, padding=12)
        theory = ttk.Frame(details, padding=12)
        details.add(steps, text="Các bước thực hiện")
        details.add(theory, text="Lý thuyết & quy ước")
        steps.columnconfigure(1, weight=1)
        matrix_frame = ttk.Frame(steps)
        matrix_frame.grid(row=0, column=0, sticky="n", padx=(0, 20))
        ttk.Label(matrix_frame, text="MA TRẬN KHÓA 5 × 5", style="Heading.TLabel").pack(anchor="w", pady=(0, 6))
        self.matrix = MatrixView(matrix_frame)
        self.matrix.pack()
        for text, color in (("Đầu vào", "input"), ("Đầu ra", "output"), ("Cả hai", "both")):
            line = ttk.Frame(matrix_frame)
            line.pack(anchor="w", pady=(3, 0))
            tk.Label(line, text="  ", bg=COLORS[color]).pack(side="left", padx=(0, 6))
            ttk.Label(line, text=text, style="Muted.TLabel").pack(side="left")

        explanation = ttk.Frame(steps)
        explanation.grid(row=0, column=1, sticky="nsew")
        explanation.columnconfigure(0, weight=1)
        for row, (label, variable) in enumerate((("Sau chuẩn hóa", self.normalized),
                                                ("Các cặp được xử lý", self.prepared))):
            ttk.Label(explanation, text=label, style="Muted.TLabel").grid(row=row * 2, column=0, sticky="w")
            ttk.Entry(explanation, textvariable=variable, state="readonly", font=("Consolas", 10)).grid(
                row=row * 2 + 1, column=0, sticky="ew", pady=(3, 6))
        self.step_title = ttk.Label(explanation, text="Chưa có bước thực hiện", style="Heading.TLabel")
        self.step_title.grid(row=4, column=0, sticky="w", pady=(6, 4))
        self.step_description = ttk.Label(explanation, text="Nhập dữ liệu rồi chọn Mã hóa hoặc Giải mã.",
                                          wraplength=600, justify="left")
        self.step_description.grid(row=5, column=0, sticky="ew")
        explanation.bind("<Configure>", lambda event: self.step_description.configure(
            wraplength=max(220, event.width - 12)))
        ttk.Label(explanation, text="Kết quả tích lũy đến bước này", style="Muted.TLabel").grid(
            row=6, column=0, sticky="w", pady=(12, 3))
        ttk.Entry(explanation, textvariable=self.partial, state="readonly", font=("Consolas", 10)).grid(
            row=7, column=0, sticky="ew")
        self.step_viewer = StepViewer(steps, self.show_step)
        self.step_viewer.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(14, 0))

        theory_panel = TextPanel(theory, "CÁCH PLAYFAIR XỬ LÝ DỮ LIỆU", readonly=True, height=13)
        theory_panel.pack(fill="both", expand=True)
        theory_panel.set(
            "1. Tạo ma trận\n"
            "Viết hoa từ khóa, đổi J thành I, bỏ khoảng trắng và chữ lặp. "
            "Điền các chữ A–Z còn thiếu (không có J) vào ma trận 5×5 theo hàng.\n\n"
            "2. Chuẩn bị bản rõ\n"
            "Chỉ nhận chữ Latin không dấu và khoảng trắng. Hai chữ giống nhau trong một cặp "
            "được tách bằng X; với chữ X dùng Q. Nếu còn một chữ cuối, thêm ký tự đệm tương ứng. "
            "Ví dụ: BALLOON → BA LX LO ON; XX → XQ XQ.\n\n"
            "3. Biến đổi từng cặp\n"
            "Cùng hàng: mã hóa dịch phải, giải mã dịch trái. Cùng cột: mã hóa dịch xuống, "
            "giải mã dịch lên. Qua mép thì quay vòng. Hình chữ nhật: giữ hàng, đổi cột.\n\n"
            "4. Giải mã\n"
            "Bản mã phải có số chữ cái chẵn, không chứa J và không có cặp hai chữ giống nhau. "
            "Kết quả giữ nguyên ký tự đệm vì không thể biết chắc X/Q nào thuộc văn bản gốc. "
            "Không thể khôi phục chính xác khoảng trắng, chữ hoa/thường hay phân biệt I/J.\n\n"
            "Ứng dụng minh họa mật mã cổ điển phục vụ học tập. Giới hạn mỗi lần nhập: 10.000 ký tự."
        )
        self.key.trace_add("write", self._changed)
        self._suspended = False
        self.load_example()

    def _scroll(self, event):
        if (str(event.widget).startswith(str(self)) and not isinstance(event.widget, tk.Text)
                and self.canvas.bbox("all")
                and self.canvas.bbox("all")[3] > self.canvas.winfo_height()):
            self.canvas.yview_scroll(-int(event.delta / 120), "units")

    def _preview_matrix(self):
        try:
            self.matrix.show(build_matrix(self.key.get()))
        except PlayfairError:
            self.matrix.show()

    def _changed(self, *_args):
        if self._suspended:
            return
        self.result = None
        self.key_error.set("")
        self.data_error.set("")
        self.copy_button.configure(state="disabled")
        self.reuse_button.configure(state="disabled")
        self.step_viewer.reset(0)
        self.normalized.set("")
        self.prepared.set("")
        self.partial.set("")
        self.step_title.configure(text="Chưa có bước thực hiện")
        self.step_description.configure(text="Nhập dữ liệu rồi chọn Mã hóa hoặc Giải mã.")
        self._preview_matrix()
        if self.output_panel.get():
            self.result_note.set("Kết quả cũ — dữ liệu đã thay đổi. Hãy thực hiện lại.")
        else:
            self.result_note.set("Kết quả sẽ xuất hiện ở đây.")
        self.set_status("Dữ liệu đã cập nhật. Sẵn sàng mã hóa hoặc giải mã.")

    def run(self, mode):
        self._changed()
        key = self.key.get()
        text = self.input_panel.get()
        if len(key) > MAX_INPUT_LENGTH:
            self.key_error.set("Khóa vượt giới hạn 10.000 ký tự.")
            self.set_status("Cần sửa khóa.")
            return
        try:
            build_matrix(key)
        except PlayfairError as error:
            self.key_error.set(str(error))
            self.key_entry.focus_set()
            self.set_status("Cần sửa khóa.")
            return
        if len(text) > MAX_INPUT_LENGTH:
            self.data_error.set("Dữ liệu vượt giới hạn 10.000 ký tự. Hãy nhập văn bản ngắn hơn.")
            self.set_status("Cần sửa dữ liệu đầu vào.")
            return
        try:
            self.result = transform(text, key, mode)
        except PlayfairError as error:
            self.data_error.set(str(error))
            self.input_panel.text.focus_set()
            self.set_status("Cần sửa dữ liệu đầu vào.")
            return
        self.output_panel.set(self.result.output)
        self.normalized.set(self.result.normalized)
        self.prepared.set(" ".join(step.source for step in self.result.steps))
        self.copy_button.configure(state="normal")
        self.reuse_button.configure(state="normal")
        if mode == "decrypt":
            self.result_note.set("Bản rõ đã chuẩn hóa; giữ nguyên ký tự đệm X/Q.")
        else:
            fillers = sum(step.filler_added for step in self.result.steps)
            self.result_note.set(f"Bản mã • {len(self.result.steps)} cặp • Đã thêm {fillers} ký tự đệm.")
        self.step_viewer.reset(len(self.result.steps))
        self.set_status(f"{'Mã hóa' if mode == 'encrypt' else 'Giải mã'} thành công: "
                        f"{len(self.result.steps)} cặp ký tự.")

    def show_step(self, index):
        if self.result is None:
            return
        step = self.result.steps[index]
        self.matrix.show(self.result.matrix, step.source_positions, step.result_positions)
        self.step_title.configure(text=f"{step.source} → {step.result}  ·  {step.rule}")
        detail = step.explanation
        if step.filler_added:
            detail += f"\nChữ {step.source[1]} ở cuối cặp là ký tự đệm được thêm vào."
        self.step_description.configure(text=detail)
        self.partial.set(self.result.output[:2 * (index + 1)])

    def load_example(self):
        example_path = Path(__file__).resolve().parents[2] / "examples" / "playfair.json"
        example = json.loads(example_path.read_text(encoding="utf-8"))
        self._suspended = True
        self.key.set(example["key"])
        self.input_panel.set(example["plaintext"])
        self.output_panel.set("")
        self._suspended = False
        self._changed()
        self.set_status("Đã nạp ví dụ PlayFair. Chọn Mã hóa để bắt đầu.")

    def clear(self):
        self._suspended = True
        self.key.set("")
        self.input_panel.set("")
        self.output_panel.set("")
        self._suspended = False
        self._changed()
        self.key_entry.focus_set()
        self.set_status("Đã xóa khóa, dữ liệu và kết quả PlayFair.")

    def copy_result(self):
        if self.result:
            self.clipboard_clear()
            self.clipboard_append(self.result.output)
            self.set_status("Đã sao chép kết quả.")

    def reuse_result(self):
        if self.result:
            output = self.result.output
            self.input_panel.set(output)
            self.set_status("Đã đưa kết quả vào ô nhập. Chọn thao tác tiếp theo.")
