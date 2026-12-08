"""Lớp xử lý file JSON an toàn, kho dữ liệu (Repository), sao lưu và nhật ký."""
import json
import os
import shutil
from datetime import datetime

from validators import ValidationError


class StorageError(Exception):
    """Lỗi đọc/ghi file."""


class JsonStore:
    """Đọc/ghi một file JSON: xử lý file chưa tồn tại, rỗng, sai định dạng, không có quyền."""

    def __init__(self, path, default_factory=list):
        self.path = path
        self.default_factory = default_factory

    def load(self):
        if not os.path.exists(self.path):
            return self.default_factory()
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                text = f.read()
        except PermissionError as exc:
            raise StorageError(f"Không có quyền đọc file: {self.path}") from exc
        except OSError as exc:
            raise StorageError(f"Không đọc được file {self.path}: {exc}") from exc
        if not text.strip():
            return self.default_factory()
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            self._quarantine()
            return self.default_factory()
        if not isinstance(data, type(self.default_factory())):
            self._quarantine()
            return self.default_factory()
        return data

    def _quarantine(self):
        """File hỏng được đổi tên để không bị ghi đè mất dữ liệu gốc."""
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        try:
            os.replace(self.path, f"{self.path}.corrupt-{stamp}")
        except OSError:
            pass

    def save(self, data):
        """Ghi an toàn: ghi file tạm, sao lưu bản cũ (.bak) rồi mới thay thế."""
        tmp = self.path + ".tmp"
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            if os.path.exists(self.path):
                shutil.copy2(self.path, self.path + ".bak")
            os.replace(tmp, self.path)
        except (OSError, TypeError) as exc:
            raise StorageError(f"Không ghi được file {self.path}: {exc}") from exc


class Repository:
    """Tập hợp đối tượng theo khóa, tự lưu xuống JSON sau mỗi thay đổi (rollback nếu lỗi)."""

    def __init__(self, store, loader, label):
        self.store = store
        self.loader = loader
        self.label = label
        self._items = {}
        self.skipped = 0
        self.reload()

    def reload(self):
        self._items = {}
        self.skipped = 0
        for raw in self.store.load():
            try:
                obj = self.loader(raw)
            except (ValidationError, KeyError, TypeError, ValueError, AttributeError):
                self.skipped += 1
                continue
            self._items[obj.key] = obj

    def _commit(self, mutate):
        snapshot = dict(self._items)
        try:
            mutate()
            self.store.save([o.to_dict() for o in self._items.values()])
        except Exception:
            self._items = snapshot
            raise

    def __len__(self):
        return len(self._items)

    def keys(self):
        return list(self._items.keys())

    def all(self):
        return list(self._items.values())

    def get(self, key):
        return self._items.get(key)

    def add(self, obj):
        if obj.key in self._items:
            raise ValidationError(f"{self.label} '{obj.key}' đã tồn tại (trùng mã).")
        self._commit(lambda: self._items.__setitem__(obj.key, obj))
        return obj.key

    def update(self, old_key, obj):
        if old_key not in self._items:
            raise ValidationError(f"Không tìm thấy {self.label.lower()} '{old_key}'.")
        if obj.key != old_key and obj.key in self._items:
            raise ValidationError(f"{self.label} '{obj.key}' đã tồn tại (trùng mã).")

        def mutate():
            rebuilt = {}
            for k, v in self._items.items():
                if k == old_key:
                    rebuilt[obj.key] = obj
                else:
                    rebuilt[k] = v
            self._items = rebuilt

        self._commit(mutate)

    def remove(self, key):
        if key not in self._items:
            raise ValidationError(f"Không tìm thấy {self.label.lower()} '{key}'.")
        self._commit(lambda: self._items.pop(key))

    def remove_where(self, predicate):
        doomed = [k for k, v in self._items.items() if predicate(v)]
        if doomed:
            def mutate():
                for k in doomed:
                    self._items.pop(k, None)
            self._commit(mutate)
        return len(doomed)

    def replace_all(self, objects):
        def mutate():
            self._items = {o.key: o for o in objects}
        self._commit(mutate)

    def clear(self):
        self.replace_all([])


class BackupManager:
    """Sao lưu / khôi phục toàn bộ file JSON trong thư mục dữ liệu."""

    def __init__(self, data_dir, backup_dir):
        self.data_dir = data_dir
        self.backup_dir = backup_dir

    def create(self):
        name = datetime.now().strftime("backup_%Y%m%d_%H%M%S")
        target = os.path.join(self.backup_dir, name)
        try:
            os.makedirs(target, exist_ok=True)
            if os.path.isdir(self.data_dir):
                for fn in os.listdir(self.data_dir):
                    if fn.endswith(".json"):
                        shutil.copy2(os.path.join(self.data_dir, fn), os.path.join(target, fn))
        except OSError as exc:
            raise StorageError(f"Không tạo được bản sao lưu: {exc}") from exc
        return name

    def list(self):
        if not os.path.isdir(self.backup_dir):
            return []
        names = [d for d in os.listdir(self.backup_dir)
                 if os.path.isdir(os.path.join(self.backup_dir, d))]
        return sorted(names, reverse=True)

    def restore(self, name):
        if os.sep in name or "/" in name or name.startswith("."):
            raise StorageError("Tên bản sao lưu không hợp lệ.")
        source = os.path.join(self.backup_dir, name)
        if not os.path.isdir(source):
            raise StorageError("Không tìm thấy bản sao lưu đã chọn.")
        try:
            os.makedirs(self.data_dir, exist_ok=True)
            for fn in os.listdir(source):
                if fn.endswith(".json"):
                    shutil.copy2(os.path.join(source, fn), os.path.join(self.data_dir, fn))
        except OSError as exc:
            raise StorageError(f"Không khôi phục được dữ liệu: {exc}") from exc


class ActivityLog:
    """Nhật ký đăng nhập và thao tác quan trọng (file văn bản)."""

    def __init__(self, path):
        self.path = path

    def write(self, user, action):
        line = f"{datetime.now():%d/%m/%Y %H:%M:%S} | {user} | {action}\n"
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(line)
        except OSError:
            pass  # nhật ký lỗi không được làm dừng ứng dụng

    def tail(self, count=200):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return f.read().splitlines()[-count:]
        except OSError:
            return []
