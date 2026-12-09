"""Xuất báo cáo ra CSV / JSON / TXT."""
import csv
import json
import os
from datetime import datetime

import config
from validators import ValidationError

HEADERS = {
    "Sinh viên": ("student_rows", [("student_id", "MSSV"), ("name", "Họ tên"), ("gender", "Giới tính"),
                                   ("dob", "Ngày sinh"), ("phone", "SĐT"), ("email", "Email"),
                                   ("class_name", "Lớp"), ("room", "Phòng"), ("hometown", "Quê quán"),
                                   ("address", "Địa chỉ")]),
    "Phòng": ("room_rows", [("room_id", "Mã phòng"), ("building_id", "Tòa"), ("floor", "Tầng"),
                            ("room_type", "Loại"), ("capacity", "Sức chứa"), ("occupied", "Đang ở"),
                            ("price", "Giá/giường"), ("status", "Trạng thái")]),
    "Hợp đồng": ("contract_rows", [("contract_id", "Mã HĐ"), ("student_id", "MSSV"),
                                   ("student_name", "Sinh viên"), ("room_id", "Phòng"),
                                   ("start_date", "Bắt đầu"), ("end_date", "Kết thúc"),
                                   ("deposit", "Tiền cọc"), ("state", "Trạng thái")]),
    "Hóa đơn": ("invoice_rows", [("invoice_id", "Mã"), ("room_id", "Phòng"), ("month", "Tháng"),
                                 ("elec_used", "Điện (kWh)"), ("water_used", "Nước (m3)"),
                                 ("rent", "Tiền phòng"), ("total", "Tổng"), ("paid_amount", "Đã thu"),
                                 ("debt", "Còn nợ"), ("status", "Trạng thái")]),
    "Vi phạm": ("violation_rows", [("violation_id", "Mã"), ("student_id", "MSSV"),
                                   ("student_name", "Sinh viên"), ("date", "Ngày"), ("level", "Mức độ"),
                                   ("points", "Điểm trừ"), ("content", "Nội dung")]),
    "Công nợ theo phòng": ("debt_by_room", [("room_id", "Phòng"), ("debt", "Còn nợ")]),
}
KINDS = tuple(HEADERS.keys())
FORMATS = ("csv", "json", "txt")


def dataset(service, kind):
    if kind not in HEADERS:
        raise ValidationError("Loại báo cáo không hợp lệ.")
    method, columns = HEADERS[kind]
    return columns, getattr(service, method)()


def export(service, kind, fmt, path):
    """Xuất một bảng dữ liệu ra file; trả về số dòng đã ghi."""
    if fmt not in FORMATS:
        raise ValidationError("Định dạng xuất không hợp lệ.")
    columns, rows = dataset(service, kind)
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        if fmt == "csv":
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([h for _, h in columns])
                for r in rows:
                    writer.writerow([r.get(k, "") for k, _ in columns])
        elif fmt == "json":
            with open(path, "w", encoding="utf-8") as f:
                json.dump([{h: r.get(k, "") for k, h in columns} for r in rows],
                          f, ensure_ascii=False, indent=2)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(_as_text(kind, columns, rows))
    except OSError as exc:
        raise ValidationError(f"Không ghi được file: {exc}") from exc
    return len(rows)


def _fmt(v):
    if isinstance(v, float):
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    return str(v)


def _as_text(kind, columns, rows):
    table = [[h for _, h in columns]] + [[_fmt(r.get(k, "")) for k, _ in columns] for r in rows]
    widths = [max(len(row[i]) for row in table) for i in range(len(columns))]
    lines = [f"BÁO CÁO: {kind.upper()}  ({datetime.now():%d/%m/%Y %H:%M})", ""]
    for n, row in enumerate(table):
        lines.append(" | ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)))
        if n == 0:
            lines.append("-+-".join("-" * w for w in widths))
    return "\n".join(lines) + "\n"


def summary_text(service):
    s = service.summary()
    lines = [f"BÁO CÁO TỔNG HỢP KÝ TÚC XÁ ({datetime.now():%d/%m/%Y %H:%M})", "=" * 50,
             f"Số tòa nhà           : {s['buildings']}",
             f"Số phòng             : {s['rooms']}",
             f"Tổng số giường       : {s['beds']}",
             f"Giường đang có người : {s['occupied']}",
             f"Giường còn trống     : {s['free']}",
             f"Số phòng trống hoàn toàn: {s['empty_rooms']}",
             f"Tổng sinh viên       : {s['students']} (chưa có phòng: {s['students_out']})",
             f"Hợp đồng sắp/đã quá hạn: {s['expiring']}",
             f"Hóa đơn chưa thanh toán: {s['unpaid_invoices']}",
             f"Tổng công nợ         : {s['debt']:,.0f} đồng",
             f"Số vi phạm đã ghi nhận: {s['violations']}", "", "Công nợ theo phòng:"]
    for r in service.debt_by_room():
        lines.append(f"  - {r['room_id']}: {r['debt']:,.0f} đồng")
    return "\n".join(lines) + "\n"


def invoice_text(service, invoice_id):
    inv = service.invoices.get(invoice_id)
    if inv is None:
        raise ValidationError("Không tìm thấy hóa đơn.")
    occupants = service.occupant_names(inv.room_id)
    lines = ["HÓA ĐƠN TIỀN PHÒNG - ĐIỆN - NƯỚC", "=" * 42,
             f"Mã hóa đơn : {inv.invoice_id}", f"Phòng      : {inv.room_id}",
             f"Tháng      : {inv.month}", f"Người ở    : {', '.join(occupants) or '(trống)'}", "-" * 42,
             f"Tiền phòng : {inv.rent:>15,.0f} đ",
             f"Điện       : {inv.elec_used:g} kWh x {inv.elec_price:,.0f} = {inv.elec_used * inv.elec_price:,.0f} đ",
             f"Nước       : {inv.water_used:g} m3 x {inv.water_price:,.0f} = {inv.water_used * inv.water_price:,.0f} đ",
             "-" * 42, f"TỔNG CỘNG  : {inv.total:>15,.0f} đ", f"Đã thu     : {inv.paid_amount:>15,.0f} đ",
             f"CÒN NỢ     : {inv.debt:>15,.0f} đ"]
    return "\n".join(lines) + "\n"


def default_path(name):
    os.makedirs(config.EXPORT_DIR, exist_ok=True)
    return os.path.join(config.EXPORT_DIR, name)
