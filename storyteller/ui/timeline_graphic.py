from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QBrush, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
)

from storyteller.engine.timeline import TimelineReport


class TimelineGraphicView(QGraphicsView):
    scene_selected = Signal(str)

    CARD_WIDTH = 224
    CARD_HEIGHT = 112
    CARD_GAP = 54

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("timelineGraphic")
        self._graphics_scene = QGraphicsScene(self)
        self.setScene(self._graphics_scene)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._card_centers: list[QPointF] = []
        self._card_paths: list[str] = []

    @property
    def card_count(self) -> int:
        return len(self._card_paths)

    @property
    def card_paths(self) -> tuple[str, ...]:
        return tuple(self._card_paths)

    def clear_timeline(self) -> None:
        self.set_report(TimelineReport(scenes=(), gaps=()))

    def card_center(self, index: int) -> QPointF:
        return QPointF(self._card_centers[index])

    def set_report(self, report: TimelineReport) -> None:
        self._graphics_scene.clear()
        self._card_centers.clear()
        self._card_paths.clear()
        palette = self.palette()
        background = palette.window().color()
        surface = palette.base().color()
        text = palette.text().color()
        secondary = palette.windowText().color()
        accent = palette.highlight().color()
        accent.setAlpha(255)
        warning = QColor("#C78B1E")
        danger = QColor("#C75C5C")

        self._graphics_scene.setBackgroundBrush(QBrush(background))
        if not report.scenes:
            empty = self._graphics_scene.addText("No scenes to show yet.")
            empty.setDefaultTextColor(text)
            empty.setFont(QFont("Segoe UI", 16))
            empty.setPos(28, 28)
            self.setSceneRect(0, 0, max(420, self.viewport().width()), 160)
            return

        step = self.CARD_WIDTH + self.CARD_GAP
        timeline_y = 180
        line_start = 30
        line_end = line_start + step * (len(report.scenes) - 1)
        timeline_line = QGraphicsLineItem(
            line_start,
            timeline_y,
            line_end + self.CARD_WIDTH,
            timeline_y,
        )
        timeline_line.setPen(QPen(accent, 4))
        self._graphics_scene.addItem(timeline_line)

        previous_day: int | None = None
        for index, scene in enumerate(report.scenes):
            center_x = line_start + index * step + self.CARD_WIDTH / 2
            card_x = center_x - self.CARD_WIDTH / 2
            above = index % 2 == 0
            card_y = timeline_y - self.CARD_HEIGHT - 36 if above else timeline_y + 36
            if scene.warnings:
                border_color = warning
            else:
                border_color = accent

            card = QGraphicsRectItem(
                QRectF(card_x, card_y, self.CARD_WIDTH, self.CARD_HEIGHT)
            )
            card.setBrush(QBrush(surface))
            card.setPen(QPen(border_color, 2.5))
            card.setData(0, str(scene.entity.path))
            card.setToolTip(
                "\n".join(scene.warnings)
                if scene.warnings
                else "Open scene in the editor"
            )
            self._graphics_scene.addItem(card)

            connector_y = card_y + self.CARD_HEIGHT if above else card_y
            connector = QGraphicsLineItem(
                center_x,
                connector_y,
                center_x,
                timeline_y,
            )
            connector.setPen(QPen(border_color, 2))
            connector.setData(0, str(scene.entity.path))
            self._graphics_scene.addItem(connector)

            marker = QGraphicsEllipseItem(
                center_x - 10,
                timeline_y - 10,
                20,
                20,
            )
            marker.setBrush(QBrush(border_color))
            marker.setPen(QPen(background, 2))
            marker.setData(0, str(scene.entity.path))
            marker.setToolTip(f"Open {scene.entity.title}")
            self._graphics_scene.addItem(marker)

            day_text = self._add_text(
                f"DAY {scene.display_day}",
                card_x + 12,
                card_y + 9,
                self.CARD_WIDTH - 24,
                10,
                text,
                bold=True,
            )
            day_text.setData(0, str(scene.entity.path))

            title_text = self._add_text(
                scene.entity.title,
                card_x + 12,
                card_y + 29,
                self.CARD_WIDTH - 24,
                13,
                text,
                bold=True,
            )
            title_text.setData(0, str(scene.entity.path))

            pov = str(scene.entity.metadata.get("pov", "")).strip() or "No POV"
            characters = self._metadata_count(
                scene.entity.metadata.get("characters")
            )
            locations = self._metadata_count(
                scene.entity.metadata.get("locations")
            )
            metadata_text = self._add_text(
                f"{pov}  |  {characters} character(s)  |  "
                f"{locations} location(s)",
                card_x + 12,
                card_y + 57,
                self.CARD_WIDTH - 24,
                9,
                secondary,
            )
            metadata_text.setData(0, str(scene.entity.path))

            footer = (
                f"{len(scene.warnings)} warning(s)"
                if scene.warnings
                else "Ready"
            )
            footer_color = danger if scene.warnings else accent
            footer_text = self._add_text(
                footer,
                card_x + 12,
                card_y + 86,
                self.CARD_WIDTH - 24,
                9,
                footer_color,
                bold=True,
            )
            footer_text.setData(0, str(scene.entity.path))

            if (
                previous_day is not None
                and scene.story_day is not None
                and scene.story_day - previous_day > 1
            ):
                start = previous_day + 1
                end = scene.story_day - 1
                gap_label = str(start) if start == end else f"{start}-{end}"
                gap_text = self._add_text(
                    f"Gap: day {gap_label}",
                    center_x - step + 8,
                    timeline_y - 25,
                    step - 16,
                    9,
                    warning,
                    bold=True,
                )
                gap_text.setTextWidth(step - 16)

            previous_day = scene.story_day
            self._card_centers.append(
                QPointF(center_x, card_y + self.CARD_HEIGHT / 2)
            )
            self._card_paths.append(str(scene.entity.path))

        scene_width = line_end + self.CARD_WIDTH + 60
        self.setSceneRect(0, 0, max(scene_width, self.viewport().width()), 340)
        self.centerOn(0, timeline_y)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            for item in self.items(event.position().toPoint()):
                path = item.data(0)
                if isinstance(path, str) and path:
                    self.scene_selected.emit(path)
                    return
        super().mouseReleaseEvent(event)

    def _add_text(
        self,
        text: str,
        x: float,
        y: float,
        width: float,
        point_size: int,
        color: QColor,
        bold: bool = False,
    ) -> QGraphicsTextItem:
        item = QGraphicsTextItem()
        font = QFont("Segoe UI", point_size)
        font.setBold(bold)
        item.setFont(font)
        item.setDefaultTextColor(color)
        item.setPlainText(text)
        item.setTextWidth(width)
        item.setPos(x, y)
        self._graphics_scene.addItem(item)
        return item

    @staticmethod
    def _metadata_count(value) -> int:
        if isinstance(value, (list, tuple, set)):
            return sum(bool(str(item).strip()) for item in value)
        return int(bool(str(value).strip())) if value is not None else 0
