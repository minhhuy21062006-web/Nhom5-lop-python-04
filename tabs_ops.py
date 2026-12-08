"""Tab Hợp đồng và Hóa đơn."""
import os
from datetime import date, timedelta
from tkinter import filedialog, messagebox

import config
import reports
from models import Contract
from ui.crud_base import CrudTab, Field
from validators import ValidationError


def _today():
    return date.today().strftime(config.DATE_FMT)


class ContractTab(CrudTab):
    name = "hợp đồng"
    repo_name = "contracts"
    columns = [("contract_id", "Mã HĐ", 70), ("student_id", "MSSV", 95), ("student_name", "Sinh viên", 150),
               ("room_id", "Phòng", 65), ("start_date", "Bắt đầu", 90), ("end_date", "Kết thúc", 90),
               ("days_left", "Còn (ngày)", 80), ("deposit", "Tiền cọc", 90), ("state", "Trạng thái", 100)]
    search_columns = [("MSSV", "student_id"), ("Sinh viên", "student_name"),
                      ("Phòng", "room_id"), ("Mã HĐ", "contract_id")]
    filter_label = "Trạng thái"
    filter_values = ("Hiệu lực", "Sắp hết hạn", "Quá hạn", "Đã kết thúc")
    filter_column = "state"

    def build_fields(self):
        return [Field("contract_id", "Mã hợp đồng", auto=True, width=14),
                Field("student_id", "Sinh viên", "combo", self.service.student_choices, width=28),
                Field("room_id", "Phòng (đang ở/sức chứa)", "combo", self.service.room_choices, width=18),
                Field("start_date", "Ngày bắt đầu", "date", default=_today),
                Field("end_date", "Ngày kết thúc", "date",
                      default=lambda: (date.today() + timedelta(days=180)).strftime(config.DATE_FMT)),
                Field("deposit", "Tiền cọc (đồng)", default="1000000", width=14),
                Field("status", "Trạng thái", "combo", list(Contract.STATUSES), default="Hiệu lực", width=14)]

    def form_values(self, key):
        c = self.service.contracts.get(key)
        if c is None:
            return None
        return {"contract_id": c.contract_id, "student_id": self.service.student_label(c.student_id),
                "room_id": self.service.room_label(c.room_id), "start_date": c.start_date,
                "end_date": c.end_date, "deposit": c.deposit, "status": c.status}

    def table_rows(self):
        return self.service.contract_rows()

    def row_tag(self, row):
        return {"Quá hạn": "danger", "Sắp hết hạn": "warn", "Đã kết thúc": "muted"}.get(row["state"], "")

    def create(self, v):
        return self.service.add_contract(v)

    def update(self, key, v):
        self.service.update_contract(key, v)

    def remove(self, key):
        self.service.delete_contract(key)

    def extra_actions(self):
        return [("Kết thúc HĐ", self.end_contract), ("Gia hạn +6 tháng", self.extend_contract)]

    def end_contract(self):
        if not self._need_selection():
            return
        key = self.current_key
        if not messagebox.askyesno("Xác nhận", f"Kết thúc hợp đồng {key}? Sinh viên sẽ rời phòng.", parent=self):
            return
        ok, _ = self.run_action(lambda: self.service.end_contract(key))
        if ok:
            self.app.log(f"Kết thúc hợp đồng {key}")
            self.app.refresh_all()
            self.clear_form()

    def extend_contract(self):
        if not self._need_selection():
            return
        key = self.current_key
        ok, _ = self.run_action(lambda: self.service.extend_contract(key, 180))
        if ok:
            self.app.log(f"Gia hạn hợp đồng {key}")
            self.app.refresh_all()
            self.clear_form()


class InvoiceTab(CrudTab):
    name = "hóa đơn"
    repo_name = "invoices"
    columns = [("invoice_id", "Mã", 65), ("room_id", "Phòng", 65), ("month", "Tháng", 70),
               ("elec_used", "Điện (kWh)", 80), ("water_used", "Nước (m3)", 80), ("rent", "Tiền phòng", 95),
               ("total", "Tổng", 100), ("paid_amount", "Đã thu", 95), ("debt", "Còn nợ", 95),
               ("status", "Trạng thái", 100)]
    search_columns = [("Phòng", "room_id"), ("Tháng", "month"), ("Mã", "invoice_id")]
    filter_label = "Thanh toán"
    filter_values = ("Đã thanh toán", "Còn nợ")
    filter_column = "status"
    filter2_label = "Tháng"
    filter2_column = "month"

    def filter2_values(self):
        months = {i.month for i in self.service.invoices.all()}
        return sorted(months, key=lambda m: (m[3:], m[:2]), reverse=True)

    def footer_text(self, rows):
        total = sum(r["total"] for r in rows)
        paid = sum(r["paid_amount"] for r in rows)
        return (f"   |   Tổng: {total:,.0f} đ   ·   Đã thu: {paid:,.0f} đ   ·   "
                f"Còn nợ: {max(0.0, total - paid):,.0f} đ")

    def build_fields(self):
        return [Field("invoice_id", "Mã hóa đơn", auto=True, width=14),
                Field("room_id", "Phòng", "combo", self.service.room_choices, readonly_on_edit=True, width=18),
                Field("month", "Tháng (MM/yyyy)", default=lambda: date.today().strftime("%m/%Y"),
                      readonly_on_edit=True, width=12),
                Field("elec_old", "Chỉ số điện cũ", default="0", width=12),
                Field("elec_new", "Chỉ số điện mới", default="0", width=12),
                Field("elec_price", "Đơn giá điện", default=str(config.ELEC_PRICE), width=12),
                Field("water_old", "Chỉ số nước cũ", default="0", width=12),
                Field("water_new", "Chỉ số nước mới", default="0", width=12),
                Field("water_price", "Đơn giá nước", default=str(config.WATER_PRICE), width=12),
                Field("paid_amount", "Đã thu (đồng)", default="0", width=14)]

    def form_values(self, key):
        i = self.service.invoices.get(key)
        if i is None:
            return None
        return {"invoice_id": i.invoice_id, "room_id": self.service.room_label(i.room_id),
                "month": i.month, "elec_old": i.elec_old, "elec_new": i.elec_new,
                "elec_price": i.elec_price, "water_old": i.water_old, "water_new": i.water_new,
                "water_price": i.water_price, "paid_amount": i.paid_amount}

    def on_field_change(self, key):
        if key == "room_id" and self.current_key is None:
            try:
                rid = self.service.first_token(self.vars["room_id"].get())
            except ValidationError:
                return
            elec, water = self.service.last_readings(rid)
            self.vars["elec_old"].set(f"{elec:g}")
            self.vars["elec_new"].set(f"{elec:g}")
            self.vars["water_old"].set(f"{water:g}")
            self.vars["water_new"].set(f"{water:g}")

    def table_rows(self):
        return self.service.invoice_rows()

    def row_tag(self, row):
        return "danger" if row["status"] == "Còn nợ" else "ok"

    def create(self, v):
        return self.service.add_invoice(v)

    def update(self, key, v):
        self.service.update_invoice(key, v)

    def remove(self, key):
        self.service.delete_invoice(key)

    def extra_actions(self):
        return [("Thanh toán đủ", self.pay), ("Xuất hóa đơn", self.export_invoice)]

    def pay(self):
        if not self._need_selection():
            return
        key = self.current_key
        ok, _ = self.run_action(lambda: self.service.pay_invoice(key))
        if ok:
            self.app.log(f"Thu tiền hóa đơn {key}")
            self.app.refresh_all()
            self.clear_form()

    def export_invoice(self):
        if not self._need_selection():
            return
        key = self.current_key
        ok, text = self.run_action(lambda: reports.invoice_text(self.service, key))
        if not ok:
            return
        os.makedirs(config.EXPORT_DIR, exist_ok=True)
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".txt", initialdir=config.EXPORT_DIR,
                                            initialfile=f"{key}.txt", filetypes=[("Văn bản", "*.txt")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        except OSError as exc:
            messagebox.showerror("Lỗi ghi file", str(exc), parent=self)
            return
        messagebox.showinfo("Đã xuất", f"Đã lưu hóa đơn tại:\n{path}", parent=self)
