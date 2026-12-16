"""Interactive Playfair workspace."""

import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from app.algorithms.playfair import PlayfairError, build_matrix, transform
from app.theme import COLORS
from app.widgets.matrix_view import MatrixView
from app.widgets.workspace import Workspace, InlineMessage, WrappedLabel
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

        self.workspace = Workspace(self, "PlayFair · Mật mã thay thế theo cặp", self.load_example, self.clear)
        settings = self.workspace.settings
        ttk.Label(settings, text="Từ khóa", style="Muted.TLabel").pack(anchor="w")
        self.key_entry = ttk.Entry(settings, textvariable=self.key)
        self.key_entry.pack(fill="x", pady=(4, 0))
        InlineMessage(settings, self.key_error).pack(fill="x")
        WrappedLabel(settings, text="A–Z không dấu · Gộp J → I · Bỏ khoảng trắng · Đệm X/Q",
                     style="Muted.TLabel").pack(fill="x", pady=4)
        self.workspace.add_io(self, self._changed, height=6)
        self.details = self.workspace.details
        self.step_page = self.workspace.page("Các bước")
        theory_page = self.workspace.page("Lý thuyết")
        steps, theory = self.step_page.body, theory_page.body
        self.step_title = WrappedLabel(steps, text="Chưa có bước thực hiện", style="Heading.TLabel")
        self.step_title.pack(fill="x", pady=(0, 8))
        self.matrix = MatrixView(steps)
        self.matrix.pack(anchor="center")
        legend = ttk.Frame(steps)
        legend.pack(anchor="center", pady=8)
        for text, color in (("Đầu vào", "input"), ("Đầu ra", "output"), ("Cả hai", "both")):
            tk.Label(legend, text="  ", bg=COLORS[color]).pack(side="left", padx=(8, 4))
            ttk.Label(legend, text=text, style="Muted.TLabel").pack(side="left")
        self.step_description = WrappedLabel(steps, text="Nhập dữ liệu rồi chọn Mã hóa hoặc Giải mã.")
        self.step_description.pack(fill="x", pady=(0, 10))
        for label, variable in (("Sau chuẩn hóa", self.normalized), ("Các cặp được xử lý", self.prepared),
                                ("Kết quả tích lũy đến bước này", self.partial)):
            ttk.Label(steps, text=label, style="Muted.TLabel").pack(anchor="w")
            ttk.Entry(steps, textvariable=variable, state="readonly", font=("Consolas", 10)).pack(fill="x", pady=(3, 8))
        self.step_viewer = StepViewer(self.step_page.navigation, self.show_step)
        self.step_viewer.pack(fill="x")
        theory_panel = TextPanel(theory, "PLAYFAIR · QUY ƯỚC", readonly=True, height=22)
        theory_panel.pack(fill="x")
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
            self.workspace.editor.reveal(self.key_entry)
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
            self.workspace.editor.reveal(self.input_panel)
            self.set_status("Cần sửa dữ liệu đầu vào.")
            return
        self.output_panel.title.configure(text="BẢN MÃ" if mode == "encrypt" else "BẢN RÕ")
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
        self.details.select(0)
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
