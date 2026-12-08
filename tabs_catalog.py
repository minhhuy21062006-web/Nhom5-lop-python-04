"""Tab Tòa nhà và Phòng."""
from tkinter import messagebox

from ui.crud_base import CrudTab, Field


class BuildingTab(CrudTab):
    name = "tòa nhà"
    repo_name = "buildings"
    columns = [("building_id", "Mã", 60), ("name", "Tên tòa", 170), ("floors", "Số tầng", 70),
               ("rooms", "Số phòng", 80), ("beds", "Tổng giường", 90), ("occupied", "Đang ở", 70),
               ("address", "Địa chỉ", 260)]
    search_columns = [("Mã", "building_id"), ("Tên", "name"), ("Địa chỉ", "address")]

    def build_fields(self):
        return [Field("building_id", "Mã tòa (A, B...)", readonly_on_edit=True, width=10),
                Field("name", "Tên tòa nhà"),
                Field("floors", "Số tầng (1-9)", default="3", width=10),
                Field("address", "Địa chỉ", kind="text")]

    def table_rows(self):
        return self.service.building_rows()

    def create(self, v):
        return self.service.add_building(v)

    def update(self, key, v):
        self.service.update_building(key, v)

    def remove(self, key):
        self.service.delete_building(key)


class RoomTab(CrudTab):
    name = "phòng"
    repo_name = "rooms"
    columns = [("room_id", "Mã phòng", 80), ("building_id", "Tòa", 50), ("floor", "Tầng", 50),
               ("room_type", "Loại", 80), ("capacity", "Sức chứa", 75), ("occupied", "Đang ở", 70),
               ("free", "Còn trống", 75), ("price", "Giá/giường", 95), ("status", "Trạng thái", 90)]
    search_columns = [("Mã phòng", "room_id"), ("Tòa", "building_id"), ("Loại phòng", "room_type"),
                      ("Tầng", "floor")]
    filter_label = "Trạng thái"
    filter_values = ("Trống", "Còn chỗ", "Đầy", "Bảo trì")
    filter_column = "status"

    def build_fields(self):
        return [Field("room_id", "Mã phòng (A101)", readonly_on_edit=True, width=12),
                Field("building_id", "Tòa nhà", "combo", lambda: self.service.buildings.keys(), width=10),
                Field("floor", "Tầng", default="1", width=8),
                Field("capacity", "Sức chứa", default="4", width=8),
                Field("room_type", "Loại phòng", "combo", list(self.service.ROOM_TYPES),
                      default="Thường", width=14),
                Field("base_price", "Giá giường cơ bản", default="350000", width=14),
                Field("maintenance", "Bảo trì", "check", "Đang bảo trì"),
                Field("note", "Ghi chú", "text")]

    def form_values(self, key):
        room = self.service.rooms.get(key)
        return room.to_dict() if room else None

    def table_rows(self):
        return self.service.room_rows()

    def row_tag(self, row):
        return {"Trống": "ok", "Còn chỗ": "info", "Đầy": "danger", "Bảo trì": "muted"}.get(row["status"], "")

    def create(self, v):
        return self.service.add_room(v)

    def update(self, key, v):
        self.service.update_room(key, v)

    def remove(self, key):
        self.service.delete_room(key)

    def extra_actions(self):
        return [("Xem người ở", self.show_occupants)]

    def show_occupants(self):
        if not self._need_selection():
            return
        names = self.service.occupant_names(self.current_key)
        text = "\n".join(f"• {n}" for n in names) or "Phòng hiện đang trống."
        messagebox.showinfo(f"Phòng {self.current_key}", text, parent=self)


