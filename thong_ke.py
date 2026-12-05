"""thong_ke.py - Thống kê: phòng trống, công nợ, doanh thu, vi phạm, cảnh báo."""
from collections import Counter
from datetime import date

import cau_hinh


def cong_suat_theo_toa(he_thong) -> list[dict]:
    cac_dong = []
    for b in sorted(he_thong.toa_nha.all(), key=lambda x: x.ma):
        phong = [r for r in he_thong.phong.all() if r.ma_toa == b.ma and r.trang_thai == "Hoạt động"]
        cap = sum(r.suc_chua for r in phong)
        used = sum(he_thong.phong.so_nguoi_o(r.ma) for r in phong)
        cac_dong.append({"building": b.ma, "ten_goi": b.ten_goi, "phong": len(phong), "suc_chua": cap,
                     "occupied": used, "free": cap - used, "rate": (used / cap * 100) if cap else 0.0})
    return cac_dong


def phong_trong(he_thong) -> list[dict]:
    cac_dong = []
    for r in he_thong.phong.all():
        if r.trang_thai != "Hoạt động":
            continue
        free = he_thong.phong.cho_trong(r)
        if free > 0:
            cac_dong.append({"room": r.ma, "type": r.loai_phong, "suc_chua": r.suc_chua, "free": free})
    return sorted(cac_dong, key=lambda x: x["room"])


def dong_cong_no(he_thong) -> list[dict]:
    cac_dong = []
    for ma_phong, so_tien in sorted(he_thong.hoa_don.cong_no_theo_phong().items()):
        n = len(he_thong.phong.ds_nguoi_o(ma_phong))
        cac_dong.append({"room": ma_phong, "con_no": so_tien, "so_nguoi": n})
    return cac_dong


def doanh_thu_theo_thang(he_thong) -> list[dict]:
    """Tổng phải thu / đã thu / còn nợ theo tháng."""
    du_lieu: dict = {}
    for b in he_thong.hoa_don.all():
        d = du_lieu.setdefault(b.thang, {"billed": 0, "da_tra": 0})
        d["billed"] += b.tong
        d["da_tra"] += b.da_tra
    return [{"thang": m, "billed": d["billed"], "da_tra": d["da_tra"], "con_no": d["billed"] - d["da_tra"]}
            for m, d in sorted(du_lieu.items())]


def vi_pham_theo_loai(he_thong) -> dict:
    counter = Counter(x.loai_vi_pham for x in he_thong.vi_pham.all())
    return {cat: counter.get(cat, 0) for cat in cau_hinh.CAC_LOAI_VI_PHAM}


def tong_quan(he_thong) -> dict:
    occ = cong_suat_theo_toa(he_thong)
    cap = sum(r["suc_chua"] for r in occ)
    used = sum(r["occupied"] for r in occ)
    return {
        "toa_nha": he_thong.toa_nha.count(), "phong": he_thong.phong.count(),
        "sinh_vien": he_thong.sinh_vien.count(), "suc_chua": cap, "occupied": used, "free": cap - used,
        "rate": (used / cap * 100) if cap else 0.0, "con_no": he_thong.hoa_don.tong_cong_no(),
        "active_contracts": sum(1 for c in he_thong.hop_dong.all() if c.dang_hieu_luc),
    }


def canh_bao(he_thong, hom_nay: date = None) -> list[tuple[str, str]]:
    """Danh sách cảnh báo (mức độ, nội dung): mức 'danger' / 'warn'."""
    hom_nay = hom_nay or date.today()
    out = []
    for c in he_thong.hop_dong.sap_het_han(hom_nay=hom_nay):
        left = c.so_ngay_con(hom_nay)
        s = he_thong.sinh_vien.get(c.mssv)
        who = f"{s.ho_ten} ({c.mssv})" if s else c.mssv
        if left < 0:
            out.append(("danger", f"Hợp đồng {c.ma} của {who} đã quá hạn {-left} ngày."))
        else:
            out.append(("warn", f"Hợp đồng {c.ma} của {who} còn {left} ngày hết hạn."))
    for r in dong_cong_no(he_thong):
        out.append(("danger", f"Phòng {r['room']} còn nợ {r['con_no']:,} đ."))
    for sid, n in he_thong.vi_pham.sv_bi_canh_bao(hom_nay):
        s = he_thong.sinh_vien.get(sid)
        out.append(("warn", f"{s.ho_ten if s else sid} có {n} vi phạm trong {cau_hinh.SO_NGAY_XET_VI_PHAM} ngày gần đây."))
    for r in he_thong.phong.all():
        if r.trang_thai == "Bảo trì":
            out.append(("warn", f"Phòng {r.ma} đang bảo trì."))
    for ma_phong in sorted({x.ma_phong for x in he_thong.tai_san.chua_tot()}):
        ds = [x for x in he_thong.tai_san.cua_phong(ma_phong) if x.tinh_trang != "Tốt"]
        muc = "danger" if any(x.tinh_trang == "Hỏng" for x in ds) else "warn"
        chi_tiet = ", ".join(f"{x.ten_tai_san} ({x.tinh_trang.lower()})" for x in ds[:3])
        out.append((muc, f"Phòng {ma_phong} có {len(ds)} tài sản cần sửa: {chi_tiet}."))
    return out


def tai_san_theo_tinh_trang(he_thong) -> dict:
    return he_thong.tai_san.theo_tinh_trang()


def tong_ket_hoa_don(he_thong, thang: str = None) -> dict:
    """Tổng kết hóa đơn của một tháng (dạng 'YYYY-MM') hoặc của tất cả các tháng nếu thang=None."""
    ds = [b for b in he_thong.hoa_don.all() if thang is None or b.thang == thang]
    chua = [b for b in ds if b.trang_thai != "Đã thanh toán"]
    return {
        "so_hoa_don": len(ds),
        "da_dong": sum(1 for b in ds if b.trang_thai == "Đã thanh toán"),
        "mot_phan": sum(1 for b in ds if b.trang_thai == "Thanh toán 1 phần"),
        "chua_dong": sum(1 for b in ds if b.trang_thai == "Chưa thanh toán"),
        "phai_thu": sum(b.tong for b in ds),
        "da_thu": sum(b.da_tra for b in ds),
        "con_no": sum(b.con_no for b in ds),
        "phong_con_no": sorted({b.ma_phong for b in chua}),
    }


def sv_chua_dong(he_thong, thang: str = None) -> list:
    """Danh sách từng sinh viên thuộc các phòng còn nợ tiền (theo tháng), kèm phần phải đóng của mỗi người."""
    ket_qua = []
    for b in sorted(he_thong.hoa_don.all(), key=lambda x: (x.thang, x.ma_phong)):
        if b.con_no <= 0 or (thang is not None and b.thang != thang):
            continue
        nguoi_o = he_thong.phong.ds_nguoi_o(b.ma_phong)
        for sv in nguoi_o or [None]:
            ket_qua.append({"ma_hoa_don": b.ma, "ma_phong": b.ma_phong, "thang": b.thang,
                            "mssv": sv.ma if sv else "", "ho_ten": sv.ho_ten if sv else "(phòng đã trống)",
                            "phan_moi_nguoi": b.moi_nguoi_dong, "con_no_phong": b.con_no, "trang_thai": b.trang_thai})
    return ket_qua
