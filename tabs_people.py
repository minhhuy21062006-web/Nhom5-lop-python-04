"""Tab Sinh viên và Vi phạm."""
from tkinter import messagebox

import config
from models import Student, Violation
from ui.crud_base import CrudTab, Field


class StudentTab(CrudTab):
    name = "sinh viên"
    repo_name = "students"
    columns = [("student_id", "MSSV", 95), ("name", "Họ tên", 150), ("gender", "Giới tính", 70),
               ("dob", "Ngày sinh", 90), ("phone", "SĐT", 95), ("email", "Email", 180),
               ("class_name", "Lớp", 90), ("hometown", "Quê quán", 110), ("room", "Phòng", 60)]
    search_columns = [("MSSV", "student_id"), ("Họ tên", "name"), ("Lớp", "class_name"),
                      ("SĐT", "phone"), ("Quê quán", "hometown"), ("Phòng", "room")]
    filter_label = "Chỗ ở"
    filter_values = ("Đang ở", "Chưa có phòng")
    filter_column = "room"

    def build_fields(self):
        return [Field("student_id", "MSSV", readonly_on_edit=True, width=16),
                Field("name", "Họ và tên"),
                Field("gender", "Giới tính", "radio", list(Student.GENDERS), default="Nam"),
                Field("dob", "Ngày sinh", "date", default="01/01/2004"),
                Field("phone", "Số điện thoại", width=16),
                Field("email", "Email"),
                Field("class_name", "Lớp", width=16),
                Field("hometown", "Quê quán", "combo", self.service.province_choices, width=24),
                Field("address", "Địa chỉ", "text")]

    def table_rows(self):
        return self.service.student_rows()

    def match_filter(self, row, value):
        return (row["room"] != "—") if value == "Đang ở" else (row["room"] == "—")

    def create(self, v):
        return self.service.add_student(v)

    def update(self, key, v):
        self.service.update_student(key, v)

    def remove(self, key):
        self.service.delete_student(key)

    def delete_warning(self, key):
        return "\nCác hợp đồng đã kết thúc và vi phạm của sinh viên này cũng sẽ bị xóa."


class ViolationTab(CrudTab):
    name = "vi phạm"
    repo_name = "violations"
    columns = [("violation_id", "Mã", 70), ("student_id", "MSSV", 95), ("student_name", "Sinh viên", 150),
               ("room", "Phòng", 60), ("date", "Ngày", 90), ("level", "Mức độ", 90),
               ("points", "Điểm trừ", 70), ("content", "Nội dung", 260)]
    search_columns = [("MSSV", "student_id"), ("Sinh viên", "student_name"),
                      ("Phòng", "room"), ("Nội dung", "content")]
    filter_label = "Mức độ"
    filter_values = Violation.LEVELS
    filter_column = "level"

    def build_fields(self):
        return [Field("violation_id", "Mã vi phạm", auto=True, width=14),
                Field("student_id", "Sinh viên", "combo", self.service.student_choices, width=28),
                Field("date", "Ngày vi phạm", "date"),
                Field("level", "Mức độ", "combo", list(Violation.LEVELS), default="Nhẹ", width=14),
                Field("points", "Điểm trừ (0-100)", default="5", width=8),
                Field("content", "Nội dung", "text")]

    def form_values(self, key):
        x = self.service.violations.get(key)
        if x is None:
            return None
        return {"violation_id": x.violation_id, "student_id": self.service.student_label(x.student_id),
                "date": x.date, "level": x.level, "points": x.points, "content": x.content}

    def table_rows(self):
        return self.service.violation_rows()

    def row_tag(self, row):
        return {"Nặng": "danger", "Trung bình": "warn"}.get(row["level"], "")

    def create(self, v):
        return self.service.add_violation(v)

    def update(self, key, v):
        self.service.update_violation(key, v)

    def remove(self, key):
        self.service.delete_violation(key)

    def extra_actions(self):
        return [("Xem cảnh báo", self.show_warnings)]

    def show_warnings(self):
        rows = [r for r in self.service.violation_summary() if r["warning"] == "Cảnh báo"]
        if not rows:
            messagebox.showinfo("Cảnh báo vi phạm", "Chưa có sinh viên nào vượt ngưỡng cảnh báo.", parent=self)
            return
        text = "\n".join(f"• {r['student_id']} - {r['name']}: {r['count']} lần, {r['points']} điểm trừ"
                         for r in rows)
        messagebox.showwarning(
            "Sinh viên cần nhắc nhở",
            f"(Ngưỡng: ≥{config.VIOLATION_WARN_COUNT} lần hoặc ≥{config.VIOLATION_WARN_POINTS} điểm)\n\n{text}",
            parent=self)
