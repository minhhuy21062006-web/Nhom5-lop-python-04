"""
ve_so_do.py - Các hàm VẼ sơ đồ mô phỏng lên một "canvas" (đối tượng có create_rectangle/line/oval/text/polygon/arc).

Không import Tkinter nên có thể kiểm thử và xem trước bằng canvas giả. Mỗi hàm vẽ trả về danh sách "vùng bấm":
    {"x0", "y0", "x1", "y1", "loai": "giuong" | "tai_san" | "phong", "khoa": ...}
để widget biết người dùng đang bấm vào giường / tài sản / phòng nào.

  ve_phong(): mặt bằng một phòng nhìn từ trên xuống (giường, tên sinh viên, tủ, bàn, quạt, điều hòa, cửa, WC).
  ve_toa_nha(): mặt cắt tòa nhà theo từng tầng, mỗi phòng là một ô cửa sổ đổi màu theo số người ở.
"""
import math

import cau_hinh

FONT = cau_hinh.FONT_FAMILY
NAM = ("#d4e6fb", "#3b7bbf")          # (màu nền, màu viền) giường sinh viên nam
NU = ("#fbd8e7", "#c2417a")           # giường sinh viên nữ
XANH, XANH_DUONG, CAM, DO, XAM = "#2e9e5b", "#1f5c99", "#e08a1e", "#c0392b", "#7b8794"
MAU_TAI_SAN = {"Tốt": ("#e8edf2", "#7b8794"), "Hỏng": ("#fbdcd8", DO), "Đang sửa": ("#fdeccb", CAM)}
MAU_TRANG_THAI_PHONG = {"trong": "#d9f2dc", "con_cho": "#fff3c4", "day": "#f8d0d0", "bao_tri": "#e4e6ea"}


def _rong_chu(chu: str, co: int) -> int:
    """Ước lượng chiều rộng (pixel) của chuỗi để căn lề và cắt chữ cho vừa khung."""
    return int(len(chu) * co * 0.78)


def _cat_chu(chu: str, toi_da: int, co: int) -> str:
    if _rong_chu(chu, co) <= toi_da:
        return chu
    so_ky_tu = max(1, int(toi_da / (co * 0.78)) - 1)
    return chu[:so_ky_tu].rstrip() + "…"


def _tim_tai_san(mo_ta: dict, *tu_khoa):
    for t in mo_ta["tai_san"]:
        ten = t["ten"].lower()
        if any(k in ten for k in tu_khoa):
            return t
    return None


def trang_thai_o_phong(p: dict) -> str:
    """Phân loại ô phòng để tô màu: bao_tri / trong / con_cho / day."""
    if p["trang_thai"] != "Hoạt động":
        return "bao_tri"
    if p["so_nguoi"] == 0:
        return "trong"
    return "day" if p["so_nguoi"] >= p["suc_chua"] else "con_cho"


def _chu_thich(cv, x, y, muc: list):
    """Vẽ hàng chú thích: muc = [(nhãn, màu nền, màu viền, nét đứt[, "tron"])]."""
    for nhan, nen, vien, dut, *hinh in muc:
        if hinh and hinh[0] == "tron":
            cv.create_oval(x, y, x + 12, y + 12, fill=nen, outline=vien)
        else:
            cv.create_rectangle(x, y, x + 12, y + 12, fill=nen, outline=vien, width=1, **({"dash": (3, 2)} if dut else {}))
        cv.create_text(x + 16, y + 6, text=nhan, anchor="w", font=(FONT, 8), fill="#444444")
        x += 24 + _rong_chu(nhan, 8)


# =============================================================================== Mặt bằng một phòng
def ve_phong(cv, w: int, h: int, mo_ta: dict, giuong_chon: int = None) -> list:
    vung = []
    cv.create_rectangle(0, 0, w, h, fill="white", outline="")
    if w < 320 or h < 280:
        cv.create_text(w / 2, h / 2, text="Cửa sổ quá nhỏ để vẽ sơ đồ", fill=XAM)
        return vung
    m, dau, cuoi = 14, 36, 52
    x0, y0, x1, y1 = m, dau + 6, w - m, h - cuoi - 4
    rw, rh = x1 - x0, y1 - y0
    bao_tri = mo_ta["trang_thai"] != "Hoạt động"

    # --- tiêu đề
    cv.create_text(m, 18, text=f"Phòng {mo_ta['ma']} · {mo_ta['loai']} · Tầng {mo_ta['tang']}", anchor="w",
                   font=(FONT, 12, "bold"), fill=cau_hinh.MAU_CHINH)
    tong_quat = "BẢO TRÌ" if bao_tri else f"{mo_ta['so_nguoi']}/{mo_ta['suc_chua']} người"
    cv.create_text(w - m, 18, text=tong_quat, anchor="e", font=(FONT, 11, "bold"), fill=XAM if bao_tri else XANH_DUONG)

    # --- sàn nhà + tường
    cv.create_rectangle(x0, y0, x1, y1, fill="#e9e4da" if bao_tri else "#fbf7ee", outline="#5b4a3a", width=4)
    for yy in range(int(y0 + 24), int(y1 - 4), 22):
        cv.create_line(x0 + 4, yy, x1 - 4, yy, fill="#f0e8d8" if not bao_tri else "#dedacf")
    wx0, wx1 = x0 + rw * 0.32, x0 + rw * 0.68                       # cửa sổ trên tường phía trên
    cv.create_rectangle(wx0, y0 - 3, wx1, y0 + 7, fill="#bfe3f7", outline="#5b8fb0", width=2)
    cv.create_line((wx0 + wx1) / 2, y0 - 3, (wx0 + wx1) / 2, y0 + 7, fill="#5b8fb0", width=2)

    # --- điều hòa (góc trái trên) và quạt trần (giữa lối đi)
    dh = _tim_tai_san(mo_ta, "điều hòa")
    if dh:
        nen, vien = MAU_TAI_SAN[dh["tinh_trang"]]
        cv.create_rectangle(x0 + 10, y0 + 12, x0 + 82, y0 + 32, fill=nen, outline=vien, width=2)
        cv.create_text(x0 + 46, y0 + 22, text="AC !" if dh["tinh_trang"] != "Tốt" else "AC", font=(FONT, 9, "bold"), fill=vien)
        vung.append({"x0": x0 + 10, "y0": y0 + 12, "x1": x0 + 82, "y1": y0 + 32, "loai": "tai_san", "khoa": dh["ma"]})
    quat = _tim_tai_san(mo_ta, "quạt")
    if quat:
        nen, vien = MAU_TAI_SAN[quat["tinh_trang"]]
        cx, cy = x0 + rw / 2, y0 + 52
        cv.create_oval(cx - 18, cy - 5, cx + 18, cy + 5, fill=nen, outline=vien, width=2)
        cv.create_oval(cx - 5, cy - 18, cx + 5, cy + 18, fill=nen, outline=vien, width=2)
        cv.create_oval(cx - 6, cy - 6, cx + 6, cy + 6, fill=vien, outline=vien)
        vung.append({"x0": cx - 18, "y0": cy - 18, "x1": cx + 18, "y1": cy + 18, "loai": "tai_san", "khoa": quat["ma"]})

    # --- cửa ra vào (dưới phải) và nhà vệ sinh (dưới trái)
    cd = 46
    hx = x1 - cd - 16
    cv.create_line(hx, y1, hx + cd, y1, fill="#fbf7ee", width=7)
    cv.create_line(hx, y1, hx, y1 - cd, fill="#8a5a3c", width=3)
    cv.create_arc(hx - cd, y1 - cd, hx + cd, y1 + cd, start=0, extent=90, style="arc", outline="#b89b86", width=1)
    cv.create_text(hx + cd / 2, y1 + 12, text="Cửa", font=(FONT, 8), fill=XAM)
    wcw, wch = max(60, rw * 0.2), max(46, rh * 0.24)
    cv.create_rectangle(x0 + 4, y1 - wch, x0 + 4 + wcw, y1 - 4, fill="#e7eef3", outline="#8aa0b0", width=2)
    cv.create_oval(x0 + 4 + wcw / 2 - 11, y1 - wch + 10, x0 + 4 + wcw / 2 + 11, y1 - wch + 30, fill="white", outline="#8aa0b0")
    cv.create_text(x0 + 4 + wcw / 2, y1 - 16, text="WC", font=(FONT, 9, "bold"), fill="#5f7384")

    # --- giường: 2 cột trái/phải, đầu giường sát tường
    so_giuong = len(mo_ta["giuong"])
    so_hang = max(1, math.ceil(so_giuong / 2))
    vung_giuong_tren, vung_giuong_duoi = y0 + 44, y1 - max(84, rh * 0.30) - 8
    gh = max(30, min(80, (vung_giuong_duoi - vung_giuong_tren) / so_hang - 8))
    gw = max(110, min(170, rw * 0.5 - 30))
    co_ten = 9 if gh >= 46 else 8
    mau_gt = NAM if mo_ta["gioi_tinh_toa"] == "Nam" else NU
    for i, g in enumerate(mo_ta["giuong"]):
        cot, hang = i % 2, i // 2
        gx = x0 + 16 if cot == 0 else x1 - 16 - gw
        gy = vung_giuong_tren + hang * (gh + 8)
        sv, xem = g["sinh_vien"], g["xem_thu"]
        if sv:
            nen, vien, dut, rong = mau_gt[0], mau_gt[1], None, 2
        elif xem:
            nen, vien, dut, rong = "#e3efff", XANH_DUONG, (5, 3), 3
        else:
            nen, vien, dut, rong = "white", XANH, (5, 3), 2
        if giuong_chon == g["so"]:
            vien, rong = CAM, 4
        tuy_chon = {"dash": dut} if dut else {}
        cv.create_rectangle(gx, gy, gx + gw, gy + gh, fill=nen, outline=vien, width=rong, **tuy_chon)
        pw = min(28, gw * 0.2)                                   # gối ở phía sát tường
        gx_goi = gx + 5 if cot == 0 else gx + gw - 5 - pw
        cv.create_rectangle(gx_goi, gy + 5, gx_goi + pw, gy + gh - 5, fill="white", outline=vien, width=1)
        vung_chu_x0 = gx + pw + 12 if cot == 0 else gx + 8
        vung_chu_x1 = gx + gw - 8 if cot == 0 else gx + gw - pw - 12
        tam_x, rong_chu = (vung_chu_x0 + vung_chu_x1) / 2, vung_chu_x1 - vung_chu_x0
        cv.create_text(vung_chu_x0, gy + 4, text=f"G{g['so']}", anchor="nw", font=(FONT, 8, "bold"), fill=vien)
        if sv:
            cv.create_text(tam_x, gy + gh / 2 - (5 if gh >= 56 else 0), text=_cat_chu(sv["ten_ngan"], rong_chu, co_ten),
                           font=(FONT, co_ten, "bold"), fill="#1f2d3d")
            if gh >= 56 and sv["mssv"]:
                cv.create_text(tam_x, gy + gh / 2 + 9, text=_cat_chu(sv["mssv"], rong_chu, 8), font=(FONT, 8), fill="#51606f")
            if sv["trang_thai_hop_dong"] in ("Sắp hết hạn", "Quá hạn"):        # chấm cảnh báo hợp đồng
                mau = DO if sv["trang_thai_hop_dong"] == "Quá hạn" else CAM
                cv.create_oval(vung_chu_x1 - 10, gy + 4, vung_chu_x1, gy + 14, fill=mau, outline="white")
            if sv["so_vi_pham"] >= cau_hinh.SO_VI_PHAM_CANH_BAO:
                cv.create_text(vung_chu_x1 - 14, gy + 9, text="VP", anchor="e", font=(FONT, 7, "bold"), fill=DO)
        elif xem:
            cv.create_text(tam_x, gy + gh / 2, text="Dự kiến:\n" + _cat_chu(xem["ten_ngan"], rong_chu, co_ten), font=(FONT, co_ten, "bold"),
                           fill=XANH_DUONG, justify="center")
        else:
            cv.create_text(tam_x, gy + gh / 2, text="Trống", font=(FONT, co_ten, "bold"), fill=XANH)
        vung.append({"x0": gx, "y0": gy, "x1": gx + gw, "y1": gy + gh, "loai": "giuong", "khoa": g["so"]})

    # --- đồ đạc: tủ, bàn học, tủ lạnh... (mỗi đơn vị một khối nhỏ)
    f_x0, f_x1 = x0 + wcw + 18, x1 - cd - 44
    f_y = vung_giuong_duoi + 14
    cv.create_text(f_x0, f_y - 2, text="Đồ đạc trong phòng", anchor="sw", font=(FONT, 8, "bold"), fill=XAM)
    do_dac = [t for t in mo_ta["tai_san"] if not any(k in t["ten"].lower() for k in ("giường", "điều hòa", "quạt"))]
    if not do_dac:
        cv.create_text(f_x0, f_y + 20, text="(Chưa ghi nhận đồ đạc)", anchor="w", font=(FONT, 8), fill=XAM)
    x_cur, y_cur = f_x0, f_y + 2
    for t in do_dac:
        nen, vien = MAU_TAI_SAN[t["tinh_trang"]]
        ten = t["ten"].lower()
        dw, dh_ = (22, 34) if "tủ đồ" in ten else (40, 24) if "bàn" in ten else (26, 36) if "tủ lạnh" in ten else (28, 28)
        so_don_vi = min(t["so_luong"], 6)
        rong_nhom = so_don_vi * (dw + 4) + 6
        if x_cur + rong_nhom > f_x1 and x_cur > f_x0:
            x_cur, y_cur = f_x0, y_cur + 54
        for k in range(so_don_vi):
            ux = x_cur + k * (dw + 4)
            cv.create_rectangle(ux, y_cur, ux + dw, y_cur + dh_, fill=nen, outline=vien, width=2)
            if "tủ đồ" in ten:
                cv.create_line(ux + dw / 2, y_cur + 4, ux + dw / 2, y_cur + dh_ - 4, fill=vien)
            elif "bàn" in ten:
                cv.create_oval(ux + dw / 2 - 5, y_cur + dh_ + 2, ux + dw / 2 + 5, y_cur + dh_ + 10, fill=nen, outline=vien)
            elif "tủ lạnh" in ten:
                cv.create_line(ux + 3, y_cur + 12, ux + dw - 3, y_cur + 12, fill=vien)
            else:
                cv.create_text(ux + dw / 2, y_cur + dh_ / 2, text=t["ten"][:1].upper(), font=(FONT, 9, "bold"), fill=vien)
        if t["tinh_trang"] != "Tốt":
            cv.create_text(x_cur + 4, y_cur - 2, text="!", anchor="sw", font=(FONT, 11, "bold"), fill=vien)
        nhan = _cat_chu(f"{t['ten']} ×{t['so_luong']}", max(rong_nhom, 96), 8)
        cv.create_text(x_cur, y_cur + dh_ + 14, text=nhan, anchor="w", font=(FONT, 8), fill="#444444")
        vung.append({"x0": x_cur, "y0": y_cur, "x1": x_cur + rong_nhom, "y1": y_cur + dh_ + 10, "loai": "tai_san", "khoa": t["ma"]})
        x_cur += max(rong_nhom, _rong_chu(nhan, 8) + 6) + 12

    if bao_tri:
        cv.create_text((x0 + x1) / 2, (y0 + y1) / 2, text="ĐANG BẢO TRÌ", font=(FONT, 26, "bold"), fill="#c9c4b8")
    _chu_thich(cv, m, h - 42, [("Có người", mau_gt[0], mau_gt[1], False), ("Trống", "white", XANH, True),
                               ("Dự kiến (xem thử)", "#e3efff", XANH_DUONG, True), ("HĐ sắp hết hạn", CAM, "white", False, "tron"),
                               ("VP = nhiều vi phạm", "white", DO, False)])
    _chu_thich(cv, m, h - 22, [("Tài sản tốt", *MAU_TAI_SAN["Tốt"], False), ("Hỏng", *MAU_TAI_SAN["Hỏng"], False),
                               ("Đang sửa", *MAU_TAI_SAN["Đang sửa"], False)])
    return vung


# =============================================================================== Mặt cắt tòa nhà
def ve_toa_nha(cv, w: int, h: int, mo_ta: dict, phong_chon: str = None) -> list:
    vung = []
    cv.create_rectangle(0, 0, w, h, fill="#e8f3fb", outline="")
    if w < 360 or h < 300:
        cv.create_text(w / 2, h / 2, text="Cửa sổ quá nhỏ để vẽ sơ đồ", fill=XAM)
        return vung
    cv.create_oval(w - 84, 26, w - 36, 74, fill="#ffd966", outline="#f0b429", width=2)            # mặt trời
    for dx, dy, r in ((90, 54, 16), (112, 46, 20), (136, 56, 15)):
        cv.create_oval(dx - r, dy - r * 0.6, dx + r, dy + r * 0.6, fill="white", outline="")
    cv.create_text(w / 2, 16, anchor="center", font=(FONT, 12, "bold"), fill=cau_hinh.MAU_CHINH,
                   text=f"{mo_ta['ten']} · {mo_ta['tong_so_nguoi']}/{mo_ta['tong_suc_chua']} chỗ đang ở")
    bx0, bx1 = 76, w - 76
    mai_y, mai_h = 44, 30
    so_tang = max(1, mo_ta["so_tang"])
    cao_tang = min(120, (h - 70 - (mai_y + mai_h)) / so_tang)
    than_tren = mai_y + mai_h
    than_duoi = than_tren + cao_tang * so_tang
    cv.create_rectangle(0, than_duoi, w, h, fill="#d4ebcf", outline="")
    cv.create_line(0, than_duoi, w, than_duoi, fill="#9cc79a", width=2)
    cv.create_polygon(bx0 - 16, mai_y + mai_h, bx0 + 22, mai_y, bx1 - 22, mai_y, bx1 + 16, mai_y + mai_h,
                      fill="#8b5a43", outline="#5b3a2b", width=2)
    cv.create_text(w / 2, mai_y + mai_h / 2, text=f"TÒA {mo_ta['ma']} · DÀNH CHO {mo_ta['gioi_tinh'].upper()}",
                   font=(FONT, 10, "bold"), fill="white")
    for i, tang in enumerate(mo_ta["tang"]):
        yt = than_tren + i * cao_tang
        cv.create_rectangle(bx0, yt, bx1, yt + cao_tang, fill="#f3ead8", outline="#8a7b66", width=2)
        cv.create_text(bx0 - 8, yt + cao_tang / 2, text=f"Tầng {tang['so']}", anchor="e", font=(FONT, 9, "bold"), fill="#4a4a4a")
        cac_phong = tang["phong"]
        if not cac_phong:
            cv.create_text(w / 2, yt + cao_tang / 2, text="(chưa có phòng)", font=(FONT, 9), fill=XAM)
            continue
        khoang = 10
        rong_phong = max(46, min(122, (bx1 - bx0 - khoang * (len(cac_phong) + 1)) / len(cac_phong)))
        tong = len(cac_phong) * rong_phong + (len(cac_phong) - 1) * khoang
        px = bx0 + (bx1 - bx0 - tong) / 2
        cao_p = cao_tang - 16
        for p in cac_phong:
            nen = MAU_TRANG_THAI_PHONG[trang_thai_o_phong(p)]
            chon = p["ma"] == phong_chon
            cv.create_rectangle(px, yt + 8, px + rong_phong, yt + 8 + cao_p, fill=nen, outline=XANH_DUONG if chon else "#6b5b45",
                                width=4 if chon else 2)
            cv.create_line(px + rong_phong / 2, yt + 8, px + rong_phong / 2, yt + 8 + cao_p * 0.35, fill="#6b5b45")     # khung cửa sổ
            cv.create_text(px + rong_phong / 2, yt + 8 + cao_p * 0.22, text=p["so_hieu"], font=(FONT, 10, "bold"), fill="#2b2b2b")
            nhan = "Bảo trì" if p["trang_thai"] != "Hoạt động" else f"{p['so_nguoi']}/{p['suc_chua']}"
            cv.create_text(px + rong_phong / 2, yt + 8 + cao_p * 0.52, text=nhan, font=(FONT, 9), fill="#333333")
            if p["trang_thai"] == "Hoạt động" and cao_p >= 54:
                so_cham = min(p["suc_chua"], 8)
                bd = px + (rong_phong - so_cham * 11) / 2 + 5
                for k in range(so_cham):                               # mỗi chấm = một chỗ: đặc = có người
                    cx = bd + k * 11
                    co_nguoi = k < p["so_nguoi"]
                    cv.create_oval(cx - 4, yt + 8 + cao_p * 0.78, cx + 4, yt + 8 + cao_p * 0.78 + 8,
                                   fill=XANH_DUONG if co_nguoi else "white", outline=XANH_DUONG)
            if p["hong"]:
                cv.create_oval(px + rong_phong - 17, yt + 10, px + rong_phong - 3, yt + 24, fill=DO, outline="white")
                cv.create_text(px + rong_phong - 10, yt + 17, text="!", font=(FONT, 9, "bold"), fill="white")
            vung.append({"x0": px, "y0": yt + 8, "x1": px + rong_phong, "y1": yt + 8 + cao_p, "loai": "phong", "khoa": p["ma"]})
            px += rong_phong + khoang
    cv.create_rectangle(w / 2 - 32, than_duoi, w / 2 + 32, than_duoi + 14, fill="#6b4f3a", outline="#4a3626")
    cv.create_text(w / 2, than_duoi + 7, text="Sảnh chính", font=(FONT, 8, "bold"), fill="white")
    for tx in (30, w - 30):                                                         # cây xanh trước tòa nhà
        cv.create_rectangle(tx - 3, than_duoi + 14, tx + 3, than_duoi + 38, fill="#7a5230", outline="")
        cv.create_oval(tx - 18, than_duoi - 6, tx + 18, than_duoi + 30, fill="#5fae5b", outline="#3d8a3a")
    _chu_thich(cv, 14, h - 24, [("Trống", MAU_TRANG_THAI_PHONG["trong"], "#6b5b45", False),
                                ("Còn chỗ", MAU_TRANG_THAI_PHONG["con_cho"], "#6b5b45", False),
                                ("Đầy", MAU_TRANG_THAI_PHONG["day"], "#6b5b45", False),
                                ("Bảo trì", MAU_TRANG_THAI_PHONG["bao_tri"], "#6b5b45", False)])
    cv.create_oval(w - 190, h - 24, w - 176, h - 10, fill=DO, outline="white")
    cv.create_text(w - 183, h - 17, text="!", font=(FONT, 8, "bold"), fill="white")
    cv.create_text(w - 170, h - 17, text="Có tài sản cần sửa  ·  ● = có người", anchor="w", font=(FONT, 8), fill="#444444")
    return vung


def tim_vung(vung: list, x: float, y: float):
    """Tìm vùng bấm chứa điểm (x, y); ưu tiên vùng vẽ sau (nằm trên)."""
    for v in reversed(vung):
        if v["x0"] <= x <= v["x1"] and v["y0"] <= y <= v["y1"]:
            return v
    return None
