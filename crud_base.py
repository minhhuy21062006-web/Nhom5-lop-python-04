"""Lớp cơ sở CrudTab: form nhập + bảng dữ liệu + tìm kiếm/lọc + Thêm/Sửa/Xóa."""
import difflib
import tkinter as tk
from tkinter import messagebox, ttk

import config
from storage import StorageError
from ui.widgets import DateEntry, TableFrame
from validators import ValidationError

AUTO_TEXT = "(tự sinh)"


class Field:
    def __init__(self, key, label, kind="entry", options=None, default="",
                 auto=False, readonly_on_edit=False, width=26, height=3):
        self.key, self.label, self.kind = key, label, kind
        self.options, self.default = options, default
        self.auto, self.readonly_on_edit = auto, readonly_on_edit
        self.width, self.height = width, height


class CrudTab(ttk.Frame):
    name = "bản ghi"
    repo_name = ""
    columns = []
    search_columns = []
    filter_label = ""
    filter_values = ()
    filter_column = ""
    filter2_label = ""
    filter2_column = ""

    def __init__(self, master, app):
        super().__init__(master, padding=8)
        self.app = app
        self.service = app.service
        self.fields = self.build_fields()
        self.widgets, self.vars = {}, {}
        self.all_rows = []
        self.current_key = None
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self._build_form()
        self._build_table_area()
        self.clear_form()
        self.refresh()

    # ---- các hàm lớp con ghi đè -------------------------------------------
    def build_fields(self):
        return []

    def table_rows(self):
        return []

    def create(self, values):
        raise NotImplementedError

    def update(self, key, values):
        raise NotImplementedError

    def remove(self, key):
        raise NotImplementedError

    def form_values(self, key):
        obj = getattr(self.service, self.repo_name).get(key)
        return obj.to_dict() if obj else None

    def row_tag(self, row):
        return ""

    def match_filter(self, row, value):
        return str(row.get(self.filter_column)) == value

    def extra_actions(self):
        return []

    def filter2_values(self):
        return []

    def footer_text(self, rows):
        return ""

    def on_field_change(self, key):
        pass

    def delete_warning(self, key):
        return ""

    # ---- xây dựng giao diện -------------------------------------------------
    def _build_form(self):
        box = ttk.LabelFrame(self, text=f"Thông tin {self.name}", padding=10)
        box.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        box.columnconfigure(1, weight=1)
        for r, f in enumerate(self.fields):
            ttk.Label(box, text=f"{f.label}:").grid(row=r, column=0, sticky="nw", pady=3, padx=(0, 8))
            widget = self._make_widget(box, f)
            widget.grid(row=r, column=1, sticky="we", pady=3)
            self.widgets[f.key] = widget
        bar = ttk.Frame(box)
        bar.grid(row=len(self.fields), column=0, columnspan=2, sticky="we", pady=(12, 0))
        bar.columnconfigure(0, weight=1)
        bar.columnconfigure(1, weight=1)
        actions = [("Thêm mới", self.on_add), ("Cập nhật", self.on_update),
                   ("Xóa", self.on_delete), ("Làm mới form", self.clear_form)] + list(self.extra_actions())
        for i, (text, command) in enumerate(actions):
            ttk.Button(bar, text=text, command=command).grid(row=i // 2, column=i % 2,
                                                              sticky="we", padx=2, pady=2)

    def _make_widget(self, parent, f):
        var = None
        if f.kind == "combo":
            var = tk.StringVar()
            widget = ttk.Combobox(parent, textvariable=var, state="readonly", width=f.width)
            widget.bind("<<ComboboxSelected>>", lambda _e, k=f.key: self.on_field_change(k))
        elif f.kind == "date":
            widget = DateEntry(parent)
        elif f.kind == "text":
            widget = tk.Text(parent, width=f.width, height=f.height, wrap="word", font=config.FONT)
        elif f.kind == "check":
            var = tk.BooleanVar()
            widget = ttk.Checkbutton(parent, text=f.options or "", variable=var)
        elif f.kind == "radio":
            var = tk.StringVar()
            widget = ttk.Frame(parent)
            for i, option in enumerate(f.options):
                ttk.Radiobutton(widget, text=option, value=option, variable=var).grid(
                    row=0, column=i, padx=(0, 12))
        else:
            var = tk.StringVar()
            widget = ttk.Entry(parent, textvariable=var, width=f.width)
        self.vars[f.key] = var
        return widget

    def _build_table_area(self):
        right = ttk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        bar = ttk.Frame(right)
        bar.grid(row=0, column=0, sticky="we", pady=(0, 6))
        self.search_field = tk.StringVar(value="Tất cả")
        self.keyword = tk.StringVar()
        self.fuzzy = tk.BooleanVar(value=False)
        self.filter_var = tk.StringVar(value="Tất cả")
        self.filter2_var = tk.StringVar(value="Tất cả")
        col = 0
        if self.search_columns:
            ttk.Label(bar, text="Tìm theo:").grid(row=0, column=col, padx=(0, 4))
            combo = ttk.Combobox(bar, textvariable=self.search_field, state="readonly", width=14,
                                 values=["Tất cả"] + [label for label, _ in self.search_columns])
            combo.grid(row=0, column=col + 1)
            combo.bind("<<ComboboxSelected>>", lambda _e: self.apply_filter())
            entry = ttk.Entry(bar, textvariable=self.keyword, width=22)
            entry.grid(row=0, column=col + 2, padx=6)
            entry.bind("<KeyRelease>", lambda _e: self.apply_filter())
            ttk.Checkbutton(bar, text="Gần đúng", variable=self.fuzzy,
                            command=self.apply_filter).grid(row=0, column=col + 3, padx=4)
            col += 4
        if self.filter_values:
            ttk.Label(bar, text=f"{self.filter_label}:").grid(row=0, column=col, padx=(10, 4))
            fcombo = ttk.Combobox(bar, textvariable=self.filter_var, state="readonly", width=14,
                                  values=["Tất cả"] + list(self.filter_values))
            fcombo.grid(row=0, column=col + 1)
            fcombo.bind("<<ComboboxSelected>>", lambda _e: self.apply_filter())
            col += 2
        if self.filter2_label:
            ttk.Label(bar, text=f"{self.filter2_label}:").grid(row=0, column=col, padx=(10, 4))
            self.filter2_combo = ttk.Combobox(bar, textvariable=self.filter2_var, state="readonly",
                                              width=10, values=["Tất cả"])
            self.filter2_combo.grid(row=0, column=col + 1)
            self.filter2_combo.bind("<<ComboboxSelected>>", lambda _e: self.apply_filter())
            col += 2
        ttk.Button(bar, text="Xóa lọc", command=self.reset_filter).grid(row=0, column=col, padx=8)
        self.table = TableFrame(right, self.columns)
        self.table.grid(row=1, column=0, sticky="nsew")
        self.table.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.count_var = tk.StringVar()
        ttk.Label(right, textvariable=self.count_var, foreground="#546e7a").grid(
            row=2, column=0, sticky="w", pady=(4, 0))

    # ---- dữ liệu form -----------------------------------------------------
    def get_values(self):
        out = {}
        for f in self.fields:
            widget, var = self.widgets[f.key], self.vars[f.key]
            if f.kind == "date":
                out[f.key] = widget.get()
            elif f.kind == "text":
                out[f.key] = widget.get("1.0", "end").strip()
            else:
                out[f.key] = var.get()
        return out

    def _set_enabled(self, f, enabled):
        widget = self.widgets[f.key]
        if f.kind == "combo":
            widget.configure(state="readonly" if enabled else "disabled")
        elif f.kind == "date":
            widget.set_state("normal" if enabled else "disabled")
        elif f.kind == "radio":
            for child in widget.winfo_children():
                child.configure(state="normal" if enabled else "disabled")
        else:
            widget.configure(state="normal" if enabled else "disabled")

    def _set_value(self, f, value):
        widget = self.widgets[f.key]
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        if f.kind == "date":
            widget.set(str(value))
        elif f.kind == "text":
            widget.configure(state="normal")
            widget.delete("1.0", "end")
            widget.insert("1.0", str(value))
        elif f.kind == "check":
            self.vars[f.key].set(bool(value))
        else:
            self.vars[f.key].set(str(value))

    def clear_form(self):
        self.current_key = None
        self.table.tree.selection_remove(*self.table.tree.selection())
        for f in self.fields:
            self._set_enabled(f, True)
            default = f.default() if callable(f.default) else f.default
            self._set_value(f, default if not f.auto else AUTO_TEXT)
            if f.auto:
                self._set_enabled(f, False)

    def on_select(self, _event=None):
        key = self.table.tree.selected_key()
        if key is None:
            return
        values = self.form_values(key)
        if values is None:
            return
        self.current_key = key
        for f in self.fields:
            self._set_enabled(f, True)
            if f.key in values:
                self._set_value(f, values[f.key])
            if f.auto or f.readonly_on_edit:
                self._set_enabled(f, False)

    # ---- bảng dữ liệu -----------------------------------------------------
    def refresh(self):
        for f in self.fields:
            if f.kind == "combo" and f.options is not None:
                options = f.options() if callable(f.options) else f.options
                self.widgets[f.key].configure(values=list(options))
        self.all_rows = self.table_rows()
        if self.filter2_label:
            values = ["Tất cả"] + list(self.filter2_values())
            self.filter2_combo.configure(values=values)
            if self.filter2_var.get() not in values:
                self.filter2_var.set("Tất cả")
        self.apply_filter()

    def reset_filter(self):
        self.keyword.set("")
        self.search_field.set("Tất cả")
        self.filter_var.set("Tất cả")
        self.filter2_var.set("Tất cả")
        self.apply_filter()

    def _match(self, keyword, text):
        if keyword in text:
            return True
        if self.fuzzy.get():
            return any(difflib.SequenceMatcher(None, keyword, w).ratio() >= 0.7 for w in text.split())
        return False

    def apply_filter(self):
        rows = self.all_rows
        flt = self.filter_var.get()
        if self.filter_values and flt != "Tất cả":
            rows = [r for r in rows if self.match_filter(r, flt)]
        flt2 = self.filter2_var.get()
        if self.filter2_label and flt2 != "Tất cả":
            rows = [r for r in rows if str(r.get(self.filter2_column)) == flt2]
        keyword = self.keyword.get().strip().lower()
        if keyword and self.search_columns:
            crit = self.search_field.get()
            cols = [c for label, c in self.search_columns if crit in ("Tất cả", label)]
            rows = [r for r in rows if any(self._match(keyword, str(r.get(c, "")).lower()) for c in cols)]
        self.table.set_rows(rows, self.row_tag)
        self.count_var.set(f"Hiển thị {len(rows)} / {len(self.all_rows)} bản ghi{self.footer_text(rows)}")

    # ---- thao tác ---------------------------------------------------------
    def run_action(self, func):
        """Chạy thao tác, bắt lỗi dữ liệu/lưu trữ và hiển thị thông báo rõ ràng."""
        try:
            return True, func()
        except ValidationError as exc:
            messagebox.showwarning("Dữ liệu chưa hợp lệ", str(exc), parent=self)
        except StorageError as exc:
            messagebox.showerror("Lỗi lưu trữ", f"{exc}\nDữ liệu chưa bị thay đổi.", parent=self)
        except Exception as exc:  # lỗi không lường trước: báo người dùng, không làm dừng ứng dụng
            messagebox.showerror("Lỗi không mong đợi", f"{type(exc).__name__}: {exc}", parent=self)
        return False, None

    def _need_selection(self):
        if self.current_key is None:
            messagebox.showinfo("Chưa chọn dòng", f"Hãy chọn một {self.name} trong bảng trước.", parent=self)
            return False
        return True

    def on_add(self):
        values = self.get_values()
        ok, key = self.run_action(lambda: self.create(values))
        if ok:
            self.app.log(f"Thêm {self.name} {key}")
            self.app.refresh_all()
            self.clear_form()
            messagebox.showinfo("Thành công", f"Đã thêm {self.name} '{key}'.", parent=self)

    def on_update(self):
        if not self._need_selection():
            return
        key, values = self.current_key, self.get_values()
        ok, _ = self.run_action(lambda: self.update(key, values))
        if ok:
            self.app.log(f"Cập nhật {self.name} {key}")
            self.app.refresh_all()
            messagebox.showinfo("Thành công", f"Đã cập nhật {self.name} '{key}'.", parent=self)

    def on_delete(self):
        if not self._need_selection():
            return
        key = self.current_key
        message = f"Bạn có chắc muốn xóa {self.name} '{key}'?{self.delete_warning(key)}"
        if not messagebox.askyesno("Xác nhận xóa", message, icon="warning", parent=self):
            return
        ok, _ = self.run_action(lambda: self.remove(key))
        if ok:
            self.app.log(f"Xóa {self.name} {key}")
            self.app.refresh_all()
            self.clear_form()
