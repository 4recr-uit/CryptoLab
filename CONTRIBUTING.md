# Hướng dẫn phát triển

## Chuẩn bị môi trường

Chạy các lệnh trong thư mục chứa `main.py`. Dùng Python 3.10+ có Tkinter;
môi trường đã kiểm tra của nhóm là Python 3.14.6 trên Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -c "import sys, tkinter; print(sys.version); print('Tk', tkinter.TkVersion)"
.\.venv\Scripts\python.exe main.py
```

Không cần kích hoạt môi trường, thay đổi ExecutionPolicy hay cài thư viện ngoài
cho phiên bản hiện tại. `requirements.txt` ghi rõ điều này. Nếu sau này có thư viện
ngoài, ghi phiên bản đã kiểm tra vào tệp đó và cài bằng Python của `.venv`.
Không đưa `tkinter` vào `requirements.txt`: Tcl/Tk thuộc bộ cài Python.

Mỗi thành viên tự tạo `.venv`; không sao chép hoặc commit môi trường này.
Trên macOS/Linux, đường dẫn Python trong môi trường là `.venv/bin/python`.

## Quy tắc tổ chức

| Vị trí | Trách nhiệm |
|---|---|
| `main.py` | Khởi chạy ứng dụng |
| `app/window.py`, `app/theme.py` | Cửa sổ và giao diện chung |
| `app/views/` | Đọc dữ liệu nhập, gọi thuật toán, trình bày kết quả/lỗi |
| `app/widgets/` | Thành phần giao diện dùng chung |
| `app/algorithms/` | Thuật toán thuần Python, độc lập với Tkinter |
| `app/utils/` | Tiện ích chung khi có nhu cầu thực tế |
| `tests/test_*.py` | Kiểm thử tự động không mở cửa sổ |
| `tests/gui_smoke.py` | Kiểm thử Tkinter chạy riêng trên desktop |
| `examples/` | Dữ liệu mẫu có thể chia sẻ và đưa vào Git |
| `docs/` | Thiết kế, báo cáo và ảnh phục vụ báo cáo |
| `output/`, `tmp/`, `.local/` | Kết quả sinh ra, tệp tạm, dữ liệu riêng; Git bỏ qua |

PlayFair, RSA, DES và AES-128 đã có trong `app/algorithms/` cùng kiểm thử. `app/utils/validation.py` chứa
bộ đọc số nguyên thập phân có giới hạn độ dài; `encoding.py` chuyển Hex/Base64;
`des_envelope.py` và `aes_envelope.py` đọc/ghi gói bản mã CBC có metadata.
`tests/gui_aes.py` được bộ `gui_smoke.py` thu thập; không chạy trong kiểm thử headless.
`tests/gui_workspace.py` kiểm tra bố cục hai vùng, điều hướng trực tiếp, cuộn độc
lập và tùy chọn CBC; cũng được thu thập bởi `gui_smoke.py`.
Không cần tạo mô-đun rỗng hoặc dùng
`NotImplementedError` để lấp cấu trúc.

Không import Tkinter trong thuật toán. Trả kết quả và dữ liệu bước trung gian
để giao diện hiển thị. Giữ dữ liệu mẫu, kết quả và thông báo lỗi đồng nhất với
quy ước thuật toán được ghi trong tài liệu.

## Định dạng

- Python: 4 dấu cách; lớp dùng `PascalCase`, hàm/biến/mô-đun dùng `snake_case`.
- JSON: 2 dấu cách. Tất cả văn bản dùng UTF-8 để giữ tiếng Việt.
- Mã nguồn và tài liệu dùng LF; `.bat`, `.cmd`, `.ps1` dùng CRLF.
- `.editorconfig` hướng dẫn trình soạn thảo; `.gitattributes` chuẩn hóa xuống dòng
  khi Git thêm/checkout tệp. Không cần thay đổi cấu hình Git toàn cục.
- Không thêm thư viện chỉ để thực hiện chức năng đã có trong thư viện chuẩn.

## Kiểm tra trước khi commit

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
git diff --check
git status --short
git diff
```

Nếu thay đổi giao diện, chạy thêm:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p gui_smoke.py -v
```

Kiểm thử thuật toán cần có kết quả biết trước và trường hợp biên; phép mã hóa rồi
giải mã đơn thuần không đủ để chứng minh thuật toán đúng. Kiểm tra cửa sổ thực tế
khi thay đổi bố cục, vì kiểm thử tự động không đánh giá được toàn bộ phần hiển thị.

## Làm việc với Git

- Chia thay đổi theo công việc: giao diện chung, một thuật toán, kiểm thử, tài liệu.
- Đặt tên nhánh theo nội dung; nhánh do Codex tạo mặc định dùng `codex/`.
- Trước khi commit, xem cả tệp mới chưa theo dõi trong `git status`; `git diff`
  thông thường chỉ hiển thị thay đổi của các tệp đã được theo dõi.
- Đưa mã nguồn, ví dụ mẫu, báo cáo và cấu hình dùng chung vào Git. Không đưa `.venv`,
  cache, log, `.env`, kết quả build hoặc dữ liệu riêng trong `.local/` vào Git.
- `.env.example` và cấu hình đóng gói `.spec` có thể được commit khi thật sự cần.
- Chưa áp đặt quy tắc remote/PR cho tới khi nhóm chọn nơi lưu repository.

## VS Code (tùy chọn)

Mở thư mục dự án và chọn interpreter `.venv` bằng **Python: Select Interpreter**
nếu VS Code đã lưu một lựa chọn khác. Cấu hình chung đã có:

- **Run Task → CryptoLab: Run application** để chạy.
- **Run Task → CryptoLab: Unit tests** để kiểm thử thuật toán.
- **Run Task → CryptoLab: GUI smoke tests (desktop required)** để kiểm thử giao diện.
- **F5 → CryptoLab: Debug application** để gỡ lỗi bằng các extension Python/Python Debugger.
- Bảng Testing tự tìm `test_*.py`; không tự chạy kiểm thử GUI.

Các extension chỉ được đề xuất, không tự cài. VS Code là tùy chọn;
toàn bộ ứng dụng và kiểm thử vẫn chạy bằng lệnh Python.
