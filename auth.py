"""Xác thực: chỉ có MỘT tài khoản quản trị viên duy nhất, không có đăng ký/đăng nhập người khác."""
import config
from models import Account
from validators import ValidationError, validate_password


class AuthError(Exception):
    """Lỗi đăng nhập / đổi mật khẩu."""


class AuthService:
    def __init__(self, service):
        self.service = service
        self.accounts = service.accounts

    def ensure_admin(self):
        """Đảm bảo chỉ tồn tại đúng một tài khoản quản trị viên."""
        stray = [k for k in self.accounts.keys() if k != config.ADMIN_USERNAME]
        if stray:
            self.accounts.remove_where(lambda a: a.username != config.ADMIN_USERNAME)
        if self.accounts.get(config.ADMIN_USERNAME) is None:
            self.accounts.add(Account.new(config.ADMIN_USERNAME, config.DEFAULT_ADMIN_PASSWORD))

    def login(self, username, password):
        username = (username or "").strip()
        account = self.accounts.get(username) if username == config.ADMIN_USERNAME else None
        if account is None or not account.verify(password or ""):
            raise AuthError("Sai tên đăng nhập hoặc mật khẩu.")
        self.service.log.write(username, "Đăng nhập")
        return account

    def change_password(self, old, new, confirm):
        account = self.accounts.get(config.ADMIN_USERNAME)
        if account is None or not account.verify(old or ""):
            raise AuthError("Mật khẩu hiện tại không đúng.")
        if new != confirm:
            raise AuthError("Mật khẩu mới và xác nhận không khớp.")
        if new == old:
            raise AuthError("Mật khẩu mới phải khác mật khẩu hiện tại.")
        try:
            validate_password(new)
            account.set_password(new)
        except ValidationError as exc:
            raise AuthError(str(exc)) from exc
        self.accounts.update(account.key, account)
        self.service.log.write(config.ADMIN_USERNAME, "Đổi mật khẩu")

    def reset_admin_password(self):
        """Đặt lại mật khẩu mặc định (dùng tham số dòng lệnh --reset-password)."""
        account = Account.new(config.ADMIN_USERNAME, config.DEFAULT_ADMIN_PASSWORD)
        if self.accounts.get(config.ADMIN_USERNAME) is None:
            self.accounts.add(account)
        else:
            self.accounts.update(config.ADMIN_USERNAME, account)
        self.service.log.write("system", "Đặt lại mật khẩu quản trị viên")
