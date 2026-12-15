from app.views.placeholder_tab import PlaceholderTab


class RSATab(PlaceholderTab):
    def __init__(self, master):
        super().__init__(master, "RSA", "Mật mã khóa công khai — minh họa bằng số nguyên nhỏ.",
                         "Dự kiến: nhập p, q, e; tạo khóa; xem n, φ(n), d; mã hóa và giải mã số nguyên; "
                         "theo dõi quá trình tính toán.")
