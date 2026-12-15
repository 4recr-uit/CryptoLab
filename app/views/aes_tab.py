from app.views.placeholder_tab import PlaceholderTab


class AESTab(PlaceholderTab):
    def __init__(self, master):
        super().__init__(master, "AES-128", "Mật mã khối 128 bit — minh họa bằng ma trận trạng thái 4×4.",
                         "Dự kiến: nhập khóa Hex; xử lý một khối hoặc văn bản; "
                         "xem SubBytes, ShiftRows, MixColumns và AddRoundKey.")
