"""tab_quan_ly.py - Các tab quản lý dành cho Quản trị viên (CRUD + nghiệp vụ)."""
import csv
import os
import tkinter as tk
from datetime import date, timedelta
from tkinter import filedialog, ttk

import cau_hinh
from nghiep_vu import xuat_file
from nghiep_vu import kiem_tra as v
from nghiep_vu.loi import LoiNghiepVu, LoiKTX
from mo_hinh.thuc_the import Phong
from giao_dien.tab_co_so import TabQuanLy
from giao_dien.thanh_phan import bang_co_cuon
from nghiep_vu import thong_ke as stats
from giao_dien.hop_thoai import HopThoaiNhap, xac_nhan, lay_tu_dau, thong_bao, chay_an_toan


def _o_so(key, label, lo, hi):
    return {"key": key, "label": label, "kind": "spin", "from": lo, "to": hi}


def _nhan_sinh_vien(s) -> str:
    return f"{s.ma} - {s.ho_ten}"


# =============================================================================== Tòa nhà
class TabToaNha(TabQuanLy):
    TIEU_DE, TEN_DOI_TUONG = "Tòa nhà", "tòa nhà"
    CAC_COT = [("ma", "Mã tòa", 70), ("ten_goi", "Tên tòa", 200), ("gioi_tinh", "Dành cho", 80),
               ("so_tang", "Số tầng", 70), ("phong", "Số phòng", 80), ("occ", "Đang ở / Sức chứa", 130)]
    CAC_TRUONG = [{"key": "ma", "label": "Mã tòa"}, {"key": "ten_goi", "label": "Tên tòa"},
              {"key": "gioi_tinh", "label": "Dành cho", "kind": "radio", "values": ["Nam", "Nữ"]},
              _o_so("so_tang", "Số tầng", 1, 9)]

    @property
    def bo_quan_ly(self): return self.he_thong.toa_nha

    def gia_tri_dong(self, b):
        phong = self.bo_quan_ly.phong_cua_toa(b.ma)
        used = sum(self.he_thong.phong.so_nguoi_o(r.ma) for r in phong)
        return b.ma, b.ten_goi, b.gioi_tinh, b.so_tang, len(phong), f"{used}/{sum(r.suc_chua for r in phong)}"

    def tao(self, du_lieu): return self.bo_quan_ly.add(self.bo_quan_ly.tao_tu_form(du_lieu))

    def sua(self, key, du_lieu):
        du_lieu["ma"] = key
        return self.bo_quan_ly.update(self.bo_quan_ly.tao_tu_form(du_lieu))


# =============================================================================== Phòng
class TabPhong(TabQuanLy):
    TIEU_DE, TEN_DOI_TUONG = "Phòng", "phòng"
    NHAN_BO_LOC = "Tòa"
    CAC_COT = [("ma", "Mã phòng", 80), ("building", "Tòa", 60), ("tang", "Tầng", 50), ("type", "Loại", 80),
               ("suc_chua", "Số chỗ", 60), ("occ", "Đang ở", 60), ("free", "Còn trống", 70), ("trang_thai", "Trạng thái", 90)]
    CAC_TRUONG = [{"key": "ma_toa", "label": "Tòa", "kind": "combo"},
              {"key": "ma", "label": "Mã phòng"}, _o_so("tang", "Tầng", 1, 9), _o_so("suc_chua", "Số chỗ", 1, cau_hinh.SUC_CHUA_TOI_DA),
              {"key": "loai_phong", "label": "Loại phòng", "kind": "combo", "values": list(cau_hinh.LOAI_PHONG), "default": "Thường"},
              {"key": "trang_thai", "label": "Trạng thái", "kind": "combo", "values": list(Phong.CAC_TRANG_THAI), "default": "Hoạt động"}]

    @property
    def bo_quan_ly(self): return self.he_thong.phong

    def cap_nhat_lua_chon(self):
        ids = sorted(b.ma for b in self.he_thong.toa_nha.all())
        self.o_loc["values"] = [self.LOC_TAT_CA] + ids
        self.bieu_mau.dat_danh_sach("ma_toa", ids)

    def khop_bo_loc(self, phong_dang_xet, value): return phong_dang_xet.ma_toa == value

    def gia_tri_dong(self, r):
        occ = self.bo_quan_ly.so_nguoi_o(r.ma)
        return r.ma, r.ma_toa, r.tang, r.loai_phong, r.suc_chua, occ, r.suc_chua - occ, r.trang_thai

    def mau_dong(self, r):
        if r.trang_thai != "Hoạt động":
            return "muted"
        return "danger" if self.bo_quan_ly.cho_trong(r) <= 0 else ""

    def tao(self, du_lieu): return self.bo_quan_ly.add(self.bo_quan_ly.tao_tu_form(du_lieu))

    def sua(self, key, du_lieu):
        du_lieu["ma"] = key
        return self.bo_quan_ly.update(self.bo_quan_ly.tao_tu_form(du_lieu))

    def sau_khi_xoa_form(self):
        self.bieu_mau.vars["trang_thai"].set("Hoạt động")
        self.bieu_mau.vars["loai_phong"].set("Thường")


# =============================================================================== Sinh viên
class TabSinhVien(TabQuanLy):
    TIEU_DE, TEN_DOI_TUONG = "Sinh viên", "sinh viên"
    NHAN_BO_LOC = "Giới tính"
    TIEU_DE_CSV = ["ma", "ho_ten", "gioi_tinh", "ngay_sinh", "sdt", "email", "lop", "que_quan"]
    CAC_COT = [("ma", "MSSV", 90), ("ten_goi", "Họ tên", 160), ("gioi_tinh", "Giới tính", 70), ("ngay_sinh", "Ngày sinh", 90),
               ("class", "Lớp", 80), ("sdt", "Điện thoại", 100), ("email", "Email", 190), ("room", "Phòng", 70)]
    CAC_TRUONG = [{"key": "ma", "label": "MSSV"}, {"key": "ho_ten", "label": "Họ tên"},
              {"key": "gioi_tinh", "label": "Giới tính", "kind": "radio", "values": ["Nam", "Nữ"]},
              {"key": "ngay_sinh", "label": "Ngày sinh", "kind": "ngay"}, {"key": "lop", "label": "Lớp"},
              {"key": "sdt", "label": "Điện thoại"}, {"key": "email", "label": "Email"},
              {"key": "que_quan", "label": "Quê quán", "required": False}]

    @property
    def bo_quan_ly(self): return self.he_thong.sinh_vien

    def cap_nhat_lua_chon(self):
        self.o_loc["values"] = [self.LOC_TAT_CA, "Nam", "Nữ"]

    def khop_bo_loc(self, s, value): return s.gioi_tinh == value

    def gia_tri_dong(self, s):
        c = self.he_thong.hop_dong.hieu_luc_cua_sv(s.ma)
        return s.ma, s.ho_ten, s.gioi_tinh, v.sang_hien_thi(s.ngay_sinh), s.lop, s.sdt, s.email, c.ma_phong if c else "—"

    def doi_tuong_ra_form(self, s):
        d = s.thanh_dict()
        d["ngay_sinh"] = v.sang_hien_thi(s.ngay_sinh)
        return d

    def tao(self, du_lieu): return self.bo_quan_ly.add(self.bo_quan_ly.tao_tu_form(du_lieu))

    def sua(self, key, du_lieu):
        du_lieu["ma"] = key
        return self.bo_quan_ly.update(self.bo_quan_ly.tao_tu_form(du_lieu))

    def thong_bao_xoa(self, key):
        deps = self.bo_quan_ly.rang_buoc_lien_quan(key)
        return (f"Xóa sinh viên {key}?\nSẽ xóa kèm {len(deps['hop_dong'])} hợp đồng đã kết thúc, "
                f"{len(deps['vi_pham'])} vi phạm và {len(deps['tai_khoan'])} tài khoản liên quan.")

    # ---- nhập / xuất CSV
    def dung_thanh_phu(self, bar):
        ttk.Button(bar, text="Nhập CSV", command=self.nhap_csv).grid(row=0, column=0, padx=2)
        ttk.Button(bar, text="Xuất CSV", command=self.xuat_csv).grid(row=0, column=1, padx=2)

    def xuat_csv(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", initialfile="sinh_vien.csv",
                                            initialdir=cau_hinh.THU_MUC_XUAT if os.path.isdir(cau_hinh.THU_MUC_XUAT) else None,
                                            filetypes=[("CSV", "*.csv")])
        if not path:
            return
        cac_dong = [[s.ma, s.ho_ten, s.gioi_tinh, v.sang_hien_thi(s.ngay_sinh), s.sdt, s.email, s.lop, s.que_quan]
                for s in self.lay_ket_qua_tim()]
        ok, _ = chay_an_toan(self, xuat_file.xuat_csv, path, self.TIEU_DE_CSV, cac_dong)
        if ok:
            thong_bao(self, f"Đã xuất {len(cac_dong)} sinh viên ra:\n{path}")

    def nhap_csv(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8-sig", newline="") as f:
                cac_dong = list(csv.DictReader(f))
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            chay_an_toan(self, self._nem_loi, LoiNghiepVu(f"Không đọc được file CSV: {exc}"))
            return
        added, loi = self.bo_quan_ly.nhap_cac_dong(cac_dong)
        msg = f"Đã nhập {added}/{len(cac_dong)} sinh viên."
        if loi:
            msg += f"\n\n{len(loi)} dòng bị bỏ qua:\n" + "\n".join(loi[:12])
            if len(loi) > 12:
                msg += f"\n... và {len(loi) - 12} lỗi khác."
        thong_bao(self, msg, "Kết quả nhập CSV")
        self._xong(f"Nhập CSV: thêm {added} sinh viên.")

    @staticmethod
    def _nem_loi(exc):
        raise exc


# =============================================================================== Hợp đồng / xếp phòng
class TabHopDong(TabQuanLy):
    TIEU_DE, TEN_DOI_TUONG = "Hợp đồng", "hợp đồng"
    NHAN_BO_LOC = "Trạng thái"
    TRUONG_KHOA = None
    CAC_COT = [("ma", "Mã HĐ", 70), ("sid", "MSSV", 85), ("ten_goi", "Họ tên", 150), ("room", "Phòng", 70),
               ("start", "Bắt đầu", 85), ("end", "Kết thúc", 85), ("left", "Còn (ngày)", 80),
               ("tien_coc", "Tiền cọc", 90), ("state", "Trạng thái", 100)]
    CAC_TRUONG = [{"key": "student", "label": "Sinh viên", "kind": "combo", "width": 30},
              {"key": "room", "label": "Phòng", "kind": "combo", "width": 30},
              {"key": "ngay_bat_dau", "label": "Ngày bắt đầu", "kind": "ngay"},
              {"key": "ngay_ket_thuc", "label": "Ngày kết thúc", "kind": "ngay"},
              {"key": "tien_coc", "label": "Tiền cọc (đ)", "required": False}]

    @property
    def bo_quan_ly(self): return self.he_thong.hop_dong

    def dung_nut(self, bar):
        specs = [("Xếp phòng", self.khi_them, "Accent.TButton"), ("Gia hạn", self.khi_gia_han, "TButton"),
                 ("Chuyển phòng", self.khi_chuyen_phong, "TButton"), ("Kết thúc HĐ", self.khi_ket_thuc, "TButton"),
                 ("Kết thúc HĐ quá hạn", self.khi_ket_thuc_qua_han, "TButton"), ("Xóa HĐ", self.khi_xoa, "Danger.TButton"),
                 ("Làm mới form", self.xoa_form, "TButton")]
        for i, (text, cmd, style) in enumerate(specs):
            ttk.Button(bar, text=text, style=style, command=cmd).grid(row=i // 2, column=i % 2, padx=2, pady=2, sticky="ew")

    def them_ben_canh(self, side):
        ttk.Label(side, wraplength=300, style="Muted.TLabel", justify="left",
                  text="Chọn sinh viên → danh sách phòng tự lọc theo giới tính tòa và còn chỗ trống. "
                       "Chọn một dòng trong bảng để gia hạn, chuyển phòng hoặc kết thúc.").grid(row=2, column=0, pady=(8, 0))
        self.bieu_mau.khi_thay_doi("student", self._khi_doi_sinh_vien)

    def cap_nhat_lua_chon(self):
        self.o_loc["values"] = [self.LOC_TAT_CA, "Hiệu lực", "Sắp hết hạn", "Quá hạn", "Đã kết thúc"]
        free = [s for s in self.he_thong.sinh_vien.all() if not self.he_thong.hop_dong.hieu_luc_cua_sv(s.ma)]
        self.bieu_mau.dat_danh_sach("student", [_nhan_sinh_vien(s) for s in sorted(free, key=lambda s: s.ma)])
        self._khi_doi_sinh_vien()

    def _nhan_phong(self, r):
        return f"{r.ma} ({r.loai_phong}, còn {self.he_thong.phong.cho_trong(r)} chỗ)"

    def _khi_doi_sinh_vien(self):
        sid = lay_tu_dau(self.bieu_mau.get()["student"])
        sinh_vien_dang_xet = self.he_thong.sinh_vien.get(sid)
        phong = self.he_thong.phong.phong_con_cho(gioi_tinh=sinh_vien_dang_xet.gioi_tinh if sinh_vien_dang_xet else None)
        self.bieu_mau.dat_danh_sach("room", [self._nhan_phong(r) for r in phong])

    def chon_san_phong(self, ma_phong: str, mssv: str = None):
        """Được gọi từ sơ đồ tầng: chọn sẵn phòng (và sinh viên nếu có)."""
        phong_dang_xet = self.he_thong.phong.get(ma_phong)
        if phong_dang_xet:
            self.xoa_form()
            sv = self.he_thong.sinh_vien.get(mssv) if mssv else None
            if sv is not None:
                self.bieu_mau.set({"student": _nhan_sinh_vien(sv)})
            self.bieu_mau.dat_danh_sach("room", [self._nhan_phong(r) for r in self.he_thong.phong.phong_con_cho()])
            self.bieu_mau.set({"room": self._nhan_phong(phong_dang_xet)})
            self._ngay_mac_dinh()

    def _ngay_mac_dinh(self):
        hom_nay = date.today()
        self.bieu_mau.set({"ngay_bat_dau": hom_nay.strftime(cau_hinh.DINH_DANG_NGAY),
                       "ngay_ket_thuc": (hom_nay + timedelta(days=180)).strftime(cau_hinh.DINH_DANG_NGAY)})

    def sau_khi_xoa_form(self):
        self._ngay_mac_dinh()
        self.bieu_mau.vars["tien_coc"].set(str(cau_hinh.TIEN_COC_MAC_DINH))

    def lay_ket_qua_tim(self):
        cac_muc = super().lay_ket_qua_tim()
        return cac_muc

    def khop_bo_loc(self, c, value): return c.trang_thai_hd() == value

    def van_ban_them(self, c):
        s = self.he_thong.sinh_vien.get(c.mssv)
        return s.chuoi_tim_kiem() if s else ""

    def khoa_sap_xep(self, c): return c.ma

    def gia_tri_dong(self, c):
        s = self.he_thong.sinh_vien.get(c.mssv)
        left = c.so_ngay_con() if c.dang_hieu_luc else "—"
        return (c.ma, c.mssv, s.ho_ten if s else "?", c.ma_phong, v.sang_hien_thi(c.ngay_bat_dau),
                v.sang_hien_thi(c.ngay_ket_thuc), left, f"{c.tien_coc:,}", c.trang_thai_hd())

    def mau_dong(self, c):
        return {"Sắp hết hạn": "warn", "Quá hạn": "danger", "Đã kết thúc": "muted"}.get(c.trang_thai_hd(), "")

    def doi_tuong_ra_form(self, c):
        s = self.he_thong.sinh_vien.get(c.mssv)
        return {"student": f"{c.mssv} - {s.ho_ten if s else ''}", "room": c.ma_phong,
                "ngay_bat_dau": v.sang_hien_thi(c.ngay_bat_dau), "ngay_ket_thuc": v.sang_hien_thi(c.ngay_ket_thuc),
                "tien_coc": str(c.tien_coc)}

    # ---- nghiệp vụ
    def tao(self, du_lieu):
        return self.bo_quan_ly.xep_phong(lay_tu_dau(du_lieu["student"]), lay_tu_dau(du_lieu["room"]),
                                            du_lieu["ngay_bat_dau"], du_lieu["ngay_ket_thuc"], du_lieu["tien_coc"])

    def khi_ket_thuc_qua_han(self):
        """Kết thúc hàng loạt các hợp đồng đã quá hạn để trả lại chỗ trống."""
        so = sum(1 for h in self.bo_quan_ly.all() if h.dang_hieu_luc and h.so_ngay_con() < 0)
        if so == 0:
            thong_bao(self, "Không có hợp đồng nào quá hạn.")
            return
        if xac_nhan(self, f"Có {so} hợp đồng đã quá hạn nhưng vẫn đang chiếm chỗ.\nKết thúc tất cả để giải phóng chỗ?"):
            ok, ds = chay_an_toan(self, self.bo_quan_ly.ket_thuc_qua_han)
            if ok:
                self._xong(f"Đã kết thúc {len(ds)} hợp đồng quá hạn.")

    def khi_gia_han(self):
        key = self.yeu_cau_chon_dong()
        if key is None:
            return
        res = HopThoaiNhap.hoi(self, "Gia hạn hợp đồng", [{"key": "end", "label": "Ngày kết thúc mới", "kind": "ngay"}],
                             message=f"Gia hạn hợp đồng {key} (hiện hết hạn {v.sang_hien_thi(self.bo_quan_ly.get(key).ngay_ket_thuc)}).")
        if res:
            ok, _ = chay_an_toan(self, self.bo_quan_ly.gia_han, key, res["end"])
            if ok:
                self._xong(f"Đã gia hạn hợp đồng {key}.")

    def khi_chuyen_phong(self):
        key = self.yeu_cau_chon_dong()
        if key is None:
            return
        c = self.bo_quan_ly.get(key)
        sinh_vien_dang_xet = self.he_thong.sinh_vien.get(c.mssv)
        phong = [self._nhan_phong(r) for r in self.he_thong.phong.phong_con_cho(sinh_vien_dang_xet.gioi_tinh if sinh_vien_dang_xet else None)
                 if r.ma != c.ma_phong]
        if not phong:
            chay_an_toan(self, self._nem_loi, LoiNghiepVu("Không có phòng nào còn chỗ để chuyển."))
            return
        res = HopThoaiNhap.hoi(self, "Chuyển phòng", [{"key": "room", "label": "Phòng mới", "kind": "combo", "values": phong, "width": 32}],
                             message=f"Chuyển sinh viên {c.mssv} khỏi phòng {c.ma_phong}.")
        if res:
            ok, _ = chay_an_toan(self, self.bo_quan_ly.chuyen_phong, key, lay_tu_dau(res["room"]))
            if ok:
                self._xong(f"Đã chuyển phòng cho hợp đồng {key}.")

    def khi_ket_thuc(self):
        key = self.yeu_cau_chon_dong()
        if key is None:
            return
        if xac_nhan(self, f"Kết thúc hợp đồng {key}? Sinh viên sẽ được xem là đã trả phòng."):
            ok, _ = chay_an_toan(self, self.bo_quan_ly.ket_thuc_hop_dong, key)
            if ok:
                self._xong(f"Đã kết thúc hợp đồng {key}.")

    @staticmethod
    def _nem_loi(exc):
        raise exc

    def sua(self, key, du_lieu):          # không dùng nút Cập nhật ở tab này
        raise LoiNghiepVu("Dùng các nút Gia hạn / Chuyển phòng / Kết thúc để thay đổi hợp đồng.")


# =============================================================================== Hóa đơn điện nước
class TabHoaDon(TabQuanLy):
    TIEU_DE, TEN_DOI_TUONG = "Hóa đơn", "hóa đơn"
    NHAN_BO_LOC = "Trạng thái"
    TAT_CA_THANG = "Tất cả tháng"
    TRUONG_KHOA = None
    CAC_COT = [("ma", "Mã HĐ", 75), ("room", "Phòng", 70), ("thang", "Tháng", 70), ("elec", "Điện (kWh)", 80),
               ("water", "Nước (m3)", 80), ("occ", "Người", 50), ("tong", "Tổng tiền", 100),
               ("da_tra", "Đã thanh toán", 100), ("con_no", "Còn nợ", 90), ("trang_thai", "Trạng thái", 120)]
    CAC_TRUONG = [{"key": "room", "label": "Phòng", "kind": "combo", "width": 26},
              {"key": "thang", "label": "Tháng (MM/yyyy)"},
              {"key": "dien_cu", "label": "Điện cũ (kWh)", "required": False},
              {"key": "dien_moi", "label": "Điện mới (kWh)"},
              {"key": "nuoc_cu", "label": "Nước cũ (m3)", "required": False},
              {"key": "nuoc_moi", "label": "Nước mới (m3)"}]

    @property
    def bo_quan_ly(self): return self.he_thong.hoa_don

    def dung_nut(self, bar):
        specs = [("Lập hóa đơn", self.khi_them, "Accent.TButton"), ("Sửa chỉ số", self.khi_cap_nhat, "TButton"),
                 ("Thanh toán", self.khi_thanh_toan, "TButton"), ("Tính thử", self.khi_tinh_thu, "TButton"),
                 ("Xuất PDF/TXT", self.khi_xuat, "TButton"), ("Xóa", self.khi_xoa, "Danger.TButton"),
                 ("Làm mới form", self.xoa_form, "TButton")]
        for i, (text, cmd, style) in enumerate(specs):
            ttk.Button(bar, text=text, style=style, command=cmd).grid(row=i // 2, column=i % 2, padx=2, pady=2, sticky="ew")

    def dung_thanh_phu(self, bar):
        """Bộ chọn tháng: xem hóa đơn từng tháng cho dễ theo dõi ai đã đóng / chưa đóng."""
        self.bien_thang = tk.StringVar(value=self.TAT_CA_THANG)
        ttk.Label(bar, text="Tháng:").grid(row=0, column=0, padx=(0, 4))
        ttk.Button(bar, text="<", width=3, command=lambda: self._doi_thang(1)).grid(row=0, column=1)
        self.o_thang = ttk.Combobox(bar, textvariable=self.bien_thang, state="readonly", width=13, values=[self.TAT_CA_THANG])
        self.o_thang.grid(row=0, column=2, padx=2)
        self.o_thang.bind("<<ComboboxSelected>>", lambda e: self.tai_lai())
        ttk.Button(bar, text=">", width=3, command=lambda: self._doi_thang(-1)).grid(row=0, column=3)
        ttk.Button(bar, text="DS chưa đóng", command=self.khi_ds_chua_dong).grid(row=0, column=4, padx=(8, 0))

    def them_ben_canh(self, side):
        self.preview = ttk.Label(side, wraplength=300, justify="left", text="", foreground=cau_hinh.MAU_CHINH)
        self.preview.grid(row=2, column=0, pady=(8, 0), sticky="w")
        khung_tk = ttk.LabelFrame(side, text="Tổng kết theo tháng", padding=6)
        khung_tk.grid(row=3, column=0, pady=(8, 0), sticky="ew")
        self.nhan_tong_ket = ttk.Label(khung_tk, wraplength=290, justify="left", text="")
        self.nhan_tong_ket.grid(row=0, column=0, sticky="w")
        self.bieu_mau.khi_thay_doi("room", self._tu_dien_chi_so)
        self.bieu_mau.khi_thay_doi("thang", self._tu_dien_chi_so)

    def cap_nhat_lua_chon(self):
        self.o_loc["values"] = [self.LOC_TAT_CA, "Chưa thanh toán", "Thanh toán 1 phần", "Đã thanh toán"]
        cac_thang = [v.nhan_thang(t) for t in sorted({b.thang for b in self.bo_quan_ly.all()}, reverse=True)]
        self.o_thang["values"] = [self.TAT_CA_THANG] + cac_thang
        if not getattr(self, "_da_chon_thang", False):          # lần đầu: mở sẵn tháng hiện tại
            self._da_chon_thang = True
            thang_nay = v.nhan_thang(date.today().strftime("%Y-%m"))
            self.bien_thang.set(thang_nay if thang_nay in cac_thang else (cac_thang[0] if cac_thang else self.TAT_CA_THANG))
        elif self.bien_thang.get() not in [self.TAT_CA_THANG] + cac_thang:
            self.bien_thang.set(self.TAT_CA_THANG)
        phong = [r for r in self.he_thong.phong.all() if self.he_thong.phong.so_nguoi_o(r.ma) > 0]
        self.bieu_mau.dat_danh_sach("room", [f"{r.ma} ({self.he_thong.phong.so_nguoi_o(r.ma)} người)" for r in sorted(phong, key=lambda r: r.ma)])

    def sau_khi_xoa_form(self):
        self.bieu_mau.vars["thang"].set(date.today().strftime("%m/%Y"))
        self.preview.configure(text="")

    def _tu_dien_chi_so(self):
        """Tự điền chỉ số cũ từ hóa đơn kỳ trước khi chọn phòng/tháng (chỉ khi không đang sửa hóa đơn)."""
        if self.khoa_dang_chon:
            return
        du_lieu = self.bieu_mau.get()
        ma_phong = lay_tu_dau(du_lieu["room"])
        if not ma_phong or not self.he_thong.phong.exists(ma_phong):
            return
        try:
            thang = v.doc_thang(du_lieu["thang"])
        except LoiKTX:
            return
        e, w = self.he_thong.hoa_don.chi_so_ky_truoc(ma_phong, thang)
        self.bieu_mau.set({"dien_cu": str(e), "nuoc_cu": str(w)})

    def khop_bo_loc(self, b, value): return b.trang_thai == value
    def khoa_sap_xep(self, b): return (b.thang, b.ma_phong)

    # ---- lọc và tổng kết theo tháng
    def _thang_dang_loc(self):
        """Tháng đang chọn dạng 'YYYY-MM', hoặc None nếu xem tất cả các tháng."""
        gia_tri = self.bien_thang.get()
        if not gia_tri or gia_tri == self.TAT_CA_THANG:
            return None
        try:
            return v.doc_thang(gia_tri)
        except LoiKTX:
            return None

    def lay_ket_qua_tim(self):
        thang = self._thang_dang_loc()
        return [b for b in super().lay_ket_qua_tim() if thang is None or b.thang == thang]

    def tai_lai(self):
        super().tai_lai()
        self._cap_nhat_tong_ket()

    def _cap_nhat_tong_ket(self):
        thang = self._thang_dang_loc()
        tk = stats.tong_ket_hoa_don(self.he_thong, thang)
        tieu_de = f"Tháng {v.nhan_thang(thang)}" if thang else "Tất cả các tháng"
        dong = [f"{tieu_de}: {tk['so_hoa_don']} hóa đơn",
                f"Đã đóng đủ: {tk['da_dong']} phòng",
                f"Đóng 1 phần: {tk['mot_phan']} phòng",
                f"Chưa đóng: {tk['chua_dong']} phòng",
                f"Phải thu: {tk['phai_thu']:,} đ | Đã thu: {tk['da_thu']:,} đ",
                f"Còn nợ: {tk['con_no']:,} đ"]
        if tk["phong_con_no"]:
            hien = ", ".join(tk["phong_con_no"][:10]) + (f" ... (+{len(tk['phong_con_no']) - 10})" if len(tk["phong_con_no"]) > 10 else "")
            dong.append(f"Phòng còn nợ: {hien}")
        self.nhan_tong_ket.configure(text="\n".join(dong))

    def _doi_thang(self, buoc):
        """Chuyển sang tháng trước (buoc=1) hoặc tháng sau (buoc=-1)."""
        cac_gia_tri = list(self.o_thang["values"])
        if len(cac_gia_tri) < 2:
            return
        hien = self.bien_thang.get()
        vi_tri = cac_gia_tri.index(hien) if hien in cac_gia_tri else 0
        vi_tri = min(max(vi_tri + buoc, 1), len(cac_gia_tri) - 1)
        self.bien_thang.set(cac_gia_tri[vi_tri])
        self.tai_lai()

    def khi_ds_chua_dong(self):
        """Cửa sổ liệt kê từng sinh viên thuộc các phòng còn nợ trong tháng đang chọn."""
        thang = self._thang_dang_loc()
        ds = stats.sv_chua_dong(self.he_thong, thang)
        nhan_thang = f"tháng {v.nhan_thang(thang)}" if thang else "tất cả các tháng"
        if not ds:
            thong_bao(self, f"Không có phòng nào còn nợ trong {nhan_thang}.")
            return
        cua_so = tk.Toplevel(self)
        cua_so.title(f"Danh sách chưa đóng đủ - {nhan_thang}")
        cua_so.geometry("820x440")
        cua_so.columnconfigure(0, weight=1)
        cua_so.rowconfigure(1, weight=1)
        ttk.Label(cua_so, text=f"Sinh viên thuộc phòng còn nợ ({nhan_thang}). Phần của mỗi người = tổng hóa đơn / số người ở.",
                  wraplength=780).grid(row=0, column=0, padx=8, pady=(8, 2), sticky="w")
        khung, bang = bang_co_cuon(cua_so, [("phong", "Phòng", 70), ("thang", "Tháng", 70), ("sv", "Sinh viên", 230),
                                            ("phan", "Phần mỗi người (đ)", 130), ("no", "Phòng còn nợ (đ)", 130),
                                            ("tt", "Trạng thái", 120)])
        khung.grid(row=1, column=0, padx=8, pady=4, sticky="nsew")
        bang.load([(f"{r['ma_hoa_don']}-{i}",
                    (r["ma_phong"], v.nhan_thang(r["thang"]), f"{r['ho_ten']} ({r['mssv']})" if r["mssv"] else r["ho_ten"],
                     f"{r['phan_moi_nguoi']:,}", f"{r['con_no_phong']:,}", r["trang_thai"]),
                    "danger" if r["trang_thai"] == "Chưa thanh toán" else "warn") for i, r in enumerate(ds)])

        def xuat():
            duong_dan = filedialog.asksaveasfilename(parent=cua_so, defaultextension=".csv", initialfile="chua_dong.csv",
                                                     filetypes=[("CSV", "*.csv")])
            if duong_dan:
                ok, _ = chay_an_toan(cua_so, xuat_file.xuat_csv, duong_dan,
                                     ["Phòng", "Tháng", "MSSV", "Họ tên", "Phần mỗi người", "Phòng còn nợ", "Trạng thái"],
                                     [[r["ma_phong"], v.nhan_thang(r["thang"]), r["mssv"], r["ho_ten"], r["phan_moi_nguoi"],
                                       r["con_no_phong"], r["trang_thai"]] for r in ds])
                if ok:
                    thong_bao(cua_so, f"Đã xuất {len(ds)} dòng ra:\n{duong_dan}")
        ttk.Button(cua_so, text="Xuất CSV", command=xuat).grid(row=2, column=0, pady=(2, 8))

    def gia_tri_dong(self, b):
        return (b.ma, b.ma_phong, v.nhan_thang(b.thang), b.dien_moi - b.dien_cu, b.nuoc_moi - b.nuoc_cu,
                b.so_nguoi, f"{b.tong:,}", f"{b.da_tra:,}", f"{b.con_no:,}", b.trang_thai)

    def mau_dong(self, b):
        return {"Chưa thanh toán": "danger", "Thanh toán 1 phần": "warn", "Đã thanh toán": "ok"}[b.trang_thai]

    def doi_tuong_ra_form(self, b):
        return {"room": b.ma_phong, "thang": v.nhan_thang(b.thang), "dien_cu": str(b.dien_cu),
                "dien_moi": str(b.dien_moi), "nuoc_cu": str(b.nuoc_cu), "nuoc_moi": str(b.nuoc_moi)}

    def khi_chon_dong(self, b):
        ten = ", ".join(s.ho_ten for s in self.he_thong.phong.ds_nguoi_o(b.ma_phong)) or "(phòng trống)"
        self.preview.configure(text=(f"Phí ở: {b.tien_phong:,} đ | Điện: {b.tien_dien:,} đ | Nước: {b.tien_nuoc:,} đ\n"
                                     f"Tổng: {b.tong:,} đ | Mỗi người: {b.moi_nguoi_dong:,} đ\nNgười ở hiện tại: {ten}"))

    def tao(self, d):
        hd = self.bo_quan_ly.lap_hoa_don(lay_tu_dau(d["room"]), d["thang"], d["dien_moi"], d["nuoc_moi"],
                                      d["dien_cu"], d["nuoc_cu"])
        self.bien_thang.set(v.nhan_thang(hd.thang))              # chuyển sang tháng vừa lập để thấy ngay hóa đơn
        return hd

    def sua(self, key, d):
        return self.bo_quan_ly.sua_chi_so(key, d["dien_cu"], d["dien_moi"], d["nuoc_cu"], d["nuoc_moi"])

    def khi_tinh_thu(self):
        def calc():
            d = self.bieu_mau.get()
            phong_dang_xet = self.he_thong.phong.bat_buoc(lay_tu_dau(d["room"]))
            occ = self.he_thong.phong.so_nguoi_o(phong_dang_xet.ma)
            cac_khoan = self.bo_quan_ly.tinh_tien(phong_dang_xet, occ, v.doc_so_nguyen(d["dien_cu"] or 0, "Điện cũ", 0),
                                          v.doc_so_nguyen(d["dien_moi"], "Điện mới", 0),
                                          v.doc_so_nguyen(d["nuoc_cu"] or 0, "Nước cũ", 0),
                                          v.doc_so_nguyen(d["nuoc_moi"], "Nước mới", 0))
            return cac_khoan, occ
        ok, res = chay_an_toan(self, calc)
        if ok:
            cac_khoan, occ = res
            self.preview.configure(text=(f"Dự kiến ({occ} người): phí ở {cac_khoan['tien_phong']:,} + điện {cac_khoan['tien_dien']:,} + "
                                         f"nước {cac_khoan['tien_nuoc']:,} = {cac_khoan['tong']:,} đ\nMỗi người ≈ {round(cac_khoan['tong'] / occ):,} đ"))

    def khi_thanh_toan(self):
        key = self.yeu_cau_chon_dong()
        if key is None:
            return
        hoa_don_dang_xet = self.bo_quan_ly.get(key)
        res = HopThoaiNhap.hoi(self, "Ghi nhận thanh toán", [{"key": "amount", "label": "Số tiền (đ)", "default": ""}],
                             message=f"Hóa đơn {key} - còn nợ {hoa_don_dang_xet.con_no:,} đ.")
        if res:
            ok, _ = chay_an_toan(self, self.bo_quan_ly.thanh_toan, key, res["amount"])
            if ok:
                self._xong(f"Đã ghi nhận thanh toán cho hóa đơn {key}.")

    def khi_xuat(self):
        key = self.yeu_cau_chon_dong()
        if key is None:
            return
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".pdf", initialfile=f"{key}.pdf",
                                            filetypes=[("PDF", "*.pdf"), ("Văn bản", "*.txt")])
        if path:
            ok, _ = chay_an_toan(self, xuat_file.xuat_hoa_don_tu_dong, self.he_thong, self.bo_quan_ly.get(key), path)
            if ok:
                thong_bao(self, f"Đã xuất hóa đơn ra:\n{path}")


# =============================================================================== Vi phạm
class TabViPham(TabQuanLy):
    TIEU_DE, TEN_DOI_TUONG = "Vi phạm", "vi phạm"
    NHAN_BO_LOC = "Loại"
    TRUONG_KHOA = None
    CAC_COT = [("ma", "Mã", 65), ("sid", "MSSV", 85), ("ten_goi", "Họ tên", 150), ("ngay", "Ngày", 85),
               ("cat", "Loại vi phạm", 120), ("sev", "Mức độ", 60), ("tien_phat", "Tiền phạt", 85),
               ("recent", "Số lần gần đây", 95), ("ghi_chu", "Ghi chú", 160)]
    CAC_TRUONG = [{"key": "student", "label": "Sinh viên", "kind": "combo", "width": 30},
              {"key": "ngay", "label": "Ngày vi phạm", "kind": "ngay"},
              {"key": "loai_vi_pham", "label": "Loại vi phạm", "kind": "combo", "values": cau_hinh.CAC_LOAI_VI_PHAM},
              {"key": "muc_do", "label": "Mức độ (1-3)", "kind": "radio", "values": ["1", "2", "3"]},
              {"key": "tien_phat", "label": "Tiền phạt (đ)", "required": False},
              {"key": "ghi_chu", "label": "Ghi chú", "kind": "text", "required": False}]

    @property
    def bo_quan_ly(self): return self.he_thong.vi_pham

    def cap_nhat_lua_chon(self):
        self.o_loc["values"] = [self.LOC_TAT_CA] + cau_hinh.CAC_LOAI_VI_PHAM
        self.bieu_mau.dat_danh_sach("student", [_nhan_sinh_vien(s) for s in sorted(self.he_thong.sinh_vien.all(), key=lambda s: s.ma)])

    def them_ben_canh(self, side):
        ttk.Label(side, wraplength=300, style="Muted.TLabel", justify="left",
                  text=f"Để trống tiền phạt: hệ thống tự gợi ý theo mức độ (1: {cau_hinh.MUC_PHAT[1]:,} đ, "
                       f"2: {cau_hinh.MUC_PHAT[2]:,} đ, 3: {cau_hinh.MUC_PHAT[3]:,} đ). "
                       f"Từ {cau_hinh.SO_VI_PHAM_CANH_BAO} vi phạm trong {cau_hinh.SO_NGAY_XET_VI_PHAM} ngày sẽ bị cảnh báo (dòng vàng)."
                  ).grid(row=2, column=0, pady=(8, 0))

    def sau_khi_xoa_form(self):
        self.bieu_mau.set({"ngay": date.today().strftime(cau_hinh.DINH_DANG_NGAY)})

    def khop_bo_loc(self, x, value): return x.loai_vi_pham == value

    def van_ban_them(self, x):
        s = self.he_thong.sinh_vien.get(x.mssv)
        return s.chuoi_tim_kiem() if s else ""

    def khoa_sap_xep(self, x): return x.ngay + x.ma

    def gia_tri_dong(self, x):
        s = self.he_thong.sinh_vien.get(x.mssv)
        return (x.ma, x.mssv, s.ho_ten if s else "?", v.sang_hien_thi(x.ngay), x.loai_vi_pham, x.muc_do,
                f"{x.tien_phat:,}", self.bo_quan_ly.so_lan_gan_day(x.mssv), x.ghi_chu)

    def mau_dong(self, x):
        return "warn" if self.bo_quan_ly.so_lan_gan_day(x.mssv) >= cau_hinh.SO_VI_PHAM_CANH_BAO else ""

    def doi_tuong_ra_form(self, x):
        s = self.he_thong.sinh_vien.get(x.mssv)
        return {"student": f"{x.mssv} - {s.ho_ten if s else ''}", "ngay": v.sang_hien_thi(x.ngay),
                "loai_vi_pham": x.loai_vi_pham, "muc_do": str(x.muc_do), "tien_phat": str(x.tien_phat), "ghi_chu": x.ghi_chu}

    def _data(self, d):
        d = dict(d)
        d["mssv"] = lay_tu_dau(d.pop("student"))
        return d

    def tao(self, d): return self.bo_quan_ly.add(self.bo_quan_ly.tao_tu_form(self._data(d)))
    def sua(self, key, d): return self.bo_quan_ly.update(self.bo_quan_ly.tao_tu_form(self._data(d), key))


# =============================================================================== Tài sản trong phòng
class TabTaiSan(TabQuanLy):
    TIEU_DE, TEN_DOI_TUONG = "Tài sản", "tài sản"
    NHAN_BO_LOC = "Tình trạng"
    TRUONG_KHOA = None
    CAC_COT = [("ma", "Mã", 65), ("ma_phong", "Phòng", 70), ("ten_tai_san", "Tên tài sản", 150), ("so_luong", "SL", 45),
               ("tinh_trang", "Tình trạng", 90), ("ngay_nhap", "Ngày nhập", 90), ("don_gia", "Đơn giá (đ)", 95),
               ("gia_tri", "Thành tiền (đ)", 105), ("ghi_chu", "Ghi chú", 150)]
    CAC_TRUONG = [{"key": "ma_phong", "label": "Phòng", "kind": "combo", "width": 28},
                  {"key": "ten_tai_san", "label": "Tên tài sản", "kind": "combo", "readonly": False,
                   "values": cau_hinh.GOI_Y_TAI_SAN, "width": 28},
                  _o_so("so_luong", "Số lượng", 1, 100),
                  {"key": "tinh_trang", "label": "Tình trạng", "kind": "combo", "values": cau_hinh.CAC_TINH_TRANG_TAI_SAN,
                   "default": "Tốt"},
                  {"key": "ngay_nhap", "label": "Ngày nhập", "kind": "ngay"},
                  {"key": "don_gia", "label": "Đơn giá (đ)", "required": False},
                  {"key": "ghi_chu", "label": "Ghi chú", "kind": "text", "required": False}]

    @property
    def bo_quan_ly(self): return self.he_thong.tai_san

    def dung_nut(self, bar):
        cac_nut = [("Thêm mới", self.khi_them, "Accent.TButton"), ("Cập nhật", self.khi_cap_nhat, "TButton"),
                   ("Báo hỏng", lambda: self.doi_tinh_trang("Hỏng"), "TButton"),
                   ("Đã sửa xong", lambda: self.doi_tinh_trang("Tốt"), "TButton"),
                   ("Xóa", self.khi_xoa, "Danger.TButton"), ("Làm mới form", self.xoa_form, "TButton")]
        for i, (text, cmd, style) in enumerate(cac_nut):
            ttk.Button(bar, text=text, style=style, command=cmd).grid(row=i // 2, column=i % 2, padx=2, pady=2, sticky="ew")

    def dung_thanh_phu(self, bar):
        ttk.Button(bar, text="Xuất CSV", command=self.xuat_csv).grid(row=0, column=0, padx=2)

    def cap_nhat_lua_chon(self):
        self.o_loc["values"] = [self.LOC_TAT_CA] + cau_hinh.CAC_TINH_TRANG_TAI_SAN
        self.bieu_mau.dat_danh_sach("ma_phong", sorted(p.ma for p in self.he_thong.phong.all()))

    def them_ben_canh(self, side):
        ttk.Label(side, wraplength=300, style="Muted.TLabel", justify="left",
                  text="Chọn một dòng rồi bấm 'Báo hỏng' hoặc 'Đã sửa xong' để đổi tình trạng. "
                       "Tài sản hỏng/đang sửa sẽ hiện ở mục Cảnh báo của tab Tổng quan. "
                       "Tên tài sản có thể chọn từ danh sách gợi ý hoặc tự gõ."
                  ).grid(row=2, column=0, pady=(8, 0))

    def sau_khi_xoa_form(self):
        self.bieu_mau.set({"ngay_nhap": date.today().strftime(cau_hinh.DINH_DANG_NGAY), "tinh_trang": "Tốt"})

    def khop_bo_loc(self, x, value): return x.tinh_trang == value
    def khoa_sap_xep(self, x): return (x.ma_phong, x.ma)

    def gia_tri_dong(self, x):
        return (x.ma, x.ma_phong, x.ten_tai_san, x.so_luong, x.tinh_trang, v.sang_hien_thi(x.ngay_nhap),
                f"{x.don_gia:,}", f"{x.gia_tri:,}", x.ghi_chu)

    def mau_dong(self, x):
        return {"Hỏng": "danger", "Đang sửa": "warn"}.get(x.tinh_trang, "")

    def doi_tuong_ra_form(self, x):
        return {"ma_phong": x.ma_phong, "ten_tai_san": x.ten_tai_san, "so_luong": str(x.so_luong),
                "tinh_trang": x.tinh_trang, "ngay_nhap": v.sang_hien_thi(x.ngay_nhap), "don_gia": str(x.don_gia),
                "ghi_chu": x.ghi_chu}

    def tao(self, d): return self.bo_quan_ly.add(self.bo_quan_ly.tao_tu_form(d))
    def sua(self, key, d): return self.bo_quan_ly.update(self.bo_quan_ly.tao_tu_form(d, key))

    def doi_tinh_trang(self, tinh_trang_moi):
        key = self.yeu_cau_chon_dong()
        if key is None:
            return
        ok, _ = chay_an_toan(self, self.bo_quan_ly.doi_tinh_trang, key, tinh_trang_moi)
        if ok:
            self._xong(f"Đã đổi tình trạng tài sản {key} thành '{tinh_trang_moi}'.")

    def xuat_csv(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", initialfile="tai_san.csv",
                                            filetypes=[("CSV", "*.csv")])
        if not path:
            return
        cac_dong = [[x.ma, x.ma_phong, x.ten_tai_san, x.so_luong, x.tinh_trang, v.sang_hien_thi(x.ngay_nhap), x.don_gia,
                     x.gia_tri, x.ghi_chu] for x in self.lay_ket_qua_tim()]
        ok, _ = chay_an_toan(self, xuat_file.xuat_csv, path, ["Mã", "Phòng", "Tên tài sản", "Số lượng", "Tình trạng",
                                                               "Ngày nhập", "Đơn giá", "Thành tiền", "Ghi chú"], cac_dong)
        if ok:
            thong_bao(self, f"Đã xuất {len(cac_dong)} dòng ra:\n{path}")


# =============================================================================== Tài khoản (Quản trị)
class TabTaiKhoan(TabQuanLy):
    TIEU_DE, TEN_DOI_TUONG = "Tài khoản", "tài khoản"
    NHAN_BO_LOC = "Vai trò"
    TRUONG_KHOA = "ten_dang_nhap"
    CAC_COT = [("ten_dang_nhap", "Tên đăng nhập", 120), ("ho_ten", "Họ tên", 170), ("vai_tro", "Vai trò", 150),
               ("mssv", "MSSV", 90), ("created", "Ngày tạo", 120)]
    CAC_TRUONG = [{"key": "ten_dang_nhap", "label": "Tên đăng nhập"}, {"key": "mat_khau", "label": "Mật khẩu", "show": "*"},
              {"key": "vai_tro", "label": "Vai trò", "kind": "combo", "values": list(cau_hinh.NHAN_VAI_TRO.values()),
               "default": cau_hinh.NHAN_VAI_TRO[cau_hinh.VAI_TRO_NGUOI_DUNG]},
              {"key": "ho_ten", "label": "Họ tên", "required": False},
              {"key": "mssv", "label": "MSSV (nếu là SV)", "required": False}]

    @property
    def bo_quan_ly(self): return self.he_thong.tai_khoan

    def cap_nhat_lua_chon(self):
        self.o_loc["values"] = [self.LOC_TAT_CA] + list(cau_hinh.NHAN_VAI_TRO.values())

    def khop_bo_loc(self, u, value): return cau_hinh.NHAN_VAI_TRO[u.vai_tro] == value
    def khoa_sap_xep(self, u): return u.ten_dang_nhap
    def khoa_dong(self, u): return u.ten_dang_nhap

    def gia_tri_dong(self, u):
        return u.ten_dang_nhap, u.ho_ten, cau_hinh.NHAN_VAI_TRO[u.vai_tro], u.mssv or "—", u.ngay_tao

    def doi_tuong_ra_form(self, u):
        return {"ten_dang_nhap": u.ten_dang_nhap, "mat_khau": "", "vai_tro": cau_hinh.NHAN_VAI_TRO[u.vai_tro],
                "ho_ten": u.ho_ten, "mssv": u.mssv}

    def dung_nut(self, bar):
        ttk.Button(bar, text="Tạo tài khoản", style="Accent.TButton", command=self.khi_them).grid(row=0, column=0, padx=2, pady=2, sticky="ew")
        ttk.Button(bar, text="Đặt lại mật khẩu", command=self.khi_dat_lai).grid(row=0, column=1, padx=2, pady=2, sticky="ew")
        ttk.Button(bar, text="Xóa", style="Danger.TButton", command=self.khi_xoa).grid(row=1, column=0, padx=2, pady=2, sticky="ew")
        ttk.Button(bar, text="Làm mới form", command=self.xoa_form).grid(row=1, column=1, padx=2, pady=2, sticky="ew")

    def tao(self, d):
        vai_tro = next(k for k, label in cau_hinh.NHAN_VAI_TRO.items() if label == d["vai_tro"])
        ten_goi = d["ho_ten"]
        if not ten_goi and d["mssv"]:
            s = self.he_thong.sinh_vien.get(d["mssv"])
            ten_goi = s.ho_ten if s else ""
        return self.bo_quan_ly.tao_tai_khoan(d["ten_dang_nhap"], d["mat_khau"], vai_tro, ten_goi or d["ten_dang_nhap"], d["mssv"])

    def khi_dat_lai(self):
        key = self.yeu_cau_chon_dong()
        if key is None:
            return
        res = HopThoaiNhap.hoi(self, "Đặt lại mật khẩu", [{"key": "pw", "label": "Mật khẩu mới", "show": "*"}],
                             message=f"Đặt lại mật khẩu cho tài khoản {key}.")
        if res:
            ok, _ = chay_an_toan(self, self.bo_quan_ly.dat_lai_mat_khau, key, res["pw"])
            if ok:
                self._xong(f"Đã đặt lại mật khẩu cho {key}.")

    def sua(self, key, d):
        raise LoiNghiepVu("Dùng nút 'Đặt lại mật khẩu' để thay đổi tài khoản.")
