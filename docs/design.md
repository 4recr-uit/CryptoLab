# Phạm vi giai đoạn 1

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

Chưa triển khai: RSA, DES, AES; nhập/xuất tệp; hoạt ảnh tự chạy; lưu lịch sử;
đóng gói chương trình. Các tab tương ứng ghi rõ trạng thái chưa triển khai.
