# Phòng thực hành mật mã — NT101, Nhóm 11

Ứng dụng desktop Python + Tkinter + ttk phục vụ học tập. Hiện đã có khung bốn tab
và PlayFair hoàn chỉnh, RSA số nguyên có tạo khóa và minh họa phép tính,
DES và AES-128 có xử lý một khối, văn bản CBC và minh họa từng bước.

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

## Sử dụng RSA số nguyên

1. Mở tab **RSA**, nhập `p`, `q`, `e` rồi chọn **Tạo khóa**. **Nạp ví dụ** tự điền
   bộ số mẫu và tạo khóa; **Sinh ví dụ** tạo bộ số nhỏ ngẫu nhiên hợp lệ.
2. Xem `n`, `φ(n)`, `d`, khóa công khai `(e, n)` và khóa bí mật `(d, n)`.
3. Nhập một số nguyên, chọn **Mã hóa** hoặc **Giải mã**.
4. Xem **Các bước tạo khóa** để theo dõi Euclid mở rộng và cách tìm `d`.
   Tab **Mã hóa / Giải mã** minh họa bình phương–nhân theo từng bit của số mũ.
5. Dùng **Sao chép** hoặc **Dùng làm đầu vào** để thử thao tác ngược lại.

Ví dụ `examples/rsa.json`: `p = 61`, `q = 53`, `e = 17` tạo `n = 3233`,
`φ(n) = 3120`, `d = 2753`. Mã hóa `65 → 2790`, giải mã `2790 → 65`.

Quy ước và giới hạn:

- `p`, `q` là hai số nguyên tố khác nhau trong khoảng `2..1.000.000`.
- `1 < e < φ(n)` và `gcd(e, φ(n)) = 1`.
- Đầu vào `m` hoặc `c` phải thỏa `0 ≤ giá trị < n`.
- Chỉ nhận số nguyên thập phân không âm, tối đa 13 chữ số; cho phép khoảng trắng
  ở hai đầu, không nhận dấu phân cách, số thực, ký hiệu khoa học hoặc chữ số Unicode.
- Sửa `p`, `q`, `e` làm vô hiệu hóa khóa và kết quả cũ, cần tạo lại khóa.
  Sửa dữ liệu chỉ làm vô hiệu hóa kết quả mã hóa/giải mã, vẫn giữ khóa.
- Đây là RSA giáo khoa với số nhỏ, không padding; không dùng bảo vệ dữ liệu thực tế.
  Mã hóa văn bản, tệp và RSA-OAEP chưa được triển khai.

## Sử dụng DES

- **Một khối (Hex):** nhập khóa 8 byte và dữ liệu 8 byte, mỗi giá trị là 16 ký tự
  Hex. Không padding, không dùng IV. Chọn **Nạp ví dụ** để thử khóa
  `133457799BBCDFF1`, bản rõ `0123456789ABCDEF` → bản mã `85E813540F0AB405`.
- **Văn bản (CBC):** mã hóa văn bản UTF-8 (kể cả tiếng Việt, emoji, xuống dòng),
  tối đa 4096 byte; CBC dùng IV 8 byte và padding PKCS#7. Văn bản rỗng được phép.
- Mặc định mỗi lần mã hóa văn bản sinh IV mới. Có thể bỏ chọn tự động để nhập IV
  cụ thể; nút **Sinh IV** chuyển sang dùng IV vừa sinh. **Sinh khóa** tạo khóa
  có parity lẻ, tránh các lịch khóa có tối đa 4 khóa con khác nhau.
- Kết quả mã hóa văn bản là **gói JSON** gồm phiên bản, thuật toán, chế độ, padding,
  định dạng Hex/Base64, IV và bản mã; **không chứa khóa**. Sao chép cả gói để lưu.
- Giải mã văn bản: dán nguyên gói JSON, nhập khóa tương ứng rồi **Giải mã**.
  IV và định dạng được lấy từ gói, không lấy từ ô cấu hình hiện tại.
- Tab **Các vòng DES** cho chọn khối (mặc định khối đầu tiên), xem IP, 16 vòng
  Feistel, bước đổi nửa/IP⁻¹ và XOR CBC. Bật **Chi tiết 8 S-box** để xem hàng/cột.
  Tab **Lịch sinh khóa** trình bày PC-1, dịch vòng C/D và PC-2 tạo K1…K16.
- Khóa nhập có thể có parity chẵn; DES bỏ 8 bit parity nên không tự sửa khóa.
  Giải mã dùng các khóa con theo thứ tự ngược K16…K1.

DES và CBC ở đây phục vụ học tập. CBC không xác thực tính toàn vẹn; lỗi padding
hoặc UTF-8 có thể giúp phát hiện dữ liệu sai nhưng không bảo đảm phát hiện mọi
trường hợp sửa bản mã/sai khóa. Chưa hỗ trợ mã hóa tệp hay lưu gói ra tệp bằng nút.

Thuật toán dùng bảng trong [FIPS 46-3](https://csrc.nist.gov/files/pubs/fips/46-3/final/docs/fips46-3.pdf);
kiểm thử CBC đối chiếu bảng C1 của [FIPS 81](https://csrc.nist.gov/files/pubs/fips/81/final/docs/fips81.pdf).
Vector FIPS 81 gồm các khối đầy đủ, không padding; chế độ văn bản của ứng dụng
luôn dùng PKCS#7 nên thêm khối đệm nếu bản rõ đã chia hết cho 8 byte.

## Sử dụng AES-128

- **Một khối (Hex):** khóa và dữ liệu đều đúng 16 byte (32 ký tự Hex), không
  padding/IV. **Nạp ví dụ** điền vector FIPS 197: khóa
  `000102030405060708090A0B0C0D0E0F`, bản rõ
  `00112233445566778899AABBCCDDEEFF` → bản mã
  `69C4E0D86A7B0430D8CDB78070B4C55A`.
- **Văn bản (CBC):** UTF-8 tối đa 4096 byte, hỗ trợ tiếng Việt, emoji, khoảng trắng,
  xuống dòng và chuỗi rỗng. IV 16 byte, padding PKCS#7 từ 1–16 byte.
- **Sinh khóa** tạo khóa ngẫu nhiên 128 bit. Mặc định mỗi lần mã hóa sinh IV mới;
  bỏ chọn tự động để nhập IV cụ thể, hoặc dùng **Sinh IV**.
- Bản mã văn bản là gói JSON `AES-128/CBC/PKCS7`, chứa IV và bản mã Hex/Base64,
  không chứa khóa. Giải mã cần dán cả gói và nhập khóa; IV/định dạng lấy từ gói.
- **Các vòng AES:** chọn khối CBC, chuyển qua 40 bước biến đổi. Ba ma trận hiển
  thị trạng thái trước, sau và khóa vòng khi AddRoundKey. Byte xếp **theo cột**:
  `state[r, c] = input[4*c + r]`; ô màu đánh dấu vị trí có giá trị thay đổi.
- **Lịch sinh khóa:** xem K0…K10, 44 word và các phép RotWord, SubWord, XOR Rcon.
  Mã hóa dùng K0→K10; giải mã dùng K10→K0. Vòng cuối bỏ MixColumns/InvMixColumns.
- Sửa dữ liệu/cấu hình vô hiệu hóa kết quả cũ, nút sao chép và các bước minh họa;
  chạy lại để có kết quả hợp lệ.

Đối chiếu thuật toán, lịch khóa và trạng thái trung gian với
[FIPS 197](https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.197.pdf), CBC với
[ví dụ NIST AES-CBC](https://csrc.nist.gov/CSRC/media/Projects/Cryptographic-Standards-and-Guidelines/documents/examples/AES_CBC.pdf).
Vector CBC chuẩn không padding; chế độ văn bản luôn thêm PKCS#7, kể cả khi đủ khối.
Bản triển khai phục vụ học tập, không chạy constant-time; CBC không xác thực
thông điệp và không bảo đảm phát hiện mọi khóa sai hay bản mã bị sửa.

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

Cả bốn thuật toán đã có mô-đun xử lý, kiểm thử và giao diện minh họa. Xem [thiết kế hiện tại](docs/design.md).
