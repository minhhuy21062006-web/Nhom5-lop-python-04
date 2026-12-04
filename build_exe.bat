@echo off
REM Đóng gói ứng dụng thành file .exe (chạy trên Windows, cần Python + pip).
chcp 65001 >nul
pip install pyinstaller reportlab
pyinstaller --noconfirm --clean --windowed --name QuanLyKTX main.py
REM Sao chép dữ liệu mẫu cạnh file .exe (ứng dụng đọc/ghi thư mục "data" nằm cạnh .exe)
xcopy /E /I /Y data dist\QuanLyKTX\data
echo.
echo Xong! Chạy file: dist\QuanLyKTX\QuanLyKTX.exe
pause
