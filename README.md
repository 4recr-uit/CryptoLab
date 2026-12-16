# CryptoLab

Ứng dụng desktop giúp học và minh họa các thuật toán mật mã, xây dựng bằng
Python + Tkinter + ttk cho đồ án NT101, Nhóm 11.

## Chức năng chính

- **PlayFair:** mã hóa/giải mã chữ A–Z, hiển thị ma trận khóa và từng cặp ký tự.
- **RSA:** tạo khóa, mã hóa/giải mã số nguyên và trình bày các bước tính toán.
- **DES và AES-128:** xử lý khối Hex hoặc văn bản UTF-8 bằng CBC/PKCS#7;
  xem từng vòng, trạng thái trung gian và lịch khóa.
- Có ví dụ mẫu, kiểm tra dữ liệu nhập, sao chép và tái sử dụng kết quả.

Ứng dụng phục vụ học tập, không dùng bảo vệ dữ liệu thực tế.

## Hướng dẫn chạy

Yêu cầu **Python 3.10+ có Tkinter/Tcl-Tk**. Không cần cài thư viện ngoài.
Mở terminal tại thư mục chứa `main.py` và chạy:

```powershell
python main.py
```

Nếu dùng môi trường riêng trên Windows, tạo một lần rồi chạy:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe main.py
```

Các lần sau chỉ cần chạy lệnh thứ hai. Có thể kiểm tra Tkinter bằng `python -m tkinter`.

Trong ứng dụng, chọn thuật toán → **Nạp ví dụ** → **Mã hóa** hoặc **Giải mã**.
Dùng **Trước / Sau** hoặc chọn số bước để theo dõi quá trình xử lý.
Kéo thanh chia để điều chỉnh vùng nhập liệu/kết quả bên trái và phần minh họa bên phải.

Hướng dẫn phát triển và kiểm thử: [CONTRIBUTING.md](CONTRIBUTING.md).
Thiết kế và quy ước thuật toán: [docs/design.md](docs/design.md).
