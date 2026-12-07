"""List models that hand songs to QML ListViews."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QAbstractListModel, QByteArray, QModelIndex, QObject, Qt, Signal, Property

ROLES = ("title", "artist", "details", "coverUrl", "links", "foundAt", "source")


class TrackListModel(QAbstractListModel):
    countChanged = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._items: list[dict[str, Any]] = []
        self._roles = {Qt.ItemDataRole.UserRole + i + 1: name for i, name in enumerate(ROLES)}

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._items)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not 0 <= index.row() < len(self._items):
            return None
        name = self._roles.get(role)
        if name is None:
            return None
        return self._items[index.row()].get(name, "")

    def roleNames(self) -> dict[int, QByteArray]:
        return {role: QByteArray(name.encode()) for role, name in self._roles.items()}

    def set_items(self, items: list[dict[str, Any]]) -> None:
        self.beginResetModel()
        self._items = list(items)
        self.endResetModel()
        self.countChanged.emit()

    def item(self, row: int) -> dict[str, Any]:
        return self._items[row]

    def _count(self) -> int:
        return len(self._items)

    count = Property(int, _count, notify=countChanged)
