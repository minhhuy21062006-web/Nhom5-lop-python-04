"""Hộp thoại đổi mật khẩu."""
import tkinter as tk
from tkinter import messagebox, ttk

from auth import AuthError
from storage import StorageError


class ChangePasswordDialog(tk.Toplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.title("Đổi mật khẩu")
        self.resizable(False, False)
        self.transient(parent)
        body = ttk.Frame(self, padding=16)
        body.grid(row=0, column=0)
        self.vars = []
        for i, label in enumerate(("Mật khẩu hiện tại:", "Mật khẩu mới (≥ 6 ký tự):", "Nhập lại mật khẩu mới:")):
            ttk.Label(body, text=label).grid(row=i, column=0, sticky="w", pady=4, padx=(0, 8))
            var = tk.StringVar()
            ttk.Entry(body, textvariable=var, show="*", width=26).grid(row=i, column=1, pady=4)
            self.vars.append(var)
        bar = ttk.Frame(body)
        bar.grid(row=3, column=0, columnspan=2, pady=(10, 0), sticky="e")
        ttk.Button(bar, text="Đổi mật khẩu", command=self.on_ok).grid(row=0, column=0, padx=4)
        ttk.Button(bar, text="Hủy", command=self.destroy).grid(row=0, column=1)
        try:
            self.wait_visibility()
            self.grab_set()
        except tk.TclError:
            pass

    def on_ok(self):
        old, new, confirm = (v.get() for v in self.vars)
        try:
            self.app.auth.change_password(old, new, confirm)
        except AuthError as exc:
            messagebox.showwarning("Không đổi được mật khẩu", str(exc), parent=self)
            return
        except StorageError as exc:
            messagebox.showerror("Lỗi lưu trữ", str(exc), parent=self)
            return
        messagebox.showinfo("Thành công", "Đã đổi mật khẩu.", parent=self)
        self.destroy()
