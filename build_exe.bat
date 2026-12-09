@echo off
REM Đóng gói thành file .exe (cần Python 3.9+ có tkinter). Kết quả: dist\KTX_Manager.exe
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name KTX_Manager main.py
pause
