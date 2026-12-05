"""tab_co_so.py - Lớp TabQuanLy: khung chung cho các tab quản lý (tìm kiếm, bảng, form, nút Thêm/Sửa/Xóa)."""
import tkinter as tk
from tkinter import ttk

import cau_hinh
from nghiep_vu import kiem_tra as v
from nghiep_vu.cac_quan_ly import QuanLyCoSo
from giao_dien.hop_thoai import xac_nhan, chay_an_toan
from giao_dien.thanh_phan import KhungNhapLieu, bang_co_cuon


class TabQuanLy(ttk.Frame):
    TIEU_DE = ""
    CAC_COT: list = []
    CAC_TRUONG: list = []
    TRUONG_KHOA = "ma"                 # trường khóa: bị khóa khi sửa
    NHAN_BO_LOC = None              # đặt tên để bật ô lọc
    LOC_TAT_CA = "Tất cả"
    TEN_DOI_TUONG = "bản ghi"

    def __init__(self, parent, ung_dung, readonly: bool = False):
        super().__init__(parent, padding=cau_hinh.LE)
        self.ung_dung, self.he_thong, self.readonly = ung_dung, ung_dung.he_thong, readonly
        self.khoa_dang_chon = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._dung_thanh_cong_cu()
        frame, self.bang = bang_co_cuon(self, self.CAC_COT)
        frame.grid(row=1, column=0, sticky="nsew")
        self.bang.bind("<<TreeviewSelect>>", lambda e: self._khi_chon_dong())
        self.nhan_so_luong = ttk.Label(self, style="Muted.TLabel")
        self.nhan_so_luong.grid(row=2, column=0, sticky="w", pady=(4, 0))
        self.bieu_mau = None
        if not readonly and self.CAC_TRUONG:
            side = ttk.Frame(self)
            side.grid(row=1, column=1, rowspan=2, sticky="n", padx=(cau_hinh.LE, 0))
            self.bieu_mau = KhungNhapLieu(side, "Thông tin " + self.TIEU_DE.lower(), self.CAC_TRUONG)
            self.bieu_mau.grid(row=0, column=0, sticky="ew")
            bar = ttk.Frame(side)
            bar.grid(row=1, column=0, sticky="ew", pady=(cau_hinh.LE, 0))
            self.dung_nut(bar)
            self.them_ben_canh(side)
        self.cap_nhat_lua_chon()
        if self.bieu_mau is not None:
            self.sau_khi_xoa_form()                  # giá trị mặc định ban đầu cho form
        self.tai_lai()

    # ------------------------------------------------------------------ dựng giao diện
    def _dung_thanh_cong_cu(self):
        bar = ttk.Frame(self)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, cau_hinh.LE))
        self.tu_khoa = tk.StringVar()
        self.gan_dung = tk.BooleanVar(value=False)
        self.bien_loc = tk.StringVar(value=self.LOC_TAT_CA)
        col = 0
        ttk.Label(bar, text="Tìm kiếm:").grid(row=0, column=col, padx=(0, 4)); col += 1
        self.o_tim_kiem = ttk.Entry(bar, textvariable=self.tu_khoa, width=26)
        self.o_tim_kiem.grid(row=0, column=col, padx=(0, 4)); col += 1
        self.o_tim_kiem.bind("<Return>", lambda e: self.tai_lai())
        ttk.Checkbutton(bar, text="Gần đúng", variable=self.gan_dung, command=self.tai_lai).grid(row=0, column=col, padx=4); col += 1
        self.o_loc = None
        if self.NHAN_BO_LOC:
            ttk.Label(bar, text=self.NHAN_BO_LOC + ":").grid(row=0, column=col, padx=(10, 4)); col += 1
            self.o_loc = ttk.Combobox(bar, textvariable=self.bien_loc, state="readonly", width=18,
                                           values=[self.LOC_TAT_CA])
            self.o_loc.grid(row=0, column=col); col += 1
            self.o_loc.bind("<<ComboboxSelected>>", lambda e: self.tai_lai())
        ttk.Button(bar, text="Tìm", command=self.tai_lai).grid(row=0, column=col, padx=(8, 2)); col += 1
        ttk.Button(bar, text="Đặt lại", command=self._dat_lai_tim_kiem).grid(row=0, column=col, padx=2); col += 1
        self.thanh_phu = ttk.Frame(bar)
        self.thanh_phu.grid(row=0, column=col, padx=(14, 0))
        if not self.readonly:
            self.dung_thanh_phu(self.thanh_phu)

    def dung_nut(self, bar):
        ttk.Button(bar, text="Thêm mới", style="Accent.TButton", command=self.khi_them).grid(row=0, column=0, padx=2, pady=2, sticky="ew")
        ttk.Button(bar, text="Cập nhật", command=self.khi_cap_nhat).grid(row=0, column=1, padx=2, pady=2, sticky="ew")
        ttk.Button(bar, text="Xóa", style="Danger.TButton", command=self.khi_xoa).grid(row=1, column=0, padx=2, pady=2, sticky="ew")
        ttk.Button(bar, text="Làm mới form", command=self.xoa_form).grid(row=1, column=1, padx=2, pady=2, sticky="ew")

    def dung_thanh_phu(self, bar): pass
    def them_ben_canh(self, side): pass
    def cap_nhat_lua_chon(self): pass

    # ------------------------------------------------------------------ hook dữ liệu (lớp con ghi đè)
    @property
    def bo_quan_ly(self) -> QuanLyCoSo:
        raise NotImplementedError

    def gia_tri_dong(self, muc) -> tuple: raise NotImplementedError
    def mau_dong(self, muc) -> str: return ""
    def doi_tuong_ra_form(self, muc) -> dict: return muc.thanh_dict()
    def tao(self, du_lieu): raise NotImplementedError
    def sua(self, key, du_lieu): raise NotImplementedError
    def delete(self, key): self.bo_quan_ly.remove(key)
    def khop_bo_loc(self, muc, value) -> bool: return True
    def khoa_sap_xep(self, muc): return muc.ma
    def thong_bao_xoa(self, key) -> str: return f"Xóa {self.TEN_DOI_TUONG} '{key}'?"
    def van_ban_them(self, muc) -> str: return ""             # văn bản bổ sung dùng khi tìm kiếm

    # ------------------------------------------------------------------ tìm kiếm / hiển thị
    def lay_ket_qua_tim(self) -> list:
        tu_khoa = v.chuan_hoa_chu(self.tu_khoa.get().strip())
        flt = self.bien_loc.get()
        use_filter = self.NHAN_BO_LOC and flt != self.LOC_TAT_CA
        ket_qua = []
        for muc in self.bo_quan_ly.all():
            if use_filter and not self.khop_bo_loc(muc, flt):
                continue
            if tu_khoa and not QuanLyCoSo._khop(muc.chuoi_tim_kiem() + " " + self.van_ban_them(muc),
                                                  tu_khoa, self.gan_dung.get()):
                continue
            ket_qua.append(muc)
        return sorted(ket_qua, key=self.khoa_sap_xep)

    def tai_lai(self):
        cac_muc = self.lay_ket_qua_tim()
        self.bang.load([(self.khoa_dong(i), self.gia_tri_dong(i), self.mau_dong(i)) for i in cac_muc])
        tong = self.bo_quan_ly.count()
        self.nhan_so_luong.configure(text=f"Hiển thị {len(cac_muc)}/{tong} {self.TEN_DOI_TUONG}")

    def khoa_dong(self, muc) -> str:
        return muc.ma

    def lam_moi(self):
        """Được UngDung gọi sau mỗi thay đổi dữ liệu."""
        self.cap_nhat_lua_chon()
        self.tai_lai()

    def _dat_lai_tim_kiem(self):
        self.tu_khoa.set("")
        self.gan_dung.set(False)
        self.bien_loc.set(self.LOC_TAT_CA)
        self.tai_lai()

    def focus_o_tim(self):
        self.o_tim_kiem.focus_set()
        self.o_tim_kiem.selection_range(0, "end")

    # ------------------------------------------------------------------ sự kiện
    def _khi_chon_dong(self):
        sel = self.bang.selection()
        if not sel or self.bieu_mau is None:
            return
        if sel[0] == self.khoa_dang_chon:
            return                     # làm mới bảng giữ nguyên dòng chọn: không ghi đè dữ liệu người dùng đang gõ trong form
        muc = self.bo_quan_ly.get(sel[0])
        if muc is None:
            return
        self.khoa_dang_chon = sel[0]
        self.bieu_mau.set(self.doi_tuong_ra_form(muc))
        if self.TRUONG_KHOA:
            self.bieu_mau.bat_tat(self.TRUONG_KHOA, False)
        self.khi_chon_dong(muc)

    def khi_chon_dong(self, muc): pass

    def xoa_form(self):
        self.khoa_dang_chon = None
        self.bieu_mau.clear()
        if self.TRUONG_KHOA:
            self.bieu_mau.bat_tat(self.TRUONG_KHOA, True)
        self.bang.selection_remove(*self.bang.selection())
        self.sau_khi_xoa_form()

    def sau_khi_xoa_form(self): pass

    def yeu_cau_chon_dong(self):
        if not self.khoa_dang_chon or not self.bang.selection():
            chay_an_toan(self, self._chua_chon_dong)
            return None
        return self.khoa_dang_chon

    @staticmethod
    def _chua_chon_dong():
        from nghiep_vu.loi import LoiNghiepVu
        raise LoiNghiepVu("Hãy chọn một dòng trong bảng trước.")

    def _xong(self, message):
        self.ung_dung.dat_trang_thai_bar(message)
        self.ung_dung.lam_moi_tat_ca()

    def khi_them(self):
        ok, _ = chay_an_toan(self, lambda: self.tao(self.bieu_mau.get()))
        if ok:
            self.xoa_form()
            self._xong(f"Đã thêm {self.TEN_DOI_TUONG} thành công.")

    def khi_cap_nhat(self):
        key = self.yeu_cau_chon_dong()
        if key is None:
            return
        ok, _ = chay_an_toan(self, lambda: self.sua(key, self.bieu_mau.get()))
        if ok:
            self._xong(f"Đã cập nhật {self.TEN_DOI_TUONG} '{key}'.")

    def khi_xoa(self):
        key = self.yeu_cau_chon_dong()
        if key is None:
            return
        if not xac_nhan(self, self.thong_bao_xoa(key)):
            return
        ok, _ = chay_an_toan(self, lambda: self.delete(key))
        if ok:
            self.xoa_form()
            self._xong(f"Đã xóa {self.TEN_DOI_TUONG} '{key}'.")
