"""
cau_hinh.py - Hằng số và cấu hình chung của ứng dụng Quản lý Ký túc xá.
Mọi đường dẫn, đơn giá, thông số giao diện đều đặt ở đây để dễ chỉnh sửa.
"""
import os
import sys

TEN_UNG_DUNG = "Quản lý Ký túc xá"
PHIEN_BAN = "1.0.0"


def _thu_muc_goc() -> str:
    """Thư mục gốc: cạnh file .exe khi đã đóng gói, hoặc thư mục mã nguồn khi chạy trực tiếp."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


THU_MUC_GOC = _thu_muc_goc()
THU_MUC_DU_LIEU = os.path.join(THU_MUC_GOC, "data")
THU_MUC_SAO_LUU = os.path.join(THU_MUC_DU_LIEU, "sao_luu")
THU_MUC_XUAT = os.path.join(THU_MUC_GOC, "exports")

# Tên file dữ liệu JSON
FILE_DU_LIEU = {
    "toa_nha": "toa_nha.json",
    "phong": "phong.json",
    "sinh_vien": "sinh_vien.json",
    "hop_dong": "hop_dong.json",
    "hoa_don": "hoa_don.json",
    "vi_pham": "vi_pham.json",
    "tai_khoan": "tai_khoan.json",          # tài khoản lưu file JSON riêng
    "tai_san": "tai_san.json",              # tài sản (thiết bị) trong phòng
}
FILE_THOI_TIET = "thoi_tiet.json"        # dữ liệu lấy từ API
FILE_NHAT_KY = "nhat_ky_hoat_dong.csv"

# ---- Định dạng ngày ----
DINH_DANG_NGAY = "%d/%m/%Y"                # hiển thị trên giao diện
DINH_DANG_ISO = "%Y-%m-%d"                 # lưu trong JSON

# ---- Đơn giá (VNĐ) ----
# Phí ở cho 1 chỗ/tháng và đơn giá điện (đ/kWh) theo loại phòng
LOAI_PHONG = {
    "Thường":    {"fee_per_bed": 300_000, "elec_price": 3_000},
    "Điều hòa":  {"fee_per_bed": 500_000, "elec_price": 3_500},
    "Dịch vụ":   {"fee_per_bed": 700_000, "elec_price": 4_000},
}
GIA_NUOC = 15_000                 # đ/m3
TIEN_COC_MAC_DINH = 500_000            # tiền cọc mặc định
SUC_CHUA_TOI_DA = 12
SO_NGAY_SAP_HET_HAN = 30                   # cảnh báo hợp đồng sắp hết hạn

# ---- Vi phạm ----
CAC_LOAI_VI_PHAM = ["Về muộn", "Gây ồn", "Hút thuốc", "Nấu ăn trái phép",
                        "Hư hỏng tài sản", "Khác"]
MUC_PHAT = {1: 50_000, 2: 150_000, 3: 300_000}   # mức phạt gợi ý theo mức độ
SO_VI_PHAM_CANH_BAO = 3             # >= 3 vi phạm trong 180 ngày -> cảnh báo
SO_NGAY_XET_VI_PHAM = 180

# ---- Tài khoản ----
VAI_TRO_QUAN_TRI = "admin"
VAI_TRO_NGUOI_DUNG = "user"
NHAN_VAI_TRO = {VAI_TRO_QUAN_TRI: "Quản trị viên", VAI_TRO_NGUOI_DUNG: "Người dùng (sinh viên)"}
DO_DAI_MAT_KHAU_TOI_THIEU = 6
SO_VONG_PBKDF2 = 120_000
SO_LAN_SAI_TOI_DA = 5
SO_GIAY_KHOA = 60
ADMIN_MAC_DINH = ("admin", "Admin@123")   # chỉ dùng cho dữ liệu mẫu, hãy đổi mật khẩu

# ---- API thời tiết (Open-Meteo, miễn phí, không cần khóa API) ----
URL_THOI_TIET = (
    "https://api.open-meteo.com/v1/forecast?latitude=10.8231&longitude=106.6297"
    "&current_weather=true&daily=temperature_2m_max,temperature_2m_min,precipitation_sum"
    "&timezone=Asia%2FBangkok&forecast_days=7"
)
NGUON_THOI_TIET = "Open-Meteo (https://open-meteo.com) - CC BY 4.0"
DIA_DIEM_THOI_TIET = "TP. Hồ Chí Minh"
THOI_GIAN_CHO_HTTP = 8
NGUONG_NANG_NONG = 35.0                      # ngưỡng cảnh báo nắng nóng

# ---- Giao diện ----
FONT_FAMILY = "Segoe UI"
FONT_NORMAL = (FONT_FAMILY, 10)
FONT_BOLD = (FONT_FAMILY, 10, "bold")
FONT_TITLE = (FONT_FAMILY, 16, "bold")
MAU_CHINH = "#1f5c99"
MAU_NEN = "#f4f6f9"
MAU_TOT = "#d9f2dc"
MAU_CANH_BAO = "#fff3c4"
MAU_NGUY_HIEM = "#f8d0d0"
MAU_XAM = "#e4e6ea"
LE = 6

# ---- Thông tin nhóm (hãy điền vào) ----
THANH_VIEN = ["Đinh Thị Bích Phương - 2044240272", "Nguyễn Bá Đạt - 2044240056", "Nguyễn Thị Minh Ngọc - 2044240207", "Trần Minh Huy - 2044240115 (Nhóm trưởng)"]
THONG_TIN_MON = "Đồ án môn Lập trình Python - Đề tài 20: Ứng dụng quản lý ký túc xá"

# ---- Tài sản trong phòng ----
CAC_TINH_TRANG_TAI_SAN = ["Tốt", "Hỏng", "Đang sửa"]
GOI_Y_TAI_SAN = ["Giường", "Tủ đồ", "Bàn học", "Ghế", "Quạt trần", "Điều hòa", "Bình nóng lạnh", "Tủ lạnh nhỏ", "Đèn", "Khác"]

# ---- Sao lưu ----
SO_BAN_SAO_LUU_TOI_DA = 20          # giữ tối đa 20 bản sao lưu mới nhất, tự xóa bản cũ
