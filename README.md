# Phòng thực hành mật mã — NT101, Nhóm 11

Ứng dụng desktop Python + Tkinter + ttk phục vụ học tập. Hiện đã có khung bốn tab
và PlayFair hoàn chỉnh; RSA, DES và AES mới là màn hình giới thiệu, chưa xử lý dữ liệu.

## Chạy ứng dụng

Yêu cầu Python 3.10 trở lên có Tkinter/Tcl-Tk. Đã kiểm tra trên Python 3.14.6.
Không cần thư viện bên ngoài, kết nối mạng, cơ sở dữ liệu hoặc bước build.

Từ thư mục dự án:

```powershell
python main.py
```

Khi phát triển cùng nhóm, dùng môi trường riêng cho dự án:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe main.py
```

Chỉ tạo `.venv` một lần trên mỗi máy. Hiện chưa cần chạy `pip install`.
Xem [hướng dẫn phát triển](CONTRIBUTING.md) để thiết lập VS Code, chạy kiểm thử
và làm việc với Git.

Kiểm tra Tkinter nếu cần: `python -m tkinter`. Cửa sổ có thể thay đổi kích thước;
tab PlayFair có thanh cuộn cho màn hình nhỏ.

## Sử dụng PlayFair

1. Nhập từ khóa và văn bản, hoặc chọn **Nạp ví dụ**.
2. Chọn **Mã hóa** hoặc **Giải mã**.
3. Xem dữ liệu sau chuẩn hóa, cách chia cặp và ma trận khóa.
4. Dùng **Bước trước / Bước sau** để xem quy tắc và kết quả từng cặp.
5. **Sao chép** kết quả hoặc chọn **Dùng làm đầu vào** để thực hiện thao tác ngược.

Khóa/văn bản chỉ nhận chữ ASCII A–Z, a–z và khoảng trắng. Ứng dụng không tự bỏ
chữ có dấu, số hoặc dấu câu. Khóa và đầu vào giới hạn 10.000 ký tự mỗi trường.

### Quy ước thuật toán

- Viết hoa, bỏ khoảng trắng, gộp J thành I; ma trận 5×5 không có J.
- Khóa loại chữ trùng theo thứ tự xuất hiện, sau đó thêm bảng chữ cái còn thiếu.
- Hai chữ giống nhau trong một cặp được tách bằng X; nếu chữ đó là X, dùng Q.
- Ký tự cuối chưa đủ cặp cũng được đệm theo quy tắc trên.
- Cùng hàng: dịch phải khi mã hóa, trái khi giải mã; cùng cột: xuống/lên.
- Hình chữ nhật: giữ hàng, đổi cột. Các phép dịch quay vòng ở mép bảng.
- Bản mã phải có số chữ cái chẵn, không có J, không có cặp hai chữ giống nhau.
- Giải mã **giữ nguyên ký tự đệm**, không khôi phục khoảng trắng, hoa/thường hay I/J.
  Vì vậy kết quả giải mã phải so với bản rõ **đã chuẩn bị**, không phải nguyên văn.
- PlayFair là mật mã cổ điển phục vụ minh họa, không dùng bảo vệ dữ liệu thực tế.

Ví dụ trong `examples/playfair.json`:

| Nội dung | Giá trị |
|---|---|
| Khóa | `PLAYFAIR EXAMPLE` |
| Bản rõ | `Hide the gold in the tree stump` |
| Bản rõ đã chuẩn bị | `HIDETHEGOLDINTHETREXESTUMP` |
| Bản mã | `BMODZBXDNABEKUDMUIXMMOUVIF` |

## Kiểm thử

```powershell
python -m unittest discover -s tests -v
```

Các kiểm thử thuật toán không mở cửa sổ. Kiểm tra tích hợp giao diện (cần môi trường desktop):

```powershell
python -m unittest discover -s tests -p "gui_smoke.py" -v
```

## Cấu trúc

```text
NT101-Group11-Project/
├── .editorconfig             Quy ước thụt lề, UTF-8 và xuống dòng
├── .gitattributes            Quy tắc xuống dòng và tệp nhị phân trong Git
├── .gitignore                Bỏ qua môi trường, cache và dữ liệu cục bộ
├── .vscode/                  Cấu hình chạy, debug và kiểm thử dùng chung
├── main.py                   Điểm khởi chạy
├── requirements.txt          Khai báo thư viện ngoài (hiện không có)
├── README.md                 Giới thiệu và hướng dẫn sử dụng
├── CONTRIBUTING.md           Thiết lập môi trường và quy trình phát triển
├── app/
│   ├── window.py             Cửa sổ và điều hướng
│   ├── theme.py              Giao diện chung
│   ├── views/                Bốn tab thuật toán
│   ├── widgets/              Ô văn bản, ma trận, điều hướng từng bước
│   ├── algorithms/           Thuật toán độc lập với Tkinter
│   └── utils/                Tiện ích dùng chung khi cần
├── tests/                    Kiểm thử thuật toán và GUI riêng biệt
├── examples/                 Ví dụ mẫu được theo dõi trong Git
└── docs/                     Thiết kế và tài liệu báo cáo
```

`.venv/` là thư mục riêng trên từng máy, được Git bỏ qua. Các thư mục `output/`,
`tmp/`, `.local/` cũng được bỏ qua và chỉ tạo khi cần lưu kết quả/tệp tạm/dữ liệu riêng.
Không bỏ qua `docs/` hay `examples/` để giữ được báo cáo và dữ liệu mẫu của nhóm.

Chỉ PlayFair đã có mô-đun thuật toán và kiểm thử; RSA, DES, AES được bổ sung theo
từng giai đoạn. Xem [thiết kế hiện tại](docs/design.md).
