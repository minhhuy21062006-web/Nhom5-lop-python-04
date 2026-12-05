"""
kiem_tra.py - Kiểm tra dữ liệu nhập bằng điều kiện và Regular Expression.
Regex được dùng cho: email, số điện thoại, MSSV, mã tòa, mã phòng, ngày, tháng, tài khoản, họ tên.
"""
import re
import unicodedata
from datetime import date, datetime

import cau_hinh
from nghiep_vu.loi import LoiDuLieu

# ---- Các mẫu Regular Expression ----
MAU_EMAIL = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
MAU_SDT = re.compile(r"^(0|\+84)[35789]\d{8}$")                   # SĐT di động VN
MAU_MSSV = re.compile(r"^\d{8,10}$")                          # MSSV 8-10 chữ số
MAU_MA_TOA = re.compile(r"^[A-Z]\d{0,2}$")                     # A, A1, B12
MAU_MA_PHONG = re.compile(r"^([A-Z]\d{0,2})-(\d)(\d{2})$")           # A1-101: tòa-tầng+số
MAU_NGAY = re.compile(r"^(0[1-9]|[12]\d|3[01])/(0[1-9]|1[0-2])/(\d{4})$")
MAU_THANG = re.compile(r"^(0[1-9]|1[0-2])/(\d{4})$")                # MM/YYYY
MAU_TEN_DANG_NHAP = re.compile(r"^[A-Za-z0-9_]{4,20}$")
MAU_HO_TEN = re.compile(r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*$")           # chỉ chữ cái (có dấu), cách, ', -
MAU_LOP = re.compile(r"^[A-Za-z0-9]{4,15}$")                      # tên lớp, vd 22DTHA1


def bat_buoc(value, field_label: str) -> str:
    """Trường bắt buộc: không được rỗng. Trả về chuỗi đã strip."""
    text = "" if value is None else str(value).strip()
    if not text:
        raise LoiDuLieu(f"{field_label} không được để trống.", field_label)
    return text


def kiem_tra_mau(value, pattern: re.Pattern, field_label: str, hint: str) -> str:
    text = bat_buoc(value, field_label)
    if not pattern.match(text):
        raise LoiDuLieu(f"{field_label} không hợp lệ. {hint}", field_label)
    return text


def kiem_tra_email(value, required: bool = True) -> str:
    if not required and not str(value or "").strip():
        return ""
    return kiem_tra_mau(value, MAU_EMAIL, "Email", "Ví dụ: ten.sv@example.com")


def kiem_tra_sdt(value) -> str:
    text = kiem_tra_mau(value, MAU_SDT, "Số điện thoại", "Gồm 10 số bắt đầu bằng 03/05/07/08/09 (hoặc +84).")
    return text


def kiem_tra_mssv(value) -> str:
    return kiem_tra_mau(value, MAU_MSSV, "Mã số sinh viên", "Gồm 8 đến 10 chữ số.")


def kiem_tra_ma_toa(value) -> str:
    return kiem_tra_mau(value, MAU_MA_TOA, "Mã tòa nhà", "Gồm 1 chữ hoa và tối đa 2 số, ví dụ A, A1.")


def kiem_tra_ma_phong(value) -> str:
    return kiem_tra_mau(value, MAU_MA_PHONG, "Mã phòng", "Dạng <Tòa>-<Tầng><Số phòng 2 chữ số>, ví dụ A1-101.")


def kiem_tra_ten_dang_nhap(value) -> str:
    return kiem_tra_mau(value, MAU_TEN_DANG_NHAP, "Tên đăng nhập", "Gồm 4-20 ký tự: chữ, số hoặc dấu gạch dưới.")


def kiem_tra_ho_ten(value, label: str = "Họ tên") -> str:
    text = " ".join(bat_buoc(value, label).split())
    if not MAU_HO_TEN.match(text):
        raise LoiDuLieu(f"{label} chỉ được chứa chữ cái và khoảng trắng.", label)
    if len(text) < 2 or len(text) > 60:
        raise LoiDuLieu(f"{label} phải dài từ 2 đến 60 ký tự.", label)
    return text


def kiem_tra_lop(value) -> str:
    return kiem_tra_mau(value, MAU_LOP, "Lớp", "Gồm 4-15 chữ/số, ví dụ 22DTHA1.")


def kiem_tra_mat_khau(value) -> str:
    text = "" if value is None else str(value)
    if len(text) < cau_hinh.DO_DAI_MAT_KHAU_TOI_THIEU:
        raise LoiDuLieu(f"Mật khẩu phải có ít nhất {cau_hinh.DO_DAI_MAT_KHAU_TOI_THIEU} ký tự.", "Mật khẩu")
    if not re.search(r"[A-Za-z]", text) or not re.search(r"\d", text):
        raise LoiDuLieu("Mật khẩu phải gồm cả chữ và số.", "Mật khẩu")
    return text


# ---- Ngày tháng ----
def doc_ngay(value, label: str = "Ngày") -> date:
    """Chuyển chuỗi dd/mm/yyyy thành date (có kiểm tra ngày tồn tại, vd 31/02 là sai)."""
    text = bat_buoc(value, label)
    if not MAU_NGAY.match(text):
        raise LoiDuLieu(f"{label} phải có dạng dd/mm/yyyy (vd 05/09/2026).", label)
    try:
        return datetime.strptime(text, cau_hinh.DINH_DANG_NGAY).date()
    except ValueError:
        raise LoiDuLieu(f"{label} không tồn tại trong lịch.", label)


def doc_ngay_iso(value, label: str = "Ngày") -> date:
    """Chuyển chuỗi yyyy-mm-dd (dạng lưu trong JSON) thành date."""
    try:
        return datetime.strptime(str(value), cau_hinh.DINH_DANG_ISO).date()
    except ValueError:
        raise LoiDuLieu(f"{label} lưu trữ sai định dạng: {value!r}.", label)


def sang_iso(d: date) -> str:
    return d.strftime(cau_hinh.DINH_DANG_ISO)


def sang_hien_thi(iso_text) -> str:
    """yyyy-mm-dd -> dd/mm/yyyy (trả về chuỗi rỗng nếu không chuyển được)."""
    try:
        return datetime.strptime(str(iso_text), cau_hinh.DINH_DANG_ISO).strftime(cau_hinh.DINH_DANG_NGAY)
    except ValueError:
        return ""


def doc_thang(value) -> str:
    """Nhận 'MM/YYYY' hoặc 'YYYY-MM' và trả về 'YYYY-MM'."""
    text = bat_buoc(value, "Tháng")
    m = MAU_THANG.match(text)
    if m:
        return f"{m.group(2)}-{m.group(1)}"
    if re.match(r"^\d{4}-(0[1-9]|1[0-2])$", text):
        return text
    raise LoiDuLieu("Tháng phải có dạng MM/yyyy (vd 09/2026).", "Tháng")


def nhan_thang(ym: str) -> str:
    """'2026-09' -> '09/2026'."""
    try:
        y, m = ym.split("-")
        return f"{m}/{y}"
    except ValueError:
        return str(ym)


# ---- Số ----
def doc_so_nguyen(value, label: str, minimum: int = None, maximum: int = None) -> int:
    text = bat_buoc(value, label).replace(",", "").replace(".", "")
    try:
        number = int(text)
    except ValueError:
        raise LoiDuLieu(f"{label} phải là số nguyên.", label)
    if minimum is not None and number < minimum:
        raise LoiDuLieu(f"{label} phải >= {minimum}.", label)
    if maximum is not None and number > maximum:
        raise LoiDuLieu(f"{label} phải <= {maximum}.", label)
    return number


def doc_so_thuc(value, label: str, minimum: float = None) -> float:
    text = bat_buoc(value, label).replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        raise LoiDuLieu(f"{label} phải là số.", label)
    if minimum is not None and number < minimum:
        raise LoiDuLieu(f"{label} phải >= {minimum}.", label)
    return number


def doc_tien(value, label: str = "Số tiền") -> int:
    return doc_so_nguyen(value, label, minimum=0)


# ---- Hỗ trợ tìm kiếm ----
def chuan_hoa_chu(text) -> str:
    """Bỏ dấu tiếng Việt + chữ thường, để tìm kiếm 'nguyen' khớp 'Nguyễn'."""
    s = unicodedata.normalize("NFD", str(text).lower().replace("đ", "d"))
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
