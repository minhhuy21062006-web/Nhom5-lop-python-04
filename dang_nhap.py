"""dang_nhap.py - Màn hình đăng nhập / đăng ký (sinh viên tự đăng ký bằng MSSV đã có trong hệ thống)."""
import tkinter as tk
from tkinter import ttk

from nghiep_vu.loi import LoiKTX


class KhungDangNhap(ttk.Frame):
    def __init__(self, parent, he_thong, khi_thanh_cong):
        super().__init__(parent)
        self.he_thong, self.khi_thanh_cong = he_thong, khi_thanh_cong
        card = ttk.Frame(self, padding=24)
        card.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(card, text="QUẢN LÝ KÝ TÚC XÁ", style="Title.TLabel").grid(row=0, column=0, pady=(0, 2))
        ttk.Label(card, text="Vui lòng đăng nhập để tiếp tục", style="Muted.TLabel").grid(row=1, column=0, pady=(0, 10))
        self.bang_tab = ttk.Notebook(card)
        self.bang_tab.grid(row=2, column=0)
        self._dung_dang_nhap()
        self._dung_dang_ky()
        self.message = ttk.Label(card, text="", foreground="#a11b1b", wraplength=330, justify="center")
        self.message.grid(row=3, column=0, pady=(8, 0))
        warnings = he_thong.canh_bao_khoi_dong()
        if warnings:
            ttk.Label(card, text="Lưu ý dữ liệu: " + "; ".join(warnings[:2]), foreground="#7a5a00",
                      wraplength=330).grid(row=4, column=0, pady=(6, 0))
        self.user_entry.focus_set()

    # ------------------------------------------------------------------ đăng nhập
    def _dung_dang_nhap(self):
        tab = ttk.Frame(self.bang_tab, padding=14)
        self.bang_tab.add(tab, text="Đăng nhập")
        self.user_var, self.pass_var, self.show_var = tk.StringVar(), tk.StringVar(), tk.BooleanVar(value=False)
        ttk.Label(tab, text="Tên đăng nhập").grid(row=0, column=0, sticky="w")
        self.user_entry = ttk.Entry(tab, textvariable=self.user_var, width=32)
        self.user_entry.grid(row=1, column=0, pady=(0, 8))
        ttk.Label(tab, text="Mật khẩu").grid(row=2, column=0, sticky="w")
        self.pass_entry = ttk.Entry(tab, textvariable=self.pass_var, show="*", width=32)
        self.pass_entry.grid(row=3, column=0)
        ttk.Checkbutton(tab, text="Hiện mật khẩu", variable=self.show_var,
                        command=lambda: self.pass_entry.configure(show="" if self.show_var.get() else "*")).grid(row=4, column=0, sticky="w", pady=4)
        ttk.Button(tab, text="Đăng nhập", style="Accent.TButton", command=self.xu_ly_dang_nhap).grid(row=5, column=0, sticky="ew", pady=(6, 0))
        self.user_entry.bind("<Return>", lambda e: self.pass_entry.focus_set())
        self.pass_entry.bind("<Return>", lambda e: self.xu_ly_dang_nhap())

    def xu_ly_dang_nhap(self):
        try:
            nguoi_dung_dang_xet = self.he_thong.tai_khoan.dang_nhap(self.user_var.get(), self.pass_var.get())
        except LoiKTX as exc:
            self.message.configure(text=str(exc))
            self.pass_var.set("")
            return
        self.message.configure(text="")
        self.khi_thanh_cong(nguoi_dung_dang_xet)

    # ------------------------------------------------------------------ đăng ký
    def _dung_dang_ky(self):
        tab = ttk.Frame(self.bang_tab, padding=14)
        self.bang_tab.add(tab, text="Đăng ký (sinh viên)")
        self.reg = {k: tk.StringVar() for k in ("sid", "user", "pw", "pw2")}
        cac_dong = [("MSSV (đã có trong danh sách KTX)", "sid", ""), ("Tên đăng nhập", "user", ""),
                ("Mật khẩu", "pw", "*"), ("Nhập lại mật khẩu", "pw2", "*")]
        for i, (label, key, show) in enumerate(cac_dong):
            ttk.Label(tab, text=label).grid(row=2 * i, column=0, sticky="w")
            ttk.Entry(tab, textvariable=self.reg[key], show=show, width=32).grid(row=2 * i + 1, column=0, pady=(0, 6))
        ttk.Button(tab, text="Tạo tài khoản", style="Accent.TButton", command=self.xu_ly_dang_ky).grid(row=8, column=0, sticky="ew", pady=(4, 0))

    def xu_ly_dang_ky(self):
        r = {k: var.get() for k, var in self.reg.items()}
        try:
            nguoi_dung_dang_xet = self.he_thong.tai_khoan.dang_ky(r["user"], r["pw"], r["pw2"], r["sid"])
        except LoiKTX as exc:
            self.message.configure(text=str(exc))
            return
        self.message.configure(text="")
        for var in self.reg.values():
            var.set("")
        self.user_var.set(nguoi_dung_dang_xet.ten_dang_nhap)
        self.pass_var.set("")
        self.bang_tab.select(0)
        self.message.configure(text="Đăng ký thành công! Hãy đăng nhập.", foreground="#1b6b2a")
        self.pass_entry.focus_set()
