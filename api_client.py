"""Lấy danh sách tỉnh/thành từ API công khai rồi làm sạch để lưu vào JSON.

Nguồn: https://provinces.open-api.vn  (dùng để chọn quê quán khi nhập sinh viên).
"""
import json
import socket
import urllib.error
import urllib.request
from datetime import datetime

import config


class ApiError(Exception):
    """Lỗi khi gọi API (mất mạng, quá thời gian, dữ liệu sai)."""


def fetch_provinces(url=None, timeout=None):
    url = url or config.PROVINCES_URL
    request = urllib.request.Request(url, headers={"User-Agent": "KTX-Manager/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=timeout or config.HTTP_TIMEOUT) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise ApiError(f"Máy chủ trả về lỗi HTTP {exc.code}.") from exc
    except (socket.timeout, TimeoutError) as exc:
        raise ApiError("Hết thời gian chờ phản hồi từ máy chủ.") from exc
    except urllib.error.URLError as exc:
        raise ApiError(f"Không kết nối được (kiểm tra mạng): {exc.reason}") from exc
    except OSError as exc:
        raise ApiError(f"Lỗi mạng: {exc}") from exc
    return clean_provinces(raw)


def clean_provinces(raw_text):
    """Kiểm tra, làm sạch (bỏ tiền tố 'Tỉnh', 'Thành phố', trùng lặp) và chuyển thành dict để lưu JSON."""
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ApiError("Dữ liệu API trả về không phải JSON hợp lệ.") from exc
    if not isinstance(payload, list):
        raise ApiError("Dữ liệu API sai định dạng (cần một danh sách).")
    names = set()
    for item in payload:
        name = item.get("name") if isinstance(item, dict) else None
        if not isinstance(name, str):
            continue  # bỏ bản ghi thiếu tên
        for prefix in ("Thành phố ", "Tỉnh "):
            if name.startswith(prefix):
                name = name[len(prefix):]
        name = " ".join(name.split())
        if name:
            names.add(name)
    if not names:
        raise ApiError("API không trả về tỉnh/thành hợp lệ nào.")
    return {"source": "provinces.open-api.vn", "fetched_at": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "provinces": sorted(names)}
