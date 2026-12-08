"""Cấu hình và hằng số dùng chung cho toàn bộ ứng dụng."""
import os
import sys


def _base_dir():
    """Thư mục chạy ứng dụng (hỗ trợ cả khi đã đóng gói bằng PyInstaller)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = _base_dir()
DATA_DIR = os.path.join(BASE_DIR, "data")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")

APP_TITLE = "Quản lý ký túc xá"
APP_VERSION = "1.0.0"

# ---- Giao diện ----
FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_TITLE = ("Segoe UI", 18, "bold")
COLOR_PRIMARY = "#1f4e79"
COLOR_BG = "#f4f6f8"
TAG_COLORS = {
    "danger": "#fde0dc",
    "warn": "#fff3cd",
    "ok": "#dcedc8",
    "info": "#e3f2fd",
    "muted": "#e0e0e0",
}

# ---- Nghiệp vụ ----
DATE_FMT = "%d/%m/%Y"
ELEC_PRICE = 3500        # đồng / kWh
WATER_PRICE = 15000      # đồng / m3
CONTRACT_WARN_DAYS = 30  # cảnh báo hợp đồng sắp hết hạn
VIOLATION_WARN_COUNT = 3
VIOLATION_WARN_POINTS = 20
MAX_CAPACITY = 12

# ---- Tài khoản quản trị viên duy nhất ----
ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "Admin@123"


# ---- API danh sách tỉnh/thành (https://provinces.open-api.vn, miễn phí, không cần khóa) ----
PROVINCES_URL = "https://provinces.open-api.vn/api/?depth=1"
HTTP_TIMEOUT = 10
# Danh sách dự phòng khi chưa lấy được từ API (máy chưa có mạng)
DEFAULT_PROVINCES = ["An Giang", "Bà Rịa - Vũng Tàu", "Bình Dương", "Bình Định", "Bình Phước", "Bình Thuận",
                     "Bến Tre", "Cà Mau", "Cần Thơ", "Đà Nẵng", "Đắk Lắk", "Đồng Nai", "Đồng Tháp",
                     "Gia Lai", "Hà Nội", "Hải Phòng", "Khánh Hòa", "Kiên Giang", "Lâm Đồng", "Long An",
                     "Nghệ An", "Quảng Ngãi", "Quảng Nam", "Sóc Trăng", "Tây Ninh", "Thanh Hóa",
                     "Thừa Thiên Huế", "Tiền Giang", "TP. Hồ Chí Minh", "Trà Vinh", "Vĩnh Long"]
