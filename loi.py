"""Các lớp ngoại lệ riêng của ứng dụng (kế thừa từ Exception)."""


class LoiKTX(Exception):
    """Lớp cơ sở cho mọi lỗi nghiệp vụ của ứng dụng."""


class LoiDuLieu(LoiKTX):
    """Dữ liệu nhập không hợp lệ (sai định dạng, thiếu, ngoài miền giá trị)."""

    def __init__(self, message: str, field: str = ""):
        super().__init__(message)
        self.field = field


class LoiNghiepVu(LoiKTX):
    """Vi phạm ràng buộc nghiệp vụ (phòng đầy, trùng mã, còn hợp đồng...)."""


class LoiLuuTru(LoiKTX):
    """Lỗi đọc/ghi file dữ liệu (không có quyền, ổ đĩa lỗi...)."""


class LoiXacThuc(LoiKTX):
    """Lỗi đăng nhập / phân quyền."""
