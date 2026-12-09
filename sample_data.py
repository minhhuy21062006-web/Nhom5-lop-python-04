"""Sinh dữ liệu mẫu ngẫu nhiên (module random) để kiểm thử các chức năng."""
import random
import unicodedata
from datetime import date, timedelta

import config
import validators as V
from models import Building, Contract, Invoice, Room, Student, Violation

LAST = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý"]
MID_M = ["Văn", "Minh", "Quốc", "Hữu", "Đức", "Thành", "Gia"]
MID_F = ["Thị", "Ngọc", "Thu", "Mai", "Khánh", "Phương"]
FIRST_M = ["Huy", "Nam", "Khoa", "Long", "Phúc", "Tuấn", "Hải", "Bảo", "Dũng", "Kiệt", "Nghĩa", "Thịnh"]
FIRST_F = ["Anh", "Linh", "Trang", "Vy", "Ngân", "Hương", "Thảo", "Nhi", "Ly", "Châu", "Uyên", "Yến"]
CLASSES = ["DHKTPM17A", "DHKTPM17B", "DHCNTT18A", "DHQTKD17A", "DHKT18B", "DHTMDT18A"]
PROVINCES = ["Long An", "Tiền Giang", "Bến Tre", "Đồng Nai", "Bình Dương", "Tây Ninh", "Cần Thơ", "Lâm Đồng", "Quảng Ngãi", "Bình Định"]
VIOLATIONS = [("Nhẹ", "Về muộn sau giờ giới nghiêm", 3), ("Nhẹ", "Không giữ vệ sinh phòng", 3),
              ("Trung bình", "Sử dụng thiết bị điện công suất lớn", 8),
              ("Trung bình", "Gây ồn sau 22h", 8), ("Nặng", "Hút thuốc trong khu vực ký túc xá", 20)]


def _slug(text):
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFD", text)
    return "".join(c for c in text if unicodedata.category(c) != "Mn").lower().replace(" ", "")


def _months_back(count):
    y, m = date.today().year, date.today().month
    out = []
    for _ in range(count):
        out.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(out))


def generate(service, students=60, seed=None):
    """Ghi đè dữ liệu nghiệp vụ bằng dữ liệu mẫu; trả về dict số lượng đã tạo."""
    rng = random.Random(seed)
    if seed is not None:
        random.seed(seed)
    students = max(5, min(int(students), 400))

    # --- tòa nhà & phòng
    specs = [("A", "Tòa A (Nam)", 3), ("B", "Tòa B (Nữ)", 3), ("C", "Tòa C (Nam)", 2)]
    buildings, rooms = [], []
    for bid, name, floors in specs:
        buildings.append(Building(bid, name, floors, "Khu nội trú, Trường ĐH Công Thương TP.HCM"))
        for f in range(1, floors + 1):
            for n in range(1, 4):
                rtype = rng.choices(["Thường", "Dịch vụ", "VIP"], weights=[6, 3, 1])[0]
                rooms.append(Room.create(rtype, f"{bid}{f}{n:02d}", bid, f, rng.choice([4, 6, 8]),
                                         rng.choice([300000, 350000, 400000]),
                                         maintenance=rng.random() < 0.05))

    # --- sinh viên
    people = []
    for i in range(1, students + 1):
        male = rng.random() < 0.5
        name = " ".join([rng.choice(LAST), rng.choice(MID_M if male else MID_F),
                         rng.choice(FIRST_M if male else FIRST_F)])
        sid = f"2100{i:06d}"
        dob = date(rng.randint(2001, 2005), rng.randint(1, 12), rng.randint(1, 28))
        phone = "0" + rng.choice("35789") + "".join(rng.choice("0123456789") for _ in range(8))
        email = f"{_slug(name)}{sid[-4:]}@student.huit.edu.vn"
        people.append(Student(sid, name, "Nam" if male else "Nữ", V.format_date(dob), phone,
                              email, rng.choice(CLASSES), hometown=rng.choice(PROVINCES)))

    # --- hợp đồng (nam -> A, C ; nữ -> B)
    free = {r.room_id: r.capacity for r in rooms if not r.maintenance}
    by_room = {r.room_id: r for r in rooms}
    contracts, history_ids = [], set()
    shuffled = people[:]
    rng.shuffle(shuffled)
    today = date.today()
    for s in shuffled:
        if rng.random() < 0.1:  # sinh viên đã ở trước đây, hiện chưa có phòng
            start = today - timedelta(days=rng.randint(300, 420))
            contracts.append(Contract(f"HD{len(contracts) + 1:04d}", s.student_id,
                                      rng.choice(list(free)), V.format_date(start),
                                      V.format_date(start + timedelta(days=180)), 500000, "Đã kết thúc"))
            history_ids.add(s.student_id)
            continue
        allowed = ("B",) if s.gender == "Nữ" else ("A", "C")
        options = [rid for rid, left in free.items() if left > 0 and by_room[rid].building_id in allowed]
        if not options or rng.random() < 0.12:
            continue
        rid = rng.choice(options)
        free[rid] -= 1
        start = today - timedelta(days=rng.randint(10, 160))
        end = start + timedelta(days=rng.choice([180, 200, 270, 365]))
        contracts.append(Contract(f"HD{len(contracts) + 1:04d}", s.student_id, rid,
                                  V.format_date(start), V.format_date(end),
                                  rng.choice([500000, 1000000]), "Hiệu lực"))

    # --- hóa đơn 3 tháng gần nhất
    invoices = []
    months = _months_back(3)
    for r in rooms:
        occ = sum(1 for c in contracts if c.is_active and c.room_id == r.room_id)
        if occ == 0:
            continue
        elec, water = rng.randint(1000, 5000), rng.randint(100, 500)
        for idx, (y, m) in enumerate(months):
            e_new = elec + occ * rng.randint(25, 70)
            w_new = water + occ * rng.randint(2, 5)
            inv = Invoice(f"PT{len(invoices) + 1:04d}", r.room_id, f"{m:02d}/{y}", elec, e_new,
                          water, w_new, config.ELEC_PRICE, config.WATER_PRICE,
                          r.price_per_bed() * occ, 0)
            last = idx == len(months) - 1
            roll = rng.random()
            if roll < (0.5 if last else 0.9):
                inv.paid_amount = inv.total
            elif roll < (0.7 if last else 0.95):
                inv.paid_amount = round(inv.total / 2, -3)
            invoices.append(inv)
            elec, water = e_new, w_new

    # --- vi phạm
    housed = [c.student_id for c in contracts if c.is_active]
    violations = []
    for _ in range(min(14, len(housed))):
        level, content, pts = rng.choice(VIOLATIONS)
        d = today - timedelta(days=rng.randint(1, 120))
        violations.append(Violation(f"VP{len(violations) + 1:04d}", rng.choice(housed),
                                    V.format_date(d), level, content, pts))

    service.clear_data()
    service.buildings.replace_all(buildings)
    service.rooms.replace_all(rooms)
    service.students.replace_all(people)
    service.contracts.replace_all(contracts)
    service.invoices.replace_all(invoices)
    service.violations.replace_all(violations)
    return {"buildings": len(buildings), "rooms": len(rooms), "students": len(people),
            "contracts": len(contracts), "invoices": len(invoices), "violations": len(violations)}
