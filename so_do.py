"""
so_do.py - Dữ liệu cho phần sơ đồ mô phỏng (không phụ thuộc Tkinter, nên kiểm thử được).

mo_ta_phong(): mô tả chi tiết 1 phòng: danh sách giường (ai nằm giường nào), tài sản và tình trạng.
mo_ta_toa():   mô tả cả tòa nhà theo tầng: mỗi phòng bao nhiêu người, có tài sản hỏng không.
"""
from nghiep_vu import kiem_tra as v
from nghiep_vu.loi import LoiNghiepVu


def ten_ngan(ho_ten: str) -> str:
    """Tên ngắn để ghi lên giường: lấy 2 từ cuối (vd 'Nguyễn Văn An' -> 'Văn An')."""
    tu = ho_ten.split()
    return " ".join(tu[-2:]) if len(tu) > 2 else ho_ten


def _mo_ta_sinh_vien(he_thong, sv, hop_dong) -> dict:
    return {"mssv": sv.ma, "ho_ten": sv.ho_ten, "ten_ngan": ten_ngan(sv.ho_ten), "lop": sv.lop, "gioi_tinh": sv.gioi_tinh,
            "sdt": sv.sdt, "ma_hop_dong": hop_dong.ma, "het_han": v.sang_hien_thi(hop_dong.ngay_ket_thuc),
            "so_ngay_con": hop_dong.so_ngay_con(), "trang_thai_hop_dong": hop_dong.trang_thai_hd(),
            "so_vi_pham": he_thong.vi_pham.so_lan_gan_day(sv.ma)}


def mo_ta_phong(he_thong, ma_phong: str, mssv_xem_thu: str = None, an_danh: bool = False, mssv_cua_toi: str = "") -> dict:
    """Mô tả 1 phòng để vẽ mô phỏng.
    mssv_xem_thu: sinh viên muốn xem thử xếp vào (đánh dấu giường trống đầu tiên).
    an_danh=True (dành cho sinh viên xem): chỉ hiện tên của chính mình, bạn cùng phòng được ẩn để bảo vệ thông tin."""
    phong = he_thong.phong.bat_buoc(ma_phong)
    toa = he_thong.toa_nha.get(phong.ma_toa)
    hop_dong_o = sorted(he_thong.hop_dong.hieu_luc_trong_phong(ma_phong), key=lambda h: (h.ngay_bat_dau, h.ma))
    giuong = []
    for i in range(phong.suc_chua):
        sv_gan = None
        if i < len(hop_dong_o):
            sv = he_thong.sinh_vien.get(hop_dong_o[i].mssv)
            if sv is not None:
                sv_gan = _mo_ta_sinh_vien(he_thong, sv, hop_dong_o[i])
                if an_danh and sv.ma != mssv_cua_toi:
                    sv_gan.update({"mssv": "", "ho_ten": "Bạn cùng phòng", "ten_ngan": "Bạn cùng phòng", "lop": "", "sdt": "",
                                   "ma_hop_dong": "", "het_han": "", "so_ngay_con": 999, "trang_thai_hop_dong": "Hiệu lực",
                                   "so_vi_pham": 0})
        giuong.append({"so": i + 1, "sinh_vien": sv_gan, "xem_thu": None})
    xem_thu = None
    if mssv_xem_thu:
        sv = he_thong.sinh_vien.get(mssv_xem_thu)
        duoc, ly_do = he_thong.hop_dong.co_the_xep(mssv_xem_thu, ma_phong)
        xem_thu = {"mssv": mssv_xem_thu, "ho_ten": sv.ho_ten if sv else mssv_xem_thu, "duoc": duoc, "ly_do": ly_do}
        if duoc:
            trong = next((g for g in giuong if g["sinh_vien"] is None), None)
            if trong is not None:
                trong["xem_thu"] = {"ten_ngan": ten_ngan(sv.ho_ten) if sv else mssv_xem_thu}
    tai_san = [{"ma": x.ma, "ten": x.ten_tai_san, "so_luong": x.so_luong, "tinh_trang": x.tinh_trang}
               for x in he_thong.tai_san.cua_phong(ma_phong)]
    return {"ma": phong.ma, "loai": phong.loai_phong, "tang": phong.tang, "suc_chua": phong.suc_chua,
            "trang_thai": phong.trang_thai, "ma_toa": phong.ma_toa, "gioi_tinh_toa": toa.gioi_tinh if toa else "Nam",
            "so_nguoi": sum(1 for g in giuong if g["sinh_vien"]), "giuong": giuong, "tai_san": tai_san,
            "xem_thu": xem_thu, "so_tai_san_hong": sum(1 for t in tai_san if t["tinh_trang"] != "Tốt")}


def mo_ta_toa(he_thong, ma_toa: str) -> dict:
    """Mô tả 1 tòa nhà theo từng tầng (tầng cao nhất đứng đầu) để vẽ mặt cắt tòa nhà."""
    toa = he_thong.toa_nha.bat_buoc(ma_toa)
    cac_phong = sorted((p for p in he_thong.phong.all() if p.ma_toa == ma_toa), key=lambda p: p.ma)
    tang = {}
    for p in cac_phong:
        so_nguoi = he_thong.phong.so_nguoi_o(p.ma)
        hong = sum(1 for x in he_thong.tai_san.cua_phong(p.ma) if x.tinh_trang != "Tốt")
        tang.setdefault(p.tang, []).append({"ma": p.ma, "so_hieu": p.ma.split("-")[-1], "loai": p.loai_phong,
                                            "suc_chua": p.suc_chua, "so_nguoi": so_nguoi, "trang_thai": p.trang_thai,
                                            "hong": hong})
    cac_tang = [{"so": so, "phong": tang.get(so, [])} for so in range(toa.so_tang, 0, -1)]
    return {"ma": toa.ma, "ten": toa.ten_goi, "gioi_tinh": toa.gioi_tinh, "so_tang": toa.so_tang, "tang": cac_tang,
            "tong_suc_chua": sum(p["suc_chua"] for t in cac_tang for p in t["phong"] if p["trang_thai"] == "Hoạt động"),
            "tong_so_nguoi": sum(p["so_nguoi"] for t in cac_tang for p in t["phong"])}


def kiem_tra_xem_thu(he_thong, mssv: str, ma_phong: str) -> None:
    """Ném LoiNghiepVu kèm lý do nếu sinh viên không thể xếp vào phòng."""
    duoc, ly_do = he_thong.hop_dong.co_the_xep(mssv, ma_phong)
    if not duoc:
        raise LoiNghiepVu(ly_do)
