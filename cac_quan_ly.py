"""
cac_quan_ly.py - Các lớp quản lý nghiệp vụ (CRUD + tìm kiếm + ràng buộc dữ liệu).

BaseManager: CRUD dùng chung, đọc/ghi JSON qua JsonStorage.
Các lớp con: BuildingManager, RoomManager, StudentManager, ContractManager,
             BillManager, ViolationManager.
(Lớp AuthManager nằm ở nghiep_vu/xac_thuc.py)
"""
import difflib
import os
from datetime import date, timedelta

import cau_hinh
from nghiep_vu import kiem_tra as v
from nghiep_vu.loi import LoiNghiepVu, LoiKTX, LoiDuLieu
from nghiep_vu.luu_tru import LuuTruJson
from mo_hinh.thuc_the import HoaDon, ToaNha, HopDong, Phong, SinhVien, TaiSan, ViPham


class QuanLyCoSo:
    KHOA_FILE = ""          # khóa trong config.FILES
    LOP_THUC_THE = None          # lớp thực thể
    NHAN_DOI_TUONG = "bản ghi"
    TIEN_TO_MA = ""

    def __init__(self, he_thong, data_dir: str):
        self.he_thong = he_thong
        self.luu_tru = LuuTruJson(os.path.join(data_dir, cau_hinh.FILE_DU_LIEU[self.KHOA_FILE]))
        self._thu_muc_du_lieu = data_dir
        self._ban_ghi: dict = {}
        self.loi_nap: list[str] = []
        self.load()

    # ---------------------------------------------------------------- đọc / ghi
    def _dung_tu_file(self, raw: dict):
        return self.LOP_THUC_THE.tu_dict(raw)

    def load(self):
        """Đọc file JSON. Bản ghi hỏng được cách ly sang file *.rejected.json, không làm mất dữ liệu."""
        self._ban_ghi.clear()
        self.loi_nap.clear()
        raw = self.luu_tru.load()
        if not isinstance(raw, list):
            self.loi_nap.append(f"{self.KHOA_FILE}: dữ liệu gốc phải là danh sách.")
            raw = []
        rejected = []
        for ban_ghi_tho in raw:
            try:
                entity = self._dung_tu_file(ban_ghi_tho)
                self._ban_ghi[entity.ma] = entity
            except (LoiKTX, TypeError, KeyError, AttributeError, ValueError) as exc:
                self.loi_nap.append(f"{self.KHOA_FILE}: bỏ qua bản ghi lỗi ({exc})")
                rejected.append(ban_ghi_tho)
        if rejected:
            LuuTruJson(os.path.join(self._thu_muc_du_lieu, f"{self.KHOA_FILE}.rejected.json")).save(rejected)

    def save(self):
        self.luu_tru.save([e.thanh_dict() for e in self._ban_ghi.values()])

    # ---------------------------------------------------------------- truy vấn
    def all(self) -> list:
        return list(self._ban_ghi.values())

    def get(self, key):
        return self._ban_ghi.get(key)

    def exists(self, key) -> bool:
        return key in self._ban_ghi

    def bat_buoc(self, key):
        muc = self._ban_ghi.get(key)
        if muc is None:
            raise LoiNghiepVu(f"Không tìm thấy {self.NHAN_DOI_TUONG} '{key}'.")
        return muc

    def count(self) -> int:
        return len(self._ban_ghi)

    def ma_ke_tiep(self) -> str:
        numbers = [int(i[len(self.TIEN_TO_MA):]) for i in self._ban_ghi
                   if i.startswith(self.TIEN_TO_MA) and i[len(self.TIEN_TO_MA):].isdigit()]
        return f"{self.TIEN_TO_MA}{(max(numbers) + 1 if numbers else 1):04d}"

    # ---------------------------------------------------------------- CRUD
    def add(self, entity):
        if entity.ma in self._ban_ghi:
            raise LoiNghiepVu(f"Mã {self.NHAN_DOI_TUONG} '{entity.ma}' đã tồn tại.")
        self._truoc_khi_them(entity)
        self._ban_ghi[entity.ma] = entity
        self._luu_va_ghi_nhat_ky(f"Thêm {self.NHAN_DOI_TUONG}", entity.ma)
        return entity

    def update(self, entity):
        ban_cu = self.bat_buoc(entity.ma)
        self._truoc_khi_sua(ban_cu, entity)
        self._ban_ghi[entity.ma] = entity
        self._luu_va_ghi_nhat_ky(f"Cập nhật {self.NHAN_DOI_TUONG}", entity.ma)
        return entity

    def remove(self, key):
        ban_cu = self.bat_buoc(key)
        self._truoc_khi_xoa(ban_cu)
        del self._ban_ghi[key]
        self._luu_va_ghi_nhat_ky(f"Xóa {self.NHAN_DOI_TUONG}", key)

    def _luu_va_ghi_nhat_ky(self, action, key):
        self.save()
        self.he_thong.ghi_nhat_ky(action, str(key))

    # hook cho lớp con
    def _truoc_khi_them(self, entity): pass
    def _truoc_khi_sua(self, ban_cu, ban_moi): pass
    def _truoc_khi_xoa(self, ban_cu): pass

    # ---------------------------------------------------------------- tìm kiếm
    def search(self, tu_khoa: str = "", gan_dung: bool = False, dieu_kien=None) -> list:
        """Tìm theo từ khóa (không phân biệt hoa/thường, không dấu); fuzzy=True: tìm gần đúng."""
        key = v.chuan_hoa_chu(tu_khoa.strip())
        ket_qua = []
        for muc in self._ban_ghi.values():
            if dieu_kien is not None and not dieu_kien(muc):
                continue
            if key and not self._khop(muc.chuoi_tim_kiem(), key, gan_dung):
                continue
            ket_qua.append(muc)
        return ket_qua

    @staticmethod
    def _khop(text: str, key: str, gan_dung: bool) -> bool:
        if key in text:
            return True
        if not gan_dung:
            return False
        words = text.split()
        return all(difflib.get_close_matches(token, words, n=1, cutoff=0.75) for token in key.split())


# =============================================================================== Tòa nhà
class QuanLyToaNha(QuanLyCoSo):
    KHOA_FILE, LOP_THUC_THE, NHAN_DOI_TUONG = "toa_nha", ToaNha, "tòa nhà"

    def tao_tu_form(self, du_lieu: dict) -> ToaNha:
        return ToaNha(du_lieu.get("ma"), du_lieu.get("ten_goi"), du_lieu.get("gioi_tinh"), du_lieu.get("so_tang"))

    def phong_cua_toa(self, ma_toa: str) -> list:
        return [r for r in self.he_thong.phong.all() if r.ma_toa == ma_toa]

    def _truoc_khi_sua(self, ban_cu, ban_moi):
        phong = self.phong_cua_toa(ban_cu.ma)
        if phong and ban_moi.so_tang < max(r.tang for r in phong):
            raise LoiNghiepVu("Không thể giảm số tầng thấp hơn tầng đang có phòng.")
        if ban_moi.gioi_tinh != ban_cu.gioi_tinh and any(self.he_thong.phong.so_nguoi_o(r.ma) for r in phong):
            raise LoiNghiepVu("Không thể đổi giới tính tòa khi còn sinh viên đang ở.")

    def _truoc_khi_xoa(self, ban_cu):
        if self.phong_cua_toa(ban_cu.ma):
            raise LoiNghiepVu(f"Tòa {ban_cu.ma} còn phòng, hãy xóa/chuyển hết phòng trước.")


# =============================================================================== Phòng
class QuanLyPhong(QuanLyCoSo):
    KHOA_FILE, LOP_THUC_THE, NHAN_DOI_TUONG = "phong", Phong, "phòng"

    def tao_tu_form(self, du_lieu: dict) -> Phong:
        phong_dang_xet = Phong.tao(du_lieu.get("loai_phong"), ma=du_lieu.get("ma"), ma_toa=du_lieu.get("ma_toa"),
                           tang=du_lieu.get("tang"), suc_chua=du_lieu.get("suc_chua"),
                           trang_thai=du_lieu.get("trang_thai") or "Hoạt động")
        phong_dang_xet.kiem_tra_nhat_quan()
        return phong_dang_xet

    def _kiem_tra_toa(self, phong_dang_xet: Phong):
        toa_dang_xet = self.he_thong.toa_nha.get(phong_dang_xet.ma_toa)
        if toa_dang_xet is None:
            raise LoiNghiepVu(f"Tòa {phong_dang_xet.ma_toa} chưa tồn tại.")
        if phong_dang_xet.tang > toa_dang_xet.so_tang:
            raise LoiNghiepVu(f"Tòa {toa_dang_xet.ma} chỉ có {toa_dang_xet.so_tang} tầng.")

    def _truoc_khi_them(self, phong_dang_xet):
        self._kiem_tra_toa(phong_dang_xet)

    def _truoc_khi_sua(self, ban_cu, ban_moi):
        self._kiem_tra_toa(ban_moi)
        so_dang_o = self.so_nguoi_o(ban_cu.ma)
        if ban_moi.suc_chua < so_dang_o:
            raise LoiNghiepVu(f"Phòng đang có {so_dang_o} người, số chỗ không thể nhỏ hơn {so_dang_o}.")
        if so_dang_o and (ban_moi.ma_toa != ban_cu.ma_toa or ban_moi.trang_thai != "Hoạt động"):
            raise LoiNghiepVu("Phòng đang có người ở: không được đổi tòa hoặc chuyển sang bảo trì.")

    def _truoc_khi_xoa(self, ban_cu):
        if any(c.ma_phong == ban_cu.ma for c in self.he_thong.hop_dong.all()):
            raise LoiNghiepVu("Phòng đã có hợp đồng (đang hoặc đã ở). Hãy chuyển sang trạng thái Bảo trì thay vì xóa.")
        if any(b.ma_phong == ban_cu.ma for b in self.he_thong.hoa_don.all()):
            raise LoiNghiepVu("Phòng đã có hóa đơn, không thể xóa.")
        if self.he_thong.tai_san.cua_phong(ban_cu.ma):
            raise LoiNghiepVu("Phòng còn tài sản được ghi nhận. Hãy xóa/chuyển tài sản trước khi xóa phòng.")

    # ---- truy vấn nghiệp vụ
    def so_nguoi_o(self, ma_phong: str) -> int:
        return self.he_thong.hop_dong.dem_hieu_luc(ma_phong)

    def cho_trong(self, phong_dang_xet: Phong) -> int:
        return phong_dang_xet.suc_chua - self.so_nguoi_o(phong_dang_xet.ma)

    def ds_nguoi_o(self, ma_phong: str) -> list:
        sinh_vien = self.he_thong.sinh_vien
        return [s for c in self.he_thong.hop_dong.hieu_luc_trong_phong(ma_phong) if (s := sinh_vien.get(c.mssv))]

    def phong_con_cho(self, gioi_tinh: str = None, include_room: str = None) -> list:
        """Các phòng còn chỗ, đang hoạt động, đúng giới tính tòa."""
        ket_qua = []
        for phong_dang_xet in self.all():
            if phong_dang_xet.trang_thai != "Hoạt động" and phong_dang_xet.ma != include_room:
                continue
            toa_dang_xet = self.he_thong.toa_nha.get(phong_dang_xet.ma_toa)
            if gioi_tinh and toa_dang_xet and toa_dang_xet.gioi_tinh != gioi_tinh:
                continue
            if self.cho_trong(phong_dang_xet) > 0:
                ket_qua.append(phong_dang_xet)
        return sorted(ket_qua, key=lambda r: r.ma)


# =============================================================================== Sinh viên
class QuanLySinhVien(QuanLyCoSo):
    KHOA_FILE, LOP_THUC_THE, NHAN_DOI_TUONG = "sinh_vien", SinhVien, "sinh viên"

    def tao_tu_form(self, du_lieu: dict) -> SinhVien:
        ngay_sinh = v.sang_iso(v.doc_ngay(du_lieu.get("ngay_sinh"), "Ngày sinh"))
        return SinhVien(du_lieu.get("ma"), du_lieu.get("ho_ten"), du_lieu.get("gioi_tinh"), ngay_sinh, du_lieu.get("sdt"),
                       du_lieu.get("email"), du_lieu.get("lop"), du_lieu.get("que_quan", ""))

    def _kiem_tra_trung(self, sinh_vien_dang_xet: SinhVien):
        for other in self._ban_ghi.values():
            if other.ma == sinh_vien_dang_xet.ma:
                continue
            if other.email.lower() == sinh_vien_dang_xet.email.lower():
                raise LoiNghiepVu(f"Email {sinh_vien_dang_xet.email} đã được sinh viên {other.ma} sử dụng.")
            if other.sdt == sinh_vien_dang_xet.sdt:
                raise LoiNghiepVu(f"Số điện thoại {sinh_vien_dang_xet.sdt} đã được sinh viên {other.ma} sử dụng.")

    def _truoc_khi_them(self, s): self._kiem_tra_trung(s)

    def _truoc_khi_sua(self, ban_cu, ban_moi):
        self._kiem_tra_trung(ban_moi)
        if ban_moi.gioi_tinh != ban_cu.gioi_tinh and self.he_thong.hop_dong.hieu_luc_cua_sv(ban_cu.ma):
            raise LoiNghiepVu("Không thể đổi giới tính khi sinh viên đang ở ký túc xá.")

    def rang_buoc_lien_quan(self, mssv: str) -> dict:
        return {
            "hop_dong": [c.ma for c in self.he_thong.hop_dong.all() if c.mssv == mssv],
            "vi_pham": [x.ma for x in self.he_thong.vi_pham.all() if x.mssv == mssv],
            "tai_khoan": [u.ten_dang_nhap for u in self.he_thong.tai_khoan.all() if u.mssv == mssv],
        }

    def _truoc_khi_xoa(self, ban_cu):
        if self.he_thong.hop_dong.hieu_luc_cua_sv(ban_cu.ma):
            raise LoiNghiepVu("Sinh viên đang có hợp đồng hiệu lực. Hãy kết thúc hợp đồng trước khi xóa.")

    def remove(self, key):
        """Xóa sinh viên kèm dữ liệu liên quan (hợp đồng đã kết thúc, vi phạm, tài khoản)."""
        ban_cu = self.bat_buoc(key)
        self._truoc_khi_xoa(ban_cu)
        deps = self.rang_buoc_lien_quan(key)
        for cid in deps["hop_dong"]:
            self.he_thong.hop_dong._ban_ghi.pop(cid, None)
        for vid in deps["vi_pham"]:
            self.he_thong.vi_pham._ban_ghi.pop(vid, None)
        for uname in deps["tai_khoan"]:
            self.he_thong.tai_khoan._ban_ghi.pop(uname, None)
        del self._ban_ghi[key]
        self.he_thong.hop_dong.save()
        self.he_thong.vi_pham.save()
        self.he_thong.tai_khoan.save()
        self._luu_va_ghi_nhat_ky("Xóa sinh viên", key)

    def nhap_cac_dong(self, cac_dong: list[dict]) -> tuple[int, list[str]]:
        """Nhập danh sách sinh viên (từ CSV). Trả về (số dòng thêm được, danh sách lỗi theo dòng)."""
        added, loi = 0, []
        for index, row in enumerate(cac_dong, start=2):           # dòng 1 là tiêu đề
            try:
                sinh_vien_dang_xet = self.tao_tu_form({k: (val or "").strip() for k, val in row.items() if k})
                self.add(sinh_vien_dang_xet)
                added += 1
            except (LoiKTX, AttributeError) as exc:
                loi.append(f"Dòng {index}: {exc}")
        return added, loi


# =============================================================================== Hợp đồng
class QuanLyHopDong(QuanLyCoSo):
    KHOA_FILE, LOP_THUC_THE, NHAN_DOI_TUONG, TIEN_TO_MA = "hop_dong", HopDong, "hợp đồng", "CT"

    # ---- truy vấn
    def hieu_luc_trong_phong(self, ma_phong: str) -> list:
        return [c for c in self._ban_ghi.values() if c.dang_hieu_luc and c.ma_phong == ma_phong]

    def dem_hieu_luc(self, ma_phong: str) -> int:
        return len(self.hieu_luc_trong_phong(ma_phong))

    def hieu_luc_cua_sv(self, mssv: str):
        for c in self._ban_ghi.values():
            if c.dang_hieu_luc and c.mssv == mssv:
                return c
        return None

    def cua_sv(self, mssv: str) -> list:
        return sorted((c for c in self._ban_ghi.values() if c.mssv == mssv),
                      key=lambda c: c.ngay_bat_dau, reverse=True)

    def sap_het_han(self, days: int = cau_hinh.SO_NGAY_SAP_HET_HAN, hom_nay: date = None) -> list:
        return sorted((c for c in self._ban_ghi.values() if c.dang_hieu_luc and c.so_ngay_con(hom_nay) <= days),
                      key=lambda c: c.ngay_ket_thuc)

    # ---- kiểm tra điều kiện xếp phòng
    def _kiem_tra_xep_phong(self, mssv: str, ma_phong: str, bo_qua_hop_dong: str = None):
        sinh_vien_dang_xet = self.he_thong.sinh_vien.bat_buoc(mssv)
        phong_dang_xet = self.he_thong.phong.bat_buoc(ma_phong)
        toa_dang_xet = self.he_thong.toa_nha.bat_buoc(phong_dang_xet.ma_toa)
        existing = self.hieu_luc_cua_sv(mssv)
        if existing and existing.ma != bo_qua_hop_dong:
            raise LoiNghiepVu(f"Sinh viên {mssv} đang ở phòng {existing.ma_phong} (hợp đồng {existing.ma}).")
        if phong_dang_xet.trang_thai != "Hoạt động":
            raise LoiNghiepVu(f"Phòng {ma_phong} đang bảo trì, không thể xếp người vào.")
        if toa_dang_xet.gioi_tinh != sinh_vien_dang_xet.gioi_tinh:
            raise LoiNghiepVu(f"Tòa {toa_dang_xet.ma} dành cho {toa_dang_xet.gioi_tinh}, không thể xếp sinh viên {sinh_vien_dang_xet.gioi_tinh}.")
        so_dang_o = self.he_thong.phong.so_nguoi_o(ma_phong)
        if bo_qua_hop_dong and (c := self._ban_ghi.get(bo_qua_hop_dong)) and c.ma_phong == ma_phong:
            so_dang_o -= 1
        if so_dang_o >= phong_dang_xet.suc_chua:
            raise LoiNghiepVu(f"Phòng {ma_phong} đã đủ {phong_dang_xet.suc_chua}/{phong_dang_xet.suc_chua} người.")

    # ---- nghiệp vụ
    def xep_phong(self, mssv, ma_phong, chuoi_ngay_bat_dau, chuoi_ngay_ket_thuc, chuoi_tien_coc=None) -> HopDong:
        start = v.doc_ngay(chuoi_ngay_bat_dau, "Ngày bắt đầu")
        end = v.doc_ngay(chuoi_ngay_ket_thuc, "Ngày kết thúc")
        tien_coc = cau_hinh.TIEN_COC_MAC_DINH if str(chuoi_tien_coc or "").strip() == "" else chuoi_tien_coc
        if (end - start).days > 366 * 2:
            raise LoiDuLieu("Một hợp đồng tối đa 2 năm.", "Ngày kết thúc")
        self._kiem_tra_xep_phong(mssv, ma_phong)
        hop_dong_dang_xet = HopDong(self.ma_ke_tiep(), mssv, ma_phong, v.sang_iso(start), v.sang_iso(end), tien_coc)
        return self.add(hop_dong_dang_xet)

    def gia_han(self, ma_hop_dong: str, chuoi_ngay_ket_thuc_moi: str) -> HopDong:
        hop_dong_dang_xet = self.bat_buoc(ma_hop_dong)
        if not hop_dong_dang_xet.dang_hieu_luc:
            raise LoiNghiepVu("Chỉ gia hạn được hợp đồng đang hiệu lực.")
        ngay_ket_thuc_moi = v.doc_ngay(chuoi_ngay_ket_thuc_moi, "Ngày kết thúc mới")
        if ngay_ket_thuc_moi <= v.doc_ngay_iso(hop_dong_dang_xet.ngay_ket_thuc):
            raise LoiNghiepVu("Ngày kết thúc mới phải sau ngày kết thúc hiện tại.")
        if (ngay_ket_thuc_moi - v.doc_ngay_iso(hop_dong_dang_xet.ngay_bat_dau)).days > 366 * 2:
            raise LoiNghiepVu("Một hợp đồng tối đa 2 năm (tính từ ngày bắt đầu).")
        hop_dong_dang_xet.dat_thoi_han(hop_dong_dang_xet.ngay_bat_dau, v.sang_iso(ngay_ket_thuc_moi))
        self._luu_va_ghi_nhat_ky("Gia hạn hợp đồng", ma_hop_dong)
        return hop_dong_dang_xet

    def ket_thuc_hop_dong(self, ma_hop_dong: str, hom_nay: date = None) -> HopDong:
        hop_dong_dang_xet = self.bat_buoc(ma_hop_dong)
        if not hop_dong_dang_xet.dang_hieu_luc:
            raise LoiNghiepVu("Hợp đồng này đã kết thúc.")
        hom_nay = hom_nay or date.today()
        start, end = v.doc_ngay_iso(hop_dong_dang_xet.ngay_bat_dau), v.doc_ngay_iso(hop_dong_dang_xet.ngay_ket_thuc)
        if start < hom_nay < end:
            hop_dong_dang_xet.dat_thoi_han(hop_dong_dang_xet.ngay_bat_dau, v.sang_iso(hom_nay))     # trả phòng sớm
        hop_dong_dang_xet.trang_thai = HopDong.DA_KET_THUC
        self._luu_va_ghi_nhat_ky("Kết thúc hợp đồng", ma_hop_dong)
        return hop_dong_dang_xet

    def ket_thuc_qua_han(self, hom_nay: date = None) -> list:
        """Kết thúc mọi hợp đồng đã quá hạn nhưng còn đánh dấu 'Hiệu lực' (đang chiếm chỗ). Trả về danh sách mã đã kết thúc."""
        hom_nay = hom_nay or date.today()
        qua_han = [h for h in self._ban_ghi.values() if h.dang_hieu_luc and h.so_ngay_con(hom_nay) < 0]
        for h in qua_han:
            h.trang_thai = HopDong.DA_KET_THUC
        if qua_han:
            self.save()
            self.he_thong.ghi_nhat_ky("Kết thúc hợp đồng quá hạn", ", ".join(h.ma for h in qua_han))
        return [h.ma for h in qua_han]

    def co_the_xep(self, mssv: str, ma_phong: str) -> tuple:
        """Kiểm tra (không ghi dữ liệu) xem sinh viên có xếp được vào phòng không. Trả về (True, '') hoặc (False, lý do)."""
        try:
            self._kiem_tra_xep_phong(mssv, ma_phong)
        except LoiKTX as exc:
            return False, str(exc)
        return True, ""

    def chuyen_phong(self, ma_hop_dong: str, ma_phong_moi: str, hom_nay: date = None) -> HopDong:
        """Chuyển phòng: kết thúc hợp đồng cũ và lập hợp đồng mới ở phòng mới."""
        ban_cu = self.bat_buoc(ma_hop_dong)
        if not ban_cu.dang_hieu_luc:
            raise LoiNghiepVu("Chỉ chuyển phòng cho hợp đồng đang hiệu lực.")
        if ma_phong_moi == ban_cu.ma_phong:
            raise LoiNghiepVu("Phòng mới trùng với phòng hiện tại.")
        hom_nay = hom_nay or date.today()
        end = v.doc_ngay_iso(ban_cu.ngay_ket_thuc)
        if end <= hom_nay:
            raise LoiNghiepVu("Hợp đồng đã quá hạn, hãy gia hạn trước khi chuyển phòng.")
        self._kiem_tra_xep_phong(ban_cu.mssv, ma_phong_moi, bo_qua_hop_dong=ban_cu.ma)
        ngay_bat_dau_moi = max(hom_nay, v.doc_ngay_iso(ban_cu.ngay_bat_dau) + timedelta(days=1))
        self.ket_thuc_hop_dong(ma_hop_dong, hom_nay)
        ban_moi = HopDong(self.ma_ke_tiep(), ban_cu.mssv, ma_phong_moi, v.sang_iso(ngay_bat_dau_moi),
                       v.sang_iso(end), ban_cu.tien_coc)
        return self.add(ban_moi)

    def _truoc_khi_xoa(self, ban_cu):
        if ban_cu.dang_hieu_luc:
            raise LoiNghiepVu("Không xóa được hợp đồng đang hiệu lực. Hãy kết thúc hợp đồng trước.")


# =============================================================================== Hóa đơn
class QuanLyHoaDon(QuanLyCoSo):
    KHOA_FILE, LOP_THUC_THE, NHAN_DOI_TUONG, TIEN_TO_MA = "hoa_don", HoaDon, "hóa đơn", "HDN"

    @staticmethod
    def tinh_tien(phong_dang_xet: Phong, so_nguoi: int, dien_cu, dien_moi, nuoc_cu, nuoc_moi) -> dict:
        """Tính tiền (đa hình theo loại phòng: phí ở, giá điện, giá nước khác nhau)."""
        if dien_moi < dien_cu or nuoc_moi < nuoc_cu:
            raise LoiDuLieu("Chỉ số mới phải lớn hơn hoặc bằng chỉ số cũ.", "Chỉ số")
        tien_phong = so_nguoi * phong_dang_xet.phi_moi_cho()
        tien_dien = (dien_moi - dien_cu) * phong_dang_xet.gia_dien()
        tien_nuoc = (nuoc_moi - nuoc_cu) * phong_dang_xet.gia_nuoc()
        return {"tien_phong": tien_phong, "tien_dien": tien_dien, "tien_nuoc": tien_nuoc,
                "tong": tien_phong + tien_dien + tien_nuoc}

    def cua_phong(self, ma_phong: str) -> list:
        return sorted((b for b in self._ban_ghi.values() if b.ma_phong == ma_phong), key=lambda b: b.thang)

    def chi_so_ky_truoc(self, ma_phong: str, thang: str = None) -> tuple[int, int]:
        """Chỉ số điện/nước mới nhất của các tháng trước `month` (hoặc mới nhất nếu month=None)."""
        hoa_don = [b for b in self.cua_phong(ma_phong) if thang is None or b.thang < thang]
        if not hoa_don:
            return 0, 0
        hd_gan_nhat = hoa_don[-1]
        return hd_gan_nhat.dien_moi, hd_gan_nhat.nuoc_moi

    def _kiem_tra_chuoi_chi_so(self, ma_phong, thang, dien_dau, dien_cuoi, nuoc_dau, nuoc_cuoi, bo_qua_ma=None):
        """Đồng hồ không thể quay ngược: đầu kỳ >= cuối kỳ tháng trước, cuối kỳ <= đầu kỳ tháng sau (nếu đã có)."""
        cac_hd = [b for b in self.cua_phong(ma_phong) if b.ma != bo_qua_ma]
        truoc = [b for b in cac_hd if b.thang < thang]
        sau = [b for b in cac_hd if b.thang > thang]
        if truoc and (dien_dau < truoc[-1].dien_moi or nuoc_dau < truoc[-1].nuoc_moi):
            raise LoiNghiepVu(f"Chỉ số đầu kỳ nhỏ hơn chỉ số cuối kỳ tháng {v.nhan_thang(truoc[-1].thang)} "
                              f"(điện {truoc[-1].dien_moi}, nước {truoc[-1].nuoc_moi}); đồng hồ không thể quay ngược.")
        if sau and (dien_cuoi > sau[0].dien_cu or nuoc_cuoi > sau[0].nuoc_cu):
            raise LoiNghiepVu(f"Chỉ số cuối kỳ lớn hơn chỉ số đầu kỳ của hóa đơn tháng {v.nhan_thang(sau[0].thang)} "
                              f"(điện {sau[0].dien_cu}, nước {sau[0].nuoc_cu}).")

    def lap_hoa_don(self, ma_phong, chuoi_thang, dien_moi, nuoc_moi, dien_cu=None, nuoc_cu=None) -> HoaDon:
        phong_dang_xet = self.he_thong.phong.bat_buoc(ma_phong)
        thang = v.doc_thang(chuoi_thang)
        if thang > date.today().strftime("%Y-%m"):
            raise LoiNghiepVu("Không thể lập hóa đơn cho tháng trong tương lai.")
        if any(b.ma_phong == ma_phong and b.thang == thang for b in self._ban_ghi.values()):
            raise LoiNghiepVu(f"Phòng {ma_phong} đã có hóa đơn tháng {v.nhan_thang(thang)}.")
        so_nguoi = self.he_thong.phong.so_nguoi_o(ma_phong)
        if so_nguoi < 1:
            raise LoiNghiepVu(f"Phòng {ma_phong} hiện không có người ở nên không thể lập hóa đơn.")
        dien_ky_truoc, nuoc_ky_truoc = self.chi_so_ky_truoc(ma_phong, thang)
        dien_dau = dien_ky_truoc if str(dien_cu or "").strip() == "" else v.doc_so_nguyen(dien_cu, "Chỉ số điện cũ", 0)
        nuoc_dau = nuoc_ky_truoc if str(nuoc_cu or "").strip() == "" else v.doc_so_nguyen(nuoc_cu, "Chỉ số nước cũ", 0)
        dien_cuoi = v.doc_so_nguyen(dien_moi, "Chỉ số điện mới", 0)
        nuoc_cuoi = v.doc_so_nguyen(nuoc_moi, "Chỉ số nước mới", 0)
        cac_khoan = self.tinh_tien(phong_dang_xet, so_nguoi, dien_dau, dien_cuoi, nuoc_dau, nuoc_cuoi)
        self._kiem_tra_chuoi_chi_so(ma_phong, thang, dien_dau, dien_cuoi, nuoc_dau, nuoc_cuoi)
        hoa_don_dang_xet = HoaDon(self.ma_ke_tiep(), ma_phong, thang, dien_dau, dien_cuoi, nuoc_dau, nuoc_cuoi, so_nguoi, **cac_khoan, da_tra=0)
        return self.add(hoa_don_dang_xet)

    def sua_chi_so(self, ma_hoa_don: str, dien_cu, dien_moi, nuoc_cu, nuoc_moi) -> HoaDon:
        ban_cu = self.bat_buoc(ma_hoa_don)
        if ban_cu.da_tra > 0:
            raise LoiNghiepVu("Hóa đơn đã có thanh toán, không được sửa chỉ số.")
        phong_dang_xet = self.he_thong.phong.bat_buoc(ban_cu.ma_phong)
        dien_dau, dien_cuoi = v.doc_so_nguyen(dien_cu, "Chỉ số điện cũ", 0), v.doc_so_nguyen(dien_moi, "Chỉ số điện mới", 0)
        nuoc_dau, nuoc_cuoi = v.doc_so_nguyen(nuoc_cu, "Chỉ số nước cũ", 0), v.doc_so_nguyen(nuoc_moi, "Chỉ số nước mới", 0)
        cac_khoan = self.tinh_tien(phong_dang_xet, ban_cu.so_nguoi, dien_dau, dien_cuoi, nuoc_dau, nuoc_cuoi)
        self._kiem_tra_chuoi_chi_so(ban_cu.ma_phong, ban_cu.thang, dien_dau, dien_cuoi, nuoc_dau, nuoc_cuoi, bo_qua_ma=ban_cu.ma)
        hoa_don_dang_xet = HoaDon(ban_cu.ma, ban_cu.ma_phong, ban_cu.thang, dien_dau, dien_cuoi, nuoc_dau, nuoc_cuoi, ban_cu.so_nguoi, **cac_khoan, da_tra=0)
        return self.update(hoa_don_dang_xet)

    def thanh_toan(self, ma_hoa_don: str, amount_text) -> HoaDon:
        hoa_don_dang_xet = self.bat_buoc(ma_hoa_don)
        so_tien = v.doc_tien(amount_text, "Số tiền thanh toán")
        if so_tien <= 0:
            raise LoiDuLieu("Số tiền thanh toán phải lớn hơn 0.", "Số tiền")
        if so_tien > hoa_don_dang_xet.con_no:
            raise LoiNghiepVu(f"Số tiền vượt công nợ còn lại ({hoa_don_dang_xet.con_no:,} đ).")
        hoa_don_dang_xet.da_tra = hoa_don_dang_xet.da_tra + so_tien
        self._luu_va_ghi_nhat_ky(f"Thanh toán {so_tien:,} đ cho hóa đơn", ma_hoa_don)
        return hoa_don_dang_xet

    def _truoc_khi_xoa(self, ban_cu):
        if ban_cu.da_tra > 0:
            raise LoiNghiepVu("Hóa đơn đã có thanh toán, không thể xóa.")

    # ---- thống kê công nợ
    def tong_cong_no(self) -> int:
        return sum(b.con_no for b in self._ban_ghi.values())

    def cong_no_theo_phong(self) -> dict:
        ket_qua: dict = {}
        for b in self._ban_ghi.values():
            if b.con_no:
                ket_qua[b.ma_phong] = ket_qua.get(b.ma_phong, 0) + b.con_no
        return ket_qua


# =============================================================================== Vi phạm
class QuanLyViPham(QuanLyCoSo):
    KHOA_FILE, LOP_THUC_THE, NHAN_DOI_TUONG, TIEN_TO_MA = "vi_pham", ViPham, "vi phạm", "VP"

    def tao_tu_form(self, du_lieu: dict, key: str = None) -> ViPham:
        d = v.sang_iso(v.doc_ngay(du_lieu.get("ngay"), "Ngày vi phạm"))
        muc_do = v.doc_so_nguyen(du_lieu.get("muc_do"), "Mức độ", 1, 3)
        fine_text = str(du_lieu.get("tien_phat", "")).strip()
        tien_phat = cau_hinh.MUC_PHAT[muc_do] if fine_text == "" else fine_text
        return ViPham(key or self.ma_ke_tiep(), du_lieu.get("mssv"), d, du_lieu.get("loai_vi_pham"),
                         muc_do, tien_phat, du_lieu.get("ghi_chu", ""))

    def _truoc_khi_them(self, vi_pham_dang_xet):
        self.he_thong.sinh_vien.bat_buoc(vi_pham_dang_xet.mssv)

    def _truoc_khi_sua(self, ban_cu, ban_moi):
        self.he_thong.sinh_vien.bat_buoc(ban_moi.mssv)

    def cua_sv(self, mssv: str) -> list:
        return sorted((x for x in self._ban_ghi.values() if x.mssv == mssv),
                      key=lambda x: x.ngay, reverse=True)

    def so_lan_gan_day(self, mssv: str, hom_nay: date = None) -> int:
        hom_nay = hom_nay or date.today()
        limit = v.sang_iso(hom_nay - timedelta(days=cau_hinh.SO_NGAY_XET_VI_PHAM))
        return sum(1 for x in self._ban_ghi.values() if x.mssv == mssv and x.ngay >= limit)

    def sv_bi_canh_bao(self, hom_nay: date = None) -> list[tuple[str, int]]:
        """Sinh viên có từ VIOLATION_WARN_COUNT vi phạm trở lên trong khoảng gần đây."""
        counts = {}
        for x in self._ban_ghi.values():
            counts[x.mssv] = self.so_lan_gan_day(x.mssv, hom_nay)
        return sorted(((sid, n) for sid, n in counts.items() if n >= cau_hinh.SO_VI_PHAM_CANH_BAO),
                      key=lambda t: -t[1])


# =============================================================================== Tài sản trong phòng
class QuanLyTaiSan(QuanLyCoSo):
    KHOA_FILE, LOP_THUC_THE, NHAN_DOI_TUONG, TIEN_TO_MA = "tai_san", TaiSan, "tài sản", "TS"

    def tao_tu_form(self, du_lieu: dict, key: str = None) -> TaiSan:
        ngay = v.sang_iso(v.doc_ngay(du_lieu.get("ngay_nhap"), "Ngày nhập"))
        return TaiSan(key or self.ma_ke_tiep(), du_lieu.get("ma_phong"), du_lieu.get("ten_tai_san"),
                      du_lieu.get("so_luong"), du_lieu.get("tinh_trang") or "Tốt", ngay,
                      du_lieu.get("don_gia", ""), du_lieu.get("ghi_chu", ""))

    def _truoc_khi_them(self, ts):
        self.he_thong.phong.bat_buoc(ts.ma_phong)

    def _truoc_khi_sua(self, ban_cu, ban_moi):
        self.he_thong.phong.bat_buoc(ban_moi.ma_phong)

    # ---- nghiệp vụ
    def cua_phong(self, ma_phong: str) -> list:
        return sorted((x for x in self._ban_ghi.values() if x.ma_phong == ma_phong), key=lambda x: x.ma)

    def chua_tot(self) -> list:
        """Các tài sản đang Hỏng hoặc Đang sửa."""
        return [x for x in self._ban_ghi.values() if x.tinh_trang != "Tốt"]

    def doi_tinh_trang(self, ma: str, tinh_trang_moi: str) -> TaiSan:
        ts = self.bat_buoc(ma)
        if ts.tinh_trang == tinh_trang_moi:
            raise LoiNghiepVu(f"Tài sản {ma} đã ở tình trạng '{tinh_trang_moi}'.")
        ts.tinh_trang = tinh_trang_moi
        self._luu_va_ghi_nhat_ky(f"Đổi tình trạng tài sản thành {tinh_trang_moi}", ma)
        return ts

    def tong_gia_tri(self, ma_phong: str = None) -> int:
        return sum(x.gia_tri for x in self._ban_ghi.values() if ma_phong is None or x.ma_phong == ma_phong)

    def theo_tinh_trang(self) -> dict:
        """Tổng số lượng tài sản theo từng tình trạng."""
        ket_qua = {t: 0 for t in cau_hinh.CAC_TINH_TRANG_TAI_SAN}
        for x in self._ban_ghi.values():
            ket_qua[x.tinh_trang] += x.so_luong
        return ket_qua
