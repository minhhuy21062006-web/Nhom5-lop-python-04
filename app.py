"""Cửa sổ gốc: quản lý chuyển màn hình Đăng nhập <-> Màn hình chính."""
import tkinter as tk
from tkinter import messagebox, ttk

import config
from ui.login import LoginFrame
from ui.main_window import MainWindow
from ui.widgets import fix_treeview_colors


class App:
    def __init__(self, service, auth):
        self.service, self.auth = service, auth
        self.user = None
        self.root = tk.Tk()
        self.root.title(config.APP_TITLE)
        self.root.geometry("1220x740")
        self.root.minsize(1000, 640)
        self._setup_style()
        self.frame = None
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.show_login()

    def _setup_style(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        self.root.option_add("*Font", config.FONT)
        self.root.configure(bg=config.COLOR_BG)
        style.configure("TFrame", background=config.COLOR_BG)
        style.configure("TLabelframe", background=config.COLOR_BG)
        style.configure("TLabelframe.Label", background=config.COLOR_BG, font=config.FONT_BOLD,
                        foreground=config.COLOR_PRIMARY)
        style.configure("TLabel", background=config.COLOR_BG)
        style.configure("TCheckbutton", background=config.COLOR_BG)
        style.configure("TRadiobutton", background=config.COLOR_BG)
        style.configure("TButton", padding=5)
        style.configure("Treeview", rowheight=26, font=config.FONT)
        style.configure("Treeview.Heading", font=config.FONT_BOLD, padding=4)
        style.configure("TNotebook.Tab", padding=(14, 6), font=config.FONT_BOLD)
        fix_treeview_colors(style)

    def _swap(self, frame_cls):
        if self.frame is not None:
            self.frame.destroy()
        self.frame = frame_cls(self.root, self)
        self.frame.pack(fill="both", expand=True)

    def show_login(self):
        self.user = None
        self.root.config(menu=tk.Menu(self.root))
        self._swap(LoginFrame)

    def login_success(self, account):
        self.user = account
        self._swap(MainWindow)

    def refresh_all(self):
        if isinstance(self.frame, MainWindow):
            self.frame.refresh_all()

    def log(self, action):
        self.service.log.write(self.user.username if self.user else "-", action)

    def logout(self):
        if messagebox.askyesno("Đăng xuất", "Bạn có chắc muốn đăng xuất?", parent=self.root):
            self.log("Đăng xuất")
            self.show_login()

    def quit(self):
        if messagebox.askyesno("Thoát", "Bạn có chắc muốn thoát ứng dụng?", parent=self.root):
            self.root.destroy()

    def run(self):
        self.root.mainloop()
