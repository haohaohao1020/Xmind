#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from enum import Enum, auto
from typing import Optional, List, Dict, Set
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsItem, QMenu
from PySide6.QtCore import Qt, QPointF, QRectF, QSizeF, Signal, QTimer, QEvent
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath,
    QPolygonF, QTransform, QImage, QPixmap, QAction, QKeySequence
)

from .models import (
    MindMapDocument, Node, Connection, NodeShape,
    ConnectionStyle, ArrowStyle, ConnectionStyleData
)
from .layout_engine import LayoutEngine, LayoutType
from .undo_stack import (
    UndoStack, AddNodeCommand, RemoveNodeCommand,
    ChangeNodePositionCommand, ChangeNodeTextCommand,
    ChangeNodeStyleCommand, BatchMoveNodesCommand
)
from utils.helpers import GeometryHelper


class CanvasMode(Enum):
    SELECT = auto()
    PAN = auto()
    ADD_NODE = auto()
    ADD_CONNECTION = auto()
    ZOOM = auto()
    EDIT_TEXT = auto()


class GraphicsNodeItem(QGraphicsItem):
    def __init__(self, node: Node, canvas: 'CanvasWidget'):
        super().__init__()
        self._node = node
        self._canvas = canvas
        self.setFlags(
            QGraphicsItem.ItemIsSelectable |
            QGraphicsItem.ItemIsMovable |
            QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setAcceptHoverEvents(True)
        self.setPos(node.position)
        self._old_pos = node.position

    @property
    def node(self) -> Node:
        return self._node

    def boundingRect(self) -> QRectF:
        size = self._node.size
        extra_right = 50
        style = self._node.style
        rect = QRectF(-size.width() / 2, -size.height() / 2, size.width(), size.height())
        if style.shadow_enabled:
            rect = rect.adjusted(
                0, 0,
                style.shadow_offset.x() + 5 + extra_right,
                style.shadow_offset.y() + 5
            )
        else:
            rect = rect.adjusted(0, 0, extra_right, 0)
        return rect

    def shape(self) -> QPainterPath:
        size = self._node.size
        rect = QRectF(-size.width() / 2, -size.height() / 2, size.width(), size.height())
        path = QPainterPath()
        shape = self._node.style.shape

        if shape == NodeShape.RECTANGLE:
            path.addRect(rect)
        elif shape == NodeShape.ROUNDED_RECTANGLE:
            path.addRoundedRect(rect, self._node.style.corner_radius, self._node.style.corner_radius)
        elif shape == NodeShape.ELLIPSE:
            path.addEllipse(rect)
        elif shape == NodeShape.DIAMOND:
            path.moveTo(0, -size.height() / 2)
            path.lineTo(size.width() / 2, 0)
            path.lineTo(0, size.height() / 2)
            path.lineTo(-size.width() / 2, 0)
            path.closeSubpath()
        elif shape == NodeShape.PARALLELOGRAM:
            offset = size.width() * 0.15
            path.moveTo(-size.width() / 2 + offset, -size.height() / 2)
            path.lineTo(size.width() / 2, -size.height() / 2)
            path.lineTo(size.width() / 2 - offset, size.height() / 2)
            path.lineTo(-size.width() / 2, size.height() / 2)
            path.closeSubpath()
        elif shape == NodeShape.HEXAGON:
            w, h = size.width(), size.height()
            offset = w * 0.25
            path.moveTo(-w / 2 + offset, -h / 2)
            path.lineTo(w / 2 - offset, -h / 2)
            path.lineTo(w / 2, 0)
            path.lineTo(w / 2 - offset, h / 2)
            path.lineTo(-w / 2 + offset, h / 2)
            path.lineTo(-w / 2, 0)
            path.closeSubpath()
        else:
            path.addRoundedRect(rect, self._node.style.corner_radius, self._node.style.corner_radius)
        return path

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        style = self._node.style
        size = self._node.size
        rect = QRectF(-size.width() / 2, -size.height() / 2, size.width(), size.height())
        path = self.shape()

        if style.shadow_enabled:
            shadow_color = QColor(style.shadow_color)
            shadow_color.setAlpha(80)
            painter.save()
            painter.translate(style.shadow_offset)
            painter.fillPath(path, QBrush(shadow_color))
            painter.restore()

        if style.gradient_enabled:
            from PySide6.QtGui import QLinearGradient
            gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
            gradient.setColorAt(0.0, style.background_color)
            gradient.setColorAt(1.0, style.gradient_color)
            painter.fillPath(path, QBrush(gradient))
        else:
            painter.fillPath(path, QBrush(style.background_color))

        pen = QPen(style.border_color, style.border_width)
        if self.isSelected():
            pen.setColor(QColor(100, 180, 255))
            pen.setWidth(3)
            pen.setStyle(Qt.DashLine)
        painter.setPen(pen)
        painter.drawPath(path)

        painter.setPen(QPen(style.text_color))
        painter.setFont(style.font)

        text_rect = rect.adjusted(style.padding, style.padding, -style.padding, -style.padding)

        if self._node.metadata.emoji:
            text = f"{self._node.metadata.emoji} {self._node.text}"
        else:
            text = self._node.text

        painter.drawText(text_rect, Qt.AlignCenter | Qt.TextWordWrap, text)

        self._draw_add_button(painter, rect)

        if not self._node.is_leaf:
            self._draw_collapse_button(painter, rect)

        if self._node.metadata.completed:
            self._draw_completed_marker(painter, rect)

    def _draw_add_button(self, painter: QPainter, rect: QRectF):
        btn_size = 18
        btn_x = rect.right() + 5
        btn_y = rect.center().y() - btn_size / 2

        painter.save()
        painter.setBrush(QBrush(QColor(100, 180, 255)))
        painter.setPen(QPen(QColor(70, 130, 180), 1))
        painter.drawEllipse(btn_x, btn_y, btn_size, btn_size)

        painter.setPen(QPen(QColor(255, 255, 255), 2))
        center_x = btn_x + btn_size / 2
        center_y = btn_y + btn_size / 2
        painter.drawLine(center_x - 5, center_y, center_x + 5, center_y)
        painter.drawLine(center_x, center_y - 5, center_x, center_y + 5)
        painter.restore()

    def _draw_collapse_button(self, painter: QPainter, rect: QRectF):
        btn_size = 16
        btn_x = rect.right() + btn_size + 10
        btn_y = rect.center().y() - btn_size / 2

        painter.save()
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.setPen(QPen(QColor(100, 100, 100), 1))
        painter.drawEllipse(btn_x, btn_y, btn_size, btn_size)

        painter.setPen(QPen(QColor(100, 100, 100), 2))
        center_x = btn_x + btn_size / 2
        center_y = btn_y + btn_size / 2
        painter.drawLine(center_x - 4, center_y, center_x + 4, center_y)
        if not self._node.is_collapsed:
            painter.drawLine(center_x, center_y - 4, center_x, center_y + 4)
        painter.restore()

    def _draw_completed_marker(self, painter: QPainter, rect: QRectF):
        marker_size = 20
        painter.save()
        painter.setBrush(QBrush(QColor(80, 200, 120)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(rect.left() - 10, rect.top() - 10, marker_size, marker_size)

        painter.setPen(QPen(QColor(255, 255, 255), 2))
        x, y = rect.left() - 10, rect.top() - 10
        painter.drawLine(x + 5, y + 10, x + 8, y + 13)
        painter.drawLine(x + 8, y + 13, x + 15, y + 6)
        painter.restore()

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionHasChanged:
            new_pos = value
            if self._node.position != new_pos:
                self._canvas.on_node_position_changed(self._node, new_pos)
        return super().itemChange(change, value)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self._is_on_collapse_button(event.pos()):
                self._canvas._toggle_collapse(self._node)
                event.accept()
                return
            elif self._is_on_add_button(event.pos()):
                self._canvas.add_node(self._node)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._canvas.start_edit_node_text(self._node)
        super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event):
        self._canvas.show_node_context_menu(self._node, event.screenPos())

    def _is_on_collapse_button(self, pos: QPointF) -> bool:
        if self._node.is_leaf:
            return False
        size = self._node.size
        btn_size = 16
        btn_x = size.width() / 2 + btn_size + 10
        btn_y = -btn_size / 2
        btn_rect = QRectF(btn_x, btn_y, btn_size, btn_size)
        return btn_rect.contains(pos)

    def _is_on_add_button(self, pos: QPointF) -> bool:
        size = self._node.size
        btn_size = 18
        btn_x = size.width() / 2 + 5
        btn_y = -btn_size / 2
        btn_rect = QRectF(btn_x, btn_y, btn_size, btn_size)
        return btn_rect.contains(pos)


class GraphicsConnectionItem(QGraphicsItem):
    def __init__(self, connection: Connection, canvas: 'CanvasWidget'):
        super().__init__()
        self._connection = connection
        self._canvas = canvas
        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.setAcceptHoverEvents(True)
        self.setZValue(-1)

    @property
    def connection(self) -> Connection:
        return self._connection

    def boundingRect(self) -> QRectF:
        src = self._connection.source
        tgt = self._connection.target
        if not src or not tgt:
            return QRectF(0, 0, 100, 100)
        src_rect = src.bounding_rect
        tgt_rect = tgt.bounding_rect
        rect = src_rect.united(tgt_rect)
        return rect.adjusted(-20, -20, 20, 20)

    def shape(self) -> QPainterPath:
        return self._connection.get_path()

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.Antialiasing)

        path = self._connection.get_path()
        if path.isEmpty():
            return

        style = self._connection.style

        pen = QPen(style.line_color, style.line_width)
        if style.style == ConnectionStyle.DASHED:
            pen.setStyle(Qt.DashLine)
        elif style.style == ConnectionStyle.DOTTED:
            pen.setStyle(Qt.DotLine)

        if self.isSelected():
            pen.setColor(QColor(100, 180, 255))
            pen.setWidth(style.line_width + 1)

        painter.setPen(pen)
        painter.drawPath(path)

        if style.end_arrow != ArrowStyle.NONE:
            self._draw_arrow(painter, path.pointAtPercent(1.0), path.pointAtPercent(0.95), style.end_arrow, style.line_color)

        if style.start_arrow != ArrowStyle.NONE:
            self._draw_arrow(painter, path.pointAtPercent(0.0), path.pointAtPercent(0.05), style.start_arrow, style.line_color)

    def _draw_arrow(self, painter: QPainter, end: QPointF, prev: QPointF, arrow_style: ArrowStyle, color: QColor):
        dx = end.x() - prev.x()
        dy = end.y() - prev.y()
        angle = 180 + 180 / 3.14159 * 1.5708

        import math
        angle = math.atan2(dy, dx)
        arrow_size = 10
        arrow_angle = math.pi / 6

        p1 = QPointF(
            end.x() - arrow_size * math.cos(angle + arrow_angle),
            end.y() - arrow_size * math.sin(angle + arrow_angle)
        )
        p2 = QPointF(
            end.x() - arrow_size * math.cos(angle - arrow_angle),
            end.y() - arrow_size * math.sin(angle - arrow_angle)
        )

        painter.save()
        painter.setBrush(QBrush(color))
        painter.setPen(Qt.NoPen)

        if arrow_style == ArrowStyle.ARROW or arrow_style == ArrowStyle.TRIANGLE:
            polygon = QPolygonF([end, p1, p2])
            painter.drawPolygon(polygon)
        elif arrow_style == ArrowStyle.DIAMOND:
            center = QPointF(
                end.x() - arrow_size * 0.6 * math.cos(angle),
                end.y() - arrow_size * 0.6 * math.sin(angle)
            )
            p3 = QPointF(
                end.x() - arrow_size * 1.2 * math.cos(angle),
                end.y() - arrow_size * 1.2 * math.sin(angle)
            )
            polygon = QPolygonF([end, p1, p3, p2])
            painter.drawPolygon(polygon)
        elif arrow_style == ArrowStyle.CIRCLE:
            radius = arrow_size / 2
            center = QPointF(
                end.x() - arrow_size * 0.5 * math.cos(angle),
                end.y() - arrow_size * 0.5 * math.sin(angle)
            )
            painter.drawEllipse(center, radius, radius)

        painter.restore()

    def update_position(self):
        self.update()


class CanvasWidget(QGraphicsView):
    node_selected = Signal(object)
    node_deselected = Signal()
    document_changed = Signal()
    mode_changed = Signal(object)
    zoom_changed = Signal(float)
    nodes_selected = Signal(list)
    node_double_clicked = Signal(object)

    def __init__(self, document: Optional[MindMapDocument] = None, theme_manager=None, event_bus=None, parent=None):
        super().__init__(parent)
        self._document: Optional[MindMapDocument] = None
        self._theme_manager = theme_manager
        self._event_bus = event_bus
        self._mode: CanvasMode = CanvasMode.SELECT
        self._zoom_factor: float = 1.0
        self._min_zoom: float = 0.1
        self._max_zoom: float = 5.0
        self._snap_to_grid: bool = True
        self._grid_size: int = 20
        self._show_grid: bool = True
        self._show_guides: bool = True
        self._undo_stack: UndoStack = UndoStack()
        self._layout_engine: LayoutEngine = LayoutEngine()
        self._node_items: Dict[str, GraphicsNodeItem] = {}
        self._connection_items: Dict[str, GraphicsConnectionItem] = {}
        self._is_panning: bool = False
        self._pan_start: QPointF = QPointF()
        self._selection_rect_start: QPointF = QPointF()
        self._is_selecting: bool = False
        self._guide_lines: List[float] = []
        self._moving_nodes: List[Node] = []
        self._moving_nodes_old_positions: List[QPointF] = []
        self._editing_node: Optional[Node] = None

        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHints(
            QPainter.Antialiasing |
            QPainter.SmoothPixmapTransform |
            QPainter.TextAntialiasing
        )
        self.setViewportUpdateMode(QGraphicsView.SmartViewportUpdate)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

        self._background_color = QColor(250, 250, 250)

        if document:
            self.set_document(document)

        self.node_selected.connect(self._on_node_selected_signal)
        self.node_deselected.connect(self._on_node_deselected_signal)

    @property
    def document(self) -> Optional[MindMapDocument]:
        return self._document

    @property
    def mode(self) -> CanvasMode:
        return self._mode

    @property
    def zoom_factor(self) -> float:
        return self._zoom_factor

    @property
    def undo_stack(self) -> Optional[UndoStack]:
        return self._undo_stack

    @undo_stack.setter
    def undo_stack(self, value: Optional[UndoStack]):
        self._undo_stack = value

    @property
    def layout_engine(self) -> LayoutEngine:
        return self._layout_engine

    def set_document(self, document: MindMapDocument) -> None:
        self._document = document
        self._layout_engine.set_document(document)
        self._rebuild_scene()
        self._background_color = document.canvas_background.get('color', QColor(250, 250, 250))
        self.setBackgroundBrush(QBrush(self._background_color))
        self.document_changed.emit()

    def set_mode(self, mode: CanvasMode) -> None:
        self._mode = mode
        if mode == CanvasMode.SELECT:
            self.setDragMode(QGraphicsView.NoDrag)
            self.setCursor(Qt.ArrowCursor)
        elif mode == CanvasMode.PAN:
            self.setDragMode(QGraphicsView.ScrollHandDrag)
            self.setCursor(Qt.OpenHandCursor)
        elif mode == CanvasMode.ADD_NODE:
            self.setDragMode(QGraphicsView.NoDrag)
            self.setCursor(Qt.CrossCursor)
        elif mode == CanvasMode.ZOOM:
            self.setDragMode(QGraphicsView.NoDrag)
            self.setCursor(Qt.SizeAllCursor)

        self.mode_changed.emit(mode)

    def set_zoom(self, factor: float) -> None:
        factor = max(self._min_zoom, min(self._max_zoom, factor))
        if factor != self._zoom_factor:
            scale = factor / self._zoom_factor
            self.scale(scale, scale)
            self._zoom_factor = factor
            self.zoom_changed.emit(self._zoom_factor)

    def _on_node_selected_signal(self, node: Node) -> None:
        selected = self.get_selected_nodes()
        self.nodes_selected.emit(selected)

    def _on_node_deselected_signal(self) -> None:
        self.nodes_selected.emit([])

    def zoom_in(self, factor: float = 1.2) -> None:
        self.set_zoom(self._zoom_factor * factor)

    def zoom_out(self, factor: float = 0.8) -> None:
        self.set_zoom(self._zoom_factor * factor)

    def reset_zoom(self) -> None:
        self.set_zoom(1.0)

    def fit_to_view(self) -> None:
        if not self._document:
            return

        nodes = self._document.get_all_visible_nodes()
        if not nodes:
            return

        rect = nodes[0].bounding_rect
        for node in nodes[1:]:
            rect = rect.united(node.bounding_rect)

        rect = rect.adjusted(-50, -50, 50, 50)
        self.fitInView(rect, Qt.KeepAspectRatio)

        transform = self.transform()
        self._zoom_factor = transform.m11()

    def center_on_node(self, node: Node) -> None:
        if node.id in self._node_items:
            item = self._node_items[node.id]
            self.centerOn(item)

    def add_node(self, parent: Optional[Node] = None, position: Optional[QPointF] = None, text: str = "新主题") -> Optional[Node]:
        if not self._document:
            return None

        if parent is None and self._document.root_node is None:
            pos = position or QPointF(0, 0)
            node = Node(text, pos)
            self._document.root_node = node
        elif parent is not None:
            pos = position or self._get_default_child_position(parent)
            node = Node(text, pos)
            parent.add_child(node)

            if self._document.root_node:
                self._apply_theme_to_node(node)
                width, height = GeometryHelper.calculate_node_size(text, node.style.font, node.style.padding)
                node.size = QRectF(0, 0, width, height)

                existing_conn = self._document.get_connection(parent.id, node.id)
                if not existing_conn:
                    conn = Connection(parent, node)
                    self._document.add_connection(conn)
                    self._add_connection_to_scene(conn)

        if self._undo_stack:
            self._undo_stack.push(AddNodeCommand(self._document, parent, node))

        self._add_node_to_scene(node)
        self.clear_selection()
        self.select_node(node)
        self.document_changed.emit()
        return node

    def remove_node(self, node: Node) -> bool:
        if not self._document or node.is_root:
            return False

        if self._undo_stack:
            self._undo_stack.push(RemoveNodeCommand(self._document, node))
        else:
            if node.parent:
                node.parent.remove_child(node)

        self._remove_node_from_scene(node)
        self.document_changed.emit()
        return True

    def select_node(self, node: Node, append: bool = False) -> None:
        if not append:
            self.clear_selection()

        if node.id in self._node_items:
            self._node_items[node.id].setSelected(True)
            node.is_selected = True

        self.node_selected.emit(node)

    def select_nodes(self, nodes: List[Node]) -> None:
        self.clear_selection()
        for node in nodes:
            if node.id in self._node_items:
                self._node_items[node.id].setSelected(True)
                node.is_selected = True

        if nodes:
            self.node_selected.emit(nodes[0])

    def clear_selection(self) -> None:
        for node in self._document.get_all_nodes() if self._document else []:
            node.is_selected = False

        for item in self._node_items.values():
            item.setSelected(False)

        self.node_deselected.emit()

    def get_selected_nodes(self) -> List[Node]:
        return [node for node in (self._document.get_all_nodes() if self._document else []) if node.is_selected]

    def start_edit_node_text(self, node: Node) -> None:
        from PySide6.QtWidgets import QTextEdit
        from PySide6.QtGui import QTextCursor

        self._editing_node = node

        if node.id not in self._node_items:
            return

        item = self._node_items[node.id]
        size = node.size
        local_rect = QRectF(-size.width() / 2, -size.height() / 2, size.width(), size.height())
        scene_rect = item.mapRectToScene(local_rect)

        self._text_edit = QTextEdit()
        self._text_edit.setPlainText(node.text)
        self._text_edit.setFont(node.style.font)
        self._text_edit.setAlignment(Qt.AlignCenter)
        self._text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._text_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._text_edit.setFrameStyle(QTextEdit.NoFrame)
        self._text_edit.setStyleSheet(f"""
            QTextEdit {{
                background-color: rgba(255, 255, 255, 250);
                border: 2px solid {node.style.border_color.name()};
                border-radius: 8px;
                padding: {node.style.padding}px;
                color: {node.style.text_color.name()};
            }}
        """)

        proxy = self._scene.addWidget(self._text_edit)
        proxy.setPos(scene_rect.topLeft())
        proxy.setMinimumSize(local_rect.size())
        proxy.setZValue(1000)

        self._text_edit.resize(local_rect.size().toSize())
        self._text_edit.setFocus()
        cursor = self._text_edit.textCursor()
        cursor.select(QTextCursor.Document)
        self._text_edit.setTextCursor(cursor)

        self._old_text = node.text

        self._text_edit.focusOutEvent = lambda e: self._finish_edit_node_text(node, self._text_edit.toPlainText())
        self._text_edit.installEventFilter(self)

    def eventFilter(self, obj, event):
        if hasattr(self, '_text_edit') and obj == self._text_edit:
            if event.type() == QEvent.Type.KeyPress:
                if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                    if not (event.modifiers() & Qt.ShiftModifier):
                        if hasattr(self, '_editing_node') and self._editing_node:
                            self._finish_edit_node_text(self._editing_node, self._text_edit.toPlainText())
                        return True
                elif event.key() == Qt.Key_Escape:
                    if hasattr(self, '_editing_node') and self._editing_node:
                        self._finish_edit_node_text(self._editing_node, self._old_text, save=False)
                    return True
        return super().eventFilter(obj, event)

    def _finish_edit_node_text(self, node: Node, new_text: str, save: bool = True) -> None:
        if not hasattr(self, '_text_edit') or self._text_edit is None:
            return

        try:
            if save and new_text.strip() and new_text != self._old_text:
                from core.undo_stack import ChangeNodeTextCommand
                cmd = ChangeNodeTextCommand(node, self._old_text, new_text)
                self._undo_stack.push(cmd)
                node.text = new_text

                width, height = GeometryHelper.calculate_node_size(
                    new_text, node.style.font, node.style.padding
                )
                node.size = QRectF(0, 0, width, height)

                if node.id in self._node_items:
                    self._node_items[node.id].update()
                    self._update_connections_for_node(node)

                self._document.set_modified()
        finally:
            if hasattr(self, '_text_edit') and self._text_edit:
                self._scene.removeItem(self._text_edit.graphicsProxyWidget())
                self._text_edit.deleteLater()
                self._text_edit = None
            self._editing_node = None

    def on_node_position_changed(self, node: Node, new_pos: QPointF) -> None:
        if self._snap_to_grid:
            new_pos = GeometryHelper.snap_to_grid(new_pos, self._grid_size)

        if self._show_guides and self._moving_nodes:
            alignments = GeometryHelper.get_aligned_positions(
                [n for n in self._document.get_all_nodes() if n != node]
            )
            if node.id in alignments:
                new_pos = alignments[node.id]

        node.position = new_pos
        self._update_connections_for_node(node)

        if self._document:
            self._document.set_modified()

    def show_node_context_menu(self, node: Node, global_pos) -> None:
        menu = QMenu(self)

        add_child_act = QAction("添加子主题", self)
        add_child_act.triggered.connect(lambda: self.add_node(node))
        menu.addAction(add_child_act)

        add_sibling_act = QAction("添加兄弟主题", self)
        add_sibling_act.triggered.connect(lambda: self.add_node(node.parent, self._get_default_child_position(node.parent, offset=1)))
        menu.addAction(add_sibling_act)

        menu.addSeparator()

        edit_act = QAction("编辑文本", self)
        edit_act.triggered.connect(lambda: self.start_edit_node_text(node))
        menu.addAction(edit_act)

        duplicate_act = QAction("复制节点", self)
        duplicate_act.triggered.connect(lambda: self._duplicate_node(node))
        menu.addAction(duplicate_act)

        delete_act = QAction("删除节点", self)
        delete_act.triggered.connect(lambda: self.remove_node(node))
        delete_act.setEnabled(not node.is_root)
        menu.addAction(delete_act)

        menu.addSeparator()

        collapse_act = QAction("折叠/展开", self)
        collapse_act.triggered.connect(lambda: self._toggle_collapse(node))
        collapse_act.setEnabled(not node.is_leaf)
        menu.addAction(collapse_act)

        menu.exec(global_pos)

    def wheelEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            if event.angleDelta().y() > 0:
                self.zoom_in()
            else:
                self.zoom_out()
            event.accept()
        else:
            super().wheelEvent(event)

    def mousePressEvent(self, event):
        scene_pos = self.mapToScene(event.pos())

        if event.button() == Qt.MiddleButton or (event.button() == Qt.LeftButton and event.modifiers() & Qt.AltModifier):
            self._is_panning = True
            self._pan_start = event.position()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return

        if self._mode == CanvasMode.ADD_NODE and event.button() == Qt.LeftButton:
            selected = self.get_selected_nodes()
            parent = selected[0] if selected else self._document.root_node if self._document else None
            self.add_node(parent, scene_pos)
            event.accept()
            return

        if self._mode == CanvasMode.SELECT and event.button() == Qt.LeftButton:
            item = self.itemAt(event.pos())
            if isinstance(item, GraphicsNodeItem):
                node = item.node
                if not node.is_selected:
                    if not event.modifiers() & Qt.ControlModifier:
                        self.clear_selection()
                    self.select_node(node, append=event.modifiers() & Qt.ControlModifier)
            elif item is None:
                self._is_selecting = True
                self._selection_rect_start = scene_pos
                if not event.modifiers() & Qt.ControlModifier:
                    self.clear_selection()

        self._moving_nodes = self.get_selected_nodes()
        self._moving_nodes_old_positions = [n.position for n in self._moving_nodes]

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._is_panning:
            delta = event.position() - self._pan_start
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            self._pan_start = event.position()
            event.accept()
            return

        if self._is_selecting:
            scene_pos = self.mapToScene(event.pos())
            rect = QRectF(self._selection_rect_start, scene_pos).normalized()
            self._scene.setSelectionArea(rect, Qt.ItemSelectionMode.IntersectsItemShape)
            for item in self._node_items.values():
                item.node.is_selected = item.isSelected()
            event.accept()
            return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._is_panning:
            self._is_panning = False
            self.setCursor(Qt.ArrowCursor if self._mode == CanvasMode.SELECT else self.cursor())
            event.accept()
            return

        if self._is_selecting:
            self._is_selecting = False
            selected = self.get_selected_nodes()
            if selected:
                self.node_selected.emit(selected[0])
            event.accept()

        if self._moving_nodes and self._undo_stack:
            new_positions = [n.position for n in self._moving_nodes]
            moved = False
            for old, new in zip(self._moving_nodes_old_positions, new_positions):
                if old != new:
                    moved = True
                    break

            if moved and len(self._moving_nodes) > 1:
                self._undo_stack.push(BatchMoveNodesCommand(
                    self._moving_nodes,
                    self._moving_nodes_old_positions,
                    new_positions
                ))
            elif moved and len(self._moving_nodes) == 1:
                self._undo_stack.push(ChangeNodePositionCommand(
                    self._moving_nodes[0],
                    self._moving_nodes_old_positions[0],
                    new_positions[0]
                ))

            self._moving_nodes = []
            self._moving_nodes_old_positions = []

        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        scene_pos = self.mapToScene(event.pos())
        item = self.itemAt(event.pos())

        if item is None and self._mode == CanvasMode.SELECT:
            selected = self.get_selected_nodes()
            parent = selected[0] if selected else self._document.root_node if self._document else None
            self.add_node(parent, scene_pos)
            event.accept()
            return

        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space:
            if not event.isAutoRepeat():
                self._prev_mode = self._mode
                self.set_mode(CanvasMode.PAN)
        elif event.key() == Qt.Key_Escape:
            self.set_mode(CanvasMode.SELECT)
            self.clear_selection()
        elif event.key() == Qt.Key_Delete:
            for node in self.get_selected_nodes():
                if not node.is_root:
                    self.remove_node(node)
        elif event.key() == Qt.Key_Tab:
            selected = self.get_selected_nodes()
            if selected:
                self.add_node(selected[0])
            event.accept()
            return
        elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            selected = self.get_selected_nodes()
            if selected:
                parent = selected[0].parent
                if parent:
                    idx = parent.children.index(selected[0])
                    self.add_node(parent, self._get_default_child_position(parent, idx + 1))
            event.accept()
            return

        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if event.key() == Qt.Key_Space and not event.isAutoRepeat():
            if hasattr(self, '_prev_mode'):
                self.set_mode(self._prev_mode)

        super().keyReleaseEvent(event)

    def drawBackground(self, painter: QPainter, rect: QRectF):
        painter.fillRect(rect, self._background_color)

        if self._show_grid:
            painter.setPen(QPen(QColor(230, 230, 230), 1, Qt.DotLine))
            grid_size = self._grid_size * self._zoom_factor

            left = int(rect.left() / grid_size) * grid_size
            top = int(rect.top() / grid_size) * grid_size
            right = int(rect.right() / grid_size) * grid_size
            bottom = int(rect.bottom() / grid_size) * grid_size

            for x in range(int(left), int(right) + int(grid_size), int(grid_size)):
                painter.drawLine(x, rect.top(), x, rect.bottom())

            for y in range(int(top), int(bottom) + int(grid_size), int(grid_size)):
                painter.drawLine(rect.left(), y, rect.right(), y)

    def drawForeground(self, painter: QPainter, rect: QRectF):
        pass

    def _rebuild_scene(self) -> None:
        self._scene.clear()
        self._node_items.clear()
        self._connection_items.clear()

        if not self._document:
            return

        def add_node_recursive(node: Node):
            self._add_node_to_scene(node)
            for child in node.children:
                add_node_recursive(child)

        if self._document.root_node:
            add_node_recursive(self._document.root_node)

        for conn in self._document.connections:
            self._add_connection_to_scene(conn)

    def _add_node_to_scene(self, node: Node) -> None:
        item = GraphicsNodeItem(node, self)
        self._scene.addItem(item)
        self._node_items[node.id] = item

        for conn in self._document.connections if self._document else []:
            if conn.source == node or conn.target == node:
                self._update_connection(conn)

    def _remove_node_from_scene(self, node: Node) -> None:
        if node.id in self._node_items:
            self._scene.removeItem(self._node_items[node.id])
            del self._node_items[node.id]

        for child in node.children:
            self._remove_node_from_scene(child)

        conns_to_remove = []
        for conn_id, conn_item in self._connection_items.items():
            conn = conn_item.connection
            if conn.source == node or conn.target == node:
                conns_to_remove.append(conn_id)

        for conn_id in conns_to_remove:
            self._scene.removeItem(self._connection_items[conn_id])
            del self._connection_items[conn_id]

    def _add_connection_to_scene(self, conn: Connection) -> None:
        item = GraphicsConnectionItem(conn, self)
        self._scene.addItem(item)
        self._connection_items[conn.id] = item

    def _update_connections_for_node(self, node: Node) -> None:
        for conn_id, item in self._connection_items.items():
            conn = item.connection
            if conn.source == node or conn.target == node:
                item.update_position()

    def _update_connection(self, conn: Connection) -> None:
        if conn.id in self._connection_items:
            self._connection_items[conn.id].update_position()

    def _get_default_child_position(self, parent: Node, index: int = -1) -> QPointF:
        if not parent:
            return QPointF(0, 0)

        children = parent.children
        if index == -1:
            index = len(children)

        config = self._layout_engine.config
        offset = (index - len(children) / 2) * (config.node_height + config.vertical_spacing)

        return QPointF(
            parent.position.x() + config.level_spacing,
            parent.position.y() + offset
        )

    def _apply_theme_to_node(self, node: Node) -> None:
        from .themes import ThemeManager
        theme_manager = ThemeManager()
        theme = theme_manager.current_theme
        if theme:
            theme.apply_to_node(node, node.depth)

    def _duplicate_node(self, node: Node) -> None:
        if not self._document:
            return

        cloned = node.clone()
        if node.parent:
            node.parent.add_child(cloned)
            pos = cloned.position
            cloned.position = QPointF(pos.x() + 30, pos.y() + 30)
            self._add_node_to_scene(cloned)
            self.clear_selection()
            self.select_node(cloned)

            if self._undo_stack:
                self._undo_stack.push(AddNodeCommand(self._document, node.parent, cloned))

            self.document_changed.emit()

    def _toggle_collapse(self, node: Node) -> None:
        node.is_collapsed = not node.is_collapsed

        if node.is_collapsed:
            for descendant in node.get_all_visible_descendants():
                if descendant.id in self._node_items:
                    self._node_items[descendant.id].setVisible(False)
        else:
            def show_recursive(n):
                if n.id in self._node_items:
                    self._node_items[n.id].setVisible(True)
                for child in n.children:
                    if not child.is_collapsed:
                        show_recursive(child)
                    elif child.id in self._node_items:
                        self._node_items[child.id].setVisible(True)

            for child in node.children:
                show_recursive(child)

        if self._document:
            self._document.set_modified()

    def set_grid_visible(self, visible: bool) -> None:
        self._show_grid = visible
        self.update()

    def set_guides_visible(self, visible: bool) -> None:
        self._show_guides = visible

    def set_snap_to_grid(self, enabled: bool) -> None:
        self._snap_to_grid = enabled

    def set_background_color(self, color: QColor) -> None:
        self._background_color = color
        self.setBackgroundBrush(QBrush(color))
        self.update()

    def take_screenshot(self, rect: Optional[QRectF] = None) -> QImage:
        if rect is None:
            nodes = self._document.get_all_visible_nodes() if self._document else []
            if nodes:
                rect = nodes[0].bounding_rect
                for node in nodes[1:]:
                    rect = rect.united(node.bounding_rect)
                rect = rect.adjusted(-50, -50, 50, 50)
            else:
                rect = QRectF(-200, -200, 400, 400)

        image = QImage(rect.size().toSize(), QImage.Format_ARGB32)
        image.fill(Qt.transparent)

        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(-rect.topLeft())
        self._scene.render(painter)
        painter.end()

        return image

    def get_zoom(self) -> float:
        return self._zoom_factor

    def zoom_to_fit(self) -> None:
        self.fit_to_view()

    def set_grid_size(self, size: int) -> None:
        self._grid_size = max(5, min(100, size))
        self.update()

    def select_all(self) -> None:
        if self._document:
            nodes = self._document.get_all_visible_nodes()
            self.select_nodes(nodes)

    def refresh_from_document(self) -> None:
        if not self._document:
            return

        self._node_items.clear()
        self._connection_items.clear()
        self._scene.clear()

        for node in self._document.get_all_nodes():
            self._add_node_to_scene(node)

        for connection in self._document.connections:
            self._add_connection_to_scene(connection)

        self.update()

    def highlight_nodes(self, nodes: List[Node]) -> None:
        self.clear_selection()
        if nodes:
            self.select_nodes(nodes)

    def apply_layout(self, layout_type: LayoutType) -> None:
        if not self._document or not self._document.root_node:
            return

        layout_engine = LayoutEngine()

        moves = []
        old_positions = {}

        nodes = self._document.get_all_nodes()
        for node in nodes:
            old_positions[node.id] = QPointF(node.position)

        layout_engine.apply_layout(self._document, layout_type)

        for node in nodes:
            if node.id in old_positions and node.position != old_positions[node.id]:
                moves.append((node, old_positions[node.id], QPointF(node.position)))

        if moves and self._undo_stack:
            batch_cmd = BatchMoveNodesCommand(
                [m[0] for m in moves],
                [m[1] for m in moves],
                [m[2] for m in moves]
            )
            self._undo_stack.push(batch_cmd)

        self.refresh_from_document()
        self._document.set_modified()

    def update_scene(self) -> None:
        self.refresh_from_document()

    def start_edit_node(self, node: Node) -> None:
        self.start_edit_node_text(node)

    def set_selected_node(self, node: Node) -> None:
        self.select_node(node)

    def update_node_item(self, node: Node) -> None:
        if node.id in self._node_items:
            self._node_items[node.id].update()

        parent = node.parent
        while parent:
            if parent.id in self._node_items:
                self._node_items[parent.id].update()
            parent = parent.parent

        for child in node.children:
            if child.id in self._node_items:
                self._node_items[child.id].update()

        self._update_connections_for_node(node)

    def add_node_item(self, node: Node) -> None:
        self._add_node_to_scene(node)
        if node.parent:
            self._rebuild_connections_for_node(node.parent)

    def _rebuild_connections_for_node(self, node: Node) -> None:
        for child in node.children:
            conn = self._document.get_connection(node.id, child.id)
            if not conn:
                from core.models import Connection
                conn = Connection(node.id, child.id)
                self._document.add_connection(conn)
            if conn.id not in self._connection_items:
                self._add_connection_to_scene(conn)
            self._rebuild_connections_for_node(child)
