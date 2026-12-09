"""Kiểm tra dữ liệu đầu vào (điều kiện + Regular Expression)."""
import math
import re
from datetime import date, datetime

import config


class ValidationError(Exception):
    """Dữ liệu nhập không hợp lệ; thông điệp hiển thị trực tiếp cho người dùng."""


PHONE_RE = re.compile(r"(0|\+84)(3|5|7|8|9)\d{8}")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
STUDENT_ID_RE = re.compile(r"\d{8,10}")
BUILDING_ID_RE = re.compile(r"[A-Z]{1,2}")
ROOM_ID_RE = re.compile(r"[A-Z]{1,2}\d{3}")
NAME_RE = re.compile(r"[^\W\d_]+( [^\W\d_]+)*")
MONTH_RE = re.compile(r"(0[1-9]|1[0-2])/\d{4}")
DATE_RE = re.compile(r"(0[1-9]|[12]\d|3[01])/(0[1-9]|1[0-2])/\d{4}")


def required(value, label):
    text = "" if value is None else str(value).strip()
    if not text:
        raise ValidationError(f"{label} không được để trống.")
    return text


def match(value, regex, label, hint):
    if not regex.fullmatch(value):
        raise ValidationError(f"{label} không hợp lệ ({hint}).")
    return value


def parse_int(value, label, minimum=None, maximum=None):
    text = required(value, label)
    try:
        number = int(text)
    except ValueError:
        raise ValidationError(f"{label} phải là số nguyên.") from None
    if minimum is not None and number < minimum:
        raise ValidationError(f"{label} phải >= {minimum}.")
    if maximum is not None and number > maximum:
        raise ValidationError(f"{label} phải <= {maximum}.")
    return number


def parse_float(value, label, minimum=None):
    text = required(value, label)
    try:
        number = float(text.replace(",", ""))
    except ValueError:
        raise ValidationError(f"{label} phải là số.") from None
    if not math.isfinite(number):
        raise ValidationError(f"{label} không hợp lệ.")
    if minimum is not None and number < minimum:
        raise ValidationError(f"{label} phải >= {minimum:g}.")
    return number


def parse_date(value, label="Ngày"):
    text = required(value, label)
    if not DATE_RE.fullmatch(text):
        raise ValidationError(f"{label} phải có dạng dd/mm/yyyy.")
    try:
        return datetime.strptime(text, config.DATE_FMT).date()
    except ValueError:
        raise ValidationError(f"{label} không tồn tại trong lịch (ví dụ 31/02).") from None


def format_date(d):
    return d.strftime(config.DATE_FMT)


def parse_month(value, label="Tháng"):
    text = required(value, label)
    match(text, MONTH_RE, label, "dạng MM/yyyy, ví dụ 03/2026")
    month, year = text.split("/")
    return int(year), int(month)


def validate_password(password):
    if password is None or len(password) < 6:
        raise ValidationError("Mật khẩu phải có ít nhất 6 ký tự.")
    if password != password.strip():
        raise ValidationError("Mật khẩu không được bắt đầu/kết thúc bằng khoảng trắng.")
    return password


def today():
    return date.today()
