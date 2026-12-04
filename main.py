"""
main.py - Điểm khởi chạy ứng dụng Quản lý Ký túc xá.

Chạy trong Spyder: mở file này rồi bấm F5 (Run file).
Dùng:  python main.py                  chạy giao diện
       python main.py --reset-sample   sinh lại dữ liệu mẫu (có sao lưu) rồi chạy
       python main.py --version | --info
"""
import sys

import cau_hinh
from nghiep_vu import tien_ich_sys


def main(argv=None) -> int:
    tien_ich_sys.kiem_tra_python()
    args = tien_ich_sys.doc_tham_so(argv)
    if args.version:
        print(f"{cau_hinh.TEN_UNG_DUNG} {cau_hinh.PHIEN_BAN}")
        return tien_ich_sys.MA_THOAT_OK
    if args.info:
        print(tien_ich_sys.thong_tin_he_thong())
        return tien_ich_sys.MA_THOAT_OK
    if args.data_dir:
        cau_hinh.THU_MUC_DU_LIEU = args.data_dir

    from nghiep_vu.loi import LoiLuuTru
    from nghiep_vu.he_thong import HeThongKTX
    try:
        he_thong = HeThongKTX(cau_hinh.THU_MUC_DU_LIEU)
        if args.reset_sample:
            from nghiep_vu import du_lieu_mau
            print("Đã sinh dữ liệu mẫu:", du_lieu_mau.sinh_du_lieu(he_thong, seed=args.seed))
    except LoiLuuTru as exc:
        print(f"Lỗi dữ liệu: {exc}", file=sys.stderr)
        return tien_ich_sys.MA_THOAT_LOI_DU_LIEU

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print("Thiếu thư viện Tkinter. Hãy cài Python bản đầy đủ (kèm tcl/tk).", file=sys.stderr)
        return tien_ich_sys.MA_THOAT_LOI_MOI_TRUONG
    from giao_dien.ung_dung import UngDung
    UngDung(he_thong).mainloop()
    return tien_ich_sys.MA_THOAT_OK


if __name__ == "__main__":
    ma_thoat = main()
    if ma_thoat != 0:          # chỉ gọi sys.exit khi có lỗi; tránh báo "SystemExit" khi chạy trong Spyder
        sys.exit(ma_thoat)
