#!/bin/sh
# Đóng gói trên macOS/Linux (cần python3 có tkinter).
pip install pyinstaller reportlab
pyinstaller --noconfirm --clean --windowed --name QuanLyKTX main.py
cp -r data dist/QuanLyKTX/data
echo "Xong! Chạy: dist/QuanLyKTX/QuanLyKTX"
