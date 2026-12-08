# Quản lý ký túc xá (Đề tài 20 – Lập trình Python)

Ứng dụng Tkinter quản lý tòa nhà, phòng, sinh viên, hợp đồng, hóa đơn điện nước và vi phạm; dữ liệu lưu bằng file JSON.

## Chạy ứng dụng
Yêu cầu: Python 3.9 trở lên (có tkinter). Không cần cài thêm thư viện.

```
python main.py
```

Lần chạy đầu ứng dụng tự tạo thư mục `data/` và sinh dữ liệu mẫu. Chỉ có một tài khoản quản trị viên `admin`; mật khẩu mặc định xem trong `config.py` (DEFAULT_ADMIN_PASSWORD) và nên đổi ngay sau khi đăng nhập. Quên mật khẩu: `python main.py --reset-password`.

Tham số khác: `--info`, `--reset-data`, `--no-sample`, `--seed N`, `--data-dir DIR`.

## Kiểm thử
```
python -m unittest discover -s tests
```

## Đóng gói file .exe
Chạy `build_exe.bat` (Windows); kết quả ở `dist\KTX_Manager.exe`.

## Phân công
Xem [PHAN_CONG.md](PHAN_CONG.md).
