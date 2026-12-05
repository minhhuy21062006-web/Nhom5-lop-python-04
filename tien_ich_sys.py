"""tien_ich_sys.py - Tiện ích dùng module sys: thông tin môi trường, tham số dòng lệnh, mã thoát."""
import argparse
import platform
import sys

import cau_hinh

MA_THOAT_OK, MA_THOAT_LOI_MOI_TRUONG, MA_THOAT_LOI_DU_LIEU = 0, 2, 3
PYTHON_TOI_THIEU = (3, 9)


def kiem_tra_python() -> None:
    if sys.version_info < PYTHON_TOI_THIEU:
        print(f"Cần Python {PYTHON_TOI_THIEU[0]}.{PYTHON_TOI_THIEU[1]}+, đang dùng {platform.python_version()}.", file=sys.stderr)
        sys.exit(MA_THOAT_LOI_MOI_TRUONG)


def thong_tin_he_thong() -> str:
    return "\n".join([
        f"{cau_hinh.TEN_UNG_DUNG} v{cau_hinh.PHIEN_BAN}",
        f"Python     : {sys.version.split()[0]} ({platform.python_implementation()})",
        f"Hệ điều hành: {platform.system()} {platform.release()}",
        f"Đã đóng gói: {'có' if getattr(sys, 'frozen', False) else 'không'}",
        f"Thư mục dữ liệu: {cau_hinh.THU_MUC_DU_LIEU}",
    ])


def doc_tham_so(argv=None):
    p = argparse.ArgumentParser(description=cau_hinh.TEN_UNG_DUNG)
    p.add_argument("--version", action="store_true", help="in phiên bản rồi thoát")
    p.add_argument("--info", action="store_true", help="in thông tin môi trường rồi thoát")
    p.add_argument("--reset-sample", action="store_true", help="xóa dữ liệu và sinh lại dữ liệu mẫu (có sao lưu)")
    p.add_argument("--seed", type=int, default=2026, help="seed cho dữ liệu mẫu ngẫu nhiên")
    p.add_argument("--data-dir", default=None, help="thư mục dữ liệu khác")
    # parse_known_args: bỏ qua các tham số lạ (ví dụ do Spyder/IPython truyền vào) thay vì báo lỗi
    tham_so, _ = p.parse_known_args(sys.argv[1:] if argv is None else argv)
    return tham_so
