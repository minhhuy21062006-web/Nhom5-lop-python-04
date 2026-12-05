"""xac_thuc.py - Tài khoản, đăng nhập, đăng ký, đổi mật khẩu, phân quyền (mật khẩu được băm PBKDF2)."""
import hashlib
import hmac
import secrets
import time
from datetime import datetime

import cau_hinh
from nghiep_vu import kiem_tra as v
from nghiep_vu.loi import LoiXacThuc, LoiNghiepVu, LoiDuLieu
from nghiep_vu.cac_quan_ly import QuanLyCoSo
from mo_hinh.thuc_the import NguoiDung


class QuanLyTaiKhoan(QuanLyCoSo):
    KHOA_FILE, LOP_THUC_THE, NHAN_DOI_TUONG = "tai_khoan", NguoiDung, "tài khoản"

    def __init__(self, he_thong, data_dir):
        super().__init__(he_thong, data_dir)
        self._so_lan_sai: dict = {}                     # username -> (số lần sai, thời điểm khóa)

    # ---------------------------------------------------------------- băm mật khẩu
    @staticmethod
    def bam_mat_khau(mat_khau: str, muoi: str = None) -> tuple[str, str]:
        muoi = muoi or secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac("sha256", mat_khau.encode("utf-8"), bytes.fromhex(muoi),
                                     cau_hinh.SO_VONG_PBKDF2)
        return muoi, digest.hex()

    def _xac_minh_mat_khau(self, nguoi_dung_dang_xet: NguoiDung, mat_khau: str) -> bool:
        _, digest = self.bam_mat_khau(mat_khau, nguoi_dung_dang_xet.muoi)
        return hmac.compare_digest(digest, nguoi_dung_dang_xet.mat_khau_bam)

    def tim_theo_ten(self, ten_dang_nhap: str):
        ten_goi = str(ten_dang_nhap).strip().lower()
        for u in self._ban_ghi.values():
            if u.ten_dang_nhap.lower() == ten_goi:
                return u
        return None

    def dung_mat_khau_mac_dinh(self, nguoi_dung) -> bool:
        """True nếu đây là tài khoản quản trị mặc định và vẫn dùng mật khẩu mặc định (cần nhắc đổi)."""
        ten, mat_khau = cau_hinh.ADMIN_MAC_DINH
        return nguoi_dung.ten_dang_nhap.lower() == ten and self._xac_minh_mat_khau(nguoi_dung, mat_khau)

    # ---------------------------------------------------------------- tạo tài khoản
    def tao_tai_khoan(self, ten_dang_nhap, mat_khau, vai_tro, ho_ten, mssv="") -> NguoiDung:
        ten_dang_nhap = v.kiem_tra_ten_dang_nhap(ten_dang_nhap)
        v.kiem_tra_mat_khau(mat_khau)
        if self.tim_theo_ten(ten_dang_nhap):
            raise LoiNghiepVu(f"Tên đăng nhập '{ten_dang_nhap}' đã tồn tại.")
        if vai_tro == cau_hinh.VAI_TRO_NGUOI_DUNG:
            if not mssv:
                raise LoiDuLieu("Tài khoản người dùng phải gắn với một MSSV.", "MSSV")
            if not self.he_thong.sinh_vien.exists(mssv):
                raise LoiNghiepVu(f"MSSV {mssv} chưa có trong danh sách sinh viên.")
        muoi, digest = self.bam_mat_khau(mat_khau)
        nguoi_dung_dang_xet = NguoiDung(ten_dang_nhap, muoi, digest, vai_tro, v.kiem_tra_ho_ten(ho_ten, "Họ tên"),
                    mssv, datetime.now().strftime("%Y-%m-%d %H:%M"))
        return self.add(nguoi_dung_dang_xet)

    def dang_ky(self, ten_dang_nhap, mat_khau, xac_nhan, mssv) -> NguoiDung:
        """Sinh viên tự tạo tài khoản: bắt buộc MSSV đã có trong hệ thống, vai trò Người dùng."""
        if mat_khau != xac_nhan:
            raise LoiDuLieu("Mật khẩu xác nhận không khớp.", "Xác nhận mật khẩu")
        sid = v.kiem_tra_mssv(mssv)
        sinh_vien_dang_xet = self.he_thong.sinh_vien.get(sid)
        if sinh_vien_dang_xet is None:
            raise LoiNghiepVu("MSSV chưa có trong danh sách ký túc xá. Hãy liên hệ quản trị viên.")
        if any(u.mssv == sid for u in self._ban_ghi.values()):
            raise LoiNghiepVu("MSSV này đã có tài khoản.")
        return self.tao_tai_khoan(ten_dang_nhap, mat_khau, cau_hinh.VAI_TRO_NGUOI_DUNG, sinh_vien_dang_xet.ho_ten, sid)

    def dam_bao_admin_mac_dinh(self):
        if not any(u.la_quan_tri for u in self._ban_ghi.values()):
            ten_goi, pwd = cau_hinh.ADMIN_MAC_DINH
            self.tao_tai_khoan(ten_goi, pwd, cau_hinh.VAI_TRO_QUAN_TRI, "Quản trị viên")

    # ---------------------------------------------------------------- đăng nhập
    def dang_nhap(self, ten_dang_nhap, mat_khau) -> NguoiDung:
        ten_goi = str(ten_dang_nhap).strip().lower()
        count, locked_at = self._so_lan_sai.get(ten_goi, (0, 0.0))
        if count >= cau_hinh.SO_LAN_SAI_TOI_DA:
            remain = cau_hinh.SO_GIAY_KHOA - (time.time() - locked_at)
            if remain > 0:
                raise LoiXacThuc(f"Đăng nhập sai quá {cau_hinh.SO_LAN_SAI_TOI_DA} lần. Thử lại sau {int(remain) + 1} giây.")
            count = 0
        nguoi_dung_dang_xet = self.tim_theo_ten(ten_goi)
        if nguoi_dung_dang_xet is None or not self._xac_minh_mat_khau(nguoi_dung_dang_xet, mat_khau):
            count += 1
            self._so_lan_sai[ten_goi] = (count, time.time())
            self.he_thong.nhat_ky.write(ten_goi or "?", "Đăng nhập thất bại", f"lần {count}")
            raise LoiXacThuc("Sai tên đăng nhập hoặc mật khẩu.")
        self._so_lan_sai.pop(ten_goi, None)
        self.he_thong.nhat_ky.write(nguoi_dung_dang_xet.ten_dang_nhap, "Đăng nhập", nguoi_dung_dang_xet.vai_tro)
        return nguoi_dung_dang_xet

    # ---------------------------------------------------------------- đổi / đặt lại mật khẩu
    def doi_mat_khau(self, ten_dang_nhap, old_password, new_password, xac_nhan) -> None:
        nguoi_dung_dang_xet = self.tim_theo_ten(ten_dang_nhap)
        if nguoi_dung_dang_xet is None or not self._xac_minh_mat_khau(nguoi_dung_dang_xet, old_password):
            raise LoiXacThuc("Mật khẩu hiện tại không đúng.")
        if new_password != xac_nhan:
            raise LoiDuLieu("Mật khẩu xác nhận không khớp.", "Xác nhận mật khẩu")
        if new_password == old_password:
            raise LoiDuLieu("Mật khẩu mới phải khác mật khẩu cũ.", "Mật khẩu")
        v.kiem_tra_mat_khau(new_password)
        nguoi_dung_dang_xet.muoi, nguoi_dung_dang_xet.mat_khau_bam = self.bam_mat_khau(new_password)
        self._luu_va_ghi_nhat_ky("Đổi mật khẩu", nguoi_dung_dang_xet.ten_dang_nhap)

    def dat_lai_mat_khau(self, ten_dang_nhap, new_password) -> None:
        nguoi_dung_dang_xet = self.bat_buoc(ten_dang_nhap)
        v.kiem_tra_mat_khau(new_password)
        nguoi_dung_dang_xet.muoi, nguoi_dung_dang_xet.mat_khau_bam = self.bam_mat_khau(new_password)
        self._luu_va_ghi_nhat_ky("Đặt lại mật khẩu", ten_dang_nhap)

    def _truoc_khi_xoa(self, ban_cu):
        admins = [u for u in self._ban_ghi.values() if u.la_quan_tri]
        if ban_cu.la_quan_tri and len(admins) <= 1:
            raise LoiNghiepVu("Không thể xóa quản trị viên cuối cùng.")
        cur = self.he_thong.nguoi_dung_hien_tai
        if cur is not None and cur.ten_dang_nhap == ban_cu.ten_dang_nhap:
            raise LoiNghiepVu("Không thể tự xóa tài khoản đang đăng nhập.")

    # ---------------------------------------------------------------- phân quyền
    @staticmethod
    def yeu_cau_quan_tri(nguoi_dung_dang_xet) -> None:
        if nguoi_dung_dang_xet is None or not nguoi_dung_dang_xet.la_quan_tri:
            raise LoiXacThuc("Chức năng này chỉ dành cho Quản trị viên.")
