"""Tab Công cụ: dữ liệu mẫu (random), sao lưu/khôi phục, xuất báo cáo, nhật ký, hệ thống."""
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import config
import api_client
import reports
import sample_data
import sysutil
from storage import StorageError
from validators import ValidationError


class ToolsTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master, padding=8)
        self.app, self.service = app, app.service
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        self.rowconfigure(2, weight=1)
        self._build_sample()
        self._build_export()
        self._build_backup()
        self._build_api()
        self._build_log()
        self.refresh()

    # ---- dữ liệu mẫu ------------------------------------------------------
    def _build_sample(self):
        box = ttk.LabelFrame(self, text="Dữ liệu mẫu (module random)", padding=10)
        box.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=(0, 6))
        self.n_students = tk.StringVar(value="60")
        self.seed = tk.StringVar()
        ttk.Label(box, text="Số sinh viên:").grid(row=0, column=0, sticky="w")
        ttk.Entry(box, textvariable=self.n_students, width=8).grid(row=0, column=1, padx=6)
        ttk.Label(box, text="Seed (tùy chọn):").grid(row=0, column=2, sticky="w")
        ttk.Entry(box, textvariable=self.seed, width=8).grid(row=0, column=3, padx=6)
        ttk.Button(box, text="Sinh dữ liệu mẫu", command=self.on_generate).grid(row=1, column=0, columnspan=2,
                                                                                pady=(8, 0), sticky="we")
        ttk.Button(box, text="Xóa toàn bộ dữ liệu", command=self.on_clear).grid(row=1, column=2, columnspan=2,
                                                                                pady=(8, 0), padx=6, sticky="we")
        ttk.Button(box, text="Thông tin hệ thống", command=self.on_sysinfo).grid(row=2, column=0, columnspan=4,
                                                                                 pady=(8, 0), sticky="we")

    def on_generate(self):
        try:
            n = int(self.n_students.get())
            seed = int(self.seed.get()) if self.seed.get().strip() else None
        except ValueError:
            messagebox.showwarning("Dữ liệu chưa hợp lệ", "Số sinh viên và seed phải là số nguyên.", parent=self)
            return
        if not messagebox.askyesno("Xác nhận", "Dữ liệu hiện tại sẽ bị thay bằng dữ liệu mẫu "
                                   "(hệ thống tự sao lưu trước). Tiếp tục?", icon="warning", parent=self):
            return
        try:
            self.service.backup.create()
            counts = sample_data.generate(self.service, n, seed)
        except (StorageError, ValidationError) as exc:
            messagebox.showerror("Lỗi", str(exc), parent=self)
            return
        self.app.log("Sinh dữ liệu mẫu")
        self.app.refresh_all()
        messagebox.showinfo("Hoàn tất", "Đã tạo: " + ", ".join(f"{v} {k}" for k, v in counts.items()), parent=self)

    def on_clear(self):
        if not messagebox.askyesno("Xác nhận xóa", "Xóa TOÀN BỘ dữ liệu nghiệp vụ? (tự sao lưu trước)",
                                   icon="warning", parent=self):
            return
        try:
            self.service.backup.create()
            self.service.clear_data()
        except StorageError as exc:
            messagebox.showerror("Lỗi", str(exc), parent=self)
            return
        self.app.log("Xóa toàn bộ dữ liệu")
        self.app.refresh_all()

    def on_sysinfo(self):
        messagebox.showinfo("Thông tin hệ thống", sysutil.describe_environment(), parent=self)

    # ---- xuất báo cáo -----------------------------------------------------
    def _build_export(self):
        box = ttk.LabelFrame(self, text="Xuất báo cáo", padding=10)
        box.grid(row=0, column=1, sticky="nsew", padx=(6, 0), pady=(0, 6))
        self.kind = tk.StringVar(value=reports.KINDS[0])
        self.fmt = tk.StringVar(value="csv")
        ttk.Label(box, text="Dữ liệu:").grid(row=0, column=0, sticky="w")
        ttk.Combobox(box, textvariable=self.kind, values=list(reports.KINDS), state="readonly",
                     width=20).grid(row=0, column=1, columnspan=3, padx=6, sticky="w")
        ttk.Label(box, text="Định dạng:").grid(row=1, column=0, sticky="w", pady=6)
        for i, f in enumerate(reports.FORMATS):
            ttk.Radiobutton(box, text=f.upper(), value=f, variable=self.fmt).grid(row=1, column=1 + i, sticky="w")
        ttk.Button(box, text="Xuất file...", command=self.on_export).grid(row=2, column=0, columnspan=2, sticky="we")
        ttk.Button(box, text="Báo cáo tổng hợp (.txt)", command=self.on_summary).grid(
            row=2, column=2, columnspan=2, padx=6, sticky="we")

    def on_export(self):
        os.makedirs(config.EXPORT_DIR, exist_ok=True)
        fmt = self.fmt.get()
        path = filedialog.asksaveasfilename(parent=self, defaultextension=f".{fmt}", initialdir=config.EXPORT_DIR,
                                            initialfile=f"{self.kind.get().replace(' ', '_')}.{fmt}")
        if not path:
            return
        try:
            n = reports.export(self.service, self.kind.get(), fmt, path)
        except ValidationError as exc:
            messagebox.showerror("Lỗi xuất file", str(exc), parent=self)
            return
        self.app.log(f"Xuất {self.kind.get()} ({fmt})")
        messagebox.showinfo("Đã xuất", f"Đã ghi {n} dòng vào:\n{path}", parent=self)

    def on_summary(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".txt", initialdir=config.EXPORT_DIR,
                                            initialfile="bao_cao_tong_hop.txt")
        if not path:
            return
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(reports.summary_text(self.service))
        except OSError as exc:
            messagebox.showerror("Lỗi ghi file", str(exc), parent=self)
            return
        messagebox.showinfo("Đã xuất", f"Đã lưu báo cáo tại:\n{path}", parent=self)

    # ---- sao lưu / khôi phục ----------------------------------------------
    def _build_backup(self):
        box = ttk.LabelFrame(self, text="Sao lưu / khôi phục", padding=10)
        box.grid(row=1, column=0, sticky="nsew", padx=(0, 6), pady=(0, 6))
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        self.backup_list = tk.Listbox(box, height=6, exportselection=False)
        self.backup_list.grid(row=0, column=0, columnspan=2, sticky="nsew")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.backup_list.yview)
        self.backup_list.configure(yscrollcommand=sb.set)
        sb.grid(row=0, column=2, sticky="ns")
        ttk.Button(box, text="Sao lưu ngay", command=self.on_backup).grid(row=1, column=0, sticky="we", pady=(8, 0))
        ttk.Button(box, text="Khôi phục bản chọn", command=self.on_restore).grid(
            row=1, column=1, columnspan=2, sticky="we", padx=(6, 0), pady=(8, 0))

    def on_backup(self):
        try:
            name = self.service.backup.create()
        except StorageError as exc:
            messagebox.showerror("Lỗi sao lưu", str(exc), parent=self)
            return
        self.app.log(f"Sao lưu {name}")
        self.refresh()

    def on_restore(self):
        selection = self.backup_list.curselection()
        if not selection:
            messagebox.showinfo("Chưa chọn", "Hãy chọn một bản sao lưu trong danh sách.", parent=self)
            return
        name = self.backup_list.get(selection[0])
        if not messagebox.askyesno("Xác nhận khôi phục", f"Khôi phục dữ liệu từ {name}? Dữ liệu hiện tại sẽ "
                                   "được sao lưu trước rồi bị thay thế.", icon="warning", parent=self):
            return
        try:
            self.service.backup.create()
            self.service.backup.restore(name)
            self.service.reload_all()
        except StorageError as exc:
            messagebox.showerror("Lỗi khôi phục", str(exc), parent=self)
            return
        self.app.log(f"Khôi phục {name}")
        self.app.refresh_all()

    # ---- API tỉnh/thành -----------------------------------------------------
    def _build_api(self):
        box = ttk.LabelFrame(self, text="Lấy dữ liệu từ API: danh sách tỉnh/thành (dùng cho Quê quán)", padding=10)
        box.grid(row=1, column=1, sticky="nsew", padx=(6, 0), pady=(0, 6))
        box.columnconfigure(0, weight=1)
        box.rowconfigure(2, weight=1)
        self.api_button = ttk.Button(box, text="Lấy danh sách tỉnh/thành từ API", command=self.on_fetch)
        self.api_button.grid(row=0, column=0, sticky="we")
        self.progress = ttk.Progressbar(box, mode="indeterminate")
        self.progress.grid(row=1, column=0, sticky="we", pady=6)
        self.api_log = tk.Text(box, height=6, state="disabled", wrap="word", font=config.FONT)
        self.api_log.grid(row=2, column=0, sticky="nsew")
        info = self.service.province_info()
        if info.get("provinces"):
            self._log_api(f"Đang dùng {len(info['provinces'])} tỉnh/thành từ {info.get('source', 'API')} "
                          f"(cập nhật {info.get('fetched_at', '?')}).")
        else:
            self._log_api("Chưa lấy từ API: đang dùng danh sách dự phòng có sẵn.")

    def _log_api(self, text):
        self.api_log.configure(state="normal")
        self.api_log.insert("end", text + "\n")
        self.api_log.see("end")
        self.api_log.configure(state="disabled")

    def on_fetch(self):
        self.api_button.configure(state="disabled")
        self.progress.start(12)
        self._log_api("Đang kết nối tới API...")
        results = queue.Queue()

        def worker():
            try:
                results.put(("ok", api_client.fetch_provinces()))
            except api_client.ApiError as exc:
                results.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()
        self.after(200, self._poll_fetch, results)

    def _poll_fetch(self, results):
        try:
            status, payload = results.get_nowait()
        except queue.Empty:
            self.after(200, self._poll_fetch, results)
            return
        self.progress.stop()
        self.api_button.configure(state="normal")
        if status == "error":
            self._log_api(f"Lỗi: {payload}")
            messagebox.showerror("Không lấy được dữ liệu", payload, parent=self)
            return
        try:
            self.service.save_provinces(payload)
        except StorageError as exc:
            self._log_api(f"Lỗi lưu file: {exc}")
            return
        self._log_api(f"Đã lưu {len(payload['provinces'])} tỉnh/thành vào provinces.json "
                      f"(nguồn {payload['source']}).")
        self.app.log("Lấy danh sách tỉnh/thành từ API")
        self.app.refresh_all()

    # ---- nhật ký ----------------------------------------------------------
    def _build_log(self):
        box = ttk.LabelFrame(self, text="Nhật ký hoạt động (200 dòng gần nhất)", padding=10)
        box.grid(row=2, column=0, columnspan=2, sticky="nsew")
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        self.log_text = tk.Text(box, height=8, state="disabled", wrap="none", font=("Consolas", 9))
        self.log_text.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        sb.grid(row=0, column=1, sticky="ns")

    def refresh(self):
        self.backup_list.delete(0, "end")
        for name in self.service.backup.list():
            self.backup_list.insert("end", name)
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.insert("end", "\n".join(self.service.log.tail(200)))
        self.log_text.see("end")
        self.log_text.configure(state="disabled")
