"""ung_dung.py - Cửa sổ chính: đăng nhập -> giao diện theo vai trò (Quản trị viên / Người dùng), menu, thanh trạng thái."""
import tkinter as tk
from datetime import datetime
from tkinter import colorchooser, messagebox, ttk

import cau_hinh
from nghiep_vu import xuat_file, du_lieu_mau
from nghiep_vu.tien_ich_sys import thong_tin_he_thong
from giao_dien import tab_quan_ly as M
from giao_dien import tab_xem as V
from giao_dien.hop_thoai import HopThoaiChon, xac_nhan, thong_bao, chay_an_toan
from giao_dien.dang_nhap import KhungDangNhap
from giao_dien.kieu_dang import ap_dung_kieu_dang
from giao_dien.thanh_phan import bang_co_cuon

NOI_DUNG_HUONG_DAN = """HƯỚNG DẪN NHANH

Quản trị viên:
 1. Tạo Tòa nhà → Phòng (mã phòng dạng A1-101: tòa A1, tầng 1).
 2. Thêm Sinh viên (hoặc Nhập CSV).
 3. Tab Hợp đồng: chọn sinh viên → chọn phòng còn chỗ → Xếp phòng.
 4. Cuối tháng: tab Hóa đơn → chọn phòng, nhập chỉ số điện/nước mới → Lập hóa đơn → Thanh toán khi sinh viên đóng tiền.
 5. Tab Vi phạm để ghi nhận; tab Tài sản để ghi tài sản từng phòng (báo hỏng/đã sửa); tab Thống kê để xem báo cáo.
    Hóa đơn có thể xuất PDF (cần thư viện reportlab) hoặc TXT.
 6. Tệp → Sao lưu dữ liệu định kỳ.

Sinh viên: đăng ký tài khoản bằng MSSV (quản trị viên phải nhập MSSV trước), sau đó xem hồ sơ, hóa đơn, vi phạm.

Phím tắt: F5 làm mới | Ctrl+F tìm kiếm | Ctrl+Q thoát."""


class UngDung(tk.Tk):
    def __init__(self, he_thong):
        super().__init__()
        self.he_thong = he_thong
        self.mssv = ""
        self.cac_tab = []
        self.bang_tab = None
        self.title(cau_hinh.TEN_UNG_DUNG)
        self.geometry("1260x740")
        self.minsize(1050, 640)
        self.accent = cau_hinh.MAU_CHINH
        ap_dung_kieu_dang(self, self.accent)
        self.bien_thanh_trang_thai = tk.StringVar(value="Sẵn sàng")
        self.clock_var = tk.StringVar()
        self.protocol("WM_DELETE_WINDOW", self.khi_dong)
        self.bind_all("<F5>", lambda e: self.lam_moi_tat_ca())
        self.bind_all("<Control-q>", lambda e: self.khi_dong())
        self.bind_all("<Control-f>", lambda e: self._focus_tim_kiem())
        self.hien_dang_nhap()

    # ------------------------------------------------------------------ chuyển màn hình
    def _xoa_man_hinh(self):
        for child in self.winfo_children():
            child.destroy()
        self.cac_tab = []
        self.bang_tab = None
        self.config(menu=tk.Menu(self))

    def hien_dang_nhap(self):
        self._xoa_man_hinh()
        self.he_thong.nguoi_dung_hien_tai = None
        self.title(cau_hinh.TEN_UNG_DUNG)
        KhungDangNhap(self, self.he_thong, self.khi_dang_nhap_xong).pack(fill="both", expand=True)

    def khi_dang_nhap_xong(self, nguoi_dung_dang_xet):
        self.he_thong.nguoi_dung_hien_tai = nguoi_dung_dang_xet
        self.mssv = nguoi_dung_dang_xet.mssv
        self.dung_man_hinh_chinh()
        if nguoi_dung_dang_xet.la_quan_tri and self.he_thong.tai_khoan.dung_mat_khau_mac_dinh(nguoi_dung_dang_xet):
            self.after(400, lambda: thong_bao(
                self, "Bạn đang dùng mật khẩu mặc định của hệ thống.\nHãy vào tab 'Tài khoản của tôi' → Đổi mật khẩu để bảo mật.",
                "Nên đổi mật khẩu"))

    def dang_xuat(self):
        if xac_nhan(self, "Đăng xuất khỏi hệ thống?"):
            self.he_thong.ghi_nhat_ky("Đăng xuất")
            self.hien_dang_nhap()

    # ------------------------------------------------------------------ giao diện chính
    def dung_man_hinh_chinh(self):
        self._xoa_man_hinh()
        nguoi_dung_dang_xet = self.he_thong.nguoi_dung_hien_tai
        self.title(f"{cau_hinh.TEN_UNG_DUNG} - {nguoi_dung_dang_xet.ho_ten} ({cau_hinh.NHAN_VAI_TRO[nguoi_dung_dang_xet.vai_tro]})")
        self._dung_menu(nguoi_dung_dang_xet.la_quan_tri)
        header = ttk.Frame(self, padding=(10, 6))
        header.pack(fill="x")
        header.columnconfigure(1, weight=1)
        ttk.Label(header, text=cau_hinh.TEN_UNG_DUNG.upper(), style="Title.TLabel").grid(row=0, column=0)
        ttk.Label(header, text=f"Xin chào, {nguoi_dung_dang_xet.ho_ten}  |  {cau_hinh.NHAN_VAI_TRO[nguoi_dung_dang_xet.vai_tro]}").grid(row=0, column=1, sticky="e", padx=10)
        ttk.Button(header, text="Đăng xuất", command=self.dang_xuat).grid(row=0, column=2)

        trang_thai = ttk.Frame(self, padding=(10, 3))
        trang_thai.pack(side="bottom", fill="x")
        trang_thai.columnconfigure(0, weight=1)
        ttk.Label(trang_thai, textvariable=self.bien_thanh_trang_thai, style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(trang_thai, textvariable=self.clock_var, style="Muted.TLabel").grid(row=0, column=1, sticky="e")
        self._cap_nhat_dong_ho()

        self.bang_tab = ttk.Notebook(self)
        self.bang_tab.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        if nguoi_dung_dang_xet.la_quan_tri:
            specs = [("Tổng quan", V.TabTongQuan), ("Tòa nhà", M.TabToaNha), ("Phòng", M.TabPhong),
                     ("Sơ đồ tầng", V.TabSoDoTang), ("Sinh viên", M.TabSinhVien), ("Hợp đồng", M.TabHopDong),
                     ("Hóa đơn", M.TabHoaDon), ("Vi phạm", M.TabViPham), ("Tài sản", M.TabTaiSan), ("Thống kê", V.TabThongKe),
                     ("Thời tiết", V.TabThoiTiet), ("Quản lý tài khoản", M.TabTaiKhoan), ("Tài khoản của tôi", V.TabTaiKhoanCuaToi)]
        else:
            specs = [("Hồ sơ của tôi", V.TabHoSoCuaToi), ("Hóa đơn", V.TabHoaDonCuaToi), ("Vi phạm", V.TabViPhamCuaToi), ("Tài sản phòng", V.TabTaiSanCuaToi),
                     ("Sơ đồ tầng", lambda p, a: V.TabSoDoTang(p, a, readonly=True)),
                     ("Thời tiết", V.TabThoiTiet), ("Tài khoản của tôi", V.TabTaiKhoanCuaToi)]
        for title, factory in specs:
            tab = factory(self.bang_tab, self)
            self.bang_tab.add(tab, text=title)
            self.cac_tab.append(tab)
        self.bang_tab.bind("<<NotebookTabChanged>>", lambda e: self._lam_moi_tab_hien_tai())
        self.dat_trang_thai_bar("Đăng nhập thành công.")

    def _dung_menu(self, la_quan_tri: bool):
        bar = tk.Menu(self)
        file_menu = tk.Menu(bar, tearoff=False)
        if la_quan_tri:
            file_menu.add_command(label="Sao lưu dữ liệu", command=self.xu_ly_sao_luu)
            file_menu.add_command(label="Khôi phục từ bản sao lưu...", command=self.xu_ly_khoi_phuc)
            file_menu.add_command(label="Xuất báo cáo tổng hợp...", command=self.xu_ly_bao_cao)
            file_menu.add_separator()
            file_menu.add_command(label="Sinh dữ liệu mẫu ngẫu nhiên...", command=self.xu_ly_du_lieu_mau)
            file_menu.add_command(label="Xem nhật ký hoạt động", command=self.hien_nhat_ky)
            file_menu.add_separator()
        file_menu.add_command(label="Đăng xuất", command=self.dang_xuat)
        file_menu.add_command(label="Thoát", command=self.khi_dong, accelerator="Ctrl+Q")
        bar.add_cascade(label="Tệp", menu=file_menu)
        view_menu = tk.Menu(bar, tearoff=False)
        view_menu.add_command(label="Làm mới dữ liệu", command=self.lam_moi_tat_ca, accelerator="F5")
        view_menu.add_command(label="Đổi màu chủ đạo...", command=self.chon_mau)
        bar.add_cascade(label="Giao diện", menu=view_menu)
        help_menu = tk.Menu(bar, tearoff=False)
        help_menu.add_command(label="Hướng dẫn nhanh", command=lambda: thong_bao(self, NOI_DUNG_HUONG_DAN, "Hướng dẫn"))
        help_menu.add_command(label="Thông tin hệ thống", command=lambda: thong_bao(self, thong_tin_he_thong(), "Thông tin hệ thống"))
        help_menu.add_command(label="Giới thiệu", command=self.hien_gioi_thieu)
        bar.add_cascade(label="Trợ giúp", menu=help_menu)
        self.config(menu=bar)

    # ------------------------------------------------------------------ tiện ích cho các tab
    def dat_trang_thai_bar(self, text):
        self.bien_thanh_trang_thai.set(f"{datetime.now():%H:%M:%S}  {text}")

    def lam_moi_tat_ca(self):
        for tab in self.cac_tab:
            tab.lam_moi()

    def _lam_moi_tab_hien_tai(self):
        if self.bang_tab and self.cac_tab:
            idx = self.bang_tab.index("current")
            self.cac_tab[idx].lam_moi()

    def lam_moi_tong_quan(self):
        for tab in self.cac_tab:
            if isinstance(tab, V.TabTongQuan):
                tab.lam_moi()

    def _focus_tim_kiem(self):
        if self.bang_tab and self.cac_tab:
            tab = self.cac_tab[self.bang_tab.index("current")]
            if hasattr(tab, "focus_search"):
                tab.focus_o_tim()

    def chuyen_den_hop_dong(self, ma_phong, mssv=None):
        for i, tab in enumerate(self.cac_tab):
            if isinstance(tab, M.TabHopDong):
                self.bang_tab.select(i)
                tab.chon_san_phong(ma_phong, mssv)
                return

    def _cap_nhat_dong_ho(self):
        if not self.bang_tab or not self.bang_tab.winfo_exists():
            return
        self.clock_var.set(datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
        self.after(1000, self._cap_nhat_dong_ho)

    # ------------------------------------------------------------------ chức năng trong menu
    def xu_ly_sao_luu(self):
        ok, ten_goi = chay_an_toan(self, self.he_thong.sao_luu.tao_sao_luu)
        if ok:
            self.he_thong.ghi_nhat_ky("Sao lưu", ten_goi)
            thong_bao(self, f"Đã sao lưu dữ liệu: {ten_goi}")
            self.dat_trang_thai_bar(f"Đã sao lưu: {ten_goi}")

    def xu_ly_khoi_phuc(self):
        cac_ten = self.he_thong.sao_luu.liet_ke_sao_luu()
        if not cac_ten:
            thong_bao(self, "Chưa có bản sao lưu nào.")
            return
        chosen = HopThoaiChon.hoi(self, "Khôi phục dữ liệu", cac_ten, "Chọn bản sao lưu để khôi phục:")
        if not chosen or not xac_nhan(self, f"Khôi phục dữ liệu từ '{chosen}'?\nDữ liệu hiện tại sẽ được sao lưu trước khi bị thay thế."):
            return
        ok, _ = chay_an_toan(self, self.he_thong.sao_luu.khoi_phuc, chosen)
        if ok:
            self.he_thong.tai_lai()
            self.he_thong.ghi_nhat_ky("Khôi phục", chosen)
            thong_bao(self, "Đã khôi phục dữ liệu. Vui lòng đăng nhập lại.")
            self.hien_dang_nhap()

    def xu_ly_bao_cao(self):
        from giao_dien.tab_xem import _chon_duong_dan_luu
        path = _chon_duong_dan_luu(self, "bao_cao_ktx.txt", ".txt", [("Văn bản", "*.txt")])
        if path:
            ok, _ = chay_an_toan(self, xuat_file.xuat_bao_cao, self.he_thong, path)
            if ok:
                thong_bao(self, f"Đã xuất báo cáo:\n{path}")

    def xu_ly_du_lieu_mau(self):
        if not xac_nhan(self, "Sinh dữ liệu mẫu ngẫu nhiên sẽ XÓA toàn bộ dữ liệu hiện tại (có sao lưu trước).\nTiếp tục?"):
            return
        ok, ket_qua = chay_an_toan(self, du_lieu_mau.sinh_du_lieu, self.he_thong)
        if ok:
            thong_bao(self, "Đã sinh dữ liệu mẫu: " + ", ".join(f"{k}={n}" for k, n in ket_qua.items())
                 + f"\n\nĐăng nhập lại bằng tài khoản mặc định: {cau_hinh.ADMIN_MAC_DINH[0]} / {cau_hinh.ADMIN_MAC_DINH[1]}")
            self.hien_dang_nhap()

    def hien_nhat_ky(self):
        win = tk.Toplevel(self)
        win.title("Nhật ký hoạt động")
        win.geometry("760x420")
        win.columnconfigure(0, weight=1)
        win.rowconfigure(0, weight=1)
        frame, bang = bang_co_cuon(win, [("time", "Thời gian", 140), ("user", "Người dùng", 100),
                                          ("action", "Hành động", 180), ("detail", "Chi tiết", 260)])
        frame.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        cac_dong = list(reversed(self.he_thong.nhat_ky.doc_tat_ca()))[:300]
        bang.load([(i, tuple(r) + ("",) * (4 - len(r)), "") for i, r in enumerate(cac_dong)])

    def chon_mau(self):
        color = colorchooser.askcolor(color=self.accent, parent=self, title="Chọn màu chủ đạo")[1]
        if color:
            self.accent = color
            ap_dung_kieu_dang(self, color)

    def hien_gioi_thieu(self):
        thong_bao(self, f"{cau_hinh.TEN_UNG_DUNG} v{cau_hinh.PHIEN_BAN}\n{cau_hinh.THONG_TIN_MON}\n\nNhóm thực hiện:\n  - "
             + "\n  - ".join(cau_hinh.THANH_VIEN) + f"\n\nDữ liệu thời tiết: {cau_hinh.NGUON_THOI_TIET}", "Giới thiệu")

    def khi_dong(self):
        if messagebox.askokcancel("Thoát", "Bạn có chắc muốn thoát chương trình?", parent=self):
            self.he_thong.ghi_nhat_ky("Thoát chương trình")
            self.destroy()
