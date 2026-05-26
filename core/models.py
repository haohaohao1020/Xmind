#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QBrush, QPen, QPainterPath
import uuid
import time


class NodeShape(Enum):
    RECTANGLE = auto()
    ROUNDED_RECTANGLE = auto()
    ELLIPSE = auto()
    DIAMOND = auto()
    CLOUD = auto()
    PARALLELOGRAM = auto()
    HEXAGON = auto()


class ConnectionStyle(Enum):
    STRAIGHT = auto()
    CURVED = auto()
    ORTHOGONAL = auto()
    DASHED = auto()
    DOTTED = auto()


class ArrowStyle(Enum):
    NONE = auto()
    ARROW = auto()
    TRIANGLE = auto()
    DIAMOND = auto()
    CIRCLE = auto()


class Priority(Enum):
    LOW = 0
    MEDIUM = 1
    HIGH = 2
    URGENT = 3


@dataclass
class NodeStyle:
    background_color: QColor = field(default_factory=lambda: QColor(70, 130, 180))
    text_color: QColor = field(default_factory=lambda: QColor(255, 255, 255))
    border_color: QColor = field(default_factory=lambda: QColor(50, 100, 150))
    border_width: float = 2.0
    font: QFont = field(default_factory=lambda: QFont("Microsoft YaHei", 11))
    shape: NodeShape = NodeShape.ROUNDED_RECTANGLE
    corner_radius: int = 8
    padding: int = 12
    shadow_enabled: bool = True
    shadow_color: QColor = field(default_factory=lambda: QColor(0, 0, 0, 80))
    shadow_offset: QPointF = field(default_factory=lambda: QPointF(3, 3))
    gradient_enabled: bool = False
    gradient_color: QColor = field(default_factory=lambda: QColor(100, 160, 220))

    def clone(self) -> 'NodeStyle':
        new_style = NodeStyle()
        new_style.background_color = QColor(self.background_color)
        new_style.text_color = QColor(self.text_color)
        new_style.border_color = QColor(self.border_color)
        new_style.border_width = self.border_width
        new_style.font = QFont(self.font)
        new_style.shape = self.shape
        new_style.corner_radius = self.corner_radius
        new_style.padding = self.padding
        new_style.shadow_enabled = self.shadow_enabled
        new_style.shadow_color = QColor(self.shadow_color)
        new_style.shadow_offset = QPointF(self.shadow_offset)
        new_style.gradient_enabled = self.gradient_enabled
        new_style.gradient_color = QColor(self.gradient_color)
        return new_style


@dataclass
class ConnectionStyleData:
    line_color: QColor = field(default_factory=lambda: QColor(100, 100, 100))
    line_width: float = 2.0
    style: ConnectionStyle = ConnectionStyle.CURVED
    start_arrow: ArrowStyle = ArrowStyle.NONE
    end_arrow: ArrowStyle = ArrowStyle.ARROW
    curvature: float = 0.5

    def clone(self) -> 'ConnectionStyleData':
        new_style = ConnectionStyleData()
        new_style.line_color = QColor(self.line_color)
        new_style.line_width = self.line_width
        new_style.style = self.style
        new_style.start_arrow = self.start_arrow
        new_style.end_arrow = self.end_arrow
        new_style.curvature = self.curvature
        return new_style


@dataclass
class NodeMetaData:
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    priority: Priority = Priority.MEDIUM
    tags: List[str] = field(default_factory=list)
    deadline: Optional[float] = None
    completed: bool = False
    notes: str = ""
    attachments: List[str] = field(default_factory=list)
    hyperlinks: List[str] = field(default_factory=list)
    emoji: str = ""

    def clone(self) -> 'NodeMetaData':
        new_meta = NodeMetaData()
        new_meta.created_at = self.created_at
        new_meta.updated_at = time.time()
        new_meta.priority = self.priority
        new_meta.tags = self.tags.copy()
        new_meta.deadline = self.deadline
        new_meta.completed = self.completed
        new_meta.notes = self.notes
        new_meta.attachments = self.attachments.copy()
        new_meta.hyperlinks = self.hyperlinks.copy()
        new_meta.emoji = self.emoji
        return new_meta


class Node:
    def __init__(self, text: str = "", position: QPointF = QPointF(0, 0)):
        self._id: str = str(uuid.uuid4())
        self._text: str = text
        self._position: QPointF = QPointF(position)
        self._size: QRectF = QRectF(0, 0, 120, 50)
        self._parent: Optional['Node'] = None
        self._children: List['Node'] = []
        self._style: NodeStyle = NodeStyle()
        self._metadata: NodeMetaData = NodeMetaData()
        self._is_collapsed: bool = False
        self._is_selected: bool = False
        self._is_folded: bool = False
        self._layer_id: str = "default"
        self._html_content: str = ""
        self._document: Optional['MindMapDocument'] = None

    @property
    def document(self) -> Optional['MindMapDocument']:
        if self._document:
            return self._document
        if self._parent:
            return self._parent.document
        return None

    @document.setter
    def document(self, value: Optional['MindMapDocument']):
        self._document = value

    @property
    def id(self) -> str:
        return self._id

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value: str):
        self._text = value
        self._metadata.updated_at = time.time()

    @property
    def position(self) -> QPointF:
        return QPointF(self._position)

    @position.setter
    def position(self, value: QPointF):
        self._position = QPointF(value)
        self._metadata.updated_at = time.time()

    @property
    def size(self) -> QRectF:
        return QRectF(self._size)

    @size.setter
    def size(self, value: QRectF):
        self._size = QRectF(value)

    @property
    def parent(self) -> Optional['Node']:
        return self._parent

    @property
    def children(self) -> List['Node']:
        return self._children.copy()

    @property
    def style(self) -> NodeStyle:
        return self._style

    @style.setter
    def style(self, value: NodeStyle):
        self._style = value.clone()

    @property
    def metadata(self) -> NodeMetaData:
        return self._metadata

    @metadata.setter
    def metadata(self, value: NodeMetaData):
        self._metadata = value.clone()

    @property
    def is_collapsed(self) -> bool:
        return self._is_collapsed

    @is_collapsed.setter
    def is_collapsed(self, value: bool):
        self._is_collapsed = value

    @property
    def is_selected(self) -> bool:
        return self._is_selected

    @is_selected.setter
    def is_selected(self, value: bool):
        self._is_selected = value

    @property
    def is_folded(self) -> bool:
        return self._is_folded

    @is_folded.setter
    def is_folded(self, value: bool):
        self._is_folded = value

    @property
    def layer_id(self) -> str:
        return self._layer_id

    @layer_id.setter
    def layer_id(self, value: str):
        self._layer_id = value

    @property
    def html_content(self) -> str:
        return self._html_content

    @html_content.setter
    def html_content(self, value: str):
        self._html_content = value

    @property
    def bounding_rect(self) -> QRectF:
        return QRectF(
            self._position.x() - self._size.width() / 2,
            self._position.y() - self._size.height() / 2,
            self._size.width(),
            self._size.height()
        )

    @property
    def depth(self) -> int:
        depth = 0
        current = self._parent
        while current:
            depth += 1
            current = current._parent
        return depth

    @property
    def is_root(self) -> bool:
        return self._parent is None

    @property
    def is_leaf(self) -> bool:
        return len(self._children) == 0

    def add_child(self, child: 'Node', index: int = -1) -> None:
        if child == self:
            return
        if child._parent:
            child._parent.remove_child(child)
        child._parent = self
        if index == -1 or index >= len(self._children):
            self._children.append(child)
        else:
            self._children.insert(index, child)
        child._metadata.updated_at = time.time()

    def remove_child(self, child: 'Node') -> None:
        if child in self._children:
            self._children.remove(child)
            child._parent = None

    def get_all_descendants(self) -> List['Node']:
        descendants = []
        for child in self._children:
            descendants.append(child)
            descendants.extend(child.get_all_descendants())
        return descendants

    def get_all_visible_descendants(self) -> List['Node']:
        if self._is_collapsed:
            return []
        descendants = []
        for child in self._children:
            descendants.append(child)
            if not child._is_collapsed:
                descendants.extend(child.get_all_visible_descendants())
        return descendants

    def clone(self) -> 'Node':
        new_node = Node(self._text, self._position)
        new_node._size = QRectF(self._size)
        new_node._style = self._style.clone()
        new_node._metadata = self._metadata.clone()
        new_node._is_collapsed = self._is_collapsed
        new_node._is_folded = self._is_folded
        new_node._layer_id = self._layer_id
        new_node._html_content = self._html_content
        for child in self._children:
            cloned_child = child.clone()
            new_node.add_child(cloned_child)
        return new_node

    def contains_point(self, point: QPointF) -> bool:
        return self.bounding_rect.contains(point)

    def get_shape_path(self) -> QPainterPath:
        path = QPainterPath()
        rect = self.bounding_rect
        shape = self._style.shape

        if shape == NodeShape.RECTANGLE:
            path.addRect(rect)
        elif shape == NodeShape.ROUNDED_RECTANGLE:
            path.addRoundedRect(rect, self._style.corner_radius, self._style.corner_radius)
        elif shape == NodeShape.ELLIPSE:
            path.addEllipse(rect)
        elif shape == NodeShape.DIAMOND:
            path.moveTo(rect.center().x(), rect.top())
            path.lineTo(rect.right(), rect.center().y())
            path.lineTo(rect.center().x(), rect.bottom())
            path.lineTo(rect.left(), rect.center().y())
            path.closeSubpath()
        elif shape == NodeShape.CLOUD:
            self._add_cloud_path(path, rect)
        elif shape == NodeShape.PARALLELOGRAM:
            offset = rect.width() * 0.15
            path.moveTo(rect.left() + offset, rect.top())
            path.lineTo(rect.right(), rect.top())
            path.lineTo(rect.right() - offset, rect.bottom())
            path.lineTo(rect.left(), rect.bottom())
            path.closeSubpath()
        elif shape == NodeShape.HEXAGON:
            self._add_hexagon_path(path, rect)
        else:
            path.addRoundedRect(rect, self._style.corner_radius, self._style.corner_radius)

        return path

    def _add_cloud_path(self, path: QPainterPath, rect: QRectF) -> None:
        w, h = rect.width(), rect.height()
        x, y = rect.x(), rect.y()
        path.moveTo(x + w * 0.25, y + h * 0.1)
        path.quadTo(x + w * 0.1, y + h * 0.05, x + w * 0.05, y + h * 0.35)
        path.quadTo(x - w * 0.05, y + h * 0.5, x + w * 0.08, y + h * 0.7)
        path.quadTo(x + w * 0.05, y + h * 0.95, x + w * 0.35, y + h * 0.9)
        path.quadTo(x + w * 0.5, y + h * 1.05, x + w * 0.65, y + h * 0.92)
        path.quadTo(x + w * 0.95, y + h * 0.95, x + w * 0.9, y + h * 0.65)
        path.quadTo(x + w * 1.05, y + h * 0.5, x + w * 0.92, y + h * 0.3)
        path.quadTo(x + w * 0.9, y + h * 0.05, x + w * 0.65, y + h * 0.1)
        path.quadTo(x + w * 0.5, y - h * 0.05, x + w * 0.25, y + h * 0.1)

    def _add_hexagon_path(self, path: QPainterPath, rect: QRectF) -> None:
        w, h = rect.width(), rect.height()
        x, y = rect.x(), rect.y()
        offset = w * 0.25
        path.moveTo(x + offset, y)
        path.lineTo(x + w - offset, y)
        path.lineTo(x + w, y + h / 2)
        path.lineTo(x + w - offset, y + h)
        path.lineTo(x + offset, y + h)
        path.lineTo(x, y + h / 2)
        path.closeSubpath()


class Connection:
    def __init__(self, source=None, target=None, source_id: str = "", target_id: str = ""):
        self._id: str = str(uuid.uuid4())
        self._source = source
        self._target = target
        self._source_id: str = source_id
        self._target_id: str = target_id
        self._style: ConnectionStyleData = ConnectionStyleData()
        self._control_points: List[QPointF] = []
        self._document: Optional['MindMapDocument'] = None

        if source is not None:
            if isinstance(source, str):
                self._source_id = source
                self._source = None
            else:
                self._source_id = source.id
        if target is not None:
            if isinstance(target, str):
                self._target_id = target
                self._target = None
            else:
                self._target_id = target.id

    @property
    def document(self) -> Optional['MindMapDocument']:
        return self._document

    @document.setter
    def document(self, value: Optional['MindMapDocument']):
        self._document = value

    @property
    def id(self) -> str:
        return self._id

    @property
    def source(self) -> Node:
        if self._source is None and self._document:
            self._source = self._document.find_node_by_id(self._source_id)
        return self._source

    @source.setter
    def source(self, value: Node):
        self._source = value
        if value:
            self._source_id = value.id

    @property
    def target(self) -> Node:
        if self._target is None and self._document:
            self._target = self._document.find_node_by_id(self._target_id)
        return self._target

    @target.setter
    def target(self, value: Node):
        self._target = value
        if value:
            self._target_id = value.id

    @property
    def source_id(self) -> str:
        return self._source_id

    @property
    def target_id(self) -> str:
        return self._target_id

    @property
    def style(self) -> ConnectionStyleData:
        return self._style

    @style.setter
    def style(self, value: ConnectionStyleData):
        self._style = value.clone()

    @property
    def control_points(self) -> List[QPointF]:
        return [QPointF(p) for p in self._control_points]

    def set_control_point(self, index: int, point: QPointF) -> None:
        if 0 <= index < len(self._control_points):
            self._control_points[index] = QPointF(point)

    def add_control_point(self, point: QPointF) -> None:
        self._control_points.append(QPointF(point))

    def get_path(self) -> QPainterPath:
        path = QPainterPath()
        src = self.source
        tgt = self.target
        if not src or not tgt:
            return path

        src_rect = src.bounding_rect
        tgt_rect = tgt.bounding_rect
        src_pos = src.position
        tgt_pos = tgt.position

        if src_pos.x() < tgt_pos.x():
            src_pos = QPointF(src_rect.right(), src_rect.center().y())
            tgt_pos = QPointF(tgt_rect.left(), tgt_rect.center().y())
        else:
            src_pos = QPointF(src_rect.left(), src_rect.center().y())
            tgt_pos = QPointF(tgt_rect.right(), tgt_rect.center().y())

        style = self._style.style
        if style == ConnectionStyle.STRAIGHT or style == ConnectionStyle.DASHED or style == ConnectionStyle.DOTTED:
            path.moveTo(src_pos)
            if self._control_points:
                for cp in self._control_points:
                    path.lineTo(cp)
            path.lineTo(tgt_pos)
        elif style == ConnectionStyle.CURVED:
            path.moveTo(src_pos)
            if self._control_points:
                path.cubicTo(
                    self._control_points[0] if len(self._control_points) > 0 else self._get_control_point(0.3, src_pos, tgt_pos),
                    self._control_points[1] if len(self._control_points) > 1 else self._get_control_point(0.7, src_pos, tgt_pos),
                    tgt_pos
                )
            else:
                path.cubicTo(
                    self._get_control_point(0.3, src_pos, tgt_pos),
                    self._get_control_point(0.7, src_pos, tgt_pos),
                    tgt_pos
                )
        elif style == ConnectionStyle.ORTHOGONAL:
            path.moveTo(src_pos)
            mid_x = (src_pos.x() + tgt_pos.x()) / 2
            path.lineTo(mid_x, src_pos.y())
            path.lineTo(mid_x, tgt_pos.y())
            path.lineTo(tgt_pos)

        return path

    def _get_control_point(self, t: float, src_pos: QPointF = None, tgt_pos: QPointF = None) -> QPointF:
        if src_pos is None:
            src = self.source
            if src:
                src_pos = src.position
            else:
                return QPointF(0, 0)
        if tgt_pos is None:
            tgt = self.target
            if tgt:
                tgt_pos = tgt.position
            else:
                return QPointF(0, 0)

        dx = tgt_pos.x() - src_pos.x()
        dy = tgt_pos.y() - src_pos.y()
        dist = (dx ** 2 + dy ** 2) ** 0.5
        curvature = self._style.curvature * dist * 0.5

        perp_x = -dy / max(dist, 1) * curvature
        perp_y = dx / max(dist, 1) * curvature

        base_x = src_pos.x() + dx * t
        base_y = src_pos.y() + dy * t

        return QPointF(base_x + perp_x, base_y + perp_y)

    def clone(self) -> 'Connection':
        new_conn = Connection(self._source, self._target)
        new_conn._style = self._style.clone()
        new_conn._control_points = [QPointF(p) for p in self._control_points]
        return new_conn


class Layer:
    def __init__(self, name: str = "Layer"):
        self._id: str = str(uuid.uuid4())
        self._name: str = name
        self._visible: bool = True
        self._locked: bool = False
        self._opacity: float = 1.0
        self._z_order: int = 0

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str):
        self._name = value

    @property
    def visible(self) -> bool:
        return self._visible

    @visible.setter
    def visible(self, value: bool):
        self._visible = value

    @property
    def locked(self) -> bool:
        return self._locked

    @locked.setter
    def locked(self, value: bool):
        self._locked = value

    @property
    def opacity(self) -> float:
        return self._opacity

    @opacity.setter
    def opacity(self, value: float):
        self._opacity = max(0.0, min(1.0, value))

    @property
    def z_order(self) -> int:
        return self._z_order

    @z_order.setter
    def z_order(self, value: int):
        self._z_order = value


class MindMapDocument:
    def __init__(self, title: str = "Untitled"):
        self._id: str = str(uuid.uuid4())
        self._title: str = title
        self._root_node: Optional[Node] = None
        self._connections: List[Connection] = []
        self._layers: List[Layer] = [Layer("Default")]
        self._created_at: float = time.time()
        self._updated_at: float = time.time()
        self._file_path: Optional[str] = None
        self._is_modified: bool = False
        self._password: Optional[str] = None
        self._metadata: Dict[str, Any] = {}
        self._canvas_background: Dict[str, Any] = {
            'type': 'solid',
            'color': QColor(250, 250, 250),
            'grid_enabled': False,
            'grid_size': 20,
            'grid_color': QColor(230, 230, 230)
        }
        self._active_layer_id: str = self._layers[0].id

    @property
    def id(self) -> str:
        return self._id

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        self._title = value
        self._is_modified = True
        self._updated_at = time.time()

    @property
    def root_node(self) -> Optional[Node]:
        return self._root_node

    @root_node.setter
    def root_node(self, value: Optional[Node]):
        def set_doc(n: Node, doc: 'MindMapDocument'):
            n._document = doc
            for child in n.children:
                set_doc(child, doc)

        if value:
            set_doc(value, self)
        self._root_node = value
        self._is_modified = True
        self._updated_at = time.time()

    @property
    def connections(self) -> List[Connection]:
        return self._connections.copy()

    @property
    def layers(self) -> List[Layer]:
        return self._layers.copy()

    @property
    def created_at(self) -> float:
        return self._created_at

    @property
    def updated_at(self) -> float:
        return self._updated_at

    @property
    def file_path(self) -> Optional[str]:
        return self._file_path

    @file_path.setter
    def file_path(self, value: Optional[str]):
        self._file_path = value

    @property
    def is_modified(self) -> bool:
        return self._is_modified

    @is_modified.setter
    def is_modified(self, value: bool):
        self._is_modified = value
        if value:
            self._updated_at = time.time()

    @property
    def password(self) -> Optional[str]:
        return self._password

    @password.setter
    def password(self, value: Optional[str]):
        self._password = value

    @property
    def metadata(self) -> Dict[str, Any]:
        return self._metadata.copy()

    @property
    def canvas_background(self) -> Dict[str, Any]:
        return self._canvas_background.copy()

    @canvas_background.setter
    def canvas_background(self, value: Dict[str, Any]):
        self._canvas_background = value
        self._is_modified = True

    @property
    def active_layer_id(self) -> str:
        return self._active_layer_id

    @active_layer_id.setter
    def active_layer_id(self, value: str):
        self._active_layer_id = value

    def get_active_layer(self) -> Optional[Layer]:
        for layer in self._layers:
            if layer.id == self._active_layer_id:
                return layer
        return None

    def add_layer(self, name: str) -> Layer:
        layer = Layer(name)
        layer.z_order = len(self._layers)
        self._layers.append(layer)
        self._is_modified = True
        return layer

    def remove_layer(self, layer_id: str) -> bool:
        if len(self._layers) <= 1:
            return False
        for i, layer in enumerate(self._layers):
            if layer.id == layer_id:
                del self._layers[i]
                for node in self.get_all_nodes():
                    if node.layer_id == layer_id:
                        node.layer_id = self._layers[0].id
                self._reorder_layers()
                self._is_modified = True
                return True
        return False

    def move_layer_up(self, layer_id: str) -> bool:
        for i, layer in enumerate(self._layers):
            if layer.id == layer_id and i < len(self._layers) - 1:
                self._layers[i], self._layers[i + 1] = self._layers[i + 1], self._layers[i]
                self._reorder_layers()
                self._is_modified = True
                return True
        return False

    def move_layer_down(self, layer_id: str) -> bool:
        for i, layer in enumerate(self._layers):
            if layer.id == layer_id and i > 0:
                self._layers[i], self._layers[i - 1] = self._layers[i - 1], self._layers[i]
                self._reorder_layers()
                self._is_modified = True
                return True
        return False

    def _reorder_layers(self) -> None:
        for i, layer in enumerate(self._layers):
            layer.z_order = i

    def get_layer_by_id(self, layer_id: str) -> Optional[Layer]:
        for layer in self._layers:
            if layer.id == layer_id:
                return layer
        return None

    def add_node(self, node: Node) -> None:
        def set_doc(n: Node, doc: 'MindMapDocument'):
            n._document = doc
            for child in n.children:
                set_doc(child, doc)

        set_doc(node, self)
        if not self._root_node:
            self._root_node = node
        else:
            if not node.parent:
                self._root_node.add_child(node)
        self._is_modified = True

    def add_connection(self, *args) -> Connection:
        if len(args) == 1 and isinstance(args[0], Connection):
            connection = args[0]
            connection.document = self
            self._connections.append(connection)
            self._is_modified = True
            return connection
        elif len(args) == 2:
            source, target = args
            conn = Connection(source, target)
            conn.document = self
            self._connections.append(conn)
            self._is_modified = True
            return conn
        raise ValueError("Invalid arguments for add_connection")

    def find_node_by_id(self, node_id: str) -> Optional[Node]:
        if not self._root_node:
            return None
        def search(node: Node) -> Optional[Node]:
            if node.id == node_id:
                return node
            for child in node.children:
                found = search(child)
                if found:
                    return found
            return None
        return search(self._root_node)

    def get_connection(self, source_id: str, target_id: str) -> Optional['Connection']:
        for conn in self._connections:
            if conn.source_id == source_id and conn.target_id == target_id:
                return conn
            if conn.source and conn.target and conn.source.id == source_id and conn.target.id == target_id:
                return conn
        return None

    def remove_connection(self, connection_id: str) -> bool:
        for i, conn in enumerate(self._connections):
            if conn.id == connection_id:
                del self._connections[i]
                self._is_modified = True
                return True
        return False

    def get_all_nodes(self) -> List[Node]:
        if not self._root_node:
            return []
        nodes = [self._root_node]
        nodes.extend(self._root_node.get_all_descendants())
        return nodes

    def get_all_visible_nodes(self) -> List[Node]:
        if not self._root_node:
            return []
        nodes = [self._root_node]
        nodes.extend(self._root_node.get_all_visible_descendants())
        return nodes

    def get_node_by_id(self, node_id: str) -> Optional[Node]:
        for node in self.get_all_nodes():
            if node.id == node_id:
                return node
        return None

    def get_connection_by_id(self, conn_id: str) -> Optional[Connection]:
        for conn in self._connections:
            if conn.id == conn_id:
                return conn
        return None

    def get_selected_nodes(self) -> List[Node]:
        return [node for node in self.get_all_nodes() if node.is_selected]

    def clear_selection(self) -> None:
        for node in self.get_all_nodes():
            node.is_selected = False

    def collapse_all(self) -> None:
        for node in self.get_all_nodes():
            if not node.is_leaf:
                node.is_collapsed = True
        self._is_modified = True

    def expand_all(self) -> None:
        for node in self.get_all_nodes():
            node.is_collapsed = False
        self._is_modified = True

    def find_nodes(self, keyword: str, case_sensitive: bool = False) -> List[Node]:
        results = []
        for node in self.get_all_nodes():
            text = node.text if case_sensitive else node.text.lower()
            kw = keyword if case_sensitive else keyword.lower()
            if kw in text or kw in node.metadata.notes:
                results.append(node)
        return results

    def clone(self) -> 'MindMapDocument':
        new_doc = MindMapDocument(self._title)
        if self._root_node:
            new_doc._root_node = self._root_node.clone()
            self._clone_connections(new_doc)
        new_doc._layers = [Layer(l.name) for l in self._layers]
        for i, layer in enumerate(new_doc._layers):
            layer.visible = self._layers[i].visible
            layer.locked = self._layers[i].locked
            layer.opacity = self._layers[i].opacity
            layer.z_order = self._layers[i].z_order
        new_doc._active_layer_id = self._active_layer_id
        new_doc._canvas_background = self._canvas_background.copy()
        new_doc._metadata = self._metadata.copy()
        new_doc._password = self._password
        return new_doc

    def _clone_connections(self, new_doc: 'MindMapDocument') -> None:
        old_nodes = self.get_all_nodes()
        new_nodes = new_doc.get_all_nodes()
        id_map = {old.id: new for old, new in zip(old_nodes, new_nodes)}

        for conn in self._connections:
            src = id_map.get(conn.source.id)
            tgt = id_map.get(conn.target.id)
            if src and tgt:
                new_conn = new_doc.add_connection(src, tgt)
                new_conn.style = conn.style.clone()

    def set_modified(self) -> None:
        self._is_modified = True
        self._updated_at = time.time()
