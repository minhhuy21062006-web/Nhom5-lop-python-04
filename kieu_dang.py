"""kieu_dang.py - Cấu hình giao diện ttk (màu, font) và cho phép đổi màu chủ đạo."""
import tkinter as tk
from tkinter import ttk

import cau_hinh


def ap_dung_kieu_dang(root: tk.Misc, accent: str = cau_hinh.MAU_CHINH) -> None:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    bg = cau_hinh.MAU_NEN
    root.configure(bg=bg)
    style.configure(".", font=cau_hinh.FONT_NORMAL, background=bg)
    style.configure("TFrame", background=bg)
    style.configure("TLabel", background=bg)
    style.configure("TLabelframe", background=bg)
    style.configure("TLabelframe.Label", background=bg, foreground=accent, font=cau_hinh.FONT_BOLD)
    style.configure("TCheckbutton", background=bg)
    style.configure("TRadiobutton", background=bg)
    style.configure("Title.TLabel", font=cau_hinh.FONT_TITLE, foreground=accent, background=bg)
    style.configure("Muted.TLabel", foreground="#666666", background=bg)
    style.configure("KPI.TLabel", font=(cau_hinh.FONT_FAMILY, 20, "bold"), foreground=accent, background=bg)
    style.configure("TButton", padding=(10, 4))
    style.configure("Accent.TButton", background=accent, foreground="white", font=cau_hinh.FONT_BOLD)
    style.map("Accent.TButton", background=[("active", "#164a7c"), ("disabled", "#9db5cc")])
    style.configure("Danger.TButton", foreground="#a11b1b", font=cau_hinh.FONT_BOLD)
    style.configure("Treeview", rowheight=26, fieldbackground="white")
    style.configure("Treeview.Heading", font=cau_hinh.FONT_BOLD, background="#dde5ee")
    style.map("Treeview", background=[("selected", accent)], foreground=[("selected", "white")])
    style.configure("TNotebook.Tab", padding=(14, 6), font=cau_hinh.FONT_NORMAL)
    style.map("TNotebook.Tab", foreground=[("selected", accent)])
