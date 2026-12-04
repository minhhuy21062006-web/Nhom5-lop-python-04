# Ứng dụng Quản lý Ký túc xá (Đề tài 20 – Đồ án Lập trình Python)

Ứng dụng desktop viết bằng **Python + Tkinter**, lập trình hướng đối tượng, dữ liệu lưu bằng **file JSON**.
Tên lớp, hàm, biến, file trong mã nguồn đều đặt **bằng tiếng Việt không dấu** (xem mục 6).

## 1. Yêu cầu
- Python **3.9 trở lên** (bản đầy đủ có Tkinter; Anaconda/Spyder và Python từ python.org đều đã có sẵn Tkinter).
- **Không cần cài thư viện ngoài** (chỉ dùng thư viện chuẩn). `pyinstaller` chỉ cần khi đóng gói `.exe`.
- Chức năng Thời tiết cần Internet; không có mạng ứng dụng vẫn chạy bình thường (dùng dữ liệu đã lưu).
- Xuất hóa đơn **PDF** cần thư viện `reportlab` (Anaconda/Spyder thường đã có sẵn; nếu thiếu: `pip install reportlab`). Không có reportlab thì vẫn xuất được hóa đơn `.txt`.

## 2. Chạy ứng dụng

### 2.1. Chạy bằng Spyder
1. Giải nén thư mục dự án (đừng chạy trực tiếp trong file zip).
2. Trong Spyder: **File → Open** → chọn `main.py` (nằm ngay trong thư mục dự án).
3. Bấm **F5** (Run file). Cửa sổ đăng nhập sẽ hiện ra; đóng cửa sổ ứng dụng thì chương trình kết thúc.
4. Nếu cửa sổ không hiện hoặc chạy lần hai bị lỗi: vào **Run → Configuration per file…** → chọn **Execute in an external system terminal** (hoặc **Execute in a dedicated console**) rồi chạy lại.
5. Nếu Spyder báo `ModuleNotFoundError`: kiểm tra thư mục làm việc của Spyder đang là thư mục dự án (ô *Working directory*, hoặc chuột phải vào thư mục → *Set as working directory*).

### 2.2. Chạy bằng dòng lệnh
```
python main.py
```
Tham số tùy chọn: `--reset-sample` (sinh lại dữ liệu mẫu, có sao lưu bản cũ), `--seed 7`, `--data-dir <thư mục>`, `--version`, `--info`.

### Tài khoản dùng thử (dữ liệu mẫu – hãy đổi mật khẩu khi dùng thật)
| Tài khoản | Mật khẩu | Vai trò |
|---|---|---|
| admin | Admin@123 | Quản trị viên |
| sv_demo1, sv_demo2, sv_demo3 | Sv@12345 | Người dùng (sinh viên) |

Sinh viên mới tự đăng ký ở tab **Đăng ký** bằng MSSV đã có trong danh sách (quản trị viên nhập sinh viên trước).

## Chức năng mới: Tài sản trong phòng và Hóa đơn PDF
- Tab **Tài sản** (quản trị viên): thêm/sửa/xóa tài sản từng phòng, nút *Báo hỏng* / *Đã sửa xong*, lọc theo tình trạng, xuất CSV. Tài sản hỏng hoặc đang sửa hiện trong mục *Cảnh báo* ở tab Tổng quan. Sinh viên xem tài sản phòng mình ở tab *Tài sản phòng*.
- Tab **Hóa đơn** xem theo từng tháng: chọn tháng ở ô *Tháng* (hoặc nút `<` `>`), khung *Tổng kết theo tháng* cho biết bao nhiêu phòng đã đóng / đóng 1 phần / chưa đóng, tổng phải thu - đã thu - còn nợ. Nút *DS chưa đóng* liệt kê từng sinh viên thuộc phòng còn nợ (xuất được CSV). Muốn lọc thêm, dùng ô *Trạng thái*.
- Tab **Hóa đơn**: nút *Xuất PDF/TXT* – chọn đuôi `.pdf` để xuất hóa đơn PDF (có tiếng Việt), chọn `.txt` để xuất văn bản.

## Sơ đồ mô phỏng (tab Sơ đồ tầng)
- **Mặt cắt tòa nhà**: mỗi phòng là một ô đổi màu (xanh = trống, vàng = còn chỗ, đỏ = đầy, xám = bảo trì), hàng chấm tròn = từng chỗ (chấm đặc = có người), dấu `!` đỏ = phòng có tài sản cần sửa. Có thể đổi sang kiểu **Thẻ phòng**.
- **Mặt bằng phòng** (bên phải): giường ghi tên và MSSV sinh viên, cửa sổ, cửa ra vào, nhà vệ sinh, quạt trần, điều hòa, tủ đồ, bàn học... vẽ theo tài sản của phòng (đỏ = hỏng, cam = đang sửa). Bấm vào giường/tài sản để xem chi tiết.
- **Xem thử xếp phòng** (quản trị viên): chọn sinh viên chưa có phòng → *Xem thử* đánh dấu giường dự kiến (nét đứt xanh) hoặc nêu lý do không xếp được; *Xếp phòng luôn* chuyển sang tab Hợp đồng với sinh viên và phòng đã chọn sẵn.
- Sinh viên đăng nhập chỉ thấy tên của chính mình, bạn cùng phòng được ẩn.
- Ảnh minh họa: `docs/mo_phong_toa_nha.png`, `docs/mo_phong_phong.png`, `docs/mo_phong_phong_xem_thu.png` (dựng bằng chính các hàm vẽ của ứng dụng).

## Các cải tiến sau khi rà soát mã nguồn
- Chuỗi chỉ số điện nước: đồng hồ không quay ngược (chặn chỉ số đầu kỳ < cuối kỳ tháng trước, cuối kỳ > đầu kỳ tháng sau).
- Nút **Kết thúc HĐ quá hạn** (tab Hợp đồng) trả lại chỗ của hợp đồng đã quá hạn.
- Sao lưu tự giữ tối đa 20 bản mới nhất; nhắc đổi mật khẩu khi admin còn dùng mật khẩu mặc định.
- Sửa lỗi form bị ghi đè khi làm mới bảng; dọn import thừa; chuẩn hóa tên biến tiếng Việt.

## 3. Tạo lại dữ liệu ban đầu
- Thư mục `data/` có sẵn dữ liệu mẫu: 2 tòa, 18 phòng, 60 sinh viên, 42 hợp đồng, 48 hóa đơn, 12 vi phạm, hơn 100 tài sản, 4 tài khoản.
- Tạo lại: `python main.py --reset-sample` hoặc menu **Tệp → Sinh dữ liệu mẫu ngẫu nhiên** (dùng `random` với seed cố định nên kết quả tái lập được).
- Bắt đầu rỗng: xóa toàn bộ file trong `data/`, chạy lại – hệ thống tự tạo tài khoản `admin / Admin@123`.
- `data/thoi_tiet.json` được tạo khi bấm **Cập nhật từ Internet** ở tab Thời tiết.

## 4. Kiểm thử
```
python chay_kiem_thu.py                      # chạy 50 ca và xuất docs/bang_kiem_thu.csv, .md
python -m unittest discover -s tests -v      # xem chi tiết từng ca
```
(Trong Spyder: mở `chay_kiem_thu.py` và bấm F5.)

## 5. Đóng gói file thực thi
- Windows: chạy `build_exe.bat` → `dist\QuanLyKTX\QuanLyKTX.exe` (thư mục `data` được chép cạnh file `.exe`).
- macOS/Linux: `./build_exe.sh`.
- Nên chép nguyên thư mục `dist\QuanLyKTX` sang máy khác để kiểm tra trước khi nộp.

## 6. Cấu trúc thư mục và quy ước đặt tên
```
main.py              điểm khởi chạy
cau_hinh.py          hằng số: đường dẫn, đơn giá, quy tắc, giao diện, API
mo_hinh/thuc_the.py  lớp dữ liệu: ThucThe, ToaNha, Phong (+PhongThuong, PhongDieuHoa, PhongDichVu),
                     SinhVien, HopDong, HoaDon, ViPham, TaiSan, NguoiDung
nghiep_vu/           kiem_tra (Regex), loi (ngoại lệ), luu_tru (JSON/sao lưu/nhật ký), cac_quan_ly, so_do,
                     xac_thuc, he_thong, thong_ke, xuat_file, api_thoi_tiet, du_lieu_mau, tien_ich_sys
giao_dien/           thanh_phan (custom widget), ve_so_do (hàm vẽ sơ đồ), tab_co_so, tab_quan_ly, tab_xem, dang_nhap,
                     ung_dung, hop_thoai, kieu_dang
tests/               50 ca kiểm thử unittest (test_nghiep_vu.py)
data/                dữ liệu JSON mẫu (toa_nha, phong, sinh_vien, hop_dong, hoa_don, vi_pham, tai_san, tai_khoan)
docs/                bảng kiểm thử, báo cáo, trình chiếu, sơ đồ lớp
```
Quy ước: lớp viết `KieuNayNay`, hàm/biến `kieu_nay_nay`, hằng số `KIEU_NAY`. Một số tên **giữ nguyên tiếng Anh** vì là
tên chuẩn của Python/Tkinter hoặc thao tác CRUD chung: `get, set, add, update, remove, all, search, exists, count, load, save,
clear, write, delete` và các tham số/tùy chọn của Tkinter (`text, width, command, state…`).

## 7. Nguồn dữ liệu / tài liệu tham khảo
- Thời tiết: **Open-Meteo** (https://open-meteo.com) – miễn phí phi thương mại, giấy phép dữ liệu CC BY 4.0.
- Tài liệu Python: https://docs.python.org/3/ ; PyInstaller: https://pyinstaller.org/
- Dữ liệu sinh viên/phòng/hóa đơn là dữ liệu giả lập sinh bằng `random`.
