"""Widget tùy biến kế thừa từ Tkinter: DateEntry, StatusBadge, SortableTree, TableFrame."""
import calendar
import re
import tkinter as tk
from datetime import date, datetime
from tkinter import ttk

import config


class DateEntry(ttk.Frame):
    """Ô nhập ngày dd/mm/yyyy kèm lịch chọn ngày (không cần thư viện ngoài)."""

    def __init__(self, master, value=None, **kw):
        super().__init__(master, **kw)
        self.var = tk.StringVar(value=value or date.today().strftime(config.DATE_FMT))
        self.columnconfigure(0, weight=1)
        self.entry = ttk.Entry(self, textvariable=self.var, width=12)
        self.entry.grid(row=0, column=0, sticky="we")
        self.button = ttk.Button(self, text="▼", width=3, command=self._open_popup)
        self.button.grid(row=0, column=1, padx=(2, 0))
        self._popup = None
        self._year = self._month = 0

    def get(self):
        return self.var.get().strip()

    def set(self, value):
        self.var.set(value)

    def set_state(self, state):
        self.entry.configure(state=state)
        self.button.configure(state=state)

    def _open_popup(self):
        if self._popup is not None and self._popup.winfo_exists():
            self._popup.destroy()
        try:
            current = datetime.strptime(self.get(), config.DATE_FMT).date()
        except ValueError:
            current = date.today()
        self._year, self._month = current.year, current.month
        pop = tk.Toplevel(self)
        pop.title("Chọn ngày")
        pop.resizable(False, False)
        pop.transient(self.winfo_toplevel())
        pop.geometry(f"+{self.winfo_rootx()}+{self.winfo_rooty() + self.winfo_height()}")
        self._popup = pop
        self._draw_calendar()

    def _draw_calendar(self):
        pop = self._popup
        for child in pop.winfo_children():
            child.destroy()
        ttk.Button(pop, text="<", width=3, command=lambda: self._shift(-1)).grid(row=0, column=0)
        ttk.Label(pop, text=f"Tháng {self._month}/{self._year}", anchor="center").grid(
            row=0, column=1, columnspan=5, sticky="we")
        ttk.Button(pop, text=">", width=3, command=lambda: self._shift(1)).grid(row=0, column=6)
        for i, name in enumerate(("T2", "T3", "T4", "T5", "T6", "T7", "CN")):
            ttk.Label(pop, text=name, anchor="center").grid(row=1, column=i, padx=2)
        for r, week in enumerate(calendar.Calendar(0).monthdayscalendar(self._year, self._month)):
            for c, day in enumerate(week):
                if day:
                    ttk.Button(pop, text=str(day), width=3,
                               command=lambda d=day: self._pick(d)).grid(row=r + 2, column=c, padx=1, pady=1)

    def _shift(self, delta):
        self._month += delta
        if self._month == 0:
            self._month, self._year = 12, self._year - 1
        elif self._month == 13:
            self._month, self._year = 1, self._year + 1
        self._draw_calendar()

    def _pick(self, day):
        self.var.set(date(self._year, self._month, day).strftime(config.DATE_FMT))
        self._popup.destroy()
        self._popup = None


class StatusBadge(tk.Label):
    """Nhãn trạng thái có màu."""

    COLORS = {"Trống": ("#1b5e20", "#c8e6c9"), "Còn chỗ": ("#0d47a1", "#bbdefb"),
              "Đầy": ("#b71c1c", "#ffcdd2"), "Bảo trì": ("#424242", "#e0e0e0")}

    def __init__(self, master, text="", **kw):
        super().__init__(master, padx=8, pady=2, font=config.FONT_BOLD, **kw)
        self.set(text)

    def set(self, text):
        fg, bg = self.COLORS.get(text, ("#212121", "#eeeeee"))
        self.configure(text=text, fg=fg, bg=bg)


def format_cell(value):
    if isinstance(value, bool):
        return "Có" if value else "Không"
    if isinstance(value, float):
        return f"{value:,.2f}".rstrip("0").rstrip(".")
    return "" if value is None else str(value)


def _sort_key(text):
    try:
        return (0, datetime.strptime(text, config.DATE_FMT).toordinal())
    except ValueError:
        pass
    if re.fullmatch(r"\d{2}/\d{4}", text):  # tháng dạng MM/yyyy: sắp theo năm rồi tháng
        month, year = text.split("/")
        return (0, int(year) * 12 + int(month))
    try:
        return (0, float(text.replace(",", "")))
    except ValueError:
        return (1, text.lower())


class SortableTree(ttk.Treeview):
    """Treeview có sắp xếp khi bấm tiêu đề cột và tô màu dòng theo thẻ (tag)."""

    def __init__(self, master, columns, **kw):
        ids = [c[0] for c in columns]
        super().__init__(master, columns=ids, show="headings", selectmode="browse", **kw)
        self.column_ids = ids
        self._descending = {}
        for cid, heading, width in columns:
            self.heading(cid, text=heading, command=lambda c=cid: self.sort_by(c))
            self.column(cid, width=width, minwidth=40, anchor="w")
        for tag, color in config.TAG_COLORS.items():
            self.tag_configure(tag, background=color)

    def set_rows(self, rows, tag_func=None):
        self.delete(*self.get_children())
        for index, row in enumerate(rows):
            values = [format_cell(row.get(cid, "")) for cid in self.column_ids]
            tag = tag_func(row) if tag_func else ""
            self.insert("", "end", iid=str(row.get("_key", index)), values=values,
                        tags=(tag,) if tag else ())

    def selected_key(self):
        selection = self.selection()
        return selection[0] if selection else None

    def sort_by(self, column):
        reverse = self._descending.get(column, False)
        items = [(_sort_key(self.set(i, column)), i) for i in self.get_children("")]
        items.sort(reverse=reverse)
        for position, (_, iid) in enumerate(items):
            self.move(iid, "", position)
        self._descending[column] = not reverse


class TableFrame(ttk.Frame):
    """SortableTree + thanh cuộn dọc/ngang."""

    def __init__(self, master, columns, **kw):
        super().__init__(master, **kw)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.tree = SortableTree(self, columns)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="we")

    def set_rows(self, rows, tag_func=None):
        self.tree.set_rows(rows, tag_func)


def fix_treeview_colors(style):
    """Sửa lỗi Tk 8.6.9 không hiển thị màu nền theo tag của Treeview."""
    def fixed(option):
        return [e for e in style.map("Treeview", query_opt=option) if e[:2] != ("!disabled", "!selected")]
    style.map("Treeview", foreground=fixed("foreground"), background=fixed("background"))


