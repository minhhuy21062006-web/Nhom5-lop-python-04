"""Biểu đồ vẽ bằng Canvas: cột nhóm, đường; sơ đồ tầng."""
import math
import tkinter as tk

import config

PALETTE = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]


def _nice_max(value):
    if value <= 0:
        return 1.0
    exp = 10 ** math.floor(math.log10(value))
    for step in (1, 2, 5, 10):
        if value <= step * exp:
            return step * exp
    return 10 * exp


def _fmt(v):
    return f"{v:,.0f}" if abs(v) >= 10 or float(v).is_integer() else f"{v:,.1f}"


class ChartCanvas(tk.Canvas):
    """Canvas tự vẽ lại khi đổi kích thước."""

    def __init__(self, master, **kw):
        kw.setdefault("bg", "white")
        kw.setdefault("height", 230)
        kw.setdefault("highlightthickness", 1)
        kw.setdefault("highlightbackground", "#cfd8dc")
        super().__init__(master, **kw)
        self._spec = None
        self.bind("<Configure>", lambda _e: self.redraw())

    def show_bars(self, title, labels, series, legend):
        self._spec = ("bar", title, labels, series, legend)
        self.redraw()

    def show_lines(self, title, labels, series, legend):
        self._spec = ("line", title, labels, series, legend)
        self.redraw()

    def redraw(self):
        self.delete("all")
        if self._spec is None:
            return
        kind, title, labels, series, legend = self._spec
        w, h = max(self.winfo_width(), 360), max(self.winfo_height(), 200)
        self.create_text(w / 2, 14, text=title, font=config.FONT_BOLD, fill="#263238")
        if not labels or not any(series):
            self.create_text(w / 2, h / 2, text="Chưa có dữ liệu", fill="#78909c", font=config.FONT)
            return
        left, right, top, bottom = 64, 16, 40, 34
        pw, ph = w - left - right, h - top - bottom
        peak = _nice_max(max(max(s) for s in series if s))
        for i in range(5):
            y = top + ph - ph * i / 4
            self.create_line(left, y, w - right, y, fill="#eceff1")
            self.create_text(left - 6, y, text=_fmt(peak * i / 4), anchor="e", fill="#546e7a",
                             font=("Segoe UI", 8))
        n = len(labels)
        if kind == "bar":
            group = pw / n
            bw = group * 0.7 / len(series)
            for gi, label in enumerate(labels):
                x0 = left + gi * group + group * 0.15
                for si, s in enumerate(series):
                    v = s[gi]
                    y1 = top + ph - ph * v / peak
                    self.create_rectangle(x0 + si * bw, y1, x0 + (si + 1) * bw - 1, top + ph,
                                          fill=PALETTE[si % 4], outline="")
                    self.create_text(x0 + si * bw + bw / 2, y1 - 8, text=_fmt(v), fill="#37474f",
                                     font=("Segoe UI", 8))
                self.create_text(left + gi * group + group / 2, h - bottom + 14, text=str(label)[:12],
                                 fill="#37474f", font=("Segoe UI", 8))
        else:
            step = pw / max(n - 1, 1)
            skip = max(1, n // 8)
            for si, s in enumerate(series):
                pts = [(left + i * step, top + ph - ph * v / peak) for i, v in enumerate(s)]
                if len(pts) > 1:
                    self.create_line(*[c for p in pts for c in p], fill=PALETTE[si % 4], width=2)
                for x, y in pts:
                    self.create_oval(x - 2, y - 2, x + 2, y + 2, fill=PALETTE[si % 4], outline="")
            for i in range(0, n, skip):
                self.create_text(left + i * step, h - bottom + 14, text=str(labels[i])[:5],
                                 fill="#37474f", font=("Segoe UI", 8))
        x = w - right
        for si in range(len(legend) - 1, -1, -1):
            self.create_text(x, 28, text=legend[si], anchor="e", fill="#37474f", font=("Segoe UI", 8))
            x -= len(legend[si]) * 6 + 18
            self.create_rectangle(x, 24, x + 10, 34, fill=PALETTE[si % 4], outline="")
            x -= 10


class FloorPlanCanvas(tk.Canvas):
    """Sơ đồ tầng: mỗi phòng là một ô tô màu theo trạng thái, bấm để xem chi tiết."""

    COLORS = {"Trống": "#a5d6a7", "Còn chỗ": "#90caf9", "Đầy": "#ef9a9a", "Bảo trì": "#bdbdbd"}

    def __init__(self, master, on_click=None, **kw):
        kw.setdefault("bg", "white")
        kw.setdefault("height", 260)
        kw.setdefault("highlightthickness", 1)
        kw.setdefault("highlightbackground", "#cfd8dc")
        super().__init__(master, **kw)
        self.on_click = on_click
        self._rooms = []
        self.bind("<Configure>", lambda _e: self.redraw())

    def show(self, rooms):
        self._rooms = rooms
        self.redraw()

    def redraw(self):
        self.delete("all")
        w = max(self.winfo_width(), 360)
        if not self._rooms:
            self.create_text(w / 2, 100, text="Tầng này chưa có phòng", fill="#78909c")
            return
        cols = min(4, len(self._rooms))
        cw = (w - 20) / cols
        ch = 78
        for i, room in enumerate(self._rooms):
            x, y = 10 + (i % cols) * cw, 10 + (i // cols) * (ch + 10)
            tag = f"room_{room['room_id']}"
            self.create_rectangle(x, y, x + cw - 10, y + ch, fill=self.COLORS.get(room["status"], "#eee"),
                                  outline="#546e7a", width=2, tags=(tag,))
            self.create_text(x + (cw - 10) / 2, y + 20, text=room["room_id"], font=config.FONT_BOLD, tags=(tag,))
            self.create_text(x + (cw - 10) / 2, y + 42, text=f"{room['occupied']}/{room['capacity']} người",
                             tags=(tag,))
            self.create_text(x + (cw - 10) / 2, y + 62, text=f"{room['type']} · {room['status']}",
                             font=("Segoe UI", 8), tags=(tag,))
            if self.on_click:
                self.tag_bind(tag, "<Button-1>", lambda _e, rid=room["room_id"]: self.on_click(rid))
