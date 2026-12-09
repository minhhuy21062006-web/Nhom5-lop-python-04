"""Kiểm thử logic nghiệp vụ (không cần giao diện): python -m unittest discover -s tests"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import api_client  # noqa: E402
import config  # noqa: E402
import reports  # noqa: E402
import sample_data  # noqa: E402
from auth import AuthError, AuthService  # noqa: E402
from services import DormService  # noqa: E402
from validators import ValidationError  # noqa: E402


def student(sid="2100000001", name="Nguyễn Văn An", phone="0912345678"):
    return {"student_id": sid, "name": name, "gender": "Nam", "dob": "01/01/2004",
            "phone": phone, "email": "an@example.com", "class_name": "X", "address": ""}


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.svc = DormService(self.tmp.name)
        self.svc.add_building({"building_id": "A", "name": "Tòa A", "floors": "3"})
        self.room = {"room_id": "A101", "building_id": "A", "floor": "1", "capacity": "2",
                     "room_type": "Thường", "base_price": "300000", "maintenance": False}
        self.svc.add_room(self.room)

    def tearDown(self):
        self.tmp.cleanup()

    def contract(self, sid, rid="A101"):
        return {"student_id": sid, "room_id": rid, "start_date": "01/01/2026",
                "end_date": "01/12/2030", "deposit": "500000", "status": "Hiệu lực"}

    def test_01_duplicate_building(self):
        with self.assertRaises(ValidationError):
            self.svc.add_building({"building_id": "A", "name": "X", "floors": "2"})

    def test_02_room_id_must_match_floor(self):
        bad = dict(self.room, room_id="A201")
        with self.assertRaises(ValidationError):
            self.svc.add_room(bad)

    def test_03_invalid_phone_and_name(self):
        with self.assertRaises(ValidationError):
            self.svc.add_student(student(phone="123"))
        with self.assertRaises(ValidationError):
            self.svc.add_student(student(sid="2100000002", name="An123"))

    def test_04_invalid_date_boundary(self):
        bad = student()
        bad["dob"] = "31/02/2004"
        with self.assertRaises(ValidationError):
            self.svc.add_student(bad)

    def test_05_room_capacity_limit(self):
        for i in (1, 2, 3):
            self.svc.add_student(student(f"210000000{i}"))
        self.svc.add_contract(self.contract("2100000001"))
        self.svc.add_contract(self.contract("2100000002"))
        with self.assertRaises(ValidationError):
            self.svc.add_contract(self.contract("2100000003"))

    def test_06_student_single_active_contract(self):
        self.svc.add_student(student())
        self.svc.add_contract(self.contract("2100000001"))
        with self.assertRaises(ValidationError):
            self.svc.add_contract(self.contract("2100000001"))

    def test_07_cannot_delete_building_with_rooms(self):
        with self.assertRaises(ValidationError):
            self.svc.delete_building("A")

    def test_08_cannot_delete_student_in_room(self):
        self.svc.add_student(student())
        self.svc.add_contract(self.contract("2100000001"))
        with self.assertRaises(ValidationError):
            self.svc.delete_student("2100000001")
        self.svc.end_contract("HD0001")
        self.svc.delete_student("2100000001")
        self.assertEqual(len(self.svc.students), 0)

    def test_09_invoice_rules_and_total(self):
        self.svc.add_student(student())
        self.svc.add_contract(self.contract("2100000001"))
        v = {"room_id": "A101 (1/2)", "month": "03/2026", "elec_old": "100", "elec_new": "150",
             "water_old": "10", "water_new": "14", "elec_price": "3500", "water_price": "15000",
             "paid_amount": "0"}
        key = self.svc.add_invoice(v)
        inv = self.svc.invoices.get(key)
        self.assertEqual(inv.total, 300000 + 50 * 3500 + 4 * 15000)
        with self.assertRaises(ValidationError):
            self.svc.add_invoice(v)  # trùng phòng + tháng
        with self.assertRaises(ValidationError):
            self.svc.add_invoice(dict(v, month="04/2026", elec_new="50"))  # chỉ số mới < cũ
        self.svc.pay_invoice(key)
        self.assertTrue(self.svc.invoices.get(key).is_paid)

    def test_10_persistence_and_corrupt_file(self):
        self.svc.add_student(student())
        path = os.path.join(self.tmp.name, "students.json")
        again = DormService(self.tmp.name)
        self.assertEqual(len(again.students), 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write("{khong phai json")
        self.assertEqual(len(DormService(self.tmp.name).students), 0)  # không văng lỗi
        open(path, "w").close()
        self.assertEqual(len(DormService(self.tmp.name).students), 0)  # file rỗng

    def test_11_single_admin_auth(self):
        auth = AuthService(self.svc)
        auth.ensure_admin()
        self.assertEqual(len(self.svc.accounts), 1)
        auth.login(config.ADMIN_USERNAME, config.DEFAULT_ADMIN_PASSWORD)
        with self.assertRaises(AuthError):
            auth.login("sinhvien", "123456")
        with self.assertRaises(AuthError):
            auth.login(config.ADMIN_USERNAME, "sai")
        auth.change_password(config.DEFAULT_ADMIN_PASSWORD, "Moi@1234", "Moi@1234")
        auth.login(config.ADMIN_USERNAME, "Moi@1234")

    def test_12_backup_restore(self):
        self.svc.add_student(student())
        name = self.svc.backup.create()
        self.svc.students.clear()
        self.svc.backup.restore(name)
        self.svc.reload_all()
        self.assertEqual(len(self.svc.students), 1)

    def test_13_sample_data_and_reports(self):
        counts = sample_data.generate(self.svc, students=30, seed=7)
        self.assertEqual(counts["students"], 30)
        self.svc.reload_all()
        for kind in reports.KINDS:
            for fmt in reports.FORMATS:
                path = os.path.join(self.tmp.name, f"out_{fmt}")
                self.assertGreaterEqual(reports.export(self.svc, kind, fmt, path), 0)
        self.assertIn("BÁO CÁO TỔNG HỢP", reports.summary_text(self.svc))
        self.assertGreaterEqual(self.svc.summary()["beds"], 1)

    def test_14_api_cleaning(self):
        good = '[{"name":"Thành phố Hà Nội","code":1},{"name":"Tỉnh Long An"},{"name":"Tỉnh Long An"},{"code":9},{"name":"  "}]'
        data = api_client.clean_provinces(good)
        self.assertEqual(data["provinces"], ["Hà Nội", "Long An"])
        for bad in ("khong phai json", '{"x":1}', "[]", '[{"code":1}]'):
            with self.assertRaises(api_client.ApiError):
                api_client.clean_provinces(bad)

    def test_15_provinces_fallback_and_save(self):
        self.assertEqual(self.svc.province_choices(), config.DEFAULT_PROVINCES)
        self.svc.save_provinces(api_client.clean_provinces('[{"name":"Tỉnh Tây Ninh"}]'))
        self.assertEqual(self.svc.province_choices(), ["Tây Ninh"])
        s = student()
        s["hometown"] = "Tây Ninh"
        self.svc.add_student(s)
        self.assertEqual(self.svc.students.get("2100000001").hometown, "Tây Ninh")

    def test_16_students_by_hometown(self):
        a, b, c = student("2100000001"), student("2100000002"), student("2100000003")
        a["hometown"] = b["hometown"] = "Long An"
        for s in (a, b, c):
            self.svc.add_student(s)
        rows = self.svc.students_by_hometown()
        self.assertEqual((rows[0]["hometown"], rows[0]["count"]), ("Long An", 2))
        self.assertEqual(rows[1]["hometown"], "Chưa nhập")
        self.assertAlmostEqual(sum(r["percent"] for r in rows), 100, delta=0.2)

    def test_17_invoices_newest_month_first(self):
        base = {"room_id": "A101", "elec_price": "3500", "water_price": "15000", "paid_amount": "0",
                "water_old": "0", "water_new": "0", "elec_old": "0", "elec_new": "10"}
        for month in ("12/2025", "01/2026", "11/2025"):
            self.svc.add_invoice(dict(base, month=month))
        months = [r["month"] for r in self.svc.invoice_rows()]
        self.assertEqual(months, ["01/2026", "12/2025", "11/2025"])


if __name__ == "__main__":
    unittest.main()
