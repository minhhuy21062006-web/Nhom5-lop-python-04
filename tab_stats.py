"""Tab Thống kê: tổng quan, công nợ, điện nước, sơ đồ tầng, cảnh báo vi phạm."""
import tkinter as tk
from tkinter import ttk

import config
from ui.charts import ChartCanvas, FloorPlanCanvas
from ui.widgets import StatusBadge, TableFrame


class StatsTab(ttk.Frame):
    CARDS = [("buildings", "Tòa nhà"), ("rooms", "Phòng"), ("beds", "Tổng giường"),
             ("occupied", "Đang ở"), ("free", "Giường trống"), ("empty_rooms", "Phòng trống hẳn"),
             ("students", "Sinh viên"), ("students_out", "Chưa có phòng"), ("expiring", "HĐ sắp/quá hạn"),
             ("unpaid_invoices", "HĐ chưa thu đủ"), ("debt", "Công nợ (đồng)"), ("violations", "Vi phạm")]

    def __init__(self, master, app):
        super().__init__(master, padding=8)
        self.app, self.service = app, app.service
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.nb = ttk.Notebook(self)
        self.nb.grid(row=0, column=0, sticky="nsew")
        self._build_overview()
        self._build_money()
        self._build_usage()
        self._build_floor()
        self._build_violations()
        self._build_hometown()
        self.refresh()

    # ---- dựng giao diện ---------------------------------------------------
    def _page(self, title):
        page = ttk.Frame(self.nb, padding=8)
        page.columnconfigure(0, weight=1)
        self.nb.add(page, text=title)
        return page

    def _build_overview(self):
        page = self._page("Tổng quan")
        page.rowconfigure(1, weight=1)
        cards = ttk.Frame(page)
        cards.grid(row=0, column=0, sticky="we")
        self.card_vars = {}
        for i, (key, caption) in enumerate(self.CARDS):
            card = ttk.LabelFrame(cards, text=caption, padding=(10, 4))
            card.grid(row=i // 6, column=i % 6, padx=4, pady=4, sticky="we")
            cards.columnconfigure(i % 6, weight=1)
            self.card_vars[key] = tk.StringVar(value="0")
            ttk.Label(card, textvariable=self.card_vars[key], font=config.FONT_TITLE,
                      foreground=config.COLOR_PRIMARY).grid(row=0, column=0)
        self.occ_chart = ChartCanvas(page)
        self.occ_chart.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

    def _build_money(self):
        page = self._page("Công nợ & doanh thu")
        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=1)
        self.money_chart = ChartCanvas(page)
        self.money_chart.grid(row=0, column=0, sticky="nsew")
        self.debt_table = TableFrame(page, [("room_id", "Phòng", 100), ("debt", "Còn nợ (đồng)", 160)])
        self.debt_table.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

    def _build_usage(self):
        page = self._page("Điện nước")
        for r in range(2):
            page.rowconfigure(r, weight=1)
        self.elec_chart = ChartCanvas(page)
        self.elec_chart.grid(row=0, column=0, sticky="nsew")
        self.water_chart = ChartCanvas(page)
        self.water_chart.grid(row=1, column=0, sticky="nsew", pady=(6, 0))

    def _build_floor(self):
        page = self._page("Sơ đồ tầng")
        page.rowconfigure(1, weight=1)
        bar = ttk.Frame(page)
        bar.grid(row=0, column=0, sticky="we", pady=(0, 6))
        ttk.Label(bar, text="Tòa:").grid(row=0, column=0)
        self.building_var = tk.StringVar()
        self.building_combo = ttk.Combobox(bar, textvariable=self.building_var, state="readonly", width=6)
        self.building_combo.grid(row=0, column=1, padx=6)
        self.building_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_building())
        ttk.Label(bar, text="Tầng:").grid(row=0, column=2)
        self.floor_var = tk.StringVar()
        self.floor_combo = ttk.Combobox(bar, textvariable=self.floor_var, state="readonly", width=4)
        self.floor_combo.grid(row=0, column=3, padx=6)
        self.floor_combo.bind("<<ComboboxSelected>>", lambda _e: self._draw_floor())
        for i, status in enumerate(("Trống", "Còn chỗ", "Đầy", "Bảo trì")):
            StatusBadge(bar, status).grid(row=0, column=4 + i, padx=(12 if i == 0 else 4, 0))
        self.floor_canvas = FloorPlanCanvas(page, on_click=self._room_clicked)
        self.floor_canvas.grid(row=1, column=0, sticky="nsew")
        self.room_info = tk.StringVar(value="Bấm vào một phòng để xem người ở.")
        ttk.Label(page, textvariable=self.room_info, wraplength=900).grid(row=2, column=0, sticky="w", pady=6)

    def _build_violations(self):
        page = self._page("Cảnh báo vi phạm")
        page.rowconfigure(0, weight=1)
        self.viol_table = TableFrame(page, [("student_id", "MSSV", 100), ("name", "Họ tên", 170),
                                            ("room", "Phòng", 70), ("count", "Số lần", 70),
                                            ("points", "Điểm trừ", 80), ("warning", "Mức cảnh báo", 120)])
        self.viol_table.grid(row=0, column=0, sticky="nsew")

    def _build_hometown(self):
        page = self._page("Quê quán")
        page.rowconfigure(0, weight=1)
        page.rowconfigure(1, weight=1)
        self.home_chart = ChartCanvas(page)
        self.home_chart.grid(row=0, column=0, sticky="nsew")
        self.home_table = TableFrame(page, [("hometown", "Quê quán", 200), ("count", "Số sinh viên", 110),
                                            ("percent", "Tỷ lệ (%)", 100)])
        self.home_table.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

    # ---- dữ liệu ----------------------------------------------------------
    def refresh(self):
        s = self.service.summary()
        for key, var in self.card_vars.items():
            var.set(f"{s[key]:,.0f}")
        rows = self.service.occupancy_by_building()
        self.occ_chart.show_bars("Số giường đang ở và sức chứa theo tòa nhà",
                                 [r[0] for r in rows], [[r[1] for r in rows], [r[2] for r in rows]],
                                 ["Đang ở", "Sức chứa"])
        money = self.service.revenue_by_month()
        self.money_chart.show_bars("Doanh thu hóa đơn theo tháng (đồng)", [m[0] for m in money],
                                   [[m[1] for m in money], [m[2] for m in money]], ["Phải thu", "Đã thu"])
        self.debt_table.set_rows(self.service.debt_by_room(), lambda _r: "danger")
        use = self.service.consumption_by_month()
        self.elec_chart.show_bars("Điện tiêu thụ theo tháng (kWh)", [u[0] for u in use],
                                  [[u[1] for u in use]], ["Điện"])
        self.water_chart.show_bars("Nước tiêu thụ theo tháng (m3)", [u[0] for u in use],
                                   [[u[2] for u in use]], ["Nước"])
        self._refresh_floor_choices()
        home = self.service.students_by_hometown()
        top = home[:8]
        self.home_chart.show_bars("Số sinh viên theo quê quán (8 nơi đông nhất)", [r["hometown"] for r in top],
                                  [[r["count"] for r in top]], ["Sinh viên"])
        self.home_table.set_rows(home)
        self.viol_table.set_rows(self.service.violation_summary(),
                                 lambda r: "danger" if r["warning"] == "Cảnh báo" else "")

    def _refresh_floor_choices(self):
        ids = self.service.buildings.keys()
        self.building_combo.configure(values=ids)
        if self.building_var.get() not in ids:
            self.building_var.set(ids[0] if ids else "")
        self._on_building(keep=True)

    def _on_building(self, keep=False):
        building = self.service.buildings.get(self.building_var.get())
        floors = [str(i) for i in range(1, building.floors + 1)] if building else []
        self.floor_combo.configure(values=floors)
        if not keep or self.floor_var.get() not in floors:
            self.floor_var.set(floors[0] if floors else "")
        self._draw_floor()

    def _draw_floor(self):
        if not self.building_var.get() or not self.floor_var.get():
            self.floor_canvas.show([])
            return
        self.floor_canvas.show(self.service.floor_rooms(self.building_var.get(), int(self.floor_var.get())))

    def _room_clicked(self, room_id):
        names = self.service.occupant_names(room_id)
        self.room_info.set(f"Phòng {room_id}: " + (", ".join(names) if names else "không có người ở"))
