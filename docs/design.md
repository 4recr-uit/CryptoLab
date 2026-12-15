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

## Phần tiếp theo

Chưa triển khai: DES, AES; nhập/xuất tệp; hoạt ảnh tự chạy; lưu lịch sử;
đóng gói chương trình. Các tab tương ứng ghi rõ trạng thái chưa triển khai.
