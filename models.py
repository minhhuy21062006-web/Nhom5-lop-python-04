"""Các lớp dữ liệu (model) của hệ thống quản lý ký túc xá."""
import hashlib
import hmac
import os
from abc import ABC, abstractmethod
from datetime import date, datetime

import config
import validators as V
from validators import ValidationError


class Entity(ABC):
    """Lớp cơ sở trừu tượng cho mọi đối tượng lưu trong file JSON."""

    @property
    @abstractmethod
    def key(self):
        """Khóa chính của đối tượng."""

    @abstractmethod
    def to_dict(self):
        """Chuyển đối tượng thành dict để ghi JSON."""

    @classmethod
    @abstractmethod
    def from_dict(cls, data):
        """Dựng đối tượng từ dict đọc từ JSON."""


class Building(Entity):
    def __init__(self, building_id, name, floors, address=""):
        self.building_id = building_id
        self.name = name
        self.floors = floors
        self.address = address

    @property
    def building_id(self):
        return self._building_id

    @building_id.setter
    def building_id(self, value):
        text = V.required(value, "Mã tòa nhà").upper()
        self._building_id = V.match(text, V.BUILDING_ID_RE, "Mã tòa nhà", "1-2 chữ cái in hoa, ví dụ A")

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = V.required(value, "Tên tòa nhà")

    @property
    def floors(self):
        return self._floors

    @floors.setter
    def floors(self, value):
        self._floors = V.parse_int(value, "Số tầng", 1, 9)

    @property
    def key(self):
        return self._building_id

    def to_dict(self):
        return {"building_id": self.building_id, "name": self.name,
                "floors": self.floors, "address": self.address}

    @classmethod
    def from_dict(cls, data):
        return cls(**data)


class Room(Entity, ABC):
    """Phòng ở (lớp trừu tượng). Các loại phòng ghi đè price_per_bed() - đa hình."""

    TYPE = ""

    def __init__(self, room_id, building_id, floor, capacity, base_price,
                 maintenance=False, note=""):
        self.room_id = room_id
        self.building_id = V.required(building_id, "Tòa nhà")
        self.floor = V.parse_int(floor, "Tầng", 1, 9)
        self.capacity = capacity
        self.base_price = base_price
        self.maintenance = bool(maintenance)
        self.note = str(note or "").strip()

    @property
    def room_id(self):
        return self._room_id

    @room_id.setter
    def room_id(self, value):
        text = V.required(value, "Mã phòng").upper()
        self._room_id = V.match(text, V.ROOM_ID_RE, "Mã phòng", "ví dụ A101: mã tòa + số tầng + số phòng")

    @property
    def capacity(self):
        return self._capacity

    @capacity.setter
    def capacity(self, value):
        self._capacity = V.parse_int(value, "Sức chứa", 1, config.MAX_CAPACITY)

    @property
    def base_price(self):
        return self._base_price

    @base_price.setter
    def base_price(self, value):
        self._base_price = V.parse_float(value, "Giá giường cơ bản", 0)

    @property
    def key(self):
        return self._room_id

    @abstractmethod
    def price_per_bed(self):
        """Tiền phòng mỗi giường mỗi tháng."""

    def to_dict(self):
        return {"room_id": self.room_id, "building_id": self.building_id,
                "floor": self.floor, "capacity": self.capacity,
                "base_price": self.base_price, "maintenance": self.maintenance,
                "note": self.note, "room_type": self.TYPE}

    @staticmethod
    def create(room_type, *args, **kwargs):
        cls = ROOM_CLASSES.get(room_type)
        if cls is None:
            raise ValidationError(f"Loại phòng '{room_type}' không hợp lệ.")
        return cls(*args, **kwargs)

    @staticmethod
    def from_dict(data):
        data = dict(data)
        room_type = data.pop("room_type", "Thường")
        return Room.create(room_type, **data)


class StandardRoom(Room):
    TYPE = "Thường"

    def price_per_bed(self):
        return float(self.base_price)


class ServiceRoom(Room):
    TYPE = "Dịch vụ"

    def price_per_bed(self):
        return float(round(self.base_price * 1.25, -3))


class VipRoom(Room):
    TYPE = "VIP"

    def price_per_bed(self):
        return float(round(self.base_price * 1.6 + 50000, -3))


ROOM_CLASSES = {c.TYPE: c for c in (StandardRoom, ServiceRoom, VipRoom)}


class Student(Entity):
    GENDERS = ("Nam", "Nữ")

    def __init__(self, student_id, name, gender, dob, phone, email="",
                 class_name="", address="", hometown=""):
        self.student_id = student_id
        self.name = name
        self.gender = gender
        self.dob = dob
        self.phone = phone
        self.email = email
        self.class_name = str(class_name or "").strip()
        self.address = str(address or "").strip()
        self.hometown = str(hometown or "").strip()

    @property
    def student_id(self):
        return self._student_id

    @student_id.setter
    def student_id(self, value):
        text = V.required(value, "MSSV")
        self._student_id = V.match(text, V.STUDENT_ID_RE, "MSSV", "gồm 8-10 chữ số")

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        text = " ".join(V.required(value, "Họ tên").split())
        self._name = V.match(text, V.NAME_RE, "Họ tên", "chỉ gồm chữ cái và khoảng trắng")

    @property
    def gender(self):
        return self._gender

    @gender.setter
    def gender(self, value):
        if value not in self.GENDERS:
            raise ValidationError("Giới tính phải là Nam hoặc Nữ.")
        self._gender = value

    @property
    def dob(self):
        return self._dob

    @dob.setter
    def dob(self, value):
        born = V.parse_date(value, "Ngày sinh")
        age = date.today().year - born.year
        if born >= date.today() or age < 15 or age > 60:
            raise ValidationError("Ngày sinh không hợp lệ (tuổi phải từ 15 đến 60).")
        self._dob = V.format_date(born)

    @property
    def phone(self):
        return self._phone

    @phone.setter
    def phone(self, value):
        text = V.required(value, "Số điện thoại").replace(" ", "")
        self._phone = V.match(text, V.PHONE_RE, "Số điện thoại", "ví dụ 0912345678")

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        text = str(value or "").strip()
        if text:
            V.match(text, V.EMAIL_RE, "Email", "ví dụ ten@example.com")
        self._email = text

    @property
    def key(self):
        return self._student_id

    def to_dict(self):
        return {"student_id": self.student_id, "name": self.name, "gender": self.gender,
                "dob": self.dob, "phone": self.phone, "email": self.email,
                "class_name": self.class_name, "address": self.address,
                "hometown": self.hometown}

    @classmethod
    def from_dict(cls, data):
        return cls(**data)


class Contract(Entity):
    STATUSES = ("Hiệu lực", "Đã kết thúc")

    def __init__(self, contract_id, student_id, room_id, start_date, end_date,
                 deposit=0, status="Hiệu lực"):
        self.contract_id = V.required(contract_id, "Mã hợp đồng")
        self.student_id = V.required(student_id, "Sinh viên")
        self.room_id = V.required(room_id, "Phòng")
        start = V.parse_date(start_date, "Ngày bắt đầu")
        end = V.parse_date(end_date, "Ngày kết thúc")
        if end <= start:
            raise ValidationError("Ngày kết thúc phải sau ngày bắt đầu.")
        self.start_date = V.format_date(start)
        self.end_date = V.format_date(end)
        self.deposit = V.parse_float(deposit, "Tiền cọc", 0)
        if status not in self.STATUSES:
            raise ValidationError("Trạng thái hợp đồng không hợp lệ.")
        self.status = status

    @property
    def key(self):
        return self.contract_id

    @property
    def start(self):
        return datetime.strptime(self.start_date, config.DATE_FMT).date()

    @property
    def end(self):
        return datetime.strptime(self.end_date, config.DATE_FMT).date()

    @property
    def is_active(self):
        return self.status == "Hiệu lực"

    def days_left(self, today=None):
        return (self.end - (today or date.today())).days

    def to_dict(self):
        return {"contract_id": self.contract_id, "student_id": self.student_id,
                "room_id": self.room_id, "start_date": self.start_date,
                "end_date": self.end_date, "deposit": self.deposit, "status": self.status}

    @classmethod
    def from_dict(cls, data):
        return cls(**data)


class Invoice(Entity):
    """Hóa đơn tiền phòng + điện nước theo tháng của một phòng."""

    def __init__(self, invoice_id, room_id, month, elec_old, elec_new, water_old,
                 water_new, elec_price, water_price, rent=0, paid_amount=0):
        self.invoice_id = V.required(invoice_id, "Mã hóa đơn")
        self.room_id = V.required(room_id, "Phòng")
        year, mon = V.parse_month(month)
        self.month = f"{mon:02d}/{year}"
        self.elec_old = V.parse_float(elec_old, "Chỉ số điện cũ", 0)
        self.elec_new = V.parse_float(elec_new, "Chỉ số điện mới", 0)
        self.water_old = V.parse_float(water_old, "Chỉ số nước cũ", 0)
        self.water_new = V.parse_float(water_new, "Chỉ số nước mới", 0)
        if self.elec_new < self.elec_old:
            raise ValidationError("Chỉ số điện mới không được nhỏ hơn chỉ số cũ.")
        if self.water_new < self.water_old:
            raise ValidationError("Chỉ số nước mới không được nhỏ hơn chỉ số cũ.")
        self.elec_price = V.parse_float(elec_price, "Đơn giá điện", 0)
        self.water_price = V.parse_float(water_price, "Đơn giá nước", 0)
        self.rent = V.parse_float(rent, "Tiền phòng", 0)
        self.paid_amount = V.parse_float(paid_amount, "Số tiền đã thu", 0)
        if self.paid_amount > self.total + 0.5:
            raise ValidationError("Số tiền đã thu không được vượt quá tổng hóa đơn.")

    @property
    def key(self):
        return self.invoice_id

    @property
    def period(self):
        month, year = self.month.split("/")
        return int(year), int(month)

    @property
    def elec_used(self):
        return self.elec_new - self.elec_old

    @property
    def water_used(self):
        return self.water_new - self.water_old

    @property
    def total(self):
        return self.rent + self.elec_used * self.elec_price + self.water_used * self.water_price

    @property
    def debt(self):
        return max(0.0, self.total - self.paid_amount)

    @property
    def is_paid(self):
        return self.debt < 0.5

    def to_dict(self):
        return {"invoice_id": self.invoice_id, "room_id": self.room_id, "month": self.month,
                "elec_old": self.elec_old, "elec_new": self.elec_new,
                "water_old": self.water_old, "water_new": self.water_new,
                "elec_price": self.elec_price, "water_price": self.water_price,
                "rent": self.rent, "paid_amount": self.paid_amount}

    @classmethod
    def from_dict(cls, data):
        return cls(**data)


class Violation(Entity):
    LEVELS = ("Nhẹ", "Trung bình", "Nặng")

    def __init__(self, violation_id, student_id, date_str, level, content, points):
        self.violation_id = V.required(violation_id, "Mã vi phạm")
        self.student_id = V.required(student_id, "Sinh viên")
        self.date = V.format_date(V.parse_date(date_str, "Ngày vi phạm"))
        if level not in self.LEVELS:
            raise ValidationError("Mức độ vi phạm không hợp lệ.")
        self.level = level
        self.content = V.required(content, "Nội dung vi phạm")
        self.points = V.parse_int(points, "Điểm trừ", 0, 100)

    @property
    def key(self):
        return self.violation_id

    def to_dict(self):
        return {"violation_id": self.violation_id, "student_id": self.student_id,
                "date_str": self.date, "level": self.level,
                "content": self.content, "points": self.points}

    @classmethod
    def from_dict(cls, data):
        return cls(**data)


class Account(Entity):
    """Tài khoản quản trị viên duy nhất. Mật khẩu được băm PBKDF2 + salt."""

    ITERATIONS = 120_000

    def __init__(self, username, salt, password_hash, created=""):
        self.username = V.required(username, "Tên đăng nhập")
        self._salt = salt
        self._hash = password_hash
        self.created = created or datetime.now().strftime("%d/%m/%Y %H:%M")

    @classmethod
    def new(cls, username, password):
        acc = cls(username, "", "")
        acc.set_password(password)
        return acc

    @staticmethod
    def _digest(password, salt_hex):
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                   bytes.fromhex(salt_hex), Account.ITERATIONS).hex()

    def set_password(self, password):
        V.validate_password(password)
        self._salt = os.urandom(16).hex()
        self._hash = self._digest(password, self._salt)

    def verify(self, password):
        try:
            return hmac.compare_digest(self._digest(password, self._salt), self._hash)
        except ValueError:
            return False

    @property
    def key(self):
        return self.username

    def to_dict(self):
        return {"username": self.username, "salt": self._salt,
                "password_hash": self._hash, "created": self.created}

    @classmethod
    def from_dict(cls, data):
        return cls(**data)
