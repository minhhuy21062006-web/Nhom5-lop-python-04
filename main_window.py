"""Màn hình chính: menu, thanh tiêu đề, các tab chức năng, thanh trạng thái."""
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

import config
import reports
import sysutil
from storage import StorageError
from ui.dialogs import ChangePasswordDialog
from ui.tab_stats import StatsTab
from ui.tab_tools import ToolsTab
from ui.tabs_catalog import BuildingTab, RoomTab
from ui.tabs_ops import ContractTab, InvoiceTab
from ui.tabs_people import StudentTab, ViolationTab


class MainWindow(ttk.Frame):
    TABS = [("Tòa nhà", BuildingTab), ("Phòng", RoomTab), ("Sinh viên", StudentTab),
            ("Hợp đồng", ContractTab), ("Hóa đơn", InvoiceTab), ("Vi phạm", ViolationTab),
            ("Thống kê", StatsTab), ("Công cụ", ToolsTab)]

    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self._clock_job = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="we", padx=10, pady=(8, 0))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="HỆ THỐNG QUẢN LÝ KÝ TÚC XÁ", font=config.FONT_TITLE,
                  foreground=config.COLOR_PRIMARY).grid(row=0, column=0, sticky="w")
        ttk.Button(header, text="Đổi mật khẩu", command=self.change_password).grid(row=0, column=1, padx=4)
        ttk.Button(header, text="Đăng xuất", command=app.logout).grid(row=0, column=2)
        self.nb = ttk.Notebook(self)
        self.nb.grid(row=1, column=0, sticky="nsew", padx=10, pady=8)
        self.tabs = []
        for title, cls in self.TABS:
            tab = cls(self.nb, app)
            self.nb.add(tab, text=title)
            self.tabs.append(tab)
        self.status = tk.StringVar()
        ttk.Label(self, textvariable=self.status, relief="sunken", anchor="w", padding=(8, 3)).grid(
            row=2, column=0, sticky="we")
        self._build_menu()
        self.nb.bind("<<NotebookTabChanged>>", lambda _e: self.refresh_all())
        self._tick()

    def _build_menu(self):
        root = self.winfo_toplevel()
        bar = tk.Menu(root)
        file_menu = tk.Menu(bar, tearoff=0)
        file_menu.add_command(label="Làm mới dữ liệu (F5)", command=self.reload)
        file_menu.add_command(label="Sao lưu dữ liệu", command=self.backup_now)
        file_menu.add_command(label="Xuất báo cáo tổng hợp", command=self.show_summary)
        file_menu.add_separator()
        file_menu.add_command(label="Thoát", command=self.app.quit)
        bar.add_cascade(label="Hệ thống", menu=file_menu)
        acc = tk.Menu(bar, tearoff=0)
        acc.add_command(label="Đổi mật khẩu", command=self.change_password)
        acc.add_command(label="Đăng xuất", command=self.app.logout)
        bar.add_cascade(label="Tài khoản", menu=acc)
        help_menu = tk.Menu(bar, tearoff=0)
        help_menu.add_command(label="Thông tin hệ thống", command=lambda: messagebox.showinfo(
            "Thông tin hệ thống", sysutil.describe_environment(), parent=root))
        help_menu.add_command(label="Giới thiệu", command=lambda: messagebox.showinfo(
            "Giới thiệu", f"{config.APP_TITLE} v{config.APP_VERSION}\nĐồ án môn Lập trình Python - Đề tài 20.",
            parent=root))
        bar.add_cascade(label="Trợ giúp", menu=help_menu)
        root.config(menu=bar)
        root.bind("<F5>", lambda _e: self.reload())

    def refresh_all(self):
        for tab in self.tabs:
            tab.refresh()

    def reload(self):
        try:
            self.app.service.reload_all()
        except StorageError as exc:
            messagebox.showerror("Lỗi dữ liệu", str(exc), parent=self)
            return
        self.refresh_all()

    def backup_now(self):
        try:
            name = self.app.service.backup.create()
        except StorageError as exc:
            messagebox.showerror("Lỗi sao lưu", str(exc), parent=self)
            return
        self.app.log(f"Sao lưu {name}")
        messagebox.showinfo("Sao lưu", f"Đã tạo bản sao lưu {name}", parent=self)

    def show_summary(self):
        top = tk.Toplevel(self)
        top.title("Báo cáo tổng hợp")
        text = tk.Text(top, width=70, height=24, wrap="word", font=("Consolas", 10))
        text.grid(row=0, column=0, sticky="nsew")
        top.columnconfigure(0, weight=1)
        top.rowconfigure(0, weight=1)
        text.insert("1.0", reports.summary_text(self.app.service))
        text.configure(state="disabled")

    def change_password(self):
        ChangePasswordDialog(self.winfo_toplevel(), self.app)

    def _tick(self):
        self.status.set(f"Đăng nhập: {self.app.user.username} (Quản trị viên)  |  "
                        f"Dữ liệu: {self.app.service.data_dir}  |  {datetime.now():%d/%m/%Y %H:%M:%S}")
        self._clock_job = self.after(1000, self._tick)

    def destroy(self):
        if self._clock_job is not None:
            self.after_cancel(self._clock_job)
            self._clock_job = None
        super().destroy()
