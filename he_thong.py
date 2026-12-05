"""he_thong.py - Lớp HeThongKTX gom tất cả manager lại (facade) và quản lý người dùng hiện tại."""
import os

import cau_hinh
from nghiep_vu.xac_thuc import QuanLyTaiKhoan
from nghiep_vu.cac_quan_ly import (QuanLyHoaDon, QuanLyToaNha, QuanLyHopDong, QuanLyPhong,
                           QuanLySinhVien, QuanLyTaiSan, QuanLyViPham)
from nghiep_vu.luu_tru import NhatKyHoatDong, QuanLySaoLuu


class HeThongKTX:
    def __init__(self, data_dir: str = None):
        self.data_dir = data_dir or cau_hinh.THU_MUC_DU_LIEU
        os.makedirs(self.data_dir, exist_ok=True)
        self.nguoi_dung_hien_tai = None
        self.nhat_ky = NhatKyHoatDong(os.path.join(self.data_dir, cau_hinh.FILE_NHAT_KY))
        self.sao_luu = QuanLySaoLuu(self.data_dir, os.path.join(self.data_dir, "sao_luu"))
        self.toa_nha = QuanLyToaNha(self, self.data_dir)
        self.phong = QuanLyPhong(self, self.data_dir)
        self.sinh_vien = QuanLySinhVien(self, self.data_dir)
        self.hop_dong = QuanLyHopDong(self, self.data_dir)
        self.hoa_don = QuanLyHoaDon(self, self.data_dir)
        self.vi_pham = QuanLyViPham(self, self.data_dir)
        self.tai_san = QuanLyTaiSan(self, self.data_dir)
        self.tai_khoan = QuanLyTaiKhoan(self, self.data_dir)
        self.tai_khoan.dam_bao_admin_mac_dinh()

    @property
    def cac_quan_ly(self):
        return [self.toa_nha, self.phong, self.sinh_vien, self.hop_dong,
                self.hoa_don, self.vi_pham, self.tai_san, self.tai_khoan]

    def tai_lai(self):
        for m in self.cac_quan_ly:
            m.load()

    def ghi_nhat_ky(self, action: str, detail: str = ""):
        ten_goi = self.nguoi_dung_hien_tai.ten_dang_nhap if self.nguoi_dung_hien_tai else "he_thong"
        self.nhat_ky.write(ten_goi, action, detail)

    def canh_bao_khoi_dong(self) -> list[str]:
        """Các cảnh báo khi đọc dữ liệu (file hỏng, bản ghi lỗi) để hiển thị cho người dùng."""
        cac_thong_bao_loi = []
        for m in self.cac_quan_ly:
            cac_thong_bao_loi.extend(m.luu_tru.warnings)
            cac_thong_bao_loi.extend(m.loi_nap)
        return cac_thong_bao_loi
