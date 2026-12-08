"""Lớp nghiệp vụ trung tâm: quy tắc ràng buộc, CRUD, tìm kiếm và thống kê."""
import os
import re
from collections import defaultdict
from datetime import date, timedelta

import config
import validators as V
from models import (Account, Building, Contract, Invoice, Room, ROOM_CLASSES,
                    Student, Violation)
from storage import ActivityLog, BackupManager, JsonStore, Repository
from validators import ValidationError


class DormService:
    ROOM_TYPES = tuple(ROOM_CLASSES.keys())
    ROOM_STATUSES = ("Trống", "Còn chỗ", "Đầy", "Bảo trì")

    def __init__(self, data_dir=None):
        self.data_dir = data_dir or config.DATA_DIR

        def mk(name, default=list):
            return JsonStore(os.path.join(self.data_dir, name + ".json"), default)

        self.buildings = Repository(mk("buildings"), Building.from_dict, "Tòa nhà")
        self.rooms = Repository(mk("rooms"), Room.from_dict, "Phòng")
        self.students = Repository(mk("students"), Student.from_dict, "Sinh viên")
        self.contracts = Repository(mk("contracts"), Contract.from_dict, "Hợp đồng")
        self.invoices = Repository(mk("invoices"), Invoice.from_dict, "Hóa đơn")
        self.violations = Repository(mk("violations"), Violation.from_dict, "Vi phạm")
        self.accounts = Repository(mk("accounts"), Account.from_dict, "Tài khoản")
        self.provinces_store = mk("provinces", dict)
        self.backup = BackupManager(self.data_dir, os.path.join(self.data_dir, "backups"))
        self.log = ActivityLog(os.path.join(self.data_dir, "activity.log"))

    # ------------------------------------------------------------------ tiện ích
    @staticmethod
    def first_token(value):
        parts = str(value or "").strip().split()
        if not parts:
            raise ValidationError("Chưa chọn giá trị trong danh sách.")
        return parts[0]

    @staticmethod
    def _next_id(repo, prefix, width=4):
        nums = []
        for k in repo.keys():
            m = re.fullmatch(prefix + r"(\d+)", k)
            if m:
                nums.append(int(m.group(1)))
        return f"{prefix}{(max(nums) + 1 if nums else 1):0{width}d}"

    def reload_all(self):
        for repo in (self.buildings, self.rooms, self.students, self.contracts,
                     self.invoices, self.violations, self.accounts):
            repo.reload()

    def is_empty(self):
        return len(self.buildings) == 0 and len(self.students) == 0

    def clear_data(self):
        """Xóa toàn bộ dữ liệu nghiệp vụ (giữ tài khoản quản trị)."""
        for repo in (self.violations, self.invoices, self.contracts, self.students,
                     self.rooms, self.buildings):
            repo.clear()

    # --------------------------------------------------------------- chỗ ở
    def _occupancy_map(self):
        occ = defaultdict(int)
        for c in self.contracts.all():
            if c.is_active:
                occ[c.room_id] += 1
        return occ

    def occupant_ids(self, room_id):
        return [c.student_id for c in self.contracts.all()
                if c.is_active and c.room_id == room_id]

    def active_contract_of(self, student_id):
        for c in self.contracts.all():
            if c.is_active and c.student_id == student_id:
                return c
        return None

    def room_status(self, room, occupied):
        if room.maintenance:
            return "Bảo trì"
        if occupied == 0:
            return "Trống"
        if occupied >= room.capacity:
            return "Đầy"
        return "Còn chỗ"

    def student_label(self, student_id):
        s = self.students.get(student_id)
        return f"{student_id} - {s.name}" if s else student_id

    def room_label(self, room_id):
        r = self.rooms.get(room_id)
        if r is None:
            return room_id
        return f"{room_id} ({self._occupancy_map().get(room_id, 0)}/{r.capacity})"

    def student_choices(self):
        return [self.student_label(s.student_id) for s in self.students.all()]

    def room_choices(self):
        occ = self._occupancy_map()
        return [f"{r.room_id} ({occ.get(r.room_id, 0)}/{r.capacity})" for r in self.rooms.all()]

    # --------------------------------------------------------------- tòa nhà
    def _build_building(self, v):
        return Building(v.get("building_id"), v.get("name"), v.get("floors"), v.get("address", ""))

    def add_building(self, v):
        return self.buildings.add(self._build_building(v))

    def update_building(self, key, v):
        new = self._build_building(v)
        top = max([r.floor for r in self.rooms.all() if r.building_id == key] or [0])
        if new.floors < top:
            raise ValidationError(f"Tòa đang có phòng ở tầng {top}, không thể giảm số tầng xuống {new.floors}.")
        self.buildings.update(key, new)

    def delete_building(self, key):
        count = sum(1 for r in self.rooms.all() if r.building_id == key)
        if count:
            raise ValidationError(f"Tòa nhà còn {count} phòng. Hãy xóa hoặc chuyển các phòng trước.")
        self.buildings.remove(key)

    # ------------------------------------------------------------------ phòng
    def _build_room(self, v):
        building_id = str(v.get("building_id", "")).strip().upper()
        building = self.buildings.get(building_id)
        if building is None:
            raise ValidationError("Hãy chọn tòa nhà hợp lệ (cần tạo tòa nhà trước).")
        floor = V.parse_int(v.get("floor"), "Tầng", 1, building.floors)
        room = Room.create(v.get("room_type"), v.get("room_id"), building_id, floor,
                           v.get("capacity"), v.get("base_price"),
                           bool(v.get("maintenance")), v.get("note", ""))
        if not room.room_id.startswith(building_id):
            raise ValidationError(f"Mã phòng phải bắt đầu bằng mã tòa '{building_id}'.")
        digits = room.room_id[len(building_id):]
        if digits[0] != str(floor):
            raise ValidationError(f"Số đầu của mã phòng ({digits[0]}) phải trùng số tầng ({floor}).")
        return room

    def add_room(self, v):
        return self.rooms.add(self._build_room(v))

    def update_room(self, key, v):
        new = self._build_room(v)
        occupied = len(self.occupant_ids(key))
        if new.capacity < occupied:
            raise ValidationError(f"Phòng đang có {occupied} sinh viên, sức chứa không được nhỏ hơn.")
        if new.maintenance and occupied:
            raise ValidationError("Phòng còn sinh viên đang ở, không thể chuyển sang bảo trì.")
        self.rooms.update(key, new)

    def delete_room(self, key):
        if any(c.room_id == key for c in self.contracts.all()):
            raise ValidationError("Phòng đã có hợp đồng (đang hoặc đã ở). Không thể xóa.")
        if any(i.room_id == key for i in self.invoices.all()):
            raise ValidationError("Phòng đã có hóa đơn. Không thể xóa.")
        self.rooms.remove(key)

    # ------------------------------------------------------------- sinh viên
    def _build_student(self, v):
        return Student(v.get("student_id"), v.get("name"), v.get("gender"), v.get("dob"),
                       v.get("phone"), v.get("email", ""), v.get("class_name", ""),
                       v.get("address", ""), v.get("hometown", ""))

    def add_student(self, v):
        return self.students.add(self._build_student(v))

    def update_student(self, key, v):
        self.students.update(key, self._build_student(v))

    def delete_student(self, key):
        active = self.active_contract_of(key)
        if active:
            raise ValidationError(f"Sinh viên đang ở phòng {active.room_id}. Hãy kết thúc hợp đồng trước khi xóa.")
        self.contracts.remove_where(lambda c: c.student_id == key)
        self.violations.remove_where(lambda x: x.student_id == key)
        self.students.remove(key)

    # --------------------------------------------------------------- hợp đồng
    def _build_contract(self, v, contract_id):
        sid = self.first_token(v.get("student_id"))
        rid = self.first_token(v.get("room_id"))
        if self.students.get(sid) is None:
            raise ValidationError("Sinh viên không tồn tại.")
        if self.rooms.get(rid) is None:
            raise ValidationError("Phòng không tồn tại.")
        return Contract(contract_id, sid, rid, v.get("start_date"), v.get("end_date"),
                        v.get("deposit", 0), v.get("status") or "Hiệu lực")

    def _check_contract(self, c, ignore_key=None):
        if not c.is_active:
            return
        room = self.rooms.get(c.room_id)
        if room.maintenance:
            raise ValidationError(f"Phòng {room.room_id} đang bảo trì, không thể xếp sinh viên vào.")
        occupied = 0
        for o in self.contracts.all():
            if o.key == ignore_key or not o.is_active:
                continue
            if o.student_id == c.student_id:
                raise ValidationError(f"Sinh viên đã có hợp đồng hiệu lực ở phòng {o.room_id}.")
            if o.room_id == c.room_id:
                occupied += 1
        if occupied >= room.capacity:
            raise ValidationError(f"Phòng {room.room_id} đã đủ {room.capacity}/{room.capacity} chỗ.")

    def add_contract(self, v):
        c = self._build_contract(v, self._next_id(self.contracts, "HD"))
        self._check_contract(c)
        return self.contracts.add(c)

    def update_contract(self, key, v):
        c = self._build_contract(v, key)
        self._check_contract(c, ignore_key=key)
        self.contracts.update(key, c)

    def end_contract(self, key):
        c = self.contracts.get(key)
        if c is None:
            raise ValidationError("Không tìm thấy hợp đồng.")
        if not c.is_active:
            raise ValidationError("Hợp đồng này đã kết thúc.")
        c.status = "Đã kết thúc"
        today = date.today()
        if c.start < today < c.end:
            c.end_date = V.format_date(today)
        self.contracts.update(key, c)

    def extend_contract(self, key, days=180):
        c = self.contracts.get(key)
        if c is None:
            raise ValidationError("Không tìm thấy hợp đồng.")
        if not c.is_active:
            raise ValidationError("Chỉ gia hạn được hợp đồng đang hiệu lực.")
        c.end_date = V.format_date(c.end + timedelta(days=days))
        self.contracts.update(key, c)

    def delete_contract(self, key):
        self.contracts.remove(key)

    def contract_state(self, c):
        if not c.is_active:
            return "Đã kết thúc"
        left = c.days_left()
        if left < 0:
            return "Quá hạn"
        if left <= config.CONTRACT_WARN_DAYS:
            return "Sắp hết hạn"
        return "Hiệu lực"

    # --------------------------------------------------------------- hóa đơn
    def last_readings(self, room_id):
        items = [i for i in self.invoices.all() if i.room_id == room_id]
        if not items:
            return 0, 0
        last = max(items, key=lambda i: i.period)
        return last.elec_new, last.water_new

    def _build_invoice(self, v, invoice_id, rent=None):
        rid = self.first_token(v.get("room_id"))
        room = self.rooms.get(rid)
        if room is None:
            raise ValidationError("Phòng không tồn tại.")
        if rent is None:
            rent = room.price_per_bed() * len(self.occupant_ids(rid))
        return Invoice(invoice_id, rid, v.get("month"), v.get("elec_old"), v.get("elec_new"),
                       v.get("water_old"), v.get("water_new"), v.get("elec_price"),
                       v.get("water_price"), rent, v.get("paid_amount") or 0)

    def add_invoice(self, v):
        inv = self._build_invoice(v, self._next_id(self.invoices, "PT"))
        for o in self.invoices.all():
            if o.room_id == inv.room_id and o.month == inv.month:
                raise ValidationError(f"Phòng {inv.room_id} đã có hóa đơn tháng {inv.month} ({o.invoice_id}).")
        return self.invoices.add(inv)

    def update_invoice(self, key, v):
        old = self.invoices.get(key)
        if old is None:
            raise ValidationError("Không tìm thấy hóa đơn.")
        v = dict(v)
        v["room_id"], v["month"] = old.room_id, old.month
        self.invoices.update(key, self._build_invoice(v, key, rent=old.rent))

    def pay_invoice(self, key):
        inv = self.invoices.get(key)
        if inv is None:
            raise ValidationError("Không tìm thấy hóa đơn.")
        if inv.is_paid:
            raise ValidationError("Hóa đơn này đã thanh toán đủ.")
        inv.paid_amount = inv.total
        self.invoices.update(key, inv)

    def delete_invoice(self, key):
        self.invoices.remove(key)

    # --------------------------------------------------------------- vi phạm
    def _build_violation(self, v, violation_id):
        sid = self.first_token(v.get("student_id"))
        if self.students.get(sid) is None:
            raise ValidationError("Sinh viên không tồn tại.")
        return Violation(violation_id, sid, v.get("date"), v.get("level"),
                         v.get("content"), v.get("points"))

    def add_violation(self, v):
        return self.violations.add(self._build_violation(v, self._next_id(self.violations, "VP")))

    def update_violation(self, key, v):
        self.violations.update(key, self._build_violation(v, key))

    def delete_violation(self, key):
        self.violations.remove(key)

    # ----------------------------------------------------- dữ liệu cho bảng
    def building_rows(self):
        occ = self._occupancy_map()
        rows = []
        for b in self.buildings.all():
            rooms = [r for r in self.rooms.all() if r.building_id == b.building_id]
            rows.append({"_key": b.key, "building_id": b.building_id, "name": b.name,
                         "floors": b.floors, "address": b.address, "rooms": len(rooms),
                         "beds": sum(r.capacity for r in rooms),
                         "occupied": sum(occ.get(r.room_id, 0) for r in rooms)})
        return rows

    def room_rows(self):
        occ = self._occupancy_map()
        rows = []
        for r in self.rooms.all():
            o = occ.get(r.room_id, 0)
            rows.append({"_key": r.key, "room_id": r.room_id, "building_id": r.building_id,
                         "floor": r.floor, "room_type": r.TYPE, "capacity": r.capacity,
                         "occupied": o, "free": 0 if r.maintenance else max(0, r.capacity - o),
                         "price": r.price_per_bed(), "status": self.room_status(r, o),
                         "note": r.note})
        return rows

    def student_rows(self):
        rooms = {c.student_id: c.room_id for c in self.contracts.all() if c.is_active}
        return [{"_key": s.key, "student_id": s.student_id, "name": s.name, "gender": s.gender,
                 "dob": s.dob, "phone": s.phone, "email": s.email, "class_name": s.class_name,
                 "room": rooms.get(s.student_id, "—"), "hometown": s.hometown,
                 "address": s.address}
                for s in self.students.all()]

    def contract_rows(self):
        rows = []
        for c in self.contracts.all():
            s = self.students.get(c.student_id)
            rows.append({"_key": c.key, "contract_id": c.contract_id, "student_id": c.student_id,
                         "student_name": s.name if s else "?", "room_id": c.room_id,
                         "start_date": c.start_date, "end_date": c.end_date,
                         "days_left": c.days_left() if c.is_active else "",
                         "deposit": float(c.deposit), "state": self.contract_state(c)})
        return rows

    def invoice_rows(self):
        rows = []
        for i in sorted(self.invoices.all(), key=lambda i: (-i.period[0], -i.period[1], i.room_id)):
            rows.append({"_key": i.key, "invoice_id": i.invoice_id, "room_id": i.room_id,
                         "month": i.month, "elec_used": i.elec_used, "water_used": i.water_used,
                         "rent": i.rent, "total": float(i.total), "paid_amount": float(i.paid_amount),
                         "debt": float(i.debt), "status": "Đã thanh toán" if i.is_paid else "Còn nợ"})
        return rows

    def violation_rows(self):
        rooms = {c.student_id: c.room_id for c in self.contracts.all() if c.is_active}
        rows = []
        for x in self.violations.all():
            s = self.students.get(x.student_id)
            rows.append({"_key": x.key, "violation_id": x.violation_id, "student_id": x.student_id,
                         "student_name": s.name if s else "?", "room": rooms.get(x.student_id, "—"),
                         "date": x.date, "level": x.level, "points": x.points, "content": x.content})
        return rows

    # -------------------------------------------------------------- thống kê
    def summary(self):
        occ = self._occupancy_map()
        rooms = self.rooms.all()
        usable = [r for r in rooms if not r.maintenance]
        occupied = sum(occ.values())
        states = [self.contract_state(c) for c in self.contracts.all()]
        unpaid = [i for i in self.invoices.all() if not i.is_paid]
        return {
            "buildings": len(self.buildings), "rooms": len(rooms),
            "beds": sum(r.capacity for r in rooms), "occupied": occupied,
            "free": sum(max(0, r.capacity - occ.get(r.room_id, 0)) for r in usable),
            "empty_rooms": sum(1 for r in usable if occ.get(r.room_id, 0) == 0),
            "students": len(self.students),
            "students_out": len(self.students) - len(set(c.student_id for c in self.contracts.all() if c.is_active)),
            "expiring": states.count("Sắp hết hạn") + states.count("Quá hạn"),
            "unpaid_invoices": len(unpaid), "debt": sum(i.debt for i in unpaid),
            "violations": len(self.violations),
        }

    def occupancy_by_building(self):
        occ = self._occupancy_map()
        out = []
        for b in self.buildings.all():
            rooms = [r for r in self.rooms.all() if r.building_id == b.building_id]
            out.append((b.building_id, sum(occ.get(r.room_id, 0) for r in rooms),
                        sum(r.capacity for r in rooms)))
        return out

    def revenue_by_month(self):
        agg = defaultdict(lambda: [0.0, 0.0])
        for i in self.invoices.all():
            agg[i.period][0] += i.total
            agg[i.period][1] += i.paid_amount
        return [(f"{m:02d}/{y}", v[0], v[1]) for (y, m), v in sorted(agg.items())]

    def consumption_by_month(self):
        agg = defaultdict(lambda: [0.0, 0.0])
        for i in self.invoices.all():
            agg[i.period][0] += i.elec_used
            agg[i.period][1] += i.water_used
        return [(f"{m:02d}/{y}", v[0], v[1]) for (y, m), v in sorted(agg.items())]

    def debt_by_room(self):
        agg = defaultdict(float)
        for i in self.invoices.all():
            agg[i.room_id] += i.debt
        rows = [{"_key": r, "room_id": r, "debt": d} for r, d in agg.items() if d >= 0.5]
        return sorted(rows, key=lambda x: -x["debt"])

    def violation_summary(self):
        agg = defaultdict(lambda: [0, 0])
        for x in self.violations.all():
            agg[x.student_id][0] += 1
            agg[x.student_id][1] += x.points
        rooms = {c.student_id: c.room_id for c in self.contracts.all() if c.is_active}
        rows = []
        for sid, (count, points) in agg.items():
            s = self.students.get(sid)
            warn = count >= config.VIOLATION_WARN_COUNT or points >= config.VIOLATION_WARN_POINTS
            rows.append({"_key": sid, "student_id": sid, "name": s.name if s else "?",
                         "room": rooms.get(sid, "—"), "count": count, "points": points,
                         "warning": "Cảnh báo" if warn else "Bình thường"})
        return sorted(rows, key=lambda r: (-r["points"], -r["count"]))

    def students_by_hometown(self):
        """Số sinh viên theo quê quán (giảm dần); quê quán trống gộp vào 'Chưa nhập'."""
        agg = defaultdict(int)
        for s in self.students.all():
            agg[s.hometown or "Chưa nhập"] += 1
        total = sum(agg.values()) or 1
        rows = [{"_key": name, "hometown": name, "count": n, "percent": round(n * 100 / total, 1)}
                for name, n in agg.items()]
        return sorted(rows, key=lambda r: (-r["count"], r["hometown"]))

    def floor_rooms(self, building_id, floor):
        occ = self._occupancy_map()
        out = []
        for r in sorted(self.rooms.all(), key=lambda r: r.room_id):
            if r.building_id == building_id and r.floor == floor:
                o = occ.get(r.room_id, 0)
                out.append({"room_id": r.room_id, "occupied": o, "capacity": r.capacity,
                            "type": r.TYPE, "status": self.room_status(r, o)})
        return out

    def occupant_names(self, room_id):
        names = []
        for sid in self.occupant_ids(room_id):
            s = self.students.get(sid)
            names.append(s.name if s else sid)
        return names

    # ------------------------------------------------------- tỉnh/thành (API)
    def province_choices(self):
        """Danh sách tỉnh/thành lấy từ API đã lưu; chưa có thì dùng danh sách dự phòng."""
        data = self.provinces_store.load()
        names = data.get("provinces") if isinstance(data, dict) else None
        return list(names) if names else list(config.DEFAULT_PROVINCES)

    def province_info(self):
        data = self.provinces_store.load()
        return data if isinstance(data, dict) else {}

    def save_provinces(self, data):
        self.provinces_store.save(data)
