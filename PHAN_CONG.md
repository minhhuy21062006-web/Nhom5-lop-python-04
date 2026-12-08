# BẢN PHÂN CÔNG – ĐỒ ÁN LẬP TRÌNH PYTHON
**Đề tài 20: Ứng dụng quản lý ký túc xá** – GVHD: Huỳnh Thị Lệ Quyên

## 1. Tổng hợp phân công

| STT | Thành viên | MSSV | Vai trò | Số dòng code | File phụ trách |
|---|---|---|---|---|---|
| 1 | Trần Minh Huy | 2044240115 | Nhóm trưởng | 1035 | `main.py`, `config.py`, `sysutil.py`, `services.py`, `storage.py`, `ui/app.py`, `ui/main_window.py` |
| 2 | Đinh Thị Bích Phương | 2044240272 | Thành viên | 863 | `models.py`, `validators.py`, `auth.py`, `ui/login.py`, `ui/dialogs.py`, `tests/test_core.py` |
| 3 | Nguyễn Bá Đạt | 2044240056 | Thành viên | 902 | `ui/__init__.py`, `ui/widgets.py`, `ui/crud_base.py`, `ui/tabs_catalog.py`, `ui/tabs_people.py`, `ui/tabs_ops.py` |
| 4 | Nguyễn Thị Minh Ngọc | 2044240207 | Thành viên | 874 | `ui/charts.py`, `ui/tab_stats.py`, `ui/tab_tools.py`, `reports.py`, `sample_data.py`, `api_client.py`, `build_exe.bat` |

Tỷ lệ đóng góp dự kiến: mỗi thành viên 25%. Số dòng code giữa các thành viên chênh nhau không nhiều.

## 2. Chi tiết nhiệm vụ

### 1. Trần Minh Huy (2044240115) – Nhóm trưởng

**Nhiệm vụ:** Điều phối nhóm, thiết kế kiến trúc, tổng hợp mã nguồn và báo cáo. Viết lớp nghiệp vụ trung tâm DormService (CRUD, ràng buộc, tìm kiếm, thống kê), tầng lưu trữ JSON (JsonStore, Repository, BackupManager, ActivityLog), điểm khởi chạy, cấu hình, tham số dòng lệnh và cửa sổ chính.

**File phụ trách:** `main.py`, `config.py`, `sysutil.py`, `services.py`, `storage.py`, `ui/app.py`, `ui/main_window.py` (~1035 dòng)

**Phần phải giải thích được khi cô hỏi:**
- DormService: add_/update_/delete_ cho từng loại dữ liệu, _check_contract, summary(), các hàm *_rows()
- JsonStore.load/save (ghi file tạm, .bak, os.replace), Repository._commit (hoàn tác khi lỗi), BackupManager
- main.py: luồng khởi động, tham số dòng lệnh, mã thoát
- ui/app.py, ui/main_window.py: chuyển màn hình đăng nhập ↔ màn hình chính, menu, thanh trạng thái

### 2. Đinh Thị Bích Phương (2044240272) – Thành viên

**Nhiệm vụ:** Thiết kế các lớp dữ liệu hướng đối tượng, kiểm tra dữ liệu bằng Regular Expression, xác thực quản trị viên duy nhất (băm mật khẩu), màn hình đăng nhập, hộp thoại đổi mật khẩu và bộ kiểm thử tự động.

**File phụ trách:** `models.py`, `validators.py`, `auth.py`, `ui/login.py`, `ui/dialogs.py`, `tests/test_core.py` (~863 dòng)

**Phần phải giải thích được khi cô hỏi:**
- models.py: Entity (lớp trừu tượng), Room và 3 lớp con (đa hình price_per_bed), property kiểm tra dữ liệu, Invoice.total/debt, Account.set_password/verify
- validators.py: các mẫu Regex, parse_int/parse_float/parse_date
- auth.py: ensure_admin, login, change_password
- tests/test_core.py: 17 trường hợp kiểm thử và cách chạy

### 3. Nguyễn Bá Đạt (2044240056) – Thành viên

**Nhiệm vụ:** Xây dựng giao diện Tkinter cho các chức năng quản lý: widget tùy biến (DateEntry, StatusBadge, SortableTree, TableFrame), lớp dùng chung CrudTab (form, bảng, tìm kiếm, lọc, Thêm/Sửa/Xóa) và sáu tab Tòa nhà, Phòng, Sinh viên, Hợp đồng, Hóa đơn, Vi phạm.

**File phụ trách:** `ui/__init__.py`, `ui/widgets.py`, `ui/crud_base.py`, `ui/tabs_catalog.py`, `ui/tabs_people.py`, `ui/tabs_ops.py` (~902 dòng)

**Phần phải giải thích được khi cô hỏi:**
- CrudTab: _build_form, _build_table_area, apply_filter, run_action, on_add/on_update/on_delete
- Field và cách khai báo form (kind: entry, combo, date, text, check, radio)
- DateEntry (lịch chọn ngày), SortableTree.sort_by, TableFrame
- Các tab: ContractTab (kết thúc, gia hạn), InvoiceTab (lọc tháng, dòng tổng, xuất hóa đơn)

### 4. Nguyễn Thị Minh Ngọc (2044240207) – Thành viên

**Nhiệm vụ:** Thống kê và trực quan hóa bằng Canvas (biểu đồ cột, sơ đồ tầng), tab Công cụ, xuất báo cáo CSV/JSON/TXT, sinh dữ liệu mẫu bằng random, lấy dữ liệu từ API tỉnh/thành và đóng gói ứng dụng.

**File phụ trách:** `ui/charts.py`, `ui/tab_stats.py`, `ui/tab_tools.py`, `reports.py`, `sample_data.py`, `api_client.py`, `build_exe.bat` (~874 dòng)

**Phần phải giải thích được khi cô hỏi:**
- ChartCanvas.redraw, FloorPlanCanvas (vẽ trên Canvas, bắt sự kiện chuột)
- tab_stats.py: 6 trang thống kê và cách lấy số liệu từ DormService
- api_client.py: fetch_provinces (urllib, timeout), clean_provinces; tab_tools.py: luồng nền + queue
- sample_data.generate (random, seed), reports.export, build_exe.bat (PyInstaller)

## 3. Quy ước làm việc trên GitHub

1. Nhóm trưởng tạo repository, thêm 3 bạn còn lại vào mục Collaborators, rồi đẩy `README.md`, `PHAN_CONG.md`, `.gitignore` trước.
2. **Mỗi bạn dùng tài khoản GitHub của chính mình** để đẩy phần file của mình (đúng danh sách ở mục 1), để lịch sử commit thể hiện đúng người làm.
3. Cách đẩy (giải nén file zip của mình vào thư mục repo, giữ nguyên thư mục con như `ui/`):
   ```
   git clone <đường-dẫn-repo>
   # giải nén zip của mình vào thư mục repo vừa clone
   git add .
   git commit -m "feat: <mô tả ngắn phần của mình>"
   git push
   ```
4. Mỗi bạn nên commit nhiều lần theo từng phần nhỏ (ví dụ mỗi tab, mỗi chức năng) thay vì một commit lớn.
5. Không đẩy thư mục `data/`, `exports/`, `build/`, `dist/` (đã khai báo trong `.gitignore`).
6. Gộp đủ 4 phần vào cùng một thư mục thì chạy được: `python main.py` (Python 3.9 trở lên, có tkinter).
7. Chạy kiểm thử: `python -m unittest discover -s tests`.

## 4. Cấu trúc thư mục

```
main.py, config.py, sysutil.py        (Huy)
services.py, storage.py               (Huy)
models.py, validators.py, auth.py     (Phương)
reports.py, sample_data.py, api_client.py   (Ngọc)
tests/test_core.py                    (Phương)
ui/app.py, ui/main_window.py          (Huy)
ui/login.py, ui/dialogs.py            (Phương)
ui/widgets.py, ui/crud_base.py, ui/tabs_*.py   (Đạt)
ui/charts.py, ui/tab_stats.py, ui/tab_tools.py (Ngọc)
build_exe.bat                         (Ngọc)
```
