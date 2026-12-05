"""
thanh_phan.py - Các widget tùy biến (kế thừa/mở rộng widget Tkinter chuẩn):
  SortableTreeview(ttk.Treeview) : bấm tiêu đề cột để sắp xếp, tô màu dòng theo trạng thái
  DateEntry(ttk.Frame)           : ô nhập ngày kèm lịch chọn ngày (tự xây dựng, không cần thư viện ngoài)
  FormPanel(ttk.LabelFrame)      : dựng form từ danh sách trường (Entry, Combobox, Radiobutton, Spinbox, Text, Checkbutton)
  RoomCard(tk.Canvas)            : thẻ phòng vẽ bằng Canvas (màu theo mức lấp đầy, thanh tiến độ, bấm để chọn)
  FloorMap(ttk.Frame)            : sơ đồ tầng gồm nhiều RoomCard
  BarChart(tk.Canvas), DonutChart(tk.Canvas): biểu đồ tự vẽ bằng Canvas, tự co giãn khi đổi kích thước cửa sổ
  StatusBadge(tk.Label)          : nhãn trạng thái có màu
"""
import calendar
import tkinter as tk
from datetime import date, datetime
from tkinter import ttk

import cau_hinh
from giao_dien import ve_so_do


# =============================================================================== Treeview
class BangSapXep(ttk.Treeview):
    def __init__(self, parent, columns, height=14, **kwargs):
        """columns: danh sách (khóa, tiêu đề, độ rộng)."""
        super().__init__(parent, columns=[c[0] for c in columns], show="headings",
                         selectmode="browse", height=height, **kwargs)
        self._reverse = {}
        for key, heading, width in columns:
            self.heading(key, text=heading, command=lambda k=key: self.sap_xep_theo(k))
            self.column(key, width=width, minwidth=50, anchor="w", stretch=True)
        self.tag_configure("odd", background="#ffffff")
        self.tag_configure("even", background="#f1f5f9")
        self.tag_configure("ok", background=cau_hinh.MAU_TOT)
        self.tag_configure("warn", background=cau_hinh.MAU_CANH_BAO)
        self.tag_configure("danger", background=cau_hinh.MAU_NGUY_HIEM)
        self.tag_configure("muted", background=cau_hinh.MAU_XAM, foreground="#555555")

    def load(self, cac_dong):
        """rows: danh sách (iid, giá trị, tag). Giữ lại dòng đang chọn nếu còn tồn tại."""
        selected = self.selection()
        self.delete(*self.get_children())
        for index, (iid, values, tag) in enumerate(cac_dong):
            tags = (tag,) if tag else (("odd",) if index % 2 else ("even",))
            self.insert("", "end", iid=str(iid), values=values, tags=tags)
        if selected and self.exists(selected[0]):
            self.selection_set(selected[0])

    @staticmethod
    def _gia_tri_sap_xep(text):
        raw = str(text).replace(",", "").replace("%", "").replace(" đ", "").strip()
        try:
            return (0, float(raw), "")
        except ValueError:
            pass
        if "/" in raw and raw.count("/") == 2:               # dd/mm/yyyy -> sắp theo ngày
            try:
                return (0, datetime.strptime(raw, cau_hinh.DINH_DANG_NGAY).toordinal(), "")
            except ValueError:
                pass
        return (1, 0, str(text).lower())

    def sap_xep_theo(self, key):
        reverse = self._reverse.get(key, False)
        cac_muc = [(self._gia_tri_sap_xep(self.set(iid, key)), iid) for iid in self.get_children("")]
        cac_muc.sort(reverse=reverse)
        for index, (_, iid) in enumerate(cac_muc):
            self.move(iid, "", index)
        self._reverse[key] = not reverse


def bang_co_cuon(parent, columns, height=14):
    """Tạo BangSapXep kèm thanh cuộn trong một Frame (dùng grid). Trả về (frame, tree)."""
    frame = ttk.Frame(parent)
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    bang = BangSapXep(frame, columns, height=height)
    ysb = ttk.Scrollbar(frame, orient="vertical", command=bang.yview)
    xsb = ttk.Scrollbar(frame, orient="horizontal", command=bang.xview)
    bang.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
    bang.grid(row=0, column=0, sticky="nsew")
    ysb.grid(row=0, column=1, sticky="ns")
    xsb.grid(row=1, column=0, sticky="ew")
    return frame, bang


# =============================================================================== OChonNgay
class OChonNgay(ttk.Frame):
    """Ô nhập ngày dd/mm/yyyy + nút mở lịch."""

    def __init__(self, parent, width=12, initial=""):
        super().__init__(parent)
        self.var = tk.StringVar(value=initial)
        self.entry = ttk.Entry(self, textvariable=self.var, width=width)
        self.button = ttk.Button(self, text="Lịch", width=5, command=self._mo_lich)
        self.entry.grid(row=0, column=0, sticky="ew")
        self.button.grid(row=0, column=1, padx=(3, 0))
        self.columnconfigure(0, weight=1)
        self._popup = None

    def get(self) -> str:
        return self.var.get().strip()

    def set(self, text: str):
        self.var.set(text or "")

    def _current(self) -> date:
        try:
            return datetime.strptime(self.get(), cau_hinh.DINH_DANG_NGAY).date()
        except ValueError:
            return date.today()

    def _mo_lich(self):
        if self._popup is not None and self._popup.winfo_exists():
            self._popup.destroy()
        current = self._current()
        self._year, self._thang = current.year, current.month
        pop = tk.Toplevel(self)
        self._popup = pop
        pop.title("Chọn ngày")
        pop.configure(bg=cau_hinh.MAU_NEN)
        pop.resizable(False, False)
        pop.transient(self.winfo_toplevel())
        pop.geometry(f"+{self.winfo_rootx()}+{self.winfo_rooty() + self.winfo_height()}")
        self._header = ttk.Label(pop, font=cau_hinh.FONT_BOLD, anchor="center")
        ttk.Button(pop, text="<", width=3, command=lambda: self._chuyen_thang(-1)).grid(row=0, column=0, padx=2, pady=4)
        self._header.grid(row=0, column=1, columnspan=5, sticky="ew")
        ttk.Button(pop, text=">", width=3, command=lambda: self._chuyen_thang(1)).grid(row=0, column=6, padx=2)
        for col, ten_goi in enumerate(["T2", "T3", "T4", "T5", "T6", "T7", "CN"]):
            ttk.Label(pop, text=ten_goi, anchor="center", width=4).grid(row=1, column=col)
        self._days_frame = ttk.Frame(pop)
        self._days_frame.grid(row=2, column=0, columnspan=7, padx=4, pady=(0, 6))
        self._ve_cac_ngay()

    def _chuyen_thang(self, delta: int):
        thang = self._thang + delta
        self._year += (thang - 1) // 12
        self._thang = (thang - 1) % 12 + 1
        self._ve_cac_ngay()

    def _ve_cac_ngay(self):
        for child in self._days_frame.winfo_children():
            child.destroy()
        self._header.configure(text=f"Tháng {self._thang:02d}/{self._year}")
        for r, week in enumerate(calendar.Calendar(firstweekday=0).monthdayscalendar(self._year, self._thang)):
            for c, day in enumerate(week):
                if day:
                    ttk.Button(self._days_frame, text=str(day), width=4,
                               command=lambda d=day: self._chon_ngay(d)).grid(row=r, column=c)

    def _chon_ngay(self, day: int):
        self.set(date(self._year, self._thang, day).strftime(cau_hinh.DINH_DANG_NGAY))
        self._popup.destroy()


# =============================================================================== KhungNhapLieu
class KhungNhapLieu(ttk.LabelFrame):
    """Form dựng từ danh sách trường.
    Mỗi trường là dict: key, label, kind (entry|combo|date|radio|spin|text|check), values, show, required, readonly..."""

    def __init__(self, parent, title, fields):
        super().__init__(parent, text=title, padding=cau_hinh.LE)
        self.fields = fields
        self.vars, self.thanh_phan = {}, {}
        self.columnconfigure(1, weight=1)
        for row, f in enumerate(fields):
            kind = f.get("kind", "entry")
            star = " *" if f.get("required", True) and kind not in ("text", "check") else ""
            ttk.Label(self, text=f["label"] + star).grid(row=row, column=0, sticky="nw", padx=(0, cau_hinh.LE), pady=3)
            widget, var = self._tao_o_nhap(kind, f)
            widget.grid(row=row, column=1, sticky="ew", pady=3)
            self.thanh_phan[f["key"]], self.vars[f["key"]] = widget, var

    def _tao_o_nhap(self, kind, f):
        if kind == "combo":
            var = tk.StringVar(value=f.get("default", ""))
            state = "readonly" if f.get("readonly", True) else "normal"
            return ttk.Combobox(self, textvariable=var, values=f.get("values", []), state=state, width=f.get("width", 26)), var
        if kind == "ngay":
            return OChonNgay(self), None
        if kind == "radio":
            values = f["values"]
            var = tk.StringVar(value=values[0])
            box = ttk.Frame(self)
            for i, val in enumerate(values):
                ttk.Radiobutton(box, text=str(val), value=str(val), variable=var).grid(row=0, column=i, padx=(0, 10))
            return box, var
        if kind == "spin":
            var = tk.StringVar(value=str(f.get("from", 1)))
            return ttk.Spinbox(self, from_=f.get("from", 1), to=f.get("to", 10), textvariable=var, width=8), var
        if kind == "text":
            return tk.Text(self, height=f.get("height", 3), width=26, wrap="word", font=cau_hinh.FONT_NORMAL,
                           relief="solid", borderwidth=1), None
        if kind == "check":
            var = tk.BooleanVar()
            return ttk.Checkbutton(self, variable=var), var
        var = tk.StringVar(value=f.get("default", ""))
        return ttk.Entry(self, textvariable=var, show=f.get("show", ""), width=f.get("width", 28)), var

    def _loai(self, key):
        return next(f.get("kind", "entry") for f in self.fields if f["key"] == key)

    def get(self) -> dict:
        du_lieu = {}
        for f in self.fields:
            key, kind = f["key"], f.get("kind", "entry")
            if kind == "ngay":
                du_lieu[key] = self.thanh_phan[key].get()
            elif kind == "text":
                du_lieu[key] = self.thanh_phan[key].get("1.0", "end-1c").strip()
            elif kind == "check":
                du_lieu[key] = bool(self.vars[key].get())
            else:
                du_lieu[key] = str(self.vars[key].get()).strip()
        return du_lieu

    def set(self, du_lieu: dict):
        for f in self.fields:
            key, kind = f["key"], f.get("kind", "entry")
            if key not in du_lieu:
                continue
            value = du_lieu[key]
            if kind == "ngay":
                self.thanh_phan[key].set(value)
            elif kind == "text":
                self.thanh_phan[key].delete("1.0", "end")
                self.thanh_phan[key].insert("1.0", value or "")
            else:
                self.vars[key].set(value)

    def clear(self):
        for f in self.fields:
            key, kind = f["key"], f.get("kind", "entry")
            if kind == "ngay":
                self.thanh_phan[key].set("")
            elif kind == "text":
                self.thanh_phan[key].delete("1.0", "end")
            elif kind == "radio":
                self.vars[key].set(str(f["values"][0]))
            elif kind == "spin":
                self.vars[key].set(str(f.get("from", 1)))
            elif kind == "check":
                self.vars[key].set(False)
            else:
                self.vars[key].set(f.get("default", ""))

    def dat_danh_sach(self, key, values):
        """Cập nhật danh sách lựa chọn của Combobox."""
        self.thanh_phan[key]["values"] = list(values)

    def bat_tat(self, key, enabled: bool):
        widget, kind = self.thanh_phan[key], self._loai(key)
        if kind in ("ngay", "radio"):
            for child in widget.winfo_children():
                try:
                    child.configure(state="normal" if enabled else "disabled")
                except tk.TclError:
                    pass
        elif kind == "combo":
            widget.configure(state="readonly" if enabled else "disabled")
        else:
            widget.configure(state="normal" if enabled else "disabled")

    def khi_thay_doi(self, key, callback):
        """Gọi callback khi giá trị của combobox/entry thay đổi."""
        widget = self.thanh_phan[key]
        if self._loai(key) == "combo":
            widget.bind("<<ComboboxSelected>>", lambda e: callback())
        else:
            widget.bind("<FocusOut>", lambda e: callback())


# =============================================================================== NhanTrangThai
class NhanTrangThai(tk.Label):
    CAC_MUC = {"ok": ("#1b6b2a", cau_hinh.MAU_TOT), "warn": ("#7a5a00", cau_hinh.MAU_CANH_BAO),
              "danger": ("#8a1c1c", cau_hinh.MAU_NGUY_HIEM), "muted": ("#444444", cau_hinh.MAU_XAM)}

    def __init__(self, parent, text="", level="muted"):
        super().__init__(parent, font=cau_hinh.FONT_BOLD, padx=8, pady=2)
        self.set(text, level)

    def set(self, text, level="muted"):
        fg, bg = self.CAC_MUC.get(level, self.CAC_MUC["muted"])
        self.configure(text=text, fg=fg, bg=bg)


# =============================================================================== ThePhong + SoDoTang
class ThePhong(tk.Canvas):
    """Thẻ phòng vẽ bằng Canvas: màu theo trạng thái, thanh lấp đầy, bấm để chọn, di chuột đổi viền."""
    W, H = 132, 88

    def __init__(self, parent, phong_dang_xet, so_dang_o: int, khi_bam=None):
        super().__init__(parent, width=self.W, height=self.H, bg=cau_hinh.MAU_NEN, highlightthickness=0)
        self.room, self.occupied, self.khi_bam, self.selected = phong_dang_xet, so_dang_o, khi_bam, False
        self.bind("<Button-1>", lambda e: self.khi_bam and self.khi_bam(self.room.ma))
        self.bind("<Enter>", lambda e: self._ve(hover=True))
        self.bind("<Leave>", lambda e: self._ve())
        self.configure(cursor="hand2")
        self._ve()

    def _mau_nen(self):
        if self.room.trang_thai != "Hoạt động":
            return cau_hinh.MAU_XAM
        if self.occupied >= self.room.suc_chua:
            return cau_hinh.MAU_NGUY_HIEM
        if self.occupied == 0:
            return cau_hinh.MAU_TOT
        return cau_hinh.MAU_CANH_BAO

    def dat_chon(self, selected: bool):
        self.selected = selected
        self._ve()

    def _ve(self, hover=False):
        self.delete("all")
        outline = cau_hinh.MAU_CHINH if (self.selected or hover) else "#9aa5b1"
        width = 3 if self.selected else 1
        self.create_rectangle(3, 3, self.W - 3, self.H - 3, fill=self._mau_nen(), outline=outline, width=width)
        self.create_text(10, 16, anchor="w", text=self.room.ma, font=cau_hinh.FONT_BOLD)
        self.create_text(10, 36, anchor="w", text=self.room.loai_phong, font=(cau_hinh.FONT_FAMILY, 9), fill="#444444")
        label = "Bảo trì" if self.room.trang_thai != "Hoạt động" else f"{self.occupied}/{self.room.suc_chua} người"
        self.create_text(10, 54, anchor="w", text=label, font=cau_hinh.FONT_NORMAL)
        bar_w = self.W - 20
        self.create_rectangle(10, 68, 10 + bar_w, 76, fill="white", outline="#9aa5b1")
        if self.room.trang_thai == "Hoạt động" and self.room.suc_chua:
            ratio = min(1.0, self.occupied / self.room.suc_chua)
            if ratio > 0:
                self.create_rectangle(10, 68, 10 + bar_w * ratio, 76, fill=cau_hinh.MAU_CHINH, outline="")


class SoDoTang(ttk.Frame):
    """Sơ đồ tầng: mỗi tầng một hàng, mỗi phòng một ThePhong."""

    def __init__(self, parent, he_thong, khi_chon=None):
        super().__init__(parent)
        self.he_thong, self.khi_chon = he_thong, khi_chon
        self.cards: dict = {}
        self.ma_dang_chon = None

    def show(self, ma_toa: str):
        for child in self.winfo_children():
            child.destroy()
        self.cards.clear()
        phong = [r for r in self.he_thong.phong.all() if r.ma_toa == ma_toa]
        if not phong:
            ttk.Label(self, text="Tòa này chưa có phòng.", style="Muted.TLabel").grid(row=0, column=0, padx=10, pady=10)
            return
        for row, tang in enumerate(sorted({r.tang for r in phong}, reverse=True)):
            ttk.Label(self, text=f"Tầng {tang}", font=cau_hinh.FONT_BOLD).grid(row=row, column=0, padx=(4, 10), sticky="w")
            line = ttk.Frame(self)
            line.grid(row=row, column=1, sticky="w", pady=4)
            for col, phong_dang_xet in enumerate(sorted((r for r in phong if r.tang == tang), key=lambda r: r.ma)):
                card = ThePhong(line, phong_dang_xet, self.he_thong.phong.so_nguoi_o(phong_dang_xet.ma), self._da_bam)
                card.grid(row=0, column=col, padx=3)
                self.cards[phong_dang_xet.ma] = card
        if self.ma_dang_chon in self.cards:
            self.cards[self.ma_dang_chon].dat_chon(True)

    def _da_bam(self, ma_phong: str):
        if self.ma_dang_chon in self.cards:
            self.cards[self.ma_dang_chon].dat_chon(False)
        self.ma_dang_chon = ma_phong
        self.cards[ma_phong].dat_chon(True)
        if self.khi_chon:
            self.khi_chon(ma_phong)


# =============================================================================== Biểu đồ
class BieuDoCot(tk.Canvas):
    """Biểu đồ cột nhóm vẽ bằng Canvas. Dùng set_data(labels, series) với series = [(tên, [giá trị], màu), ...]"""
    BANG_MAU = ["#1f5c99", "#e08a1e", "#2e9e5b", "#b04a4a"]

    def __init__(self, parent, title="", height=230, formatter=lambda x: f"{x:,.0f}"):
        super().__init__(parent, height=height, bg="white", highlightthickness=1, highlightbackground="#c9d1da")
        self.title, self.formatter = title, formatter
        self.labels, self.series = [], []
        self.bind("<Configure>", lambda e: self.ve_lai())

    def dat_du_lieu(self, labels, series):
        self.labels, self.series = list(labels), list(series)
        self.ve_lai()

    def ve_lai(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 50 or h < 50:
            return
        self.create_text(w / 2, 14, text=self.title, font=cau_hinh.FONT_BOLD, fill=cau_hinh.MAU_CHINH)
        peak = max((max(vals) for _, vals, _ in self.series if vals), default=0)
        if not self.labels or peak <= 0:
            self.create_text(w / 2, h / 2, text="Chưa có dữ liệu", fill="#888888")
            return
        left, right, top, bottom = 56, 14, 52, 34
        plot_w, plot_h = w - left - right, h - top - bottom
        for i in range(5):                                           # lưới ngang + nhãn trục
            y = top + plot_h * i / 4
            self.create_line(left, y, w - right, y, fill="#e3e8ee")
            self.create_text(left - 6, y, anchor="e", text=self.formatter(peak * (4 - i) / 4), font=(cau_hinh.FONT_FAMILY, 8))
        n_groups, n_series = len(self.labels), max(1, len(self.series))
        group_w = plot_w / n_groups
        bar_w = min(38, group_w * 0.7 / n_series)
        for g, label in enumerate(self.labels):
            x0 = left + g * group_w + (group_w - bar_w * n_series) / 2
            for s, (_, vals, color) in enumerate(self.series):
                value = vals[g] if g < len(vals) else 0
                bar_h = plot_h * value / peak
                x = x0 + s * bar_w
                self.create_rectangle(x, top + plot_h - bar_h, x + bar_w - 2, top + plot_h, fill=color or self.BANG_MAU[s % 4], outline="")
                if value:
                    self.create_text(x + bar_w / 2 - 1, top + plot_h - bar_h - 8, text=self.formatter(value), font=(cau_hinh.FONT_FAMILY, 8))
            self.create_text(left + g * group_w + group_w / 2, h - bottom + 14, text=label, font=(cau_hinh.FONT_FAMILY, 9))
        lx = left
        for s, (ten_goi, _, color) in enumerate(self.series):          # chú thích
            if len(self.series) > 1:
                self.create_rectangle(lx, 28, lx + 10, 38, fill=color or self.BANG_MAU[s % 4], outline="")
                self.create_text(lx + 14, 33, anchor="w", text=ten_goi, font=(cau_hinh.FONT_FAMILY, 9))
                lx += 24 + 7 * len(ten_goi)


class BieuDoVong(tk.Canvas):
    """Biểu đồ vòng thể hiện một tỷ lệ phần trăm (ví dụ tỷ lệ lấp đầy)."""

    def __init__(self, parent, title="", size=190):
        super().__init__(parent, width=size, height=size, bg="white", highlightthickness=1, highlightbackground="#c9d1da")
        self.title, self.size, self.percent, self.caption = title, size, 0.0, ""
        self.bind("<Configure>", lambda e: self.ve_lai())

    def dat_gia_tri(self, percent: float, caption: str = ""):
        self.percent, self.caption = max(0.0, min(100.0, percent)), caption
        self.ve_lai()

    def ve_lai(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 60 or h < 60:
            return
        self.create_text(w / 2, 14, text=self.title, font=cau_hinh.FONT_BOLD, fill=cau_hinh.MAU_CHINH)
        r = min(w, h) / 2 - 30
        cx, cy = w / 2, h / 2 + 8
        box = (cx - r, cy - r, cx + r, cy + r)
        self.create_arc(*box, start=0, extent=359.9, style="arc", width=16, outline="#e3e8ee")
        if self.percent > 0:
            color = cau_hinh.MAU_CHINH if self.percent < 90 else "#c0392b"
            self.create_arc(*box, start=90, extent=-3.599 * self.percent, style="arc", width=16, outline=color)
        self.create_text(cx, cy - 6, text=f"{self.percent:.0f}%", font=(cau_hinh.FONT_FAMILY, 20, "bold"))
        self.create_text(cx, cy + 18, text=self.caption, font=(cau_hinh.FONT_FAMILY, 9), fill="#666666")


# =============================================================================== Sơ đồ mô phỏng (Canvas tương tác)
class _CanvasSoDo(tk.Canvas):
    """Canvas vẽ sơ đồ mô phỏng: tự vẽ lại khi đổi kích thước, bấm vào vùng nào thì gọi khi_chon(vung)."""
    NHAN_TRONG = "Chưa có dữ liệu"

    def __init__(self, parent, khi_chon=None, height=380, width=400):
        super().__init__(parent, height=height, width=width, bg="white", highlightthickness=1, highlightbackground="#c9d1da")
        self.khi_chon, self.mo_ta, self.tham_so, self.vung = khi_chon, None, None, []
        self.bind("<Configure>", lambda e: self.ve_lai())
        self.bind("<Button-1>", self._khi_bam)
        self.bind("<Motion>", self._khi_di_chuot)

    def hien_thi(self, mo_ta, tham_so=None):
        self.mo_ta, self.tham_so = mo_ta, tham_so
        self.ve_lai()

    def ve(self, w, h) -> list:
        raise NotImplementedError

    def ve_lai(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 50 or h < 50:
            return
        if self.mo_ta is None:
            self.vung = []
            self.create_text(w / 2, h / 2, text=self.NHAN_TRONG, fill="#888888", font=(cau_hinh.FONT_FAMILY, 10))
            return
        self.vung = self.ve(w, h)

    def _khi_bam(self, su_kien):
        vung = ve_so_do.tim_vung(self.vung, su_kien.x, su_kien.y)
        if vung is not None and self.khi_chon:
            self.khi_chon(vung)

    def _khi_di_chuot(self, su_kien):
        self.configure(cursor="hand2" if ve_so_do.tim_vung(self.vung, su_kien.x, su_kien.y) else "")


class MoPhongPhong(_CanvasSoDo):
    """Mặt bằng một phòng: giường (kèm tên sinh viên), tủ, bàn, quạt, điều hòa, cửa, WC."""
    NHAN_TRONG = "Bấm vào một phòng ở bên trái để xem mô phỏng chi tiết"

    def ve(self, w, h):
        return ve_so_do.ve_phong(self, w, h, self.mo_ta, self.tham_so)


class MoPhongToaNha(_CanvasSoDo):
    """Mặt cắt tòa nhà theo từng tầng, mỗi phòng là một ô đổi màu theo số người ở."""
    NHAN_TRONG = "Chưa có tòa nhà để hiển thị"

    def ve(self, w, h):
        return ve_so_do.ve_toa_nha(self, w, h, self.mo_ta, self.tham_so)
