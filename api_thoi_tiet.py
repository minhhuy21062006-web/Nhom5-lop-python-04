"""
api_thoi_tiet.py - Lấy dữ liệu thời tiết TP.HCM từ API Open-Meteo, làm sạch và lưu vào thoi_tiet.json.

Nguồn: https://open-meteo.com (miễn phí cho mục đích phi thương mại, giấy phép CC BY 4.0, không cần khóa API).
Ứng dụng: cảnh báo nắng nóng -> nhắc quản lý kiểm tra điện/quạt/điều hòa và nhắc sinh viên tiết kiệm điện.
Xử lý lỗi: mất mạng, hết thời gian chờ, HTTP lỗi, JSON hỏng, dữ liệu thiếu; khi lỗi dùng bản đã lưu.
"""
from __future__ import annotations

import json
import os
import socket
import urllib.error
import urllib.request
from datetime import datetime

import cau_hinh
from nghiep_vu.loi import LoiKTX
from nghiep_vu.luu_tru import LuuTruJson

MA_THOI_TIET = {0: "Trời quang", 1: "Ít mây", 2: "Có mây", 3: "Nhiều mây", 45: "Sương mù", 48: "Sương mù",
                 51: "Mưa phùn", 53: "Mưa phùn", 55: "Mưa phùn", 61: "Mưa nhẹ", 63: "Mưa vừa", 65: "Mưa to",
                 80: "Mưa rào", 81: "Mưa rào", 82: "Mưa rào lớn", 95: "Dông", 96: "Dông kèm mưa đá", 99: "Dông kèm mưa đá"}


class LoiThoiTiet(LoiKTX):
    """Lỗi khi lấy dữ liệu thời tiết."""


class DichVuThoiTiet:
    def __init__(self, data_dir: str = None, url: str = None, timeout: int = None):
        self.url = url or cau_hinh.URL_THOI_TIET
        self.timeout = timeout or cau_hinh.THOI_GIAN_CHO_HTTP
        path = os.path.join(data_dir or cau_hinh.THU_MUC_DU_LIEU, cau_hinh.FILE_THOI_TIET)
        self.luu_tru = LuuTruJson(path, default_factory=dict)

    # ---------------------------------------------------------------- gọi API
    def _tai_xuong(self) -> dict:
        req = urllib.request.Request(self.url, headers={"User-Agent": "KTX-Manager/1.0 (student project)"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status != 200:
                    raise LoiThoiTiet(f"Máy chủ trả về mã lỗi {resp.status}.")
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise LoiThoiTiet(f"Máy chủ API báo lỗi HTTP {exc.code}.") from exc
        except (socket.timeout, TimeoutError) as exc:
            raise LoiThoiTiet("Hết thời gian chờ, nguồn dữ liệu không phản hồi.") from exc
        except urllib.error.URLError as exc:
            raise LoiThoiTiet("Không kết nối được Internet hoặc nguồn dữ liệu.") from exc
        except json.JSONDecodeError as exc:
            raise LoiThoiTiet("Dữ liệu API trả về không đúng định dạng JSON.") from exc

    # ---------------------------------------------------------------- làm sạch dữ liệu
    @staticmethod
    def lam_sach(raw: dict) -> dict:
        try:
            daily = raw["daily"]
            days = []
            for d, tmax, tmin, rain in zip(daily["time"], daily["temperature_2m_max"],
                                           daily["temperature_2m_min"], daily["precipitation_sum"]):
                if None in (d, tmax, tmin):                       # bỏ ngày thiếu dữ liệu
                    continue
                datetime.strptime(d, cau_hinh.DINH_DANG_ISO)              # kiểm tra định dạng ngày
                days.append({"ngay": d, "tmax": round(float(tmax), 1), "tmin": round(float(tmin), 1),
                             "rain": round(float(rain or 0), 1),
                             "hot": float(tmax) >= cau_hinh.NGUONG_NANG_NONG})
            cw = raw.get("current_weather") or {}
            current = {"temperature": cw.get("temperature"), "windspeed": cw.get("windspeed"),
                       "description": MA_THOI_TIET.get(cw.get("weathercode"), "Không rõ"), "time": cw.get("time")}
        except (KeyError, TypeError, ValueError) as exc:
            raise LoiThoiTiet(f"Dữ liệu thời tiết thiếu hoặc sai cấu trúc ({exc}).") from exc
        if not days:
            raise LoiThoiTiet("API không trả về ngày nào có đủ dữ liệu.")
        hot_days = sum(1 for d in days if d["hot"])
        advice = (f"Có {hot_days} ngày nắng nóng (>= {cau_hinh.NGUONG_NANG_NONG:.0f}°C): nhắc sinh viên tiết kiệm điện, "
                  "kiểm tra quạt/điều hòa và chỉ số điện các phòng."
                  if hot_days else "Thời tiết ổn định, chưa cần cảnh báo đặc biệt về điện.")
        return {"fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "source": cau_hinh.NGUON_THOI_TIET,
                "location": cau_hinh.DIA_DIEM_THOI_TIET, "current": current, "days": days, "advice": advice,
                "from_cache": False}

    # ---------------------------------------------------------------- giao diện chính
    def tai_va_luu(self) -> dict:
        """Tải dữ liệu mới, làm sạch và lưu JSON. Nếu lỗi: ném LoiThoiTiet."""
        du_lieu = self.lam_sach(self._tai_xuong())
        self.luu_tru.save(du_lieu)
        return du_lieu

    def doc_du_lieu_luu(self):
        du_lieu = self.luu_tru.load()
        if isinstance(du_lieu, dict) and du_lieu.get("days"):
            du_lieu["from_cache"] = True
            return du_lieu
        return None

    def get(self) -> tuple[dict | None, str]:
        """Thử tải mới; thất bại thì dùng bản lưu. Trả về (dữ liệu, thông báo)."""
        try:
            return self.tai_va_luu(), "Đã cập nhật dữ liệu thời tiết mới nhất."
        except LoiThoiTiet as exc:
            cached = self.doc_du_lieu_luu()
            if cached:
                return cached, f"{exc} Đang hiển thị dữ liệu đã lưu lúc {cached.get('fetched_at', '?')}."
            return None, f"{exc} Chưa có dữ liệu đã lưu."
