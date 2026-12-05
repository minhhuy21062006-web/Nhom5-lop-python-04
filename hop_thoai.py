"""hop_thoai.py - Hộp thoại dùng chung: bắt lỗi an toàn, xác nhận, form nhỏ, chọn từ danh sách."""
import tkinter as tk
import traceback
from tkinter import messagebox, ttk

import cau_hinh
from nghiep_vu.loi import LoiKTX

_NHAT_KY_LOI = []


def chay_an_toan(parent, func, *args, **kwargs):
    """Chạy func và hiển thị thông báo thân thiện nếu lỗi. Trả về (thành_công, kết_quả)."""
    try:
        return True, func(*args, **kwargs)
    except LoiKTX as exc:
        messagebox.showwarning("Không thực hiện được", str(exc), parent=parent)
    except Exception as exc:                                    # lỗi không lường trước: không để chương trình sập
        _NHAT_KY_LOI.append(traceback.format_exc())
        messagebox.showerror("Lỗi không mong muốn",
                             f"Đã xảy ra lỗi: {exc}\nDữ liệu không bị thay đổi nếu thao tác chưa hoàn tất.", parent=parent)
    return False, None


def thong_bao(parent, message, title="Thông báo"):
    messagebox.showinfo(title, message, parent=parent)


def xac_nhan(parent, message, title="Xác nhận") -> bool:
    return messagebox.askyesno(title, message, parent=parent, icon="warning")


def khoa_cua_so(window) -> None:
    """Khóa cửa sổ cha khi hộp thoại hiển thị (bỏ qua nếu hệ điều hành chưa cho phép)."""
    try:
        window.wait_visibility()
        window.grab_set()
    except tk.TclError:
        pass


def lay_tu_dau(text: str) -> str:
    """'22000001 - Nguyễn Văn An' -> '22000001'; 'A1-101 (Thường)' -> 'A1-101'."""
    return str(text).strip().split(" ")[0] if str(text).strip() else ""


class HopThoaiNhap(tk.Toplevel):
    """Hộp thoại nhập liệu nhỏ dựng từ danh sách trường (dùng KhungNhapLieu). Kết quả ở self.result."""

    def __init__(self, parent, title, fields, ok_text="Đồng ý", message=""):
        from giao_dien.thanh_phan import KhungNhapLieu          # import muộn để tránh vòng lặp
        super().__init__(parent)
        self.title(title)
        self.configure(bg=cau_hinh.MAU_NEN)
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.result = None
        self.columnconfigure(0, weight=1)
        row = 0
        if message:
            ttk.Label(self, text=message, wraplength=360, justify="left").grid(row=0, column=0, padx=12, pady=(12, 0), sticky="w")
            row = 1
        self.bieu_mau = KhungNhapLieu(self, "", fields)
        self.bieu_mau.grid(row=row, column=0, padx=12, pady=8, sticky="ew")
        bar = ttk.Frame(self)
        bar.grid(row=row + 1, column=0, pady=(0, 12))
        ttk.Button(bar, text=ok_text, style="Accent.TButton", command=self._ok).grid(row=0, column=0, padx=4)
        ttk.Button(bar, text="Hủy", command=self.destroy).grid(row=0, column=1, padx=4)
        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self.destroy())
        khoa_cua_so(self)

    def _ok(self):
        self.result = self.bieu_mau.get()
        self.destroy()

    @classmethod
    def hoi(cls, parent, title, fields, ok_text="Đồng ý", message=""):
        dlg = cls(parent, title, fields, ok_text, message)
        parent.wait_window(dlg)
        return dlg.result


class HopThoaiChon(tk.Toplevel):
    """Chọn một mục trong danh sách (dùng Listbox), ví dụ chọn bản sao lưu để khôi phục."""

    def __init__(self, parent, title, cac_muc, message=""):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=cau_hinh.MAU_NEN)
        self.transient(parent.winfo_toplevel())
        self.result = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        ttk.Label(self, text=message or "Chọn một mục:").grid(row=0, column=0, columnspan=2, padx=12, pady=(12, 4), sticky="w")
        self.listbox = tk.Listbox(self, height=10, width=44, exportselection=False)
        self.listbox.grid(row=1, column=0, padx=(12, 0), sticky="nsew")
        scroll = ttk.Scrollbar(self, command=self.listbox.yview)
        scroll.grid(row=1, column=1, sticky="ns", padx=(0, 12))
        self.listbox.configure(yscrollcommand=scroll.set)
        for muc in cac_muc:
            self.listbox.insert("end", muc)
        bar = ttk.Frame(self)
        bar.grid(row=2, column=0, columnspan=2, pady=10)
        ttk.Button(bar, text="Chọn", style="Accent.TButton", command=self._ok).grid(row=0, column=0, padx=4)
        ttk.Button(bar, text="Hủy", command=self.destroy).grid(row=0, column=1, padx=4)
        self.listbox.bind("<Double-Button-1>", lambda e: self._ok())
        khoa_cua_so(self)

    def _ok(self):
        sel = self.listbox.curselection()
        if sel:
            self.result = self.listbox.get(sel[0])
        self.destroy()

    @classmethod
    def hoi(cls, parent, title, cac_muc, message=""):
        dlg = cls(parent, title, cac_muc, message)
        parent.wait_window(dlg)
        return dlg.result
