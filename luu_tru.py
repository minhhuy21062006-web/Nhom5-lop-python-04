"""
luu_tru.py - Đọc/ghi file JSON an toàn + sao lưu/khôi phục + nhật ký hoạt động.

An toàn dữ liệu:
  * Luôn dùng `with open(...)`.
  * Ghi vào file tạm rồi os.replace() -> nếu lỗi giữa chừng, file cũ không bị hỏng.
  * Trước khi ghi đè, sao chép file cũ thành *.bak.
  * File chưa tồn tại / rỗng -> trả về danh sách rỗng.
  * File sai định dạng JSON -> thử khôi phục từ *.bak, nếu không được thì giữ lại file hỏng
    (đổi tên *.corrupt-<giờ>) và trả về danh sách rỗng, KHÔNG làm chương trình dừng.
"""
import csv
import json
import os
import shutil
from datetime import datetime

import cau_hinh
from nghiep_vu.loi import LoiLuuTru


class LuuTruJson:
    """Lớp xử lý file: đọc, ghi, cập nhật và sao lưu một file JSON dạng danh sách/dict."""

    def __init__(self, path: str, default_factory=list):
        self.path = path
        self.default_factory = default_factory
        self.warnings: list[str] = []          # thông báo phục hồi để giao diện hiển thị

    # ------------------------------------------------------------------ đọc
    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                text = f.read()
        except FileNotFoundError:
            return self.default_factory()
        except PermissionError as exc:
            raise LoiLuuTru(f"Không có quyền đọc file {os.path.basename(self.path)}.") from exc
        except OSError as exc:
            raise LoiLuuTru(f"Không đọc được file {os.path.basename(self.path)}: {exc}") from exc

        if not text.strip():                    # file rỗng
            return self.default_factory()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return self._phuc_hoi()

    def _phuc_hoi(self):
        ten_goi = os.path.basename(self.path)
        bak = self.path + ".bak"
        try:
            with open(bak, "r", encoding="utf-8") as f:
                du_lieu = json.load(f)
            self.warnings.append(f"File {ten_goi} bị hỏng, đã khôi phục từ bản sao lưu gần nhất.")
            return du_lieu
        except (OSError, json.JSONDecodeError):
            pass
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        try:
            os.replace(self.path, f"{self.path}.corrupt-{stamp}")
        except OSError:
            pass
        self.warnings.append(f"File {ten_goi} sai định dạng và không có bản sao lưu; "
                             f"file hỏng được giữ lại với đuôi .corrupt-{stamp}.")
        return self.default_factory()

    # ------------------------------------------------------------------ ghi
    def save(self, du_lieu) -> None:
        directory = os.path.dirname(self.path)
        tmp = self.path + ".tmp"
        try:
            os.makedirs(directory, exist_ok=True)
            if os.path.exists(self.path):
                shutil.copy2(self.path, self.path + ".bak")      # sao lưu trước khi ghi đè
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(du_lieu, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)                            # thay thế nguyên tử
        except PermissionError as exc:
            raise LoiLuuTru(f"Không có quyền ghi file {os.path.basename(self.path)}.") from exc
        except (OSError, TypeError) as exc:
            raise LoiLuuTru(f"Ghi file {os.path.basename(self.path)} thất bại: {exc}") from exc
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass

    def update(self, func) -> None:
        """Đọc -> sửa bằng hàm func(data) -> ghi lại."""
        du_lieu = self.load()
        ket_qua = func(du_lieu)
        self.save(du_lieu if ket_qua is None else ket_qua)


class QuanLySaoLuu:
    """Sao lưu / khôi phục toàn bộ thư mục dữ liệu."""

    def __init__(self, data_dir: str = None, backup_dir: str = None):
        self.data_dir = data_dir or cau_hinh.THU_MUC_DU_LIEU
        self.backup_dir = backup_dir or cau_hinh.THU_MUC_SAO_LUU

    def _cac_file_du_lieu(self):
        cac_ten = list(cau_hinh.FILE_DU_LIEU.values()) + [cau_hinh.FILE_THOI_TIET]
        return [n for n in cac_ten if os.path.exists(os.path.join(self.data_dir, n))]

    def tao_sao_luu(self, label: str = "") -> str:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        ten_goi = f"{stamp}{'-' + label if label else ''}"
        target = os.path.join(self.backup_dir, ten_goi)
        try:
            os.makedirs(target, exist_ok=True)
            for fname in self._cac_file_du_lieu():
                shutil.copy2(os.path.join(self.data_dir, fname), os.path.join(target, fname))
        except OSError as exc:
            raise LoiLuuTru(f"Sao lưu thất bại: {exc}") from exc
        self._don_dep()
        return ten_goi

    def _don_dep(self, giu: int = None) -> None:
        """Xóa các bản sao lưu cũ, chỉ giữ lại `giu` bản mới nhất (tránh đầy ổ đĩa)."""
        giu = giu or cau_hinh.SO_BAN_SAO_LUU_TOI_DA
        for ten_cu in self.liet_ke_sao_luu()[giu:]:
            shutil.rmtree(os.path.join(self.backup_dir, ten_cu), ignore_errors=True)

    def liet_ke_sao_luu(self) -> list[str]:
        if not os.path.isdir(self.backup_dir):
            return []
        return sorted((d for d in os.listdir(self.backup_dir)
                       if os.path.isdir(os.path.join(self.backup_dir, d))), reverse=True)

    def khoi_phuc(self, ten_goi: str) -> None:
        source = os.path.join(self.backup_dir, ten_goi)
        if not os.path.isdir(source):
            raise LoiLuuTru(f"Không tìm thấy bản sao lưu {ten_goi!r}.")
        self.tao_sao_luu("truoc-khi-khoi-phuc")                # luôn giữ bản hiện tại
        try:
            for fname in os.listdir(source):
                shutil.copy2(os.path.join(source, fname), os.path.join(self.data_dir, fname))
        except OSError as exc:
            raise LoiLuuTru(f"Khôi phục thất bại: {exc}") from exc


class NhatKyHoatDong:
    """Nhật ký đăng nhập và thao tác quan trọng, ghi vào file CSV."""

    TIEU_DE_NHAT_KY = ["thoi_gian", "nguoi_dung", "hanh_dong", "chi_tiet"]

    def __init__(self, path: str = None):
        self.path = path or os.path.join(cau_hinh.THU_MUC_DU_LIEU, cau_hinh.FILE_NHAT_KY)

    def write(self, nguoi_dung_dang_xet: str, action: str, detail: str = "") -> None:
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            new_file = not os.path.exists(self.path) or os.path.getsize(self.path) == 0
            with open(self.path, "a", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                if new_file:
                    writer.writerow(self.TIEU_DE_NHAT_KY)
                writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), nguoi_dung_dang_xet, action, detail])
        except OSError:
            pass            # nhật ký lỗi không được làm hỏng thao tác chính

    def doc_tat_ca(self) -> list[list[str]]:
        try:
            with open(self.path, "r", encoding="utf-8-sig", newline="") as f:
                return list(csv.reader(f))[1:]
        except (FileNotFoundError, OSError):
            return []
