"""tab_xem.py - Tab tổng quan, sơ đồ tầng, thống kê, thời tiết (API), và các tab dành cho sinh viên."""
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, ttk

import cau_hinh
from nghiep_vu import xuat_file
from nghiep_vu import so_do
from nghiep_vu import thong_ke as stats
from nghiep_vu import kiem_tra as v
from nghiep_vu.api_thoi_tiet import DichVuThoiTiet
from nghiep_vu.loi import LoiNghiepVu
from giao_dien.hop_thoai import lay_tu_dau, thong_bao, chay_an_toan
from giao_dien.thanh_phan import (BieuDoCot, BieuDoVong, KhungNhapLieu, MoPhongPhong, MoPhongToaNha, NhanTrangThai,
                                  SoDoTang, bang_co_cuon)


def _the_kpi(parent, col, title):
    box = ttk.LabelFrame(parent, text=title, padding=(14, 6))
    box.grid(row=0, column=col, padx=4, sticky="ew")
    parent.columnconfigure(col, weight=1)
    label = ttk.Label(box, text="0", style="KPI.TLabel")
    label.grid(row=0, column=0)
    return label


def _chon_duong_dan_luu(parent, ten_goi, ext, types):
    initial = cau_hinh.THU_MUC_XUAT if os.path.isdir(cau_hinh.THU_MUC_XUAT) else None
    return filedialog.asksaveasfilename(parent=parent, defaultextension=ext, initialfile=ten_goi,
                                        initialdir=initial, filetypes=types)


# =============================================================================== Tổng quan
class TabTongQuan(ttk.Frame):
    def __init__(self, parent, ung_dung):
        super().__init__(parent, padding=cau_hinh.LE)
        self.ung_dung, self.he_thong = ung_dung, ung_dung.he_thong
        self.columnconfigure(1, weight=1)
        self.rowconfigure(2, weight=1)
        ttk.Label(self, text="Tổng quan ký túc xá", style="Title.TLabel").grid(row=0, column=0, columnspan=3, sticky="w")
        kpi = ttk.Frame(self)
        kpi.grid(row=1, column=0, columnspan=3, sticky="ew", pady=8)
        self.kpis = {key: _the_kpi(kpi, i, title) for i, (key, title) in enumerate(
            [("phong", "Số phòng"), ("sinh_vien", "Sinh viên"), ("occupied", "Đang ở"), ("free", "Chỗ trống"),
             ("hop_dong", "Hợp đồng hiệu lực"), ("con_no", "Công nợ (đ)")])}
        self.donut = BieuDoVong(self, "Tỷ lệ lấp đầy")
        self.donut.grid(row=2, column=0, sticky="ns", padx=(0, 6))
        self.bar = BieuDoCot(self, "Sức chứa và số người đang ở theo tòa")
        self.bar.grid(row=2, column=1, sticky="nsew", padx=6)
        right = ttk.Frame(self)
        right.grid(row=2, column=2, sticky="nsew", padx=(6, 0))
        right.rowconfigure(0, weight=1)
        alerts = ttk.LabelFrame(right, text="Cảnh báo cần xử lý", padding=4)
        alerts.grid(row=0, column=0, sticky="nsew")
        alerts.columnconfigure(0, weight=1)
        alerts.rowconfigure(0, weight=1)
        self.alert_box = tk.Listbox(alerts, width=52, height=12, activestyle="none", exportselection=False)
        self.alert_box.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(alerts, command=self.alert_box.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.alert_box.configure(yscrollcommand=sb.set)
        weather = ttk.LabelFrame(right, text="Thời tiết TP.HCM (API)", padding=6)
        weather.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.weather_label = ttk.Label(weather, wraplength=380, justify="left")
        self.weather_label.grid(row=0, column=0, sticky="w")
        self.lam_moi()

    def lam_moi(self):
        o = stats.tong_quan(self.he_thong)
        values = {"phong": o["phong"], "sinh_vien": o["sinh_vien"], "occupied": o["occupied"], "free": o["free"],
                  "hop_dong": o["active_contracts"], "con_no": f"{o['con_no']:,}"}
        for key, label in self.kpis.items():
            label.configure(text=str(values[key]))
        self.donut.dat_gia_tri(o["rate"], f"{o['occupied']}/{o['suc_chua']} chỗ")
        cac_dong = stats.cong_suat_theo_toa(self.he_thong)
        self.bar.dat_du_lieu([r["building"] for r in cac_dong],
                          [("Sức chứa", [r["suc_chua"] for r in cac_dong], "#9db5cc"),
                           ("Đang ở", [r["occupied"] for r in cac_dong], cau_hinh.MAU_CHINH)])
        self.alert_box.delete(0, "end")
        cac_muc = stats.canh_bao(self.he_thong)
        for i, (level, text) in enumerate(cac_muc):
            self.alert_box.insert("end", "• " + text)
            self.alert_box.itemconfig(i, background=cau_hinh.MAU_NGUY_HIEM if level == "danger" else cau_hinh.MAU_CANH_BAO)
        if not cac_muc:
            self.alert_box.insert("end", "Không có cảnh báo nào.")
        cached = DichVuThoiTiet(self.he_thong.data_dir).doc_du_lieu_luu()
        if cached and cached.get("days"):
            d = cached["days"][0]
            self.weather_label.configure(text=f"Hôm nay: {d['tmin']:.0f}–{d['tmax']:.0f}°C, mưa {d['rain']} mm. "
                                              f"{cached['advice']}\n(cập nhật {cached.get('fetched_at', '?')})")
        else:
            self.weather_label.configure(text="Chưa có dữ liệu. Mở tab 'Thời tiết' và bấm Cập nhật.")


# =============================================================================== Sơ đồ tầng
class TabSoDoTang(ttk.Frame):
    """Sơ đồ mô phỏng: mặt cắt tòa nhà (hoặc thẻ phòng) ở bên trái, mặt bằng chi tiết của phòng được chọn ở bên phải.
    Bấm giường / tài sản để xem chi tiết; quản trị viên có thể 'xem thử' xếp một sinh viên vào phòng."""
    KIEU_MAT_CAT, KIEU_THE = "Mặt cắt tòa nhà", "Thẻ phòng"

    def __init__(self, parent, ung_dung, readonly=False):
        super().__init__(parent, padding=cau_hinh.LE)
        self.ung_dung, self.he_thong, self.readonly = ung_dung, ung_dung.he_thong, readonly
        self.ma_phong_chon, self.giuong_chon, self.mssv_xem_thu, self.mo_ta_hien_tai = None, None, None, None
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(1, weight=1)
        # ---- thanh trên: chọn tòa, kiểu xem, chú thích
        top = ttk.Frame(self)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        ttk.Label(top, text="Tòa nhà:").grid(row=0, column=0, padx=(0, 4))
        self.toa = tk.StringVar()
        self.o_toa = ttk.Combobox(top, textvariable=self.toa, state="readonly", width=8)
        self.o_toa.grid(row=0, column=1)
        self.o_toa.bind("<<ComboboxSelected>>", lambda e: self._khi_doi_toa())
        ttk.Label(top, text="Kiểu xem:").grid(row=0, column=2, padx=(16, 4))
        self.kieu_xem = tk.StringVar(value=self.KIEU_MAT_CAT)
        for i, kieu in enumerate((self.KIEU_MAT_CAT, self.KIEU_THE)):
            ttk.Radiobutton(top, text=kieu, value=kieu, variable=self.kieu_xem, command=self._doi_kieu).grid(row=0, column=3 + i, padx=4)
        for i, (text, level) in enumerate([("Trống", "ok"), ("Còn chỗ", "warn"), ("Đầy", "danger"), ("Bảo trì", "muted")]):
            NhanTrangThai(top, text, level).grid(row=0, column=5 + i, padx=(16 if i == 0 else 4, 0))
        # ---- bên trái: mặt cắt tòa nhà hoặc thẻ phòng
        self.khung_trai = ttk.Frame(self)
        self.khung_trai.grid(row=1, column=0, sticky="nsew")
        self.khung_trai.columnconfigure(0, weight=1)
        self.khung_trai.rowconfigure(0, weight=1)
        self.cv_toa = MoPhongToaNha(self.khung_trai, self._khi_bam_vung, height=440, width=560)
        self.cv_toa.grid(row=0, column=0, sticky="nsew")
        self.the_phong = SoDoTang(self.khung_trai, self.he_thong, self._chon_phong)
        self.map = self.the_phong
        # ---- bên phải: mặt bằng phòng + thông tin + xem thử xếp phòng
        phai = ttk.LabelFrame(self, text="Mô phỏng phòng", padding=6)
        phai.grid(row=1, column=1, sticky="nsew", padx=(10, 0))
        phai.columnconfigure(0, weight=1)
        phai.rowconfigure(0, weight=1)
        self.cv_phong = MoPhongPhong(phai, self._khi_bam_vung, height=400, width=480)
        self.cv_phong.grid(row=0, column=0, sticky="nsew")
        self.nhan_thong_tin = ttk.Label(phai, text="", wraplength=470, justify="left")
        self.nhan_thong_tin.grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.bien_sv = tk.StringVar()
        self.o_sv = None
        if not readonly:
            xem = ttk.LabelFrame(phai, text="Xem thử xếp phòng", padding=6)
            xem.grid(row=2, column=0, sticky="ew", pady=(8, 0))
            xem.columnconfigure(0, weight=1)
            self.o_sv = ttk.Combobox(xem, textvariable=self.bien_sv, state="readonly")
            self.o_sv.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 4))
            ttk.Button(xem, text="Xem thử", command=self.khi_xem_thu).grid(row=1, column=0, sticky="ew", padx=2)
            ttk.Button(xem, text="Bỏ xem thử", command=self.khi_bo_xem_thu).grid(row=1, column=1, sticky="ew", padx=2)
            ttk.Button(xem, text="Xếp phòng luôn", style="Accent.TButton", command=self._xep_vao_phong).grid(row=1, column=2, sticky="ew", padx=2)
        self.lam_moi()

    # ------------------------------------------------------------------ vẽ lại
    def lam_moi(self):
        cac_toa = sorted(b.ma for b in self.he_thong.toa_nha.all())
        self.o_toa["values"] = cac_toa
        if self.toa.get() not in cac_toa:
            self.toa.set(cac_toa[0] if cac_toa else "")
        phong = self.he_thong.phong.get(self.ma_phong_chon) if self.ma_phong_chon else None
        if phong is None:
            self.ma_phong_chon = self.giuong_chon = self.mssv_xem_thu = None
        self._ve_toa(ca_the_phong=True)
        self._ve_phong()
        self._cap_nhat_sv_xem_thu()

    def _ve_toa(self, ca_the_phong=False):
        if not self.toa.get():
            self.cv_toa.hien_thi(None)
            return
        self.cv_toa.hien_thi(so_do.mo_ta_toa(self.he_thong, self.toa.get()), self.ma_phong_chon)
        if ca_the_phong:
            self.the_phong.show(self.toa.get())

    def _ve_phong(self):
        if not self.ma_phong_chon:
            self.mo_ta_hien_tai = None
            self.cv_phong.hien_thi(None)
            self.nhan_thong_tin.configure(text="")
            return
        self.mo_ta_hien_tai = so_do.mo_ta_phong(self.he_thong, self.ma_phong_chon, None if self.readonly else self.mssv_xem_thu,
                                                an_danh=self.readonly, mssv_cua_toi=self.ung_dung.mssv if self.readonly else "")
        self.cv_phong.hien_thi(self.mo_ta_hien_tai, self.giuong_chon)
        self.nhan_thong_tin.configure(text=self._tom_tat_phong())

    def _tom_tat_phong(self) -> str:
        phong = self.he_thong.phong.get(self.ma_phong_chon)
        dong = [f"Phí ở {phong.phi_moi_cho():,} đ/người/tháng · điện {phong.gia_dien():,} đ/kWh · nước {phong.gia_nuoc():,} đ/m3"]
        xem = self.mo_ta_hien_tai["xem_thu"] if self.mo_ta_hien_tai else None
        if xem:
            if xem["duoc"]:
                dong.append(f"Xem thử: xếp {xem['ho_ten']} vào phòng này được (giường nét đứt màu xanh).")
            else:
                dong.append(f"Xem thử: KHÔNG xếp được {xem['ho_ten']} - {xem['ly_do']}")
        return "\n".join(dong)

    # ------------------------------------------------------------------ sự kiện
    def _doi_kieu(self):
        if self.kieu_xem.get() == self.KIEU_MAT_CAT:
            self.the_phong.grid_remove()
            self.cv_toa.grid(row=0, column=0, sticky="nsew")
        else:
            self.cv_toa.grid_remove()
            self.the_phong.grid(row=0, column=0, sticky="nw")

    def _khi_doi_toa(self):
        phong = self.he_thong.phong.get(self.ma_phong_chon) if self.ma_phong_chon else None
        if phong is not None and phong.ma_toa != self.toa.get():
            self.ma_phong_chon = self.giuong_chon = self.mssv_xem_thu = None
        self._ve_toa(ca_the_phong=True)
        self._ve_phong()
        self._cap_nhat_sv_xem_thu()

    def _chon_phong(self, ma_phong, ve_lai=True):
        if self.he_thong.phong.get(ma_phong) is None:
            return
        self.ma_phong_chon, self.giuong_chon, self.mssv_xem_thu = ma_phong, None, None
        self.bien_sv.set("")
        self._ve_toa()
        self._ve_phong()
        self._cap_nhat_sv_xem_thu()

    def _khi_bam_vung(self, vung):
        """Người dùng bấm vào một phòng / giường / tài sản trên sơ đồ."""
        if vung["loai"] == "phong":
            self._chon_phong(vung["khoa"])
        elif vung["loai"] == "giuong":
            self.giuong_chon = vung["khoa"]
            self._ve_phong()
            self.nhan_thong_tin.configure(text=self._tom_tat_phong() + "\n" + self._mo_ta_giuong(vung["khoa"]))
        elif vung["loai"] == "tai_san":
            self.nhan_thong_tin.configure(text=self._tom_tat_phong() + "\n" + self._mo_ta_tai_san(vung["khoa"]))

    def _mo_ta_giuong(self, so) -> str:
        g = next((x for x in self.mo_ta_hien_tai["giuong"] if x["so"] == so), None)
        sv = g["sinh_vien"] if g else None
        if sv is None:
            return f"Giường G{so}: đang trống."
        if not sv["mssv"]:
            return f"Giường G{so}: bạn cùng phòng (thông tin được ẩn)."
        return (f"Giường G{so}: {sv['ho_ten']} (MSSV {sv['mssv']}) · lớp {sv['lop']} · SĐT {sv['sdt']}\n"
                f"Hợp đồng {sv['ma_hop_dong']} hết hạn {sv['het_han']} (còn {sv['so_ngay_con']} ngày) · "
                f"vi phạm gần đây: {sv['so_vi_pham']}")

    def _mo_ta_tai_san(self, ma) -> str:
        t = next((x for x in self.mo_ta_hien_tai["tai_san"] if x["ma"] == ma), None)
        if t is None:
            return ""
        goi_y = "" if t["tinh_trang"] == "Tốt" else (" Hãy báo quản lý." if self.readonly else " Cập nhật ở tab Tài sản.")
        return f"{t['ten']} ×{t['so_luong']} - tình trạng: {t['tinh_trang']}.{goi_y}"

    # ------------------------------------------------------------------ xem thử xếp phòng (quản trị viên)
    def _cap_nhat_sv_xem_thu(self):
        if self.o_sv is None:
            return
        phong = self.he_thong.phong.get(self.ma_phong_chon) if self.ma_phong_chon else None
        toa = self.he_thong.toa_nha.get(phong.ma_toa) if phong else None
        cac_sv = [s for s in self.he_thong.sinh_vien.all()
                  if not self.he_thong.hop_dong.hieu_luc_cua_sv(s.ma) and (toa is None or s.gioi_tinh == toa.gioi_tinh)]
        self.o_sv["values"] = [f"{s.ma} - {s.ho_ten}" for s in sorted(cac_sv, key=lambda s: s.ma)]

    def khi_xem_thu(self):
        mssv = lay_tu_dau(self.bien_sv.get())
        if not self.ma_phong_chon:
            chay_an_toan(self, self._nem_loi, LoiNghiepVu("Hãy chọn một phòng trên sơ đồ trước."))
        elif not mssv:
            chay_an_toan(self, self._nem_loi, LoiNghiepVu("Hãy chọn một sinh viên chưa có phòng để xem thử."))
        else:
            self.mssv_xem_thu = mssv
            self._ve_phong()

    def khi_bo_xem_thu(self):
        self.mssv_xem_thu = None
        self.bien_sv.set("")
        self._ve_phong()

    def _xep_vao_phong(self):
        if not self.ma_phong_chon:
            chay_an_toan(self, self._nem_loi, LoiNghiepVu("Hãy chọn một phòng trên sơ đồ trước."))
            return
        self.ung_dung.chuyen_den_hop_dong(self.ma_phong_chon, lay_tu_dau(self.bien_sv.get()) or None)

    @staticmethod
    def _nem_loi(exc):
        raise exc


# =============================================================================== Thống kê
class TabThongKe(ttk.Frame):
    def __init__(self, parent, ung_dung):
        super().__init__(parent, padding=cau_hinh.LE)
        self.ung_dung, self.he_thong = ung_dung, ung_dung.he_thong
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(1, weight=1)
        bar = ttk.Frame(self)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        ttk.Label(bar, text="Thống kê & báo cáo", style="Title.TLabel").grid(row=0, column=0, padx=(0, 20))
        ttk.Button(bar, text="Xuất báo cáo (.txt)", command=self.xuat_bao_cao).grid(row=0, column=1, padx=3)
        ttk.Button(bar, text="Xuất công nợ (.csv)", command=self.xuat_cong_no).grid(row=0, column=2, padx=3)
        ttk.Button(bar, text="Xuất số liệu (.json)", command=self.xuat_json).grid(row=0, column=3, padx=3)
        charts = ttk.Frame(self)
        charts.grid(row=1, column=0, sticky="nsew")
        charts.columnconfigure(0, weight=1)
        for r in range(3):
            charts.rowconfigure(r, weight=1)
        self.c_occ = BieuDoCot(charts, "Số chỗ đang ở / trống theo tòa", height=170)
        self.c_rev = BieuDoCot(charts, "Doanh thu theo tháng (đ)", height=170, formatter=lambda x: f"{x / 1e6:.1f}tr")
        self.c_vio = BieuDoCot(charts, "Vi phạm theo loại", height=170)
        for i, c in enumerate((self.c_occ, self.c_rev, self.c_vio)):
            c.grid(row=i, column=0, sticky="nsew", pady=3)
        side = ttk.Frame(self)
        side.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        side.columnconfigure(0, weight=1)
        side.rowconfigure(0, weight=1)
        side.rowconfigure(1, weight=1)
        f1 = ttk.LabelFrame(side, text="Phòng còn chỗ trống", padding=4)
        f1.grid(row=0, column=0, sticky="nsew")
        f1.columnconfigure(0, weight=1)
        f1.rowconfigure(0, weight=1)
        fr, self.t_empty = bang_co_cuon(f1, [("room", "Phòng", 80), ("type", "Loại", 80), ("cap", "Số chỗ", 60), ("free", "Trống", 60)], height=7)
        fr.grid(row=0, column=0, sticky="nsew")
        f2 = ttk.LabelFrame(side, text="Công nợ theo phòng", padding=4)
        f2.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        f2.columnconfigure(0, weight=1)
        f2.rowconfigure(0, weight=1)
        fr, self.t_debt = bang_co_cuon(f2, [("room", "Phòng", 80), ("people", "Số người", 70), ("con_no", "Còn nợ (đ)", 110), ("each", "Bình quân/người", 120)], height=7)
        fr.grid(row=0, column=0, sticky="nsew")
        self.lam_moi()

    def lam_moi(self):
        occ = stats.cong_suat_theo_toa(self.he_thong)
        self.c_occ.dat_du_lieu([r["building"] for r in occ], [("Đang ở", [r["occupied"] for r in occ], cau_hinh.MAU_CHINH),
                                                           ("Trống", [r["free"] for r in occ], "#2e9e5b")])
        rev = stats.doanh_thu_theo_thang(self.he_thong)
        self.c_rev.dat_du_lieu([v.nhan_thang(r["thang"]) for r in rev],
                            [("Phải thu", [r["billed"] for r in rev], "#9db5cc"), ("Đã thu", [r["da_tra"] for r in rev], cau_hinh.MAU_CHINH)])
        cats = stats.vi_pham_theo_loai(self.he_thong)
        self.c_vio.dat_du_lieu(list(cats), [("Số vụ", list(cats.values()), "#b04a4a")])
        self.t_empty.load([(r["room"], (r["room"], r["type"], r["suc_chua"], r["free"]), "") for r in stats.phong_trong(self.he_thong)])
        self.t_debt.load([(r["room"], (r["room"], r["so_nguoi"], f"{r['con_no']:,}",
                                       f"{round(r['con_no'] / r['so_nguoi']):,}" if r["so_nguoi"] else "—"), "danger")
                          for r in stats.dong_cong_no(self.he_thong)])

    def xuat_bao_cao(self):
        path = _chon_duong_dan_luu(self, "bao_cao_ktx.txt", ".txt", [("Văn bản", "*.txt")])
        if path:
            ok, _ = chay_an_toan(self, xuat_file.xuat_bao_cao, self.he_thong, path)
            if ok:
                thong_bao(self, f"Đã xuất báo cáo:\n{path}")

    def xuat_cong_no(self):
        path = _chon_duong_dan_luu(self, "cong_no.csv", ".csv", [("CSV", "*.csv")])
        if path:
            cac_dong = [[r["room"], r["so_nguoi"], r["con_no"]] for r in stats.dong_cong_no(self.he_thong)]
            ok, _ = chay_an_toan(self, xuat_file.xuat_csv, path, ["Phòng", "Số người", "Còn nợ (đ)"], cac_dong)
            if ok:
                thong_bao(self, f"Đã xuất công nợ:\n{path}")

    def xuat_json(self):
        path = _chon_duong_dan_luu(self, "so_lieu_ktx.json", ".json", [("JSON", "*.json")])
        if path:
            du_lieu = {"tong_quan": stats.tong_quan(self.he_thong), "theo_toa": stats.cong_suat_theo_toa(self.he_thong),
                    "doanh_thu": stats.doanh_thu_theo_thang(self.he_thong), "vi_pham": stats.vi_pham_theo_loai(self.he_thong)}
            ok, _ = chay_an_toan(self, xuat_file.xuat_json, path, du_lieu)
            if ok:
                thong_bao(self, f"Đã xuất số liệu:\n{path}")


# =============================================================================== Thời tiết (API)
class TabThoiTiet(ttk.Frame):
    def __init__(self, parent, ung_dung):
        super().__init__(parent, padding=cau_hinh.LE)
        self.ung_dung, self.he_thong = ung_dung, ung_dung.he_thong
        self.client = DichVuThoiTiet(self.he_thong.data_dir)
        self._queue = queue.Queue()
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        top = ttk.Frame(self)
        top.grid(row=0, column=0, sticky="ew")
        ttk.Label(top, text=f"Thời tiết {cau_hinh.DIA_DIEM_THOI_TIET}", style="Title.TLabel").grid(row=0, column=0, padx=(0, 20))
        self.button = ttk.Button(top, text="Cập nhật từ Internet", style="Accent.TButton", command=self.cap_nhat_truc_tuyen)
        self.button.grid(row=0, column=1)
        self.progress = ttk.Progressbar(top, mode="indeterminate", length=120)
        self.progress.grid(row=0, column=2, padx=10)
        self.progress.grid_remove()
        self.trang_thai = ttk.Label(self, text="", wraplength=800, justify="left")
        self.trang_thai.grid(row=1, column=0, sticky="w", pady=4)
        self.current = ttk.Label(self, text="", font=cau_hinh.FONT_BOLD)
        self.current.grid(row=2, column=0, sticky="w")
        frame, self.bang = bang_co_cuon(self, [("ngay", "Ngày", 100), ("tmax", "Cao nhất (°C)", 100), ("tmin", "Thấp nhất (°C)", 110),
                                                ("rain", "Lượng mưa (mm)", 110), ("ghi_chu", "Ghi chú", 220)], height=8)
        frame.grid(row=3, column=0, sticky="nsew", pady=6)
        self.advice = ttk.Label(self, text="", wraplength=800, justify="left", foreground=cau_hinh.MAU_CHINH, font=cau_hinh.FONT_BOLD)
        self.advice.grid(row=4, column=0, sticky="w")
        ttk.Label(self, text=f"Nguồn dữ liệu: {cau_hinh.NGUON_THOI_TIET}", style="Muted.TLabel").grid(row=5, column=0, sticky="w", pady=(6, 0))
        cached = self.client.doc_du_lieu_luu()
        if cached:
            self.hien_thi_du_lieu(cached, f"Đang hiển thị dữ liệu đã lưu lúc {cached.get('fetched_at', '?')}.")
        else:
            self.trang_thai.configure(text="Chưa có dữ liệu. Bấm 'Cập nhật từ Internet' (cần kết nối mạng).")

    def lam_moi(self):
        pass

    def cap_nhat_truc_tuyen(self):
        self.button.configure(state="disabled")
        self.progress.grid()
        self.progress.start(12)
        self.trang_thai.configure(text="Đang tải dữ liệu từ Open-Meteo...")
        threading.Thread(target=self._luong_tai, daemon=True).start()           # không làm treo giao diện
        self.after(150, self._kiem_tra_ket_qua)

    def _luong_tai(self):
        self._queue.put(self.client.get())

    def _kiem_tra_ket_qua(self):
        if not self.winfo_exists():
            return
        try:
            du_lieu, message = self._queue.get_nowait()
        except queue.Empty:
            self.after(150, self._kiem_tra_ket_qua)
            return
        self.progress.stop()
        self.progress.grid_remove()
        self.button.configure(state="normal")
        self.hien_thi_du_lieu(du_lieu, message)
        self.ung_dung.lam_moi_tong_quan()

    def hien_thi_du_lieu(self, du_lieu, message):
        self.trang_thai.configure(text=message)
        self.bang.load([])
        if not du_lieu:
            self.current.configure(text="")
            self.advice.configure(text="")
            return
        cur = du_lieu.get("current", {})
        if cur.get("temperature") is not None:
            self.current.configure(text=f"Hiện tại: {cur['temperature']}°C, {cur.get('description', '')}, gió {cur.get('windspeed', '?')} km/h")
        cac_dong = []
        for d in du_lieu["days"]:
            ghi_chu = "Nắng nóng" if d["hot"] else ("Có mưa" if d["rain"] >= 1 else "")
            cac_dong.append((d["ngay"], (v.sang_hien_thi(d["ngay"]), d["tmax"], d["tmin"], d["rain"], ghi_chu), "danger" if d["hot"] else ""))
        self.bang.load(cac_dong)
        self.advice.configure(text=du_lieu.get("advice", ""))


# =============================================================================== Tab của sinh viên
class TabHoSoCuaToi(ttk.Frame):
    def __init__(self, parent, ung_dung):
        super().__init__(parent, padding=12)
        self.ung_dung, self.he_thong = ung_dung, ung_dung.he_thong
        self.columnconfigure(1, weight=1)
        ttk.Label(self, text="Hồ sơ của tôi", style="Title.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.values = {}
        cac_dong = [("ma", "MSSV"), ("ten_goi", "Họ tên"), ("gioi_tinh", "Giới tính"), ("ngay_sinh", "Ngày sinh"), ("class", "Lớp"),
                ("sdt", "Điện thoại"), ("email", "Email"), ("room", "Phòng đang ở"), ("contract", "Hợp đồng"), ("viol", "Vi phạm gần đây")]
        for i, (key, title) in enumerate(cac_dong, start=1):
            ttk.Label(self, text=title + ":", font=cau_hinh.FONT_BOLD).grid(row=i, column=0, sticky="nw", padx=(0, 12), pady=2)
            self.values[key] = ttk.Label(self, text="", wraplength=520, justify="left")
            self.values[key].grid(row=i, column=1, sticky="w", pady=2)
        self.badge = NhanTrangThai(self, "", "ok")
        self.badge.grid(row=len(cac_dong) + 1, column=0, columnspan=2, sticky="w", pady=8)
        ttk.Label(self, text="Bạn cùng phòng:", font=cau_hinh.FONT_BOLD).grid(row=len(cac_dong) + 2, column=0, sticky="nw")
        self.mates = tk.Listbox(self, height=7, width=40, exportselection=False)
        self.mates.grid(row=len(cac_dong) + 2, column=1, sticky="w")
        self.lam_moi()

    def lam_moi(self):
        sid = self.ung_dung.mssv
        s = self.he_thong.sinh_vien.get(sid)
        if s is None:
            self.values["ten_goi"].configure(text="Không tìm thấy hồ sơ sinh viên gắn với tài khoản này.")
            return
        c = self.he_thong.hop_dong.hieu_luc_cua_sv(sid)
        du_lieu = {"ma": s.ma, "ten_goi": s.ho_ten, "gioi_tinh": s.gioi_tinh, "ngay_sinh": v.sang_hien_thi(s.ngay_sinh),
                "class": s.lop, "sdt": s.sdt, "email": s.email,
                "room": c.ma_phong if c else "Chưa được xếp phòng",
                "contract": (f"{c.ma}: {v.sang_hien_thi(c.ngay_bat_dau)} → {v.sang_hien_thi(c.ngay_ket_thuc)} (còn {c.so_ngay_con()} ngày)" if c else "—"),
                "viol": f"{self.he_thong.vi_pham.so_lan_gan_day(sid)} trong {cau_hinh.SO_NGAY_XET_VI_PHAM} ngày"}
        for key, label in self.values.items():
            label.configure(text=du_lieu[key])
        if c is None:
            self.badge.set("Bạn chưa có hợp đồng ký túc xá", "muted")
        elif c.trang_thai_hd() == "Quá hạn":
            self.badge.set("Hợp đồng đã quá hạn - hãy liên hệ quản lý để gia hạn", "danger")
        elif c.trang_thai_hd() == "Sắp hết hạn":
            self.badge.set(f"Hợp đồng sắp hết hạn trong {c.so_ngay_con()} ngày", "warn")
        else:
            self.badge.set("Hợp đồng đang hiệu lực", "ok")
        self.mates.delete(0, "end")
        if c:
            for m in self.he_thong.phong.ds_nguoi_o(c.ma_phong):
                if m.ma != sid:
                    self.mates.insert("end", f"{m.ho_ten} ({m.lop})")
        if self.mates.size() == 0:
            self.mates.insert("end", "(không có)")


class TabHoaDonCuaToi(ttk.Frame):
    CAC_COT = [("ma", "Mã HĐ", 80), ("room", "Phòng", 70), ("thang", "Tháng", 70), ("tong", "Tổng phòng", 100),
               ("share", "Phần của bạn", 100), ("con_no", "Phòng còn nợ", 100), ("trang_thai", "Trạng thái", 120)]

    def __init__(self, parent, ung_dung):
        super().__init__(parent, padding=cau_hinh.LE)
        self.ung_dung, self.he_thong = ung_dung, ung_dung.he_thong
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        ttk.Label(self, text="Hóa đơn phòng của tôi (chia đều theo số người ở)", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        frame, self.bang = bang_co_cuon(self, self.CAC_COT)
        frame.grid(row=1, column=0, sticky="nsew", pady=6)
        bar = ttk.Frame(self)
        bar.grid(row=2, column=0, sticky="ew")
        ttk.Button(bar, text="Xuất hóa đơn đã chọn", command=self.xuat).grid(row=0, column=0)
        self.summary = ttk.Label(bar, text="", font=cau_hinh.FONT_BOLD)
        self.summary.grid(row=0, column=1, padx=20)
        self.lam_moi()

    def _hoa_don_cua_sv(self):
        out = []
        for c in self.he_thong.hop_dong.cua_sv(self.ung_dung.mssv):
            first, hd_gan_nhat = c.ngay_bat_dau[:7], c.ngay_ket_thuc[:7]
            out += [b for b in self.he_thong.hoa_don.cua_phong(c.ma_phong) if first <= b.thang <= hd_gan_nhat]
        return sorted({b.ma: b for b in out}.values(), key=lambda b: b.thang, reverse=True)

    def lam_moi(self):
        hoa_don = self._hoa_don_cua_sv()
        self.bang.load([(b.ma, (b.ma, b.ma_phong, v.nhan_thang(b.thang), f"{b.tong:,}", f"{b.moi_nguoi_dong:,}", f"{b.con_no:,}", b.trang_thai),
                          {"Chưa thanh toán": "danger", "Thanh toán 1 phần": "warn", "Đã thanh toán": "ok"}[b.trang_thai]) for b in hoa_don])
        owed = sum(round(b.con_no / b.so_nguoi) for b in hoa_don)
        self.summary.configure(text=f"Phần bạn còn phải đóng (ước tính): {owed:,} đ")

    def xuat(self):
        sel = self.bang.selection()
        if not sel:
            chay_an_toan(self, self._nem_loi, LoiNghiepVu("Hãy chọn một hóa đơn."))
            return
        path = _chon_duong_dan_luu(self, f"{sel[0]}.pdf", ".pdf", [("PDF", "*.pdf"), ("Văn bản", "*.txt")])
        if path:
            ok, _ = chay_an_toan(self, xuat_file.xuat_hoa_don_tu_dong, self.he_thong, self.he_thong.hoa_don.get(sel[0]), path)
            if ok:
                thong_bao(self, f"Đã xuất hóa đơn:\n{path}")

    @staticmethod
    def _nem_loi(exc):
        raise exc


class TabViPhamCuaToi(ttk.Frame):
    def __init__(self, parent, ung_dung):
        super().__init__(parent, padding=cau_hinh.LE)
        self.ung_dung, self.he_thong = ung_dung, ung_dung.he_thong
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        ttk.Label(self, text="Vi phạm của tôi", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        frame, self.bang = bang_co_cuon(self, [("ngay", "Ngày", 90), ("cat", "Loại vi phạm", 140), ("sev", "Mức độ", 70),
                                                ("tien_phat", "Tiền phạt (đ)", 100), ("ghi_chu", "Ghi chú", 260)])
        frame.grid(row=1, column=0, sticky="nsew", pady=6)
        self.summary = ttk.Label(self, text="", font=cau_hinh.FONT_BOLD)
        self.summary.grid(row=2, column=0, sticky="w")
        self.lam_moi()

    def lam_moi(self):
        cac_dong = self.he_thong.vi_pham.cua_sv(self.ung_dung.mssv)
        self.bang.load([(x.ma, (v.sang_hien_thi(x.ngay), x.loai_vi_pham, x.muc_do, f"{x.tien_phat:,}", x.ghi_chu), "") for x in cac_dong])
        n = self.he_thong.vi_pham.so_lan_gan_day(self.ung_dung.mssv)
        self.summary.configure(text=f"Tổng {len(cac_dong)} vi phạm; {n} trong {cau_hinh.SO_NGAY_XET_VI_PHAM} ngày gần đây"
                                    + (" - CẢNH BÁO!" if n >= cau_hinh.SO_VI_PHAM_CANH_BAO else "."))


class TabTaiSanCuaToi(ttk.Frame):
    """Sinh viên xem danh sách tài sản trong phòng mình đang ở (chỉ xem)."""

    def __init__(self, parent, ung_dung):
        super().__init__(parent, padding=cau_hinh.LE)
        self.ung_dung, self.he_thong = ung_dung, ung_dung.he_thong
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        ttk.Label(self, text="Tài sản trong phòng của tôi", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        self.nhan = ttk.Label(self, text="", font=cau_hinh.FONT_BOLD)
        self.nhan.grid(row=1, column=0, sticky="w", pady=4)
        khung, self.bang = bang_co_cuon(self, [("ten_tai_san", "Tên tài sản", 190), ("so_luong", "Số lượng", 70),
                                               ("tinh_trang", "Tình trạng", 100), ("ngay_nhap", "Ngày nhập", 100),
                                               ("ghi_chu", "Ghi chú", 240)])
        khung.grid(row=2, column=0, sticky="nsew", pady=6)
        self.lam_moi()

    def lam_moi(self):
        hd = self.he_thong.hop_dong.hieu_luc_cua_sv(self.ung_dung.mssv)
        if hd is None:
            self.nhan.configure(text="Bạn chưa được xếp phòng nên chưa có danh sách tài sản.")
            self.bang.load([])
            return
        ds = self.he_thong.tai_san.cua_phong(hd.ma_phong)
        hong = sum(1 for x in ds if x.tinh_trang != "Tốt")
        self.nhan.configure(text=f"Phòng {hd.ma_phong}: {len(ds)} loại tài sản, {hong} cần sửa. Nếu tài sản hỏng, hãy báo quản lý.")
        self.bang.load([(x.ma, (x.ten_tai_san, x.so_luong, x.tinh_trang, v.sang_hien_thi(x.ngay_nhap), x.ghi_chu),
                         {"Hỏng": "danger", "Đang sửa": "warn"}.get(x.tinh_trang, "")) for x in ds])


# =============================================================================== Tài khoản cá nhân
class TabTaiKhoanCuaToi(ttk.Frame):
    CAC_TRUONG = [{"key": "old", "label": "Mật khẩu hiện tại", "show": "*"}, {"key": "new", "label": "Mật khẩu mới", "show": "*"},
              {"key": "confirm", "label": "Nhập lại mật khẩu mới", "show": "*"}]

    def __init__(self, parent, ung_dung):
        super().__init__(parent, padding=12)
        self.ung_dung, self.he_thong = ung_dung, ung_dung.he_thong
        nguoi_dung_dang_xet = ung_dung.he_thong.nguoi_dung_hien_tai
        ttk.Label(self, text="Tài khoản của tôi", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(self, text=f"Tên đăng nhập: {nguoi_dung_dang_xet.ten_dang_nhap}\nVai trò: {cau_hinh.NHAN_VAI_TRO[nguoi_dung_dang_xet.vai_tro]}\nHọ tên: {nguoi_dung_dang_xet.ho_ten}",
                  justify="left").grid(row=1, column=0, sticky="w", pady=8)
        self.bieu_mau = KhungNhapLieu(self, "Đổi mật khẩu", self.CAC_TRUONG)
        self.bieu_mau.grid(row=2, column=0, sticky="w")
        ttk.Button(self, text="Đổi mật khẩu", style="Accent.TButton", command=self.change).grid(row=3, column=0, sticky="w", pady=8)
        ttk.Label(self, text=f"Mật khẩu tối thiểu {cau_hinh.DO_DAI_MAT_KHAU_TOI_THIEU} ký tự, gồm cả chữ và số.", style="Muted.TLabel").grid(row=4, column=0, sticky="w")

    def lam_moi(self):
        pass

    def change(self):
        d = self.bieu_mau.get()
        ok, _ = chay_an_toan(self, self.he_thong.tai_khoan.doi_mat_khau, self.he_thong.nguoi_dung_hien_tai.ten_dang_nhap, d["old"], d["new"], d["confirm"])
        if ok:
            self.bieu_mau.clear()
            thong_bao(self, "Đổi mật khẩu thành công.")
