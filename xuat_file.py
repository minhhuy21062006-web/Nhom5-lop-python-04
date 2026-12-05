"""xuat_file.py - Xuất báo cáo / hóa đơn ra file văn bản, CSV, JSON."""
import csv
import json
import os
from datetime import datetime

from nghiep_vu import thong_ke as stats
from nghiep_vu import kiem_tra as v
from nghiep_vu.loi import LoiLuuTru


def _dam_bao_thu_muc(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def xuat_csv(path: str, headers: list, cac_dong: list) -> str:
    try:
        _dam_bao_thu_muc(path)
        with open(path, "w", encoding="utf-8-sig", newline="") as f:     # utf-8-sig để Excel đọc đúng tiếng Việt
            w = csv.writer(f)
            w.writerow(headers)
            w.writerows(cac_dong)
    except OSError as exc:
        raise LoiLuuTru(f"Không ghi được file {path}: {exc}") from exc
    return path


def xuat_json(path: str, obj) -> str:
    try:
        _dam_bao_thu_muc(path)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
    except (OSError, TypeError) as exc:
        raise LoiLuuTru(f"Không ghi được file {path}: {exc}") from exc
    return path


def xuat_van_ban(path: str, text: str) -> str:
    try:
        _dam_bao_thu_muc(path)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    except OSError as exc:
        raise LoiLuuTru(f"Không ghi được file {path}: {exc}") from exc
    return path


def noi_dung_hoa_don(he_thong, hoa_don_dang_xet) -> str:
    phong_dang_xet = he_thong.phong.get(hoa_don_dang_xet.ma_phong)
    cac_ten = ", ".join(s.ho_ten for s in he_thong.phong.ds_nguoi_o(hoa_don_dang_xet.ma_phong)) or "(không có)"
    line = "=" * 52
    return "\n".join([
        line, "         HÓA ĐƠN PHÍ KÝ TÚC XÁ".center(52), line,
        f"Mã hóa đơn : {hoa_don_dang_xet.ma}",
        f"Phòng      : {hoa_don_dang_xet.ma_phong} ({phong_dang_xet.loai_phong if phong_dang_xet else '?'})",
        f"Tháng      : {v.nhan_thang(hoa_don_dang_xet.thang)}",
        f"Người ở    : {hoa_don_dang_xet.so_nguoi} - {cac_ten}", "-" * 52,
        f"Phí ở      : {hoa_don_dang_xet.so_nguoi} x {phong_dang_xet.phi_moi_cho() if phong_dang_xet else 0:,} = {hoa_don_dang_xet.tien_phong:,} đ",
        f"Điện       : {hoa_don_dang_xet.dien_cu} -> {hoa_don_dang_xet.dien_moi} ({hoa_don_dang_xet.dien_moi - hoa_don_dang_xet.dien_cu} kWh) = {hoa_don_dang_xet.tien_dien:,} đ",
        f"Nước       : {hoa_don_dang_xet.nuoc_cu} -> {hoa_don_dang_xet.nuoc_moi} ({hoa_don_dang_xet.nuoc_moi - hoa_don_dang_xet.nuoc_cu} m3) = {hoa_don_dang_xet.tien_nuoc:,} đ",
        "-" * 52,
        f"TỔNG CỘNG  : {hoa_don_dang_xet.tong:,} đ",
        f"Đã thanh toán: {hoa_don_dang_xet.da_tra:,} đ",
        f"Còn nợ     : {hoa_don_dang_xet.con_no:,} đ  [{hoa_don_dang_xet.trang_thai}]",
        f"Mỗi người  : {hoa_don_dang_xet.moi_nguoi_dong:,} đ", line,
        f"In lúc {datetime.now().strftime('%d/%m/%Y %H:%M')}",
    ])


def xuat_hoa_don(he_thong, hoa_don_dang_xet, path: str) -> str:
    return xuat_van_ban(path, noi_dung_hoa_don(he_thong, hoa_don_dang_xet))


def noi_dung_bao_cao(he_thong) -> str:
    o = stats.tong_quan(he_thong)
    lines = [f"BÁO CÁO TỔNG HỢP KÝ TÚC XÁ - {datetime.now().strftime('%d/%m/%Y %H:%M')}", "=" * 60,
             f"Số tòa: {o['toa_nha']} | Số phòng: {o['phong']} | Sinh viên: {o['sinh_vien']}",
             f"Tổng chỗ: {o['suc_chua']} | Đang ở: {o['occupied']} | Trống: {o['free']} | Lấp đầy: {o['rate']:.1f}%",
             f"Hợp đồng hiệu lực: {o['active_contracts']} | Tổng công nợ: {o['con_no']:,} đ", "",
             "--- Theo tòa nhà ---"]
    for r in stats.cong_suat_theo_toa(he_thong):
        lines.append(f"{r['building']:<4}{r['ten_goi']:<22}{r['occupied']}/{r['suc_chua']} chỗ ({r['rate']:.0f}%)")
    lines += ["", "--- Doanh thu theo tháng ---"]
    for r in stats.doanh_thu_theo_thang(he_thong):
        lines.append(f"{v.nhan_thang(r['thang'])}: phải thu {r['billed']:,} | đã thu {r['da_tra']:,} | nợ {r['con_no']:,}")
    lines += ["", "--- Công nợ theo phòng ---"]
    lines += [f"{r['room']}: {r['con_no']:,} đ" for r in stats.dong_cong_no(he_thong)] or ["(không có)"]
    lines += ["", "--- Vi phạm theo loại ---"]
    lines += [f"{k}: {n}" for k, n in stats.vi_pham_theo_loai(he_thong).items()]
    lines += ["", "--- Tài sản trong phòng ---"]
    lines += [f"{k}: {n}" for k, n in stats.tai_san_theo_tinh_trang(he_thong).items()]
    lines.append(f"Tổng giá trị tài sản: {he_thong.tai_san.tong_gia_tri():,} đ")
    return "\n".join(lines)


# ---------------------------------------------------------------- Hóa đơn PDF (dùng thư viện reportlab)
_PHONG_CHU = [
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
]


def _tim_phong_chu():
    """Tìm cặp phông (thường, đậm) hỗ trợ tiếng Việt có sẵn trên máy."""
    ung_vien = list(_PHONG_CHU)
    try:
        import matplotlib
        thu_muc = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
        ung_vien.append((os.path.join(thu_muc, "DejaVuSans.ttf"), os.path.join(thu_muc, "DejaVuSans-Bold.ttf")))
    except ImportError:
        pass
    for thuong, dam in ung_vien:
        if os.path.exists(thuong) and os.path.exists(dam):
            return thuong, dam
    return None


def xuat_hoa_don_pdf(he_thong, hd, duong_dan: str) -> str:
    """Xuất hóa đơn ra file PDF (cần thư viện reportlab; Anaconda/Spyder thường đã có sẵn)."""
    try:
        from xml.sax.saxutils import escape
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as exc:
        raise LoiLuuTru("Xuất PDF cần thư viện reportlab. Cài bằng lệnh: pip install reportlab "
                        "(bạn vẫn có thể xuất hóa đơn dạng .txt).") from exc
    phong_chu = _tim_phong_chu()
    if phong_chu is None:
        raise LoiLuuTru("Không tìm thấy phông chữ hỗ trợ tiếng Việt (Arial hoặc DejaVu) để tạo PDF.")
    pdfmetrics.registerFont(TTFont("KTX", phong_chu[0]))
    pdfmetrics.registerFont(TTFont("KTX-Dam", phong_chu[1]))
    pdfmetrics.registerFontFamily("KTX", normal="KTX", bold="KTX-Dam", italic="KTX", boldItalic="KTX-Dam")

    phong = he_thong.phong.get(hd.ma_phong)
    ten_nguoi_o = ", ".join(s.ho_ten for s in he_thong.phong.ds_nguoi_o(hd.ma_phong)) or "(không có)"

    def kieu(ten, co, dam=False, **kw):
        return ParagraphStyle(ten, fontName="KTX-Dam" if dam else "KTX", fontSize=co, leading=co * 1.4, **kw)

    ch = kieu("tieu_de", 17, True, alignment=1, textColor=colors.HexColor("#1F3864"), spaceAfter=4)
    ph = kieu("phu", 10, alignment=1, textColor=colors.HexColor("#555555"), spaceAfter=12)
    th = kieu("thuong", 10.5)
    cau_chuyen = [Paragraph("HÓA ĐƠN PHÍ KÝ TÚC XÁ", ch),
                  Paragraph(f"Tháng {escape(v.nhan_thang(hd.thang))}", ph)]
    thong_tin = [["Mã hóa đơn:", hd.ma, "Phòng:", f"{hd.ma_phong} ({phong.loai_phong if phong else '?'})"],
                 ["Số người ở:", str(hd.so_nguoi), "Trạng thái:", hd.trang_thai]]
    bang_tt = Table([[Paragraph(escape(c), th) for c in dong] for dong in thong_tin], colWidths=[28 * mm, 52 * mm, 28 * mm, 62 * mm])
    bang_tt.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    cau_chuyen += [bang_tt, Paragraph(f"Người ở: {escape(ten_nguoi_o)}", th), Spacer(1, 10)]

    phi, gd, gn = (phong.phi_moi_cho(), phong.gia_dien(), phong.gia_nuoc()) if phong else (0, 0, 0)
    dong = [["Khoản mục", "Chi tiết", "Thành tiền (đ)"],
            ["Phí ở", f"{hd.so_nguoi} người × {phi:,} đ", f"{hd.tien_phong:,}"],
            ["Tiền điện", f"{hd.dien_cu} → {hd.dien_moi} ({hd.dien_moi - hd.dien_cu} kWh) × {gd:,} đ", f"{hd.tien_dien:,}"],
            ["Tiền nước", f"{hd.nuoc_cu} → {hd.nuoc_moi} ({hd.nuoc_moi - hd.nuoc_cu} m3) × {gn:,} đ", f"{hd.tien_nuoc:,}"],
            ["TỔNG CỘNG", "", f"{hd.tong:,}"]]
    bang = Table(dong, colWidths=[35 * mm, 100 * mm, 35 * mm])
    bang.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "KTX"), ("FONTSIZE", (0, 0), (-1, -1), 10.5),
        ("FONTNAME", (0, 0), (-1, 0), "KTX-Dam"), ("FONTNAME", (0, -1), (-1, -1), "KTX-Dam"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F2")),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#F3F6FA")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    cau_chuyen += [bang, Spacer(1, 10),
                   Paragraph(f"Đã thanh toán: <b>{hd.da_tra:,} đ</b> &nbsp;&nbsp;|&nbsp;&nbsp; Còn nợ: <b>{hd.con_no:,} đ</b>", th),
                   Paragraph(f"Mỗi người đóng: <b>{hd.moi_nguoi_dong:,} đ</b>", th), Spacer(1, 14),
                   Paragraph(f"In lúc {datetime.now().strftime('%d/%m/%Y %H:%M')}", kieu("chan", 9, textColor=colors.HexColor("#777777")))]
    try:
        _dam_bao_thu_muc(duong_dan)
        SimpleDocTemplate(duong_dan, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm,
                          bottomMargin=20 * mm, title=f"Hóa đơn {hd.ma}").build(cau_chuyen)
    except OSError as exc:
        raise LoiLuuTru(f"Không ghi được file {duong_dan}: {exc}") from exc
    return duong_dan


def xuat_hoa_don_tu_dong(he_thong, hd, duong_dan: str) -> str:
    """Xuất .pdf nếu đường dẫn kết thúc bằng .pdf, ngược lại xuất .txt."""
    if duong_dan.lower().endswith(".pdf"):
        return xuat_hoa_don_pdf(he_thong, hd, duong_dan)
    return xuat_hoa_don(he_thong, hd, duong_dan)


def xuat_bao_cao(he_thong, path: str) -> str:
    return xuat_van_ban(path, noi_dung_bao_cao(he_thong))
