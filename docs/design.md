# Thiết kế hiện tại

CryptoLab dùng cửa sổ chung bốn tab, chủ đề sáng và thanh trạng thái.
Mỗi tab có hai vùng kéo giãn được: thiết lập/đầu vào/kết quả bên trái và minh họa
bên phải. Nút mã hóa/giải mã, kết quả và thanh chuyển bước nằm cố định; nội dung
dài trong từng vùng cuộn độc lập. Cửa sổ tối thiểu 1000×650, mặc định 1240×820.

`Workspace`, `ScrollPane`, `DetailPage` trong `app.widgets.workspace` dùng chung
giữa bốn thuật toán. Focus bằng bàn phím hoặc báo lỗi đưa trường nhập vào vùng
nhìn thấy. `StepViewer` hỗ trợ Trước/Sau và chọn trực tiếp số bước; khi dữ liệu
thay đổi, bộ chọn bị vô hiệu hóa cùng trace. Nút Xóa dữ liệu nằm trên thanh công
cụ, tách khỏi thao tác mã hóa/giải mã.

DES/AES dùng `BlockControls`: IV/định dạng chỉ hiện trong chế độ văn bản CBC;
IV thủ công nằm trong phần mở rộng. AES hiển thị hai ma trận trước/sau, khóa
vòng mở riêng khi cần. RSA đặt khóa công khai/bí mật và thông số suy ra trong
vùng giải thích. PlayFair giữ ma trận, chuẩn hóa, chia cặp và kết quả tích lũy.

`app.algorithms.playfair` không import Tkinter. Kết quả là các dataclass bất biến:
`PlayfairResult` chứa ma trận, văn bản chuẩn hóa/chuẩn bị, kết quả và `PairStep`.
Mỗi bước có tọa độ đầu vào/đầu ra, quy tắc, giải thích và đánh dấu ký tự đệm.
Giao diện sử dụng chính dữ liệu này để minh họa, không tính lại thuật toán.

Sửa đầu vào hoặc khóa làm mất hiệu lực trace hiện tại. Kết quả cũ vẫn nhìn thấy
với nhãn rõ ràng; nút sao chép/tái sử dụng bị vô hiệu hóa cho đến khi chạy thành công.
Khóa hợp lệ có thể xem ngay trên ma trận, trước khi thực hiện mã hóa.

## RSA số nguyên

`app.algorithms.rsa` độc lập với Tkinter. Kiểm tra nguyên tố bằng chia thử chính xác,
giới hạn p/q từ 2 đến 1.000.000. Hai số phải khác nhau; e thỏa 1 < e < φ(n) và
gcd(e, φ(n)) = 1. Số 2 được chấp nhận nếu bộ tham số có e hợp lệ.

`generate_key` trả `KeyGenerationResult`: `RSAKey` và các `CalculationStep`.
Euclid mở rộng lưu cả hệ số s/t sao cho r = s×φ(n) + t×e, cho phép hiển thị
phép chia và đẳng thức Bézout trước khi chuẩn hóa nghịch đảo thành d.

`encrypt`/`decrypt` trả `RSAResult`. Bình phương–nhân đọc bit số mũ từ trái sang
phải và lấy modulo sau từng phép tính. Các bước trình bày được thu trực tiếp khi
tính kết quả. Kiểm thử đối chiếu với đáp án biết trước và `pow` của Python.

Giao diện có ba phần chi tiết: tạo khóa, mã hóa/giải mã và lý thuyết. `StepViewer`
nhận nhãn đơn vị tùy chọn: PlayFair dùng “Cặp”, RSA dùng “Bước”.

Sửa p/q/e xóa hiệu lực khóa, số liệu suy ra và mọi bước tính; nút mã hóa/giải mã bị
khóa đến khi tạo khóa thành công. Sửa dữ liệu giữ lại khóa/các bước tạo khóa nhưng
xóa hiệu lực kết quả phép toán. Kết quả cũ vẫn nhìn thấy với nhãn rõ ràng và không
thể sao chép/tái sử dụng bằng các nút cho tới khi tính lại.

`app.utils.validation.parse_decimal` từ chối định dạng mơ hồ và giới hạn 13 chữ số
trước khi chuyển sang int. Không thêm phụ thuộc ngoài. Đây là RSA số nguyên phục vụ
học tập, chưa có padding hoặc mã hóa văn bản/tệp.

## DES

`app.algorithms.des_tables` chứa các bảng IP, IP⁻¹, E, P, PC-1, PC-2, số bit dịch
và 8 S-box theo [FIPS 46-3](https://csrc.nist.gov/files/pubs/fips/46-3/final/docs/fips46-3.pdf).
`app.algorithms.des` chỉ nhận/trả byte và dataclass bất biến, độc lập với Tkinter.

- `KeySchedule` chứa PC-1 và 16 `KeyRound` với C/D, số bit dịch, khóa con.
- `BlockResult` chứa IP, R16||L16, kết quả và 16 `RoundTrace`. Mỗi vòng có L/R,
  khóa con, E, XOR, S-box và P; `SBoxStep` giữ giá trị 6 bit, hàng, cột, kết quả.
- `CBCResult` chứa IV, dữ liệu có đệm, số byte đệm và các `CBCBlock` giữ giá trị
  nguồn, khối nối trước, kết quả DES và kết quả XOR cuối. Lịch khóa được tính một
  lần cho cả thông điệp. Mặc định UI xem khối 1, có thể đổi sang các khối còn lại.
- CBC mặc định dùng PKCS#7; API có `padding=False` để đối chiếu vector FIPS 81
  (dữ liệu phải có độ dài dương và chia hết cho 8). UI văn bản luôn dùng padding.
- Giới hạn bản rõ 4096 byte, bản mã 4104 byte, tránh quá nhiều dữ liệu bước trung
  gian trên GUI. Trường hợp dài nhất có 513 khối và vẫn giữ đủ các bước.
- Khóa nhập bất kỳ 8 byte được chấp nhận cho minh họa; PC-1 loại bit parity.
  Khóa tự sinh dùng `secrets`, đặt parity lẻ và loại lịch khóa có ≤4 khóa con khác nhau.

`app.utils.encoding` đọc Hex/Base64 có giới hạn kích thước, kiểm tra định dạng.
`app.utils.des_envelope` đóng gói JSON phiên bản 1, chỉ hỗ trợ DES/CBC/PKCS7,
không chấp nhận trường trùng/thiếu/thừa, không chứa khóa. Giải mã đọc IV và định
dạng từ gói; mã hóa mặc định sinh IV mới mỗi lần. Có thể dùng IV cụ thể để demo.

Sửa dữ liệu/khóa/IV/chế độ/định dạng làm vô hiệu hóa kết quả và mọi bước minh họa.
Sao chép và tái sử dụng chỉ bật khi kết quả hiện tại hợp lệ. Không tự cắt khoảng
trắng của văn bản UTF-8. Kết quả rỗng sau giải mã vẫn là kết quả hợp lệ.

DES là thuật toán học tập trong dự án. CBC không có xác thực; không hứa phát hiện
mọi khóa sai hay sửa bản mã. Kiểm thử gồm vector một khối, bảng C1 trong
[FIPS 81](https://csrc.nist.gov/files/pubs/fips/81/final/docs/fips81.pdf), trạng thái vòng đầu,
parity, padding, Unicode, giới hạn dữ liệu và luồng GUI.

## AES-128

`app.algorithms.aes` độc lập với Tkinter, nhận/trả bytes và dataclass bất biến.
Khóa/khối/IV dài 16 byte; chỉ hỗ trợ AES-128, không AES-192/256. Byte trạng thái
xếp theo cột, `state_matrix` cung cấp ma trận Hex 4×4 cho giao diện.

- `KeySchedule`: 44 word, 11 khóa vòng và 40 `WordStep` lưu các bước mở rộng khóa
  thực tế: word trước, RotWord, SubWord, Rcon, temp, word cách 4 vị trí và kết quả XOR.
- `BlockResult`: 40 `StateStep`, mỗi bước giữ trạng thái trước/sau, tên phép biến
  đổi, số vòng theo thứ tự thực hiện, chỉ số khóa và khóa vòng nếu là AddRoundKey.
  Vòng cuối mã hóa/giải mã bỏ MixColumns/InvMixColumns. GUI đọc trace để hiển thị.
- SubBytes dùng S-box FIPS 197; ShiftRows dịch vòng hàng; MixColumns thực hiện
  trong GF(2⁸) modulo 0x11B. Giải mã dùng phép nghịch đảo và khóa K10→K0.
- CBC tính lịch khóa một lần, lưu nguồn/khối nối/kết quả AES/kết quả XOR cho mỗi
  khối. Giới hạn bản rõ 4096 byte, bản mã 4112 byte, tối đa 257 khối có đủ trace.
  API `padding=False` dành cho vector CBC; UI văn bản luôn dùng PKCS#7.
- Khóa và IV tự sinh dùng `secrets`. Gói JSON phiên bản 1 bắt buộc thuật toán
  `AES-128`, chế độ CBC, padding PKCS7. Từ chối gói DES, trường trùng/thiếu/thừa,
  IV sai độ dài, bản mã không đủ khối hoặc vượt giới hạn. Khóa không nằm trong gói.

UI gồm một khối Hex/văn bản UTF-8, chọn khối CBC, ma trận trước/sau/khóa vòng,
điều hướng 40 bước, lịch khóa K0…K10 và lý thuyết. Sửa dữ liệu làm mất hiệu lực
kết quả và xóa ma trận/trace. Văn bản rỗng sau giải mã vẫn sao chép/tái sử dụng được.

Kiểm thử dùng vector FIPS 197, trạng thái vòng 1, khóa K1/K10, vector CBC NIST,
phép nghịch đảo, padding, Unicode, giới hạn, metadata và luồng GUI. CBC không xác
thực toàn vẹn; triển khai thuần Python này phục vụ học tập, không constant-time.

## Phần tiếp theo

Chưa triển khai: nhập/xuất tệp; hoạt ảnh tự chạy; lưu lịch sử; đóng gói chương trình.
