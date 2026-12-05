"""
chay_kiem_thu.py - Chạy toàn bộ test và xuất bảng kiểm thử ra docs/bang_kiem_thu.csv (+ .md).
Kết quả "Thực tế" lấy từ lần chạy thật: Đạt nếu test qua, ngược lại ghi nội dung lỗi.
"""
import csv
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))


def lam_phang(suite):
    for muc in suite:
        if isinstance(muc, unittest.TestSuite):
            yield from lam_phang(muc)
        else:
            yield muc


def main() -> int:
    suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests"))
    cac_dong, failed = [], 0
    for test in lam_phang(suite):
        ket_qua = unittest.TestResult()
        test.run(ket_qua)
        doc = (test._testMethodDoc or "").strip()
        title, _, rest = doc.partition("|")
        inp, _, expected = rest.partition("||")
        problems = ket_qua.failures + ket_qua.errors
        ok = not problems
        bo_qua = bool(ket_qua.skipped)
        failed += 0 if ok else 1
        actual = ("Bỏ qua: " + ket_qua.skipped[0][1]) if (ok and bo_qua) else ("Đúng như mong đợi" if ok else problems[0][1].strip().splitlines()[-1])
        cac_dong.append([title.strip(), inp.strip(), expected.strip(), actual, "Bỏ qua" if (ok and bo_qua) else ("Đạt" if ok else "KHÔNG ĐẠT")])
    cac_dong.sort(key=lambda r: r[0])
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    headers = ["Mã & nội dung", "Đầu vào / thao tác", "Kết quả mong đợi", "Kết quả thực tế", "Trạng thái"]
    with open(os.path.join(ROOT, "docs", "bang_kiem_thu.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(cac_dong)
    with open(os.path.join(ROOT, "docs", "bang_kiem_thu.md"), "w", encoding="utf-8") as f:
        f.write("| " + " | ".join(headers) + " |\n|" + "---|" * len(headers) + "\n")
        for r in cac_dong:
            f.write("| " + " | ".join(c.replace("|", "/") for c in r) + " |\n")
    print(f"Tổng {len(cac_dong)} ca kiểm thử: {len(cac_dong) - failed} đạt, {failed} không đạt. Đã ghi docs/bang_kiem_thu.csv")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
