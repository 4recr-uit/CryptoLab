from app.views.placeholder_tab import PlaceholderTab


class DESTab(PlaceholderTab):
    def __init__(self, master):
        super().__init__(master, "DES", "Mật mã khối 64 bit — cấu trúc Feistel với 16 vòng.",
                         "Dự kiến: nhập khóa Hex; xử lý một khối hoặc văn bản; "
                         "xem hai nửa L/R, khóa con và hàm F qua từng vòng.")
