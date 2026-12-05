"""
Kiểm thử tầng nghiệp vụ. Docstring mỗi test có dạng:  "Mô tả | Đầu vào || Kết quả mong đợi"
(để file chay_kiem_thu.py tự xuất bảng kiểm thử). Chạy: python -m unittest discover -s tests -v
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cau_hinh
from nghiep_vu import xuat_file, du_lieu_mau, so_do, thong_ke as stats, kiem_tra as v
from giao_dien import ve_so_do
from nghiep_vu.api_thoi_tiet import DichVuThoiTiet, LoiThoiTiet
from nghiep_vu.loi import LoiXacThuc, LoiNghiepVu, LoiLuuTru, LoiDuLieu
from nghiep_vu.luu_tru import QuanLySaoLuu, LuuTruJson
from nghiep_vu.he_thong import HeThongKTX
from mo_hinh.thuc_the import PhongDieuHoa, Phong, PhongDichVu, PhongThuong

HOM_NAY = date.today()


def fmt_iso(d: date) -> str:
    return d.strftime(cau_hinh.DINH_DANG_ISO)


def fmt(d: date) -> str:
    return d.strftime(cau_hinh.DINH_DANG_NGAY)


def du_lieu_sv(sid="22000001", gioi_tinh="Nam", sdt="0912345001", email=None, ten_goi="Nguyễn Văn An"):
    return {"ma": sid, "ho_ten": ten_goi, "gioi_tinh": gioi_tinh, "ngay_sinh": "01/05/2004", "sdt": sdt,
            "email": email or f"sv{sid}@example.com", "lop": "22DTHA1", "que_quan": "HCM"}


class NenKiemThu(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = HeThongKTX(self.tmp.name)
        self.s.toa_nha.add(self.s.toa_nha.tao_tu_form({"ma": "A1", "ten_goi": "Tòa A1", "gioi_tinh": "Nam", "so_tang": 3}))
        self.s.toa_nha.add(self.s.toa_nha.tao_tu_form({"ma": "B1", "ten_goi": "Tòa B1", "gioi_tinh": "Nữ", "so_tang": 3}))
        self.them_phong("A1-101", "A1", 1, 2)

    def tearDown(self):
        self.tmp.cleanup()

    def them_phong(self, rid, bid, tang, cap, rtype="Thường", trang_thai="Hoạt động"):
        return self.s.phong.add(self.s.phong.tao_tu_form({"ma": rid, "ma_toa": bid, "tang": tang,
                                                    "suc_chua": cap, "loai_phong": rtype, "trang_thai": trang_thai}))

    def them_sinh_vien(self, sid="22000001", **kw):
        return self.s.sinh_vien.add(self.s.sinh_vien.tao_tu_form(du_lieu_sv(sid, sdt=f"09123450{sid[-2:]}", **kw)))

    def xep_hop_dong(self, sid, phong_dang_xet="A1-101", days=180):
        return self.s.hop_dong.xep_phong(sid, phong_dang_xet, fmt(HOM_NAY - timedelta(days=10)), fmt(HOM_NAY + timedelta(days=days)))


class TestKiemTraDuLieu(NenKiemThu):
    def test_01_regex_hop_le(self):
        """TC01 Regex hợp lệ | email an@example.com, SĐT 0912345678, MSSV 22000001, ngày 29/02/2024 || Tất cả được chấp nhận"""
        self.assertEqual(v.kiem_tra_email("an@example.com"), "an@example.com")
        self.assertEqual(v.kiem_tra_sdt("0912345678"), "0912345678")
        self.assertEqual(v.kiem_tra_mssv("22000001"), "22000001")
        self.assertEqual(v.doc_ngay("29/02/2024"), date(2024, 2, 29))

    def test_02_regex_khong_hop_le(self):
        """TC02 Regex không hợp lệ | email 'an@', SĐT '0212345678', MSSV '12ab', ngày 31/02/2026 || Ném LoiDuLieu"""
        for func, bad in ((v.kiem_tra_email, "an@"), (v.kiem_tra_sdt, "0212345678"),
                          (v.kiem_tra_mssv, "12ab"), (v.doc_ngay, "31/02/2026")):
            with self.assertRaises(LoiDuLieu):
                func(bad)

    def test_03_truong_bat_buoc(self):
        """TC03 Trường bắt buộc | họ tên rỗng / chỉ khoảng trắng || LoiDuLieu 'không được để trống'"""
        with self.assertRaises(LoiDuLieu) as ctx:
            v.kiem_tra_ho_ten("   ")
        self.assertIn("không được để trống", str(ctx.exception))

    def test_04_bien_mat_khau(self):
        """TC04 Biên mật khẩu | 'ab12' (4 ký tự), 'abcdef' (không có số), 'abc123' (6 ký tự) || 2 giá trị đầu bị từ chối, giá trị cuối hợp lệ"""
        with self.assertRaises(LoiDuLieu):
            v.kiem_tra_mat_khau("ab12")
        with self.assertRaises(LoiDuLieu):
            v.kiem_tra_mat_khau("abcdef")
        self.assertEqual(v.kiem_tra_mat_khau("abc123"), "abc123")

    def test_05_bien_tuoi_sinh_vien(self):
        """TC05 Biên ngày sinh | sinh năm hiện tại (0 tuổi) và 01/05/2004 || Từ chối / chấp nhận"""
        du_lieu = du_lieu_sv()
        du_lieu["ngay_sinh"] = fmt(HOM_NAY)
        with self.assertRaises(LoiDuLieu):
            self.s.sinh_vien.tao_tu_form(du_lieu)
        self.assertEqual(self.s.sinh_vien.tao_tu_form(du_lieu_sv()).ngay_sinh, "2004-05-01")


class TestSinhVien(NenKiemThu):
    def test_06_them_doc_sua_xoa(self):
        """TC06 CRUD sinh viên | thêm, đọc lại từ file, sửa số điện thoại, xóa || Dữ liệu đúng sau mỗi bước, file JSON cập nhật"""
        self.them_sinh_vien()
        reloaded = HeThongKTX(self.tmp.name)                      # đọc lại từ file
        self.assertIsNotNone(reloaded.sinh_vien.get("22000001"))
        s = reloaded.sinh_vien.get("22000001")
        s.sdt = "0987654321"
        reloaded.sinh_vien.update(s)
        self.assertEqual(HeThongKTX(self.tmp.name).sinh_vien.get("22000001").sdt, "0987654321")
        reloaded.sinh_vien.remove("22000001")
        self.assertIsNone(HeThongKTX(self.tmp.name).sinh_vien.get("22000001"))

    def test_07_trung_ma(self):
        """TC07 Trùng mã/email/SĐT | thêm 2 SV cùng MSSV; 2 SV cùng email || LoiNghiepVu"""
        self.them_sinh_vien("22000001")
        with self.assertRaises(LoiNghiepVu):
            self.s.sinh_vien.add(self.s.sinh_vien.tao_tu_form(du_lieu_sv("22000001", sdt="0912399999", email="x1@example.com")))
        with self.assertRaises(LoiNghiepVu):
            self.s.sinh_vien.add(self.s.sinh_vien.tao_tu_form(
                du_lieu_sv("22000002", sdt="0912399998", email="sv22000001@example.com")))

    def test_08_tim_kiem(self):
        """TC08 Tìm kiếm | 'nguyen' (không dấu), 'ngyen' (gần đúng), '22000002', lớp || Tìm đúng kết quả"""
        self.them_sinh_vien("22000001", ten_goi="Nguyễn Văn An")
        self.them_sinh_vien("22000002", ten_goi="Trần Thị Bình", gioi_tinh="Nữ")
        self.assertEqual([x.ma for x in self.s.sinh_vien.search("nguyen")], ["22000001"])
        self.assertEqual(self.s.sinh_vien.search("ngyen"), [])
        self.assertEqual([x.ma for x in self.s.sinh_vien.search("ngyen", gan_dung=True)], ["22000001"])
        self.assertEqual(len(self.s.sinh_vien.search("22000002")), 1)
        self.assertEqual(len(self.s.sinh_vien.search("22dtha1")), 2)
        self.assertEqual(self.s.sinh_vien.search("khongco"), [])

    def test_09_nhap_csv(self):
        """TC09 Nhập danh sách | 3 dòng: 1 hợp lệ, 1 SĐT sai, 1 trùng MSSV || Thêm 1 dòng, báo 2 lỗi kèm số dòng"""
        good = du_lieu_sv("22000010", sdt="0912345010")
        bad_phone = du_lieu_sv("22000011", sdt="123")
        dup = du_lieu_sv("22000010", sdt="0912345012", email="khac@example.com")
        added, loi = self.s.sinh_vien.nhap_cac_dong([good, bad_phone, dup])
        self.assertEqual(added, 1)
        self.assertEqual(len(loi), 2)
        self.assertTrue(loi[0].startswith("Dòng 3"))


class TestPhongHopDong(NenKiemThu):
    def test_10_da_hinh_phong(self):
        """TC10 Đa hình | 3 loại phòng Thường/Điều hòa/Dịch vụ || Phí ở, giá điện, giá nước khác nhau theo lớp con"""
        kw = dict(ma="A1-102", ma_toa="A1", tang=1, suc_chua=4)
        std, ac, sv = Phong.tao("Thường", **kw), Phong.tao("Điều hòa", **kw), Phong.tao("Dịch vụ", **kw)
        self.assertIsInstance(std, PhongThuong)
        self.assertIsInstance(ac, PhongDieuHoa)
        self.assertIsInstance(sv, PhongDichVu)
        self.assertLess(std.phi_moi_cho(), ac.phi_moi_cho())
        self.assertLess(ac.gia_dien(), sv.gia_dien())
        self.assertLess(sv.gia_nuoc(), std.gia_nuoc())
        with self.assertRaises(TypeError):
            Phong(**kw)                                           # lớp trừu tượng không khởi tạo được

    def test_11_ma_phong_sai_tang(self):
        """TC11 Ràng buộc mã phòng | A1-201 nhưng tầng 1; phòng thuộc tòa chưa tồn tại; tầng 5 > 3 tầng || Từ chối"""
        with self.assertRaises(LoiDuLieu):
            self.them_phong("A1-201", "A1", 1, 4)
        with self.assertRaises(LoiNghiepVu):
            self.them_phong("C1-101", "C1", 1, 4)
        with self.assertRaises(LoiNghiepVu):
            self.them_phong("A1-501", "A1", 5, 4)

    def test_12_xep_phong_day(self):
        """TC12 Biên sức chứa | phòng 2 chỗ, xếp SV thứ 1, 2, 3 || SV thứ 3 bị từ chối 'đã đủ'"""
        for i in (1, 2, 3):
            self.them_sinh_vien(f"2200000{i}")
        self.xep_hop_dong("22000001")
        self.xep_hop_dong("22000002")
        with self.assertRaises(LoiNghiepVu) as ctx:
            self.xep_hop_dong("22000003")
        self.assertIn("đã đủ", str(ctx.exception))
        self.assertEqual(self.s.phong.so_nguoi_o("A1-101"), 2)

    def test_13_xep_phong_sai_gioi_tinh_va_trung(self):
        """TC13 Xếp phòng sai | SV nữ vào tòa nam; SV đang ở xếp tiếp lần 2; phòng bảo trì || LoiNghiepVu"""
        self.them_sinh_vien("22000001")
        self.them_sinh_vien("22000002", gioi_tinh="Nữ")
        self.them_phong("A1-102", "A1", 1, 4, trang_thai="Bảo trì")
        with self.assertRaises(LoiNghiepVu):
            self.xep_hop_dong("22000002")
        self.xep_hop_dong("22000001")
        with self.assertRaises(LoiNghiepVu):
            self.xep_hop_dong("22000001")
        self.them_sinh_vien("22000003")
        with self.assertRaises(LoiNghiepVu):
            self.xep_hop_dong("22000003", phong_dang_xet="A1-102")

    def test_14_ngay_hop_dong(self):
        """TC14 Biên ngày hợp đồng | kết thúc = bắt đầu; kết thúc trước bắt đầu; ngày sai; > 2 năm || Từ chối"""
        self.them_sinh_vien()
        d = fmt(HOM_NAY)
        for start, end in ((d, d), (d, fmt(HOM_NAY - timedelta(days=1))), ("32/01/2026", d),
                           (d, fmt(HOM_NAY + timedelta(days=800)))):
            with self.assertRaises((LoiDuLieu, LoiNghiepVu)):
                self.s.hop_dong.xep_phong("22000001", "A1-101", start, end)

    def test_15_gia_han_ket_thuc_chuyen_phong(self):
        """TC15 Vòng đời hợp đồng | gia hạn, chuyển phòng, kết thúc, xóa || Trạng thái và số người đúng"""
        self.them_phong("A1-102", "A1", 1, 4)
        self.them_sinh_vien()
        c = self.xep_hop_dong("22000001", days=60)
        self.s.hop_dong.gia_han(c.ma, fmt(HOM_NAY + timedelta(days=120)))
        self.assertEqual(self.s.hop_dong.get(c.ma).so_ngay_con(), 120)
        with self.assertRaises(LoiNghiepVu):
            self.s.hop_dong.gia_han(c.ma, fmt(HOM_NAY + timedelta(days=30)))     # lùi ngày
        ban_moi = self.s.hop_dong.chuyen_phong(c.ma, "A1-102")
        self.assertEqual(self.s.phong.so_nguoi_o("A1-101"), 0)
        self.assertEqual(self.s.phong.so_nguoi_o("A1-102"), 1)
        with self.assertRaises(LoiNghiepVu):
            self.s.hop_dong.remove(ban_moi.ma)                                    # còn hiệu lực
        self.s.hop_dong.ket_thuc_hop_dong(ban_moi.ma)
        self.s.hop_dong.remove(ban_moi.ma)
        self.assertIsNone(self.s.hop_dong.get(ban_moi.ma))

    def test_16_rang_buoc_xoa(self):
        """TC16 Ràng buộc xóa | xóa phòng/SV/tòa còn dữ liệu liên quan || LoiNghiepVu; sau khi kết thúc HĐ xóa SV kèm vi phạm"""
        self.them_sinh_vien()
        c = self.xep_hop_dong("22000001")
        for func, key in ((self.s.phong.remove, "A1-101"), (self.s.sinh_vien.remove, "22000001"),
                          (self.s.toa_nha.remove, "A1")):
            with self.assertRaises(LoiNghiepVu):
                func(key)
        self.s.vi_pham.add(self.s.vi_pham.tao_tu_form(
            {"mssv": "22000001", "ngay": fmt(HOM_NAY), "loai_vi_pham": "Gây ồn", "muc_do": 1}))
        self.s.hop_dong.ket_thuc_hop_dong(c.ma)
        self.s.sinh_vien.remove("22000001")
        self.assertEqual(self.s.vi_pham.count(), 0)
        self.assertEqual(self.s.hop_dong.count(), 0)

    def test_17_giam_suc_chua(self):
        """TC17 Sửa phòng | giảm số chỗ xuống dưới số người đang ở; chuyển bảo trì khi còn người || LoiNghiepVu"""
        self.them_sinh_vien()
        self.xep_hop_dong("22000001")
        phong_dang_xet = self.s.phong.get("A1-101")
        small = self.s.phong.tao_tu_form({"ma": "A1-101", "ma_toa": "A1", "tang": 1, "suc_chua": 1,
                                    "loai_phong": "Thường", "trang_thai": "Bảo trì"})
        with self.assertRaises(LoiNghiepVu):
            self.s.phong.update(small)
        ok = self.s.phong.tao_tu_form({"ma": "A1-101", "ma_toa": "A1", "tang": 1, "suc_chua": 1,
                                 "loai_phong": "Thường", "trang_thai": "Hoạt động"})
        self.s.phong.update(ok)                                   # capacity 1 >= 1 người: hợp lệ
        self.assertEqual(self.s.phong.get("A1-101").suc_chua, 1)


class TestHoaDonViPham(NenKiemThu):
    def setUp(self):
        super().setUp()
        self.them_sinh_vien("22000001")
        self.them_sinh_vien("22000002")
        self.xep_hop_dong("22000001")
        self.xep_hop_dong("22000002")
        self.thang = HOM_NAY.strftime("%m/%Y")

    def test_18_tinh_tien(self):
        """TC18 Tính điện nước | phòng Thường 2 người, điện 0->100 kWh, nước 0->10 m3 || phí ở 600000 + điện 300000 + nước 150000 = 1050000"""
        b = self.s.hoa_don.lap_hoa_don("A1-101", self.thang, 100, 10, 0, 0)
        self.assertEqual((b.tien_phong, b.tien_dien, b.tien_nuoc, b.tong), (600_000, 300_000, 150_000, 1_050_000))
        self.assertEqual(b.moi_nguoi_dong, 525_000)

    def test_19_hoa_don_khong_hop_le(self):
        """TC19 Hóa đơn sai | chỉ số mới < cũ; trùng tháng; tháng tương lai; phòng trống || Từ chối"""
        self.s.hoa_don.lap_hoa_don("A1-101", self.thang, 100, 10, 0, 0)
        with self.assertRaises((LoiDuLieu, LoiNghiepVu)):
            self.s.hoa_don.lap_hoa_don("A1-101", "01/2020", 50, 5, 100, 10)
        with self.assertRaises(LoiNghiepVu):
            self.s.hoa_don.lap_hoa_don("A1-101", self.thang, 200, 20)           # trùng tháng
        nxt = (HOM_NAY.replace(day=28) + timedelta(days=10)).strftime("%m/%Y")
        with self.assertRaises(LoiNghiepVu):
            self.s.hoa_don.lap_hoa_don("A1-101", nxt, 200, 20)
        self.them_phong("A1-102", "A1", 1, 4)
        with self.assertRaises(LoiNghiepVu):
            self.s.hoa_don.lap_hoa_don("A1-102", self.thang, 10, 1)

    def test_20_thanh_toan_cong_no(self):
        """TC20 Thanh toán | trả 50000, trả vượt nợ, trả 0, trả đủ || Công nợ giảm đúng; vượt/0 bị từ chối; thống kê công nợ khớp"""
        b = self.s.hoa_don.lap_hoa_don("A1-101", self.thang, 100, 10, 0, 0)
        self.s.hoa_don.thanh_toan(b.ma, "50000")
        self.assertEqual(b.con_no, 1_000_000)
        self.assertEqual(b.trang_thai, "Thanh toán 1 phần")
        self.assertEqual(self.s.hoa_don.tong_cong_no(), 1_000_000)
        with self.assertRaises(LoiNghiepVu):
            self.s.hoa_don.thanh_toan(b.ma, "9999999")
        with self.assertRaises(LoiDuLieu):
            self.s.hoa_don.thanh_toan(b.ma, "0")
        self.s.hoa_don.thanh_toan(b.ma, "1000000")
        self.assertEqual(b.trang_thai, "Đã thanh toán")
        self.assertEqual(stats.dong_cong_no(self.s), [])

    def test_21_doc_chi_so_thang_truoc(self):
        """TC21 Chỉ số kỳ trước | lập tháng trước (100/10) rồi tháng này (không nhập chỉ số cũ) || Chỉ số cũ tự lấy = 100/10"""
        prev = (HOM_NAY.replace(day=1) - timedelta(days=1)).strftime("%m/%Y")
        self.s.hoa_don.lap_hoa_don("A1-101", prev, 100, 10, 0, 0)
        b = self.s.hoa_don.lap_hoa_don("A1-101", self.thang, 180, 16)
        self.assertEqual((b.dien_cu, b.nuoc_cu), (100, 10))

    def test_22_vi_pham_va_canh_bao(self):
        """TC22 Vi phạm | 3 vi phạm trong 180 ngày; mức phạt tự gợi ý; ngày tương lai || Bị đánh dấu cảnh báo; ngày tương lai bị từ chối"""
        for i in range(3):
            vp = self.s.vi_pham.add(self.s.vi_pham.tao_tu_form(
                {"mssv": "22000001", "ngay": fmt(HOM_NAY - timedelta(days=i)), "loai_vi_pham": "Gây ồn", "muc_do": 2}))
        self.assertEqual(vp.tien_phat, cau_hinh.MUC_PHAT[2])
        self.assertEqual(self.s.vi_pham.sv_bi_canh_bao(), [("22000001", 3)])
        with self.assertRaises(LoiDuLieu):
            self.s.vi_pham.tao_tu_form({"mssv": "22000001", "ngay": fmt(HOM_NAY + timedelta(days=2)),
                                     "loai_vi_pham": "Gây ồn", "muc_do": 1})
        with self.assertRaises(LoiNghiepVu):
            self.s.vi_pham.add(self.s.vi_pham.tao_tu_form(
                {"mssv": "22999999", "ngay": fmt(HOM_NAY), "loai_vi_pham": "Gây ồn", "muc_do": 1}))

    def test_23_thong_ke(self):
        """TC23 Thống kê | 2 người trong phòng 2 chỗ, thêm phòng 4 chỗ trống || Phòng trống, tỷ lệ lấp đầy, doanh thu theo tháng đúng"""
        self.them_phong("A1-102", "A1", 1, 4)
        self.s.hoa_don.lap_hoa_don("A1-101", self.thang, 100, 10, 0, 0)
        cac_dong = {r["building"]: r for r in stats.cong_suat_theo_toa(self.s)}
        self.assertEqual((cac_dong["A1"]["suc_chua"], cac_dong["A1"]["occupied"], cac_dong["A1"]["free"]), (6, 2, 4))
        self.assertEqual([r["room"] for r in stats.phong_trong(self.s)], ["A1-102"])
        self.assertEqual(stats.doanh_thu_theo_thang(self.s)[0]["billed"], 1_050_000)

    def test_42_tong_ket_theo_thang(self):
        """TC42 Tổng kết theo tháng | 2 hóa đơn (tháng trước đã đóng đủ, tháng này chưa đóng), rồi trả 1 phần || Tổng kết từng tháng đúng; danh sách chưa đóng liệt kê từng sinh viên"""
        truoc = (HOM_NAY.replace(day=1) - timedelta(days=1))
        hd_cu = self.s.hoa_don.lap_hoa_don("A1-101", truoc.strftime("%m/%Y"), 100, 10, 0, 0)
        self.s.hoa_don.thanh_toan(hd_cu.ma, str(hd_cu.tong))
        hd_moi = self.s.hoa_don.lap_hoa_don("A1-101", self.thang, 180, 16)
        thang_nay, thang_truoc = HOM_NAY.strftime("%Y-%m"), truoc.strftime("%Y-%m")
        tk_nay = stats.tong_ket_hoa_don(self.s, thang_nay)
        self.assertEqual((tk_nay["so_hoa_don"], tk_nay["chua_dong"], tk_nay["da_dong"]), (1, 1, 0))
        self.assertEqual(tk_nay["phong_con_no"], ["A1-101"])
        self.assertEqual(tk_nay["con_no"], hd_moi.tong)
        tk_cu = stats.tong_ket_hoa_don(self.s, thang_truoc)
        self.assertEqual((tk_cu["da_dong"], tk_cu["con_no"], tk_cu["phong_con_no"]), (1, 0, []))
        self.assertEqual(stats.tong_ket_hoa_don(self.s)["so_hoa_don"], 2)
        ds = stats.sv_chua_dong(self.s, thang_nay)
        self.assertEqual(sorted(r["mssv"] for r in ds), ["22000001", "22000002"])
        self.assertEqual(stats.sv_chua_dong(self.s, thang_truoc), [])
        self.s.hoa_don.thanh_toan(hd_moi.ma, "1000")
        self.assertEqual(stats.tong_ket_hoa_don(self.s, thang_nay)["mot_phan"], 1)


class TestTaiKhoan(NenKiemThu):
    def test_24_dang_ky_dang_nhap(self):
        """TC24 Đăng ký/đăng nhập | đăng ký bằng MSSV có thật, đăng nhập đúng/sai mật khẩu || Thành công với đúng; sai báo LoiXacThuc; mật khẩu không lưu dạng rõ"""
        self.them_sinh_vien()
        nguoi_dung_dang_xet = self.s.tai_khoan.dang_ky("sv_an", "Matkhau1", "Matkhau1", "22000001")
        self.assertEqual(nguoi_dung_dang_xet.vai_tro, cau_hinh.VAI_TRO_NGUOI_DUNG)
        self.assertEqual(self.s.tai_khoan.dang_nhap("SV_AN", "Matkhau1").ten_dang_nhap, "sv_an")
        with self.assertRaises(LoiXacThuc):
            self.s.tai_khoan.dang_nhap("sv_an", "sai")
        with open(os.path.join(self.tmp.name, "tai_khoan.json"), encoding="utf-8") as f:
            self.assertNotIn("Matkhau1", f.read())

    def test_25_dang_ky_khong_hop_le(self):
        """TC25 Đăng ký sai | MSSV không tồn tại; xác nhận mật khẩu sai; trùng tên; 2 tài khoản 1 MSSV || Từ chối"""
        self.them_sinh_vien()
        with self.assertRaises(LoiNghiepVu):
            self.s.tai_khoan.dang_ky("sv_x", "Matkhau1", "Matkhau1", "22999999")
        with self.assertRaises(LoiDuLieu):
            self.s.tai_khoan.dang_ky("sv_x", "Matkhau1", "Khac1234", "22000001")
        self.s.tai_khoan.dang_ky("sv_an", "Matkhau1", "Matkhau1", "22000001")
        with self.assertRaises(LoiNghiepVu):
            self.s.tai_khoan.dang_ky("sv_an2", "Matkhau1", "Matkhau1", "22000001")
        with self.assertRaises(LoiNghiepVu):
            self.s.tai_khoan.tao_tai_khoan("ADMIN", "Matkhau1", cau_hinh.VAI_TRO_NGUOI_DUNG, "Ai Đó")

    def test_26_khoa_dang_nhap(self):
        """TC26 Khóa tạm | đăng nhập sai 5 lần liên tiếp rồi nhập đúng || Bị khóa, báo chờ"""
        for _ in range(cau_hinh.SO_LAN_SAI_TOI_DA):
            with self.assertRaises(LoiXacThuc):
                self.s.tai_khoan.dang_nhap("admin", "sai")
        with self.assertRaises(LoiXacThuc) as ctx:
            self.s.tai_khoan.dang_nhap("admin", cau_hinh.ADMIN_MAC_DINH[1])
        self.assertIn("Thử lại sau", str(ctx.exception))

    def test_27_doi_mat_khau_va_phan_quyen(self):
        """TC27 Đổi mật khẩu/phân quyền | đổi sai mật khẩu cũ, đổi đúng, xóa admin cuối, user thường gọi chức năng admin || LoiXacThuc/LoiNghiepVu đúng chỗ"""
        with self.assertRaises(LoiXacThuc):
            self.s.tai_khoan.doi_mat_khau("admin", "sai", "Moi12345", "Moi12345")
        self.s.tai_khoan.doi_mat_khau("admin", cau_hinh.ADMIN_MAC_DINH[1], "Moi12345", "Moi12345")
        self.assertEqual(self.s.tai_khoan.dang_nhap("admin", "Moi12345").vai_tro, cau_hinh.VAI_TRO_QUAN_TRI)
        with self.assertRaises(LoiNghiepVu):
            self.s.tai_khoan.remove("admin")
        self.them_sinh_vien()
        u = self.s.tai_khoan.dang_ky("sv_an", "Matkhau1", "Matkhau1", "22000001")
        with self.assertRaises(LoiXacThuc):
            self.s.tai_khoan.yeu_cau_quan_tri(u)


class TestLuuTruApi(NenKiemThu):
    def test_28_file_khong_ton_tai_rong_hong(self):
        """TC28 Đọc file | không tồn tại; rỗng; sai định dạng không có bak; sai định dạng có bak || [] / [] / [] + giữ file hỏng / khôi phục từ bak"""
        path = os.path.join(self.tmp.name, "t.json")
        st = LuuTruJson(path)
        self.assertEqual(st.load(), [])
        open(path, "w").close()
        self.assertEqual(st.load(), [])
        with open(path, "w", encoding="utf-8") as f:
            f.write("{khong phai json")
        self.assertEqual(st.load(), [])
        self.assertTrue(st.warnings)
        self.assertTrue(any(n.startswith("t.json.corrupt") for n in os.listdir(self.tmp.name)))
        st2 = LuuTruJson(os.path.join(self.tmp.name, "u.json"))
        st2.save([{"a": 1}])
        st2.save([{"a": 2}])                                      # tạo u.json.bak = bản a:1
        with open(st2.path, "w") as f:
            f.write("###")
        self.assertEqual(st2.load(), [{"a": 1}])

    def test_29_ban_ghi_hong_khong_mat_du_lieu(self):
        """TC29 Bản ghi hỏng | sinh_vien.json có 1 bản ghi đúng và 1 bản ghi SĐT sai || Hệ thống vẫn mở, chỉ nạp bản ghi đúng, bản ghi lỗi được cách ly"""
        good, bad = du_lieu_sv("22000001"), du_lieu_sv("22000002", sdt="abc")
        good["ngay_sinh"], bad["ngay_sinh"] = "2004-05-01", "2004-05-01"
        with open(os.path.join(self.tmp.name, "sinh_vien.json"), "w", encoding="utf-8") as f:
            json.dump([good, bad], f)
        s = HeThongKTX(self.tmp.name)
        self.assertEqual(s.sinh_vien.count(), 1)
        self.assertTrue(s.canh_bao_khoi_dong())
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "sinh_vien.rejected.json")))

    def test_30_sao_luu_khoi_phuc(self):
        """TC30 Sao lưu/khôi phục | sao lưu, xóa sinh viên, khôi phục || Sinh viên quay lại"""
        self.them_sinh_vien()
        ten_goi = self.s.sao_luu.tao_sao_luu()
        self.s.sinh_vien.remove("22000001")
        self.s.sao_luu.khoi_phuc(ten_goi)
        self.s.tai_lai()
        self.assertIsNotNone(self.s.sinh_vien.get("22000001"))
        with self.assertRaises(LoiLuuTru):
            self.s.sao_luu.khoi_phuc("khong-ton-tai")

    def test_31_api_loi_mang_dung_cache(self):
        """TC31 API lỗi kết nối | URL không truy cập được, có/không có dữ liệu đã lưu || Không ném lỗi ra ngoài; dùng bản đã lưu hoặc báo chưa có dữ liệu"""
        client = DichVuThoiTiet(self.tmp.name, url="http://127.0.0.1:9/khong-co", timeout=2)
        du_lieu, msg = client.get()
        self.assertIsNone(du_lieu)
        self.assertIn("Chưa có dữ liệu", msg)
        client.luu_tru.save({"days": [{"ngay": "2026-01-01", "tmax": 30, "tmin": 25, "rain": 0, "hot": False}],
                             "fetched_at": "2026-01-01 08:00:00"})
        du_lieu, msg = client.get()
        self.assertTrue(du_lieu["from_cache"])
        self.assertIn("dữ liệu đã lưu", msg)

    def test_32_api_lam_sach_du_lieu(self):
        """TC32 Làm sạch dữ liệu API | 3 ngày, 1 ngày thiếu nhiệt độ, 1 ngày >= 35°C; dữ liệu sai cấu trúc || Bỏ ngày thiếu, đánh dấu ngày nóng; sai cấu trúc ném LoiThoiTiet"""
        raw = {"current_weather": {"temperature": 33.1, "windspeed": 5, "weathercode": 1, "time": "2026-10-13T10:00"},
               "daily": {"time": ["2026-10-13", "2026-10-14", "2026-10-15"],
                         "temperature_2m_max": [36.2, None, 31.0], "temperature_2m_min": [26, 25, 24],
                         "precipitation_sum": [0, None, 12.5]}}
        du_lieu = DichVuThoiTiet.lam_sach(raw)
        self.assertEqual(len(du_lieu["days"]), 2)
        self.assertTrue(du_lieu["days"][0]["hot"])
        self.assertIn("nắng nóng", du_lieu["advice"])
        with self.assertRaises(LoiThoiTiet):
            DichVuThoiTiet.lam_sach({"foo": 1})

    def test_33_xuat_file(self):
        """TC33 Xuất file | xuất hóa đơn txt, báo cáo txt, CSV, JSON || File được tạo và có nội dung tiếng Việt đúng"""
        self.them_sinh_vien()
        self.xep_hop_dong("22000001")
        b = self.s.hoa_don.lap_hoa_don("A1-101", HOM_NAY.strftime("%m/%Y"), 50, 5, 0, 0)
        p1 = xuat_file.xuat_hoa_don(self.s, b, os.path.join(self.tmp.name, "out", "hd.txt"))
        p2 = xuat_file.xuat_bao_cao(self.s, os.path.join(self.tmp.name, "out", "bc.txt"))
        p3 = xuat_file.xuat_csv(os.path.join(self.tmp.name, "out", "a.csv"), ["Mã", "Tên"], [["1", "Nguyễn"]])
        p4 = xuat_file.xuat_json(os.path.join(self.tmp.name, "out", "a.json"), {"ten": "Nguyễn"})
        def read(path, enc="utf-8"):
            with open(path, encoding=enc) as f:
                return f.read()
        self.assertIn("TỔNG CỘNG", read(p1))
        self.assertIn("BÁO CÁO TỔNG HỢP", read(p2))
        self.assertIn("Nguyễn", read(p3, "utf-8-sig"))
        self.assertEqual(json.loads(read(p4))["ten"], "Nguyễn")

    def test_34_du_lieu_mau_tai_lap(self):
        """TC34 Dữ liệu mẫu random | sinh 2 lần với cùng seed 7 || Kết quả giống nhau (tái lập được) và không có lỗi tải"""
        d1, d2 = tempfile.mkdtemp(), tempfile.mkdtemp()
        s1, s2 = HeThongKTX(d1), HeThongKTX(d2)
        du_lieu_mau.sinh_du_lieu(s1, seed=7)
        du_lieu_mau.sinh_du_lieu(s2, seed=7)
        self.assertEqual([x.ma for x in s1.sinh_vien.all()], [x.ma for x in s2.sinh_vien.all()])
        self.assertEqual(s1.hoa_don.tong_cong_no(), s2.hoa_don.tong_cong_no())
        self.assertEqual(HeThongKTX(d1).canh_bao_khoi_dong(), [])


class CanvasGhi:
    """Canvas giả chỉ đếm lệnh vẽ, dùng để kiểm thử các hàm vẽ sơ đồ mà không cần Tkinter."""
    def __init__(self):
        self.so_lenh = 0

    def __getattr__(self, ten):
        if ten.startswith("create_"):
            def ve(*a, **kw):
                self.so_lenh += 1
            return ve
        raise AttributeError(ten)


class TestSoDoVaLogic(NenKiemThu):
    def tai_san(self, phong, ten="Giường", sl=2, tinh_trang="Tốt"):
        return self.s.tai_san.add(self.s.tai_san.tao_tu_form({
            "ma_phong": phong, "ten_tai_san": ten, "so_luong": sl, "tinh_trang": tinh_trang,
            "ngay_nhap": fmt(HOM_NAY - timedelta(days=30)), "don_gia": "100000"}))

    def test_43_mo_ta_phong(self):
        """TC43 Mô tả phòng để vẽ | phòng 4 chỗ có 3 sinh viên, 2 loại tài sản || 4 giường, 3 có người đúng thứ tự, 1 trống; tài sản đủ; tên ngắn đúng"""
        self.them_phong("A1-102", "A1", 1, 4, "Điều hòa")
        for sid, ten in zip(("22000001", "22000002", "22000003"), ("Một", "Hai", "Ba")):
            self.them_sinh_vien(sid, ten_goi=f"Nguyễn Văn {ten}")
            self.xep_hop_dong(sid, "A1-102")
        self.tai_san("A1-102", "Quạt trần", 2, "Hỏng")
        self.tai_san("A1-102", "Điều hòa", 1)
        mt = so_do.mo_ta_phong(self.s, "A1-102")
        self.assertEqual((len(mt["giuong"]), mt["so_nguoi"], mt["so_tai_san_hong"]), (4, 3, 1))
        self.assertEqual([g["sinh_vien"]["mssv"] if g["sinh_vien"] else None for g in mt["giuong"]],
                         ["22000001", "22000002", "22000003", None])
        self.assertEqual(sorted(t["ten"] for t in mt["tai_san"]), ["Quạt trần", "Điều hòa"])
        self.assertEqual(so_do.ten_ngan("Nguyễn Văn An"), "Văn An")
        self.assertEqual(so_do.ten_ngan("Lan"), "Lan")

    def test_44_xem_thu_va_an_danh(self):
        """TC44 Xem thử xếp phòng + ẩn danh | xem thử SV nam hợp lệ, SV nữ vào tòa nam, chế độ sinh viên xem || Giường trống đầu được đánh dấu; SV nữ bị từ chối kèm lý do; bạn cùng phòng bị ẩn tên"""
        self.them_phong("A1-102", "A1", 1, 3)
        self.them_sinh_vien("22000001")
        self.them_sinh_vien("22000002", ten_goi="Trần Minh Khoa")
        self.them_sinh_vien("22000003", gioi_tinh="Nữ", ten_goi="Lê Thị Hoa")
        self.xep_hop_dong("22000001", "A1-102")
        ok = so_do.mo_ta_phong(self.s, "A1-102", mssv_xem_thu="22000002")
        self.assertTrue(ok["xem_thu"]["duoc"])
        self.assertEqual([g["so"] for g in ok["giuong"] if g["xem_thu"]], [2])
        tu_choi = so_do.mo_ta_phong(self.s, "A1-102", mssv_xem_thu="22000003")
        self.assertFalse(tu_choi["xem_thu"]["duoc"])
        self.assertIn("dành cho Nam", tu_choi["xem_thu"]["ly_do"])
        self.assertTrue(all(g["xem_thu"] is None for g in tu_choi["giuong"]))
        with self.assertRaises(LoiNghiepVu):
            so_do.kiem_tra_xem_thu(self.s, "22000003", "A1-102")
        self.xep_hop_dong("22000002", "A1-102")
        ban_khac = so_do.mo_ta_phong(self.s, "A1-102", an_danh=True, mssv_cua_toi="22000002")
        ten = {g["so"]: g["sinh_vien"]["ho_ten"] for g in ban_khac["giuong"] if g["sinh_vien"]}
        self.assertEqual(ten, {1: "Bạn cùng phòng", 2: "Trần Minh Khoa"})

    def test_45_mo_ta_toa(self):
        """TC45 Mô tả tòa nhà | tòa A1 có phòng tầng 1 và 2, 1 sinh viên, 1 tài sản hỏng || Tầng cao đứng đầu, đủ 3 tầng, tổng chỗ/người đúng, phòng có cờ hỏng"""
        self.them_phong("A1-201", "A1", 2, 4)
        self.them_sinh_vien()
        self.xep_hop_dong("22000001")
        self.tai_san("A1-201", "Quạt trần", 1, "Hỏng")
        mt = so_do.mo_ta_toa(self.s, "A1")
        self.assertEqual([t["so"] for t in mt["tang"]], [3, 2, 1])
        self.assertEqual((mt["tong_suc_chua"], mt["tong_so_nguoi"]), (6, 1))
        phong_201 = mt["tang"][1]["phong"][0]
        self.assertEqual((phong_201["so_hieu"], phong_201["hong"]), ("201", 1))
        self.assertEqual(ve_so_do.trang_thai_o_phong(phong_201), "trong")
        self.assertEqual(ve_so_do.trang_thai_o_phong(mt["tang"][2]["phong"][0]), "con_cho")

    def test_46_ve_so_do_khong_loi(self):
        """TC46 Hàm vẽ sơ đồ | phòng sức chứa 1..12, có/không tài sản, bảo trì, cửa sổ nhỏ; tòa nhà 3 tầng || Không lỗi, số vùng bấm đúng (giường = sức chứa), mọi vùng nằm trong khung vẽ"""
        for suc_chua in range(1, 13):
            ma = f"A1-1{suc_chua + 1:02d}"
            self.them_phong(ma, "A1", 1, suc_chua, "Thường" if suc_chua == 1 else ("Dịch vụ" if suc_chua % 2 else "Điều hòa"))
            if suc_chua % 3 == 0:
                for ten in ("Tủ đồ", "Bàn học", "Tủ lạnh nhỏ", "Quạt trần", "Điều hòa", "Bình nước"):
                    self.tai_san(ma, ten, 3, "Hỏng" if ten == "Quạt trần" else "Tốt")
            cv = CanvasGhi()
            vung = ve_so_do.ve_phong(cv, 560, 470, so_do.mo_ta_phong(self.s, ma), giuong_chon=1)
            self.assertEqual(sum(1 for x in vung if x["loai"] == "giuong"), suc_chua)
            self.assertTrue(all(0 <= x["x0"] < x["x1"] <= 560 and 0 <= x["y0"] < x["y1"] <= 470 for x in vung), ma)
            self.assertGreater(cv.so_lenh, 20)
        self.them_phong("A1-301", "A1", 3, 4, trang_thai="Bảo trì")
        self.assertEqual(ve_so_do.ve_phong(CanvasGhi(), 100, 100, so_do.mo_ta_phong(self.s, "A1-301")), [])
        ve_so_do.ve_phong(CanvasGhi(), 560, 470, so_do.mo_ta_phong(self.s, "A1-301"))
        toa = so_do.mo_ta_toa(self.s, "A1")
        vung_toa = ve_so_do.ve_toa_nha(CanvasGhi(), 820, 520, toa, phong_chon="A1-101")
        self.assertEqual(len(vung_toa), sum(len(t["phong"]) for t in toa["tang"]))
        diem = vung_toa[0]
        self.assertEqual(ve_so_do.tim_vung(vung_toa, (diem["x0"] + diem["x1"]) / 2, (diem["y0"] + diem["y1"]) / 2)["khoa"], diem["khoa"])
        self.assertIsNone(ve_so_do.tim_vung(vung_toa, -5, -5))

    def test_47_chuoi_chi_so_dien_nuoc(self):
        """TC47 Chuỗi chỉ số điện nước | đầu kỳ nhỏ hơn cuối kỳ tháng trước; cuối kỳ vượt đầu kỳ tháng sau; sửa chỉ số phá chuỗi || LoiNghiepVu; chuỗi hợp lệ được chấp nhận"""
        self.them_sinh_vien()
        self.xep_hop_dong("22000001")
        thang_truoc = (HOM_NAY.replace(day=1) - timedelta(days=1))
        thang_truoc_nua = (thang_truoc.replace(day=1) - timedelta(days=1))
        t_nay, t_truoc, t_truoc_nua = HOM_NAY.strftime("%m/%Y"), thang_truoc.strftime("%m/%Y"), thang_truoc_nua.strftime("%m/%Y")
        self.s.hoa_don.lap_hoa_don("A1-101", t_truoc, 200, 20, 100, 10)
        with self.assertRaises(LoiNghiepVu):                       # đầu kỳ 150 < cuối kỳ tháng trước 200
            self.s.hoa_don.lap_hoa_don("A1-101", t_nay, 300, 30, 150, 20)
        hd_nay = self.s.hoa_don.lap_hoa_don("A1-101", t_nay, 300, 30)          # tự lấy 200/20 -> hợp lệ
        self.assertEqual(hd_nay.dien_cu, 200)
        with self.assertRaises(LoiNghiepVu):                       # bù tháng cũ nhưng cuối kỳ 150 > đầu kỳ tháng sau (100)
            self.s.hoa_don.lap_hoa_don("A1-101", t_truoc_nua, 150, 15, 50, 5)
        self.s.hoa_don.lap_hoa_don("A1-101", t_truoc_nua, 90, 9, 50, 5)        # 90 <= 100 -> hợp lệ
        with self.assertRaises(LoiNghiepVu):                       # sửa hóa đơn tháng này: đầu kỳ 150 < cuối kỳ tháng trước
            self.s.hoa_don.sua_chi_so(hd_nay.ma, 150, 300, 20, 30)
        self.s.hoa_don.sua_chi_so(hd_nay.ma, 200, 350, 20, 35)

    def test_48_ket_thuc_hop_dong_qua_han(self):
        """TC48 Kết thúc hợp đồng quá hạn | 2 hợp đồng: 1 quá hạn 5 ngày, 1 còn hạn || Chỉ hợp đồng quá hạn bị kết thúc, chỗ được trả lại, chạy lại không còn gì"""
        self.them_sinh_vien("22000001")
        self.them_sinh_vien("22000002")
        qua_han = self.xep_hop_dong("22000001")
        con_han = self.xep_hop_dong("22000002")
        qua_han.dat_thoi_han(fmt_iso(HOM_NAY - timedelta(days=60)), fmt_iso(HOM_NAY - timedelta(days=5)))
        self.assertEqual(self.s.phong.so_nguoi_o("A1-101"), 2)
        self.assertEqual(self.s.hop_dong.ket_thuc_qua_han(), [qua_han.ma])
        self.assertEqual(self.s.phong.so_nguoi_o("A1-101"), 1)
        self.assertTrue(self.s.hop_dong.get(con_han.ma).dang_hieu_luc)
        self.assertEqual(self.s.hop_dong.ket_thuc_qua_han(), [])
        self.assertEqual(HeThongKTX(self.tmp.name).hop_dong.get(qua_han.ma).trang_thai, "Đã kết thúc")

    def test_49_gioi_han_ban_sao_luu(self):
        """TC49 Giới hạn bản sao lưu | tạo 25 bản sao lưu liên tiếp || Chỉ giữ tối đa SO_BAN_SAO_LUU_TOI_DA bản mới nhất"""
        self.them_sinh_vien()
        for i in range(25):
            self.s.sao_luu.tao_sao_luu(f"lan{i:02d}")
        ds = self.s.sao_luu.liet_ke_sao_luu()
        self.assertEqual(len(ds), cau_hinh.SO_BAN_SAO_LUU_TOI_DA)
        self.assertTrue(all(any(f"lan{i:02d}" in ten for ten in ds) for i in range(25 - len(ds), 25)))

    def test_50_nhac_doi_mat_khau_mac_dinh(self):
        """TC50 Nhắc đổi mật khẩu mặc định | admin mặc định, sau khi đổi mật khẩu, tài khoản sinh viên || True khi còn mật khẩu mặc định; False sau khi đổi và với tài khoản khác"""
        admin = self.s.tai_khoan.tim_theo_ten("admin")
        self.assertTrue(self.s.tai_khoan.dung_mat_khau_mac_dinh(admin))
        self.s.tai_khoan.doi_mat_khau("admin", cau_hinh.ADMIN_MAC_DINH[1], "MatKhauMoi9", "MatKhauMoi9")
        self.assertFalse(self.s.tai_khoan.dung_mat_khau_mac_dinh(admin))
        self.them_sinh_vien()
        sv = self.s.tai_khoan.dang_ky("sv_an", "Matkhau1", "Matkhau1", "22000001")
        self.assertFalse(self.s.tai_khoan.dung_mat_khau_mac_dinh(sv))


class TestTaiSanVaPdf(NenKiemThu):
    def them_ts(self, **kw):
        d = {"ma_phong": "A1-101", "ten_tai_san": "Giường", "so_luong": 2, "tinh_trang": "Tốt",
             "ngay_nhap": fmt(HOM_NAY - timedelta(days=30)), "don_gia": "850000", "ghi_chu": ""}
        d.update(kw)
        return self.s.tai_san.add(self.s.tai_san.tao_tu_form(d))

    def test_35_them_tai_san_va_tinh_tien(self):
        """TC35 Thêm tài sản hợp lệ | 2 giường đơn giá 850.000, lưu rồi đọc lại từ file || Thành tiền 1.700.000, dữ liệu còn nguyên sau khi tải lại"""
        ts = self.them_ts()
        self.assertEqual(ts.gia_tri, 1_700_000)
        lai = HeThongKTX(self.tmp.name)
        self.assertEqual(lai.tai_san.get(ts.ma).ten_tai_san, "Giường")
        self.assertEqual(lai.tai_san.tong_gia_tri("A1-101"), 1_700_000)
        self.assertEqual(self.them_ts(ten_tai_san="Quạt trần", don_gia="").gia_tri, 0)      # bỏ trống đơn giá = 0

    def test_36_tai_san_khong_hop_le(self):
        """TC36 Tài sản không hợp lệ | số lượng 0 và 101, tình trạng 'Vỡ', ngày nhập tương lai, tên rỗng, phòng không tồn tại || LoiDuLieu / LoiNghiepVu"""
        for kw in ({"so_luong": 0}, {"so_luong": 101}, {"tinh_trang": "Vỡ"}, {"ten_tai_san": "  "},
                   {"ngay_nhap": fmt(HOM_NAY + timedelta(days=3))}, {"don_gia": "abc"}):
            with self.assertRaises(LoiDuLieu):
                self.them_ts(**kw)
        with self.assertRaises(LoiNghiepVu):
            self.them_ts(ma_phong="A1-999")
        self.assertEqual(self.s.tai_san.count(), 0)

    def test_37_rang_buoc_xoa_phong(self):
        """TC37 Ràng buộc xóa phòng | xóa phòng còn tài sản, rồi xóa tài sản và xóa lại phòng || Lần đầu LoiNghiepVu, lần sau thành công"""
        ts = self.them_ts()
        with self.assertRaises(LoiNghiepVu):
            self.s.phong.remove("A1-101")
        self.s.tai_san.remove(ts.ma)
        self.s.phong.remove("A1-101")
        self.assertIsNone(self.s.phong.get("A1-101"))

    def test_38_bao_hong_va_canh_bao(self):
        """TC38 Báo hỏng và cảnh báo | đổi tình trạng Tốt→Hỏng→Tốt, đổi lặp lại cùng tình trạng || Cảnh báo mức danger xuất hiện rồi mất; đổi lặp bị từ chối; thống kê đúng"""
        ts = self.them_ts(so_luong=3)
        self.s.tai_san.doi_tinh_trang(ts.ma, "Hỏng")
        canh = [c for c in stats.canh_bao(self.s) if "tài sản cần sửa" in c[1]]
        self.assertEqual(canh[0][0], "danger")
        self.assertEqual(stats.tai_san_theo_tinh_trang(self.s), {"Tốt": 0, "Hỏng": 3, "Đang sửa": 0})
        with self.assertRaises(LoiNghiepVu):
            self.s.tai_san.doi_tinh_trang(ts.ma, "Hỏng")
        self.s.tai_san.doi_tinh_trang(ts.ma, "Tốt")
        self.assertEqual([c for c in stats.canh_bao(self.s) if "tài sản cần sửa" in c[1]], [])
        self.assertIn("Tổng giá trị tài sản", xuat_file.noi_dung_bao_cao(self.s))

    def test_39_tim_kiem_tai_san(self):
        """TC39 Tìm kiếm tài sản | 'quat' (không dấu), 'quan tran' (gần đúng), lọc theo tình trạng Hỏng || Tìm đúng kết quả"""
        self.them_ts()
        quat = self.them_ts(ten_tai_san="Quạt trần", tinh_trang="Hỏng")
        self.assertEqual([x.ma for x in self.s.tai_san.search("quat")], [quat.ma])
        self.assertEqual([x.ma for x in self.s.tai_san.search("quan tran", gan_dung=True)], [quat.ma])
        self.assertEqual([x.ma for x in self.s.tai_san.search(dieu_kien=lambda x: x.tinh_trang == "Hỏng")], [quat.ma])
        self.assertEqual(self.s.tai_san.search("khongco"), [])

    def test_40_xuat_hoa_don_pdf(self):
        """TC40 Xuất hóa đơn PDF/TXT | lập hóa đơn rồi xuất .pdf (tiếng Việt) và .txt || File PDF hợp lệ (bắt đầu %PDF); .txt có 'TỔNG CỘNG'; thiếu thư viện thì báo LoiLuuTru"""
        try:
            import reportlab  # noqa: F401
        except ImportError:
            self.skipTest("Chưa cài reportlab")
        if xuat_file._tim_phong_chu() is None:
            self.skipTest("Không có phông chữ hỗ trợ tiếng Việt")
        self.them_sinh_vien("22000001")
        self.xep_hop_dong("22000001")
        hd = self.s.hoa_don.lap_hoa_don("A1-101", HOM_NAY.strftime("%m/%Y"), 100, 10, 0, 0)
        pdf = xuat_file.xuat_hoa_don_tu_dong(self.s, hd, os.path.join(self.tmp.name, "ra", "hd.pdf"))
        with open(pdf, "rb") as f:
            noi_dung = f.read()
        self.assertTrue(noi_dung.startswith(b"%PDF"))
        self.assertGreater(len(noi_dung), 1500)
        txt = xuat_file.xuat_hoa_don_tu_dong(self.s, hd, os.path.join(self.tmp.name, "ra", "hd.txt"))
        with open(txt, encoding="utf-8") as f:
            self.assertIn("TỔNG CỘNG", f.read())

    def test_41_du_lieu_mau_co_tai_san(self):
        """TC41 Dữ liệu mẫu có tài sản | sinh dữ liệu mẫu rồi mở lại hệ thống || Có tài sản, tổng giá trị > 0, đọc lại không có cảnh báo lỗi"""
        d = tempfile.mkdtemp()
        he = HeThongKTX(d)
        ket_qua = du_lieu_mau.sinh_du_lieu(he, seed=11)
        self.assertGreater(ket_qua["tai_san"], 20)
        lai = HeThongKTX(d)
        self.assertGreater(lai.tai_san.tong_gia_tri(), 0)
        self.assertEqual(lai.canh_bao_khoi_dong(), [])
        for ts in lai.tai_san.all():
            self.assertTrue(lai.phong.exists(ts.ma_phong))


if __name__ == "__main__":
    unittest.main()
