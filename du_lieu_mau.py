"""
du_lieu_mau.py - Sinh dữ liệu mẫu / kiểm thử bằng module random (có seed để tái lập kết quả).
"""
import random
from datetime import date, timedelta

import cau_hinh
from nghiep_vu import kiem_tra as v
from nghiep_vu.he_thong import HeThongKTX

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ", "Ngô", "Dương"]
DEM_NAM = ["Văn", "Minh", "Quốc", "Hữu", "Đức", "Thanh", "Gia", "Anh"]
DEM_NU = ["Thị", "Ngọc", "Thu", "Mai", "Khánh", "Bảo", "Hồng", "Phương"]
TEN_NAM = ["An", "Bình", "Cường", "Dũng", "Hải", "Hiếu", "Khoa", "Long", "Nam", "Phúc", "Quân", "Sơn", "Tài", "Việt"]
TEN_NU = ["Anh", "Chi", "Dung", "Giang", "Hà", "Hương", "Lan", "Linh", "My", "Ngân", "Trang", "Uyên", "Vy", "Yến"]
LOP = ["22DTHA1", "22DTHB2", "23DKTA1", "23DATA2", "24DTHA3", "24DQTA1", "25DTHA1"]
QUE = ["TP.HCM", "Đồng Nai", "Long An", "Bình Dương", "Tiền Giang", "Cần Thơ", "Lâm Đồng", "Bình Thuận"]


def _bo_dau(text: str) -> str:
    return v.chuan_hoa_chu(text).replace(" ", "")


def _cac_thang_truoc(n: int, hom_nay: date) -> list[str]:
    y, m, out = hom_nay.year, hom_nay.month, []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(out))


def xoa_het(he_thong: HeThongKTX):
    for m in he_thong.cac_quan_ly:
        m._ban_ghi.clear()
        m.save()


def sinh_du_lieu(he_thong: HeThongKTX, seed: int = 2026, sinh_vien: int = 60, hom_nay: date = None) -> dict:
    """Xóa dữ liệu cũ (sau khi sao lưu) và sinh dữ liệu mẫu. Trả về thống kê đã sinh."""
    rnd = random.Random(seed)
    hom_nay = hom_nay or date.today()
    he_thong.sao_luu.tao_sao_luu("truoc-du-lieu-mau")
    xoa_het(he_thong)
    he_thong.nguoi_dung_hien_tai = None

    # --- Tòa nhà & phòng
    for bid, ten_goi, gioi_tinh in (("A1", "Tòa A1 - Nam", "Nam"), ("B1", "Tòa B1 - Nữ", "Nữ")):
        he_thong.toa_nha.add(he_thong.toa_nha.tao_tu_form({"ma": bid, "ten_goi": ten_goi, "gioi_tinh": gioi_tinh, "so_tang": 3}))
        for tang in (1, 2, 3):
            for n in range(1, 4):
                rtype = rnd.choice(["Thường", "Thường", "Điều hòa", "Dịch vụ"])
                he_thong.phong.add(he_thong.phong.tao_tu_form({
                    "ma": f"{bid}-{tang}{n:02d}", "ma_toa": bid, "tang": tang,
                    "suc_chua": rnd.choice([4, 4, 6, 6]), "loai_phong": rtype, "trang_thai": "Hoạt động"}))
    he_thong.phong.update(he_thong.phong.tao_tu_form({"ma": "B1-303", "ma_toa": "B1", "tang": 3, "suc_chua": 6,
                                            "loai_phong": "Thường", "trang_thai": "Bảo trì"}))

    # --- Sinh viên
    used_ids, used_phone = set(), set()
    for i in range(sinh_vien):
        gioi_tinh = "Nam" if i % 2 == 0 else "Nữ"
        ho = rnd.choice(HO)
        dem = rnd.choice(DEM_NAM if gioi_tinh == "Nam" else DEM_NU)
        ten = rnd.choice(TEN_NAM if gioi_tinh == "Nam" else TEN_NU)
        while True:
            sid = f"{rnd.choice([22, 23, 24, 25])}{rnd.randint(100000, 999999)}"
            sdt = "0" + rnd.choice("35789") + "".join(str(rnd.randint(0, 9)) for _ in range(8))
            if sid not in used_ids and sdt not in used_phone:
                break
        used_ids.add(sid)
        used_phone.add(sdt)
        ngay_sinh = date(rnd.randint(2003, 2007), rnd.randint(1, 12), rnd.randint(1, 28))
        he_thong.sinh_vien.add(he_thong.sinh_vien.tao_tu_form({
            "ma": sid, "ho_ten": f"{ho} {dem} {ten}", "gioi_tinh": gioi_tinh,
            "ngay_sinh": ngay_sinh.strftime(cau_hinh.DINH_DANG_NGAY), "sdt": sdt,
            "email": f"{_bo_dau(ten)}{sid[-4:]}@example.edu.vn", "lop": rnd.choice(LOP),
            "que_quan": rnd.choice(QUE)}))

    # --- Hợp đồng: xếp ~70% sinh viên vào phòng đúng giới tính
    for s in rnd.sample(he_thong.sinh_vien.all(), k=int(sinh_vien * 0.7)):
        phong = he_thong.phong.phong_con_cho(gioi_tinh=s.gioi_tinh)
        if not phong:
            continue
        phong_dang_xet = rnd.choice(phong)
        start = hom_nay - timedelta(days=rnd.randint(20, 200))
        end = start + timedelta(days=rnd.choice([180, 270, 365]))
        he_thong.hop_dong.xep_phong(s.ma, phong_dang_xet.ma, start.strftime(cau_hinh.DINH_DANG_NGAY),
                                         end.strftime(cau_hinh.DINH_DANG_NGAY))
    # một hợp đồng sắp hết hạn và một đã quá hạn để thấy cảnh báo
    active = [c for c in he_thong.hop_dong.all() if c.dang_hieu_luc]
    if len(active) >= 2:
        active[0].dat_thoi_han(v.sang_iso(hom_nay - timedelta(days=150)), v.sang_iso(hom_nay + timedelta(days=12)))
        active[1].dat_thoi_han(v.sang_iso(hom_nay - timedelta(days=200)), v.sang_iso(hom_nay - timedelta(days=5)))
        he_thong.hop_dong.save()

    # --- Hóa đơn 3 tháng gần nhất cho phòng có người
    months = _cac_thang_truoc(3, hom_nay)
    for phong_dang_xet in he_thong.phong.all():
        if he_thong.phong.so_nguoi_o(phong_dang_xet.ma) == 0:
            continue
        e, w = rnd.randint(100, 500), rnd.randint(20, 80)
        e0, w0 = e, w                                                   # chỉ số đầu kỳ của tháng đầu tiên
        for idx, thang in enumerate(months):
            e += rnd.randint(80, 260)
            w += rnd.randint(5, 18)
            hoa_don_dang_xet = he_thong.hoa_don.lap_hoa_don(phong_dang_xet.ma, thang, e, w,
                                            dien_cu=e0 if idx == 0 else None,
                                            nuoc_cu=w0 if idx == 0 else None)
            if idx < len(months) - 1:                                   # tháng cũ: đã đóng đủ
                hoa_don_dang_xet.da_tra = hoa_don_dang_xet.tong
            elif rnd.random() < 0.4:                                    # tháng mới: một số đã đóng
                hoa_don_dang_xet.da_tra = hoa_don_dang_xet.tong
            elif rnd.random() < 0.3:
                hoa_don_dang_xet.da_tra = hoa_don_dang_xet.tong // 2
    he_thong.hoa_don.save()

    # --- Vi phạm
    sids = [s.ma for s in he_thong.sinh_vien.all()]
    for _ in range(12):
        sid = rnd.choice(sids[:8])                                      # tập trung vào vài sinh viên để có cảnh báo
        sev = rnd.randint(1, 3)
        he_thong.vi_pham.add(he_thong.vi_pham.tao_tu_form({
            "mssv": sid, "ngay": (hom_nay - timedelta(days=rnd.randint(1, 120))).strftime(cau_hinh.DINH_DANG_NGAY),
            "loai_vi_pham": rnd.choice(cau_hinh.CAC_LOAI_VI_PHAM), "muc_do": sev, "tien_phat": "",
            "ghi_chu": "Dữ liệu mẫu"}))

    # --- Tài sản trong phòng
    for ph in he_thong.phong.all():
        mau = [("Giường", ph.suc_chua, 850_000), ("Tủ đồ", ph.suc_chua, 600_000), ("Bàn học", max(1, ph.suc_chua // 2), 450_000),
               ("Quạt trần", 2, 350_000)]
        if ph.loai_phong != "Thường":
            mau.append(("Điều hòa", 1, 9_000_000))
        if ph.loai_phong == "Dịch vụ":
            mau.append(("Tủ lạnh nhỏ", 1, 3_200_000))
        for ten, sl, gia in mau:
            tinh_trang = rnd.choices(cau_hinh.CAC_TINH_TRANG_TAI_SAN, weights=[90, 6, 4])[0]
            he_thong.tai_san.add(he_thong.tai_san.tao_tu_form({
                "ma_phong": ph.ma, "ten_tai_san": ten, "so_luong": sl, "tinh_trang": tinh_trang,
                "ngay_nhap": (hom_nay - timedelta(days=rnd.randint(200, 900))).strftime(cau_hinh.DINH_DANG_NGAY),
                "don_gia": gia, "ghi_chu": ""}))

    # --- Tài khoản
    ten_goi, pwd = cau_hinh.ADMIN_MAC_DINH
    he_thong.tai_khoan.tao_tai_khoan(ten_goi, pwd, cau_hinh.VAI_TRO_QUAN_TRI, "Quản trị viên")
    with_contract = [c.mssv for c in he_thong.hop_dong.all() if c.dang_hieu_luc][:3]
    for i, sid in enumerate(with_contract, start=1):
        he_thong.tai_khoan.dang_ky(f"sv_demo{i}", "Sv@12345", "Sv@12345", sid)

    return {"toa_nha": he_thong.toa_nha.count(), "phong": he_thong.phong.count(),
            "sinh_vien": he_thong.sinh_vien.count(), "hop_dong": he_thong.hop_dong.count(),
            "hoa_don": he_thong.hoa_don.count(), "vi_pham": he_thong.vi_pham.count(), "tai_san": he_thong.tai_san.count(),
            "tai_khoan": he_thong.tai_khoan.count()}
