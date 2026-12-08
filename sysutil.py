"""Tiện ích hệ thống: tham số dòng lệnh, thông tin môi trường, mã thoát (module sys)."""
import argparse
import platform
import sys

import config

EXIT_OK = 0
EXIT_NO_TK = 3
EXIT_STORAGE = 4


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="ktx", description="Ứng dụng quản lý ký túc xá")
    p.add_argument("--info", action="store_true", help="in thông tin môi trường rồi thoát")
    p.add_argument("--reset-password", action="store_true",
                   help="đặt lại mật khẩu quản trị viên về mặc định rồi thoát")
    p.add_argument("--reset-data", action="store_true", help="xóa dữ liệu và sinh lại dữ liệu mẫu")
    p.add_argument("--no-sample", action="store_true", help="không tự sinh dữ liệu mẫu lần đầu")
    p.add_argument("--seed", type=int, default=None, help="seed cho dữ liệu mẫu ngẫu nhiên")
    p.add_argument("--data-dir", default=None, help="thư mục dữ liệu khác")
    return p.parse_args(argv)


def describe_environment():
    return "\n".join([
        f"{config.APP_TITLE} v{config.APP_VERSION}",
        f"Python     : {sys.version.split()[0]} ({platform.python_implementation()})",
        f"Hệ điều hành: {platform.system()} {platform.release()} ({platform.machine()})",
        f"Nền tảng   : {sys.platform}",
        f"Thư mục dữ liệu: {config.DATA_DIR}",
        f"Đóng gói exe   : {'có' if getattr(sys, 'frozen', False) else 'không'}",
    ])


def fail(message, code=1):
    print(message, file=sys.stderr)
    sys.exit(code)
