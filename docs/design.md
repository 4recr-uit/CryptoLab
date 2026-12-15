# Thiết kế hiện tại

Đã triển khai: cửa sổ chung bốn tab, chủ đề sáng, hướng dẫn, trạng thái và màn hình
PlayFair với ma trận, chuẩn hóa, chia cặp, mã hóa/giải mã, sao chép, tái sử dụng
kết quả, ví dụ và chuyển bước thủ công.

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

## Phần tiếp theo

Chưa triển khai: AES; nhập/xuất tệp; hoạt ảnh tự chạy; lưu lịch sử;
đóng gói chương trình. Tab AES ghi rõ trạng thái chưa triển khai.
