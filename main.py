"""Điểm khởi chạy: python main.py"""
import sys

import config
import sysutil


def main(argv=None):
    args = sysutil.parse_args(argv)
    if args.data_dir:
        config.DATA_DIR = args.data_dir
    if args.info:
        print(sysutil.describe_environment())
        return sysutil.EXIT_OK

    from auth import AuthService
    from services import DormService
    from storage import StorageError
    import sample_data

    try:
        service = DormService(config.DATA_DIR)
        auth = AuthService(service)
        auth.ensure_admin()
        if args.reset_password:
            auth.reset_admin_password()
            print(f"Đã đặt lại mật khẩu '{config.ADMIN_USERNAME}' về mặc định.")
            return sysutil.EXIT_OK
        if args.reset_data or (service.is_empty() and not args.no_sample):
            sample_data.generate(service, seed=args.seed)
    except StorageError as exc:
        sysutil.fail(f"Lỗi dữ liệu: {exc}", sysutil.EXIT_STORAGE)

    try:
        import tkinter  # noqa: F401
    except ImportError:
        sysutil.fail("Máy chưa cài tkinter. Hãy cài Python bản đầy đủ (python.org).", sysutil.EXIT_NO_TK)

    from ui.app import App
    App(service, auth).run()
    return sysutil.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
