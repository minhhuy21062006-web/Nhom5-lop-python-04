"""Màn hình đăng nhập: chỉ dành cho quản trị viên duy nhất."""
import tkinter as tk
from tkinter import messagebox, ttk

import config
from auth import AuthError
from storage import StorageError


class LoginFrame(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        card = ttk.LabelFrame(self, text=" Đăng nhập quản trị viên ", padding=24)
        card.grid(row=0, column=0)
        ttk.Label(card, text="QUẢN LÝ KÝ TÚC XÁ", font=config.FONT_TITLE,
                  foreground=config.COLOR_PRIMARY).grid(row=0, column=0, columnspan=2, pady=(0, 16))
        self.user = tk.StringVar(value=config.ADMIN_USERNAME)
        self.password = tk.StringVar()
        self.show = tk.BooleanVar(value=False)
        ttk.Label(card, text="Tên đăng nhập:").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(card, textvariable=self.user, width=28).grid(row=1, column=1, pady=4)
        ttk.Label(card, text="Mật khẩu:").grid(row=2, column=0, sticky="w", pady=4)
        self.pw_entry = ttk.Entry(card, textvariable=self.password, show="*", width=28)
        self.pw_entry.grid(row=2, column=1, pady=4)
        ttk.Checkbutton(card, text="Hiện mật khẩu", variable=self.show,
                        command=self._toggle).grid(row=3, column=1, sticky="w")
        ttk.Button(card, text="Đăng nhập", command=self.on_login).grid(row=4, column=0, columnspan=2,
                                                                       sticky="we", pady=(14, 0))
        self.pw_entry.bind("<Return>", lambda _e: self.on_login())
        self.pw_entry.focus_set()

    def _toggle(self):
        self.pw_entry.configure(show="" if self.show.get() else "*")

    def on_login(self):
        try:
            account = self.app.auth.login(self.user.get(), self.password.get())
        except AuthError as exc:
            messagebox.showerror("Đăng nhập thất bại", str(exc), parent=self)
            self.password.set("")
            return
        except StorageError as exc:
            messagebox.showerror("Lỗi dữ liệu", str(exc), parent=self)
            return
        self.app.login_success(account)
