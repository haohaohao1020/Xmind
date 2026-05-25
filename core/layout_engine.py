#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from enum import Enum, auto
from typing import List, Dict, Optional, Tuple
from PySide6.QtCore import QPointF, QRectF
import math

from .models import Node, MindMapDocument


class LayoutType(Enum):
    MINDMAP = auto()
    ORG_CHART = auto()
    FISHBONE = auto()
    TIMELINE = auto()
    TREE_RIGHT = auto()
    TREE_LEFT = auto()
    TREE_BOTH = auto()
    RADIAL = auto()


class LayoutDirection(Enum):
    RIGHT = auto()
    LEFT = auto()
    UP = auto()
    DOWN = auto()
    BOTH = auto()


class LayoutConfig:
    def __init__(self):
        self.horizontal_spacing: float = 80.0
        self.vertical_spacing: float = 50.0
        self.level_spacing: float = 120.0
        self.node_width: float = 120.0
        self.node_height: float = 50.0
        self.direction: LayoutDirection = LayoutDirection.RIGHT
        self.curved_connections: bool = True
        self.auto_size_nodes: bool = True


class LayoutEngine:
    def __init__(self):
        self._config = LayoutConfig()
        self._document: Optional[MindMapDocument] = None

    @property
    def config(self) -> LayoutConfig:
        return self._config

    def set_config(self, config: LayoutConfig) -> None:
        self._config = config

    def set_document(self, document: MindMapDocument) -> None:
        self._document = document

    def layout(self, layout_type: LayoutType, root: Optional[Node] = None) -> None:
        if not self._document:
            return

        root_node = root or self._document.root_node
        if not root_node:
            return

        layout_funcs = {
            LayoutType.MINDMAP: self._layout_mindmap,
            LayoutType.ORG_CHART: self._layout_org_chart,
            LayoutType.FISHBONE: self._layout_fishbone,
            LayoutType.TIMELINE: self._layout_timeline,
            LayoutType.TREE_RIGHT: self._layout_tree_right,
            LayoutType.TREE_LEFT: self._layout_tree_left,
            LayoutType.TREE_BOTH: self._layout_tree_both,
            LayoutType.RADIAL: self._layout_radial,
        }

        func = layout_funcs.get(layout_type, self._layout_mindmap)
        func(root_node)
        self._document.set_modified()

    def apply_layout(self, document: MindMapDocument, layout_type: LayoutType) -> None:
        self.set_document(document)
        self.layout(layout_type)

    def _layout_mindmap(self, root: Node) -> None:
        children = root.children
        if not children:
            return

        mid = len(children) // 2
        left_children = children[:mid]
        right_children = children[mid:]

        if left_children:
            self._config.direction = LayoutDirection.LEFT
            self._layout_subtree(root, left_children, QPointF(root.position.x() - self._config.level_spacing, root.position.y()))

        if right_children:
            self._config.direction = LayoutDirection.RIGHT
            self._layout_subtree(root, right_children, QPointF(root.position.x() + self._config.level_spacing, root.position.y()))

    def _layout_subtree(self, parent: Node, children: List[Node], start_pos: QPointF) -> None:
        if not children:
            return

        direction = 1 if self._config.direction in [LayoutDirection.RIGHT, LayoutDirection.DOWN] else -1

        heights = []
        for child in children:
            h = self._calculate_subtree_height(child)
            heights.append(h)

        total_height = sum(heights) + (len(children) - 1) * self._config.vertical_spacing
        current_y = start_pos.y() - total_height / 2

        for i, child in enumerate(children):
            child_height = heights[i]
            child_y = current_y + child_height / 2

            if self._config.direction in [LayoutDirection.LEFT, LayoutDirection.RIGHT]:
                child.position = QPointF(start_pos.x(), child_y)
            else:
                child.position = QPointF(child_y, start_pos.x())

            child.size = QRectF(0, 0, self._config.node_width, self._config.node_height)

            if child.children:
                next_x = start_pos.x() + self._config.level_spacing * direction
                self._layout_subtree(child, child.children, QPointF(next_x, child_y))

            current_y += child_height + self._config.vertical_spacing

    def _calculate_subtree_height(self, node: Node) -> float:
        if not node.children or node.is_collapsed:
            return self._config.node_height

        child_heights = 0.0
        for child in node.children:
            child_heights += self._calculate_subtree_height(child)

        total = child_heights + (len(node.children) - 1) * self._config.vertical_spacing
        return max(total, self._config.node_height)

    def _calculate_subtree_width(self, node: Node) -> float:
        if not node.children or node.is_collapsed:
            return self._config.node_width

        max_width = 0.0
        for child in node.children:
            w = self._calculate_subtree_width(child) + self._config.level_spacing
            max_width = max(max_width, w)

        return max(self._config.node_width, max_width)

    def _layout_org_chart(self, root: Node) -> None:
        if not root.children:
            return

        self._config.direction = LayoutDirection.DOWN
        self._layout_horizontal_tree(root, QPointF(root.position.x(), root.position.y()))

    def _layout_horizontal_tree(self, parent: Node, parent_pos: QPointF) -> None:
        if not parent.children or parent.is_collapsed:
            return

        children = parent.children
        widths = []
        for child in children:
            w = self._calculate_subtree_width(child)
            widths.append(w)

        total_width = sum(widths) + (len(children) - 1) * self._config.horizontal_spacing
        current_x = parent_pos.x() - total_width / 2

        child_y = parent_pos.y() + self._config.level_spacing

        for i, child in enumerate(children):
            child_width = widths[i]
            child_x = current_x + child_width / 2

            child.position = QPointF(child_x, child_y)
            child.size = QRectF(0, 0, self._config.node_width, self._config.node_height)

            if child.children and not child.is_collapsed:
                self._layout_horizontal_tree(child, QPointF(child_x, child_y))

            current_x += child_width + self._config.horizontal_spacing

    def _layout_fishbone(self, root: Node) -> None:
        if not root.children:
            return

        children = root.children
        spine_length = (len(children) + 1) * self._config.level_spacing * 1.5

        root.position = QPointF(0, 0)
        root.size = QRectF(0, 0, self._config.node_width * 1.5, self._config.node_height * 1.5)

        for i, child in enumerate(children):
            x_pos = (i + 1) * self._config.level_spacing * 1.5
            y_offset = self._config.node_height + self._config.vertical_spacing

            if i % 2 == 0:
                child.position = QPointF(x_pos, -y_offset)
            else:
                child.position = QPointF(x_pos, y_offset)

            child.size = QRectF(0, 0, self._config.node_width, self._config.node_height)

            if child.children and not child.is_collapsed:
                self._layout_fishbone_children(child, i % 2 == 0)

    def _layout_fishbone_children(self, parent: Node, is_top: bool) -> None:
        direction = -1 if is_top else 1
        start_y = parent.position.y() + direction * (self._config.node_height + self._config.vertical_spacing)

        for i, child in enumerate(parent.children):
            offset_x = (i - len(parent.children) / 2) * (self._config.node_width + self._config.horizontal_spacing)
            child.position = QPointF(parent.position.x() + offset_x, start_y)
            child.size = QRectF(0, 0, self._config.node_width * 0.8, self._config.node_height * 0.8)

            if child.children and not child.is_collapsed:
                self._layout_fishbone_children(child, is_top)

    def _layout_timeline(self, root: Node) -> None:
        if not root.children:
            return

        children = sorted(root.children, key=lambda n: n.metadata.created_at if n.metadata.created_at else 0)

        root.position = QPointF(0, 0)
        root.size = QRectF(0, 0, self._config.node_width * 1.5, self._config.node_height * 1.5)

        for i, child in enumerate(children):
            x_pos = (i + 1) * self._config.level_spacing * 1.2
            y_offset = (i % 3 - 1) * (self._config.node_height + self._config.vertical_spacing * 1.5)

            child.position = QPointF(x_pos, y_offset)
            child.size = QRectF(0, 0, self._config.node_width, self._config.node_height)

            if child.children and not child.is_collapsed:
                for j, grandchild in enumerate(child.children):
                    grandchild.position = QPointF(
                        x_pos,
                        y_offset + (j + 1) * (self._config.node_height + self._config.vertical_spacing) * (1 if y_offset >= 0 else -1)
                    )
                    grandchild.size = QRectF(0, 0, self._config.node_width * 0.85, self._config.node_height * 0.85)

    def _layout_tree_right(self, root: Node) -> None:
        self._config.direction = LayoutDirection.RIGHT
        root.position = QPointF(0, 0)
        self._layout_subtree(root, root.children, QPointF(self._config.level_spacing, 0))

    def _layout_tree_left(self, root: Node) -> None:
        self._config.direction = LayoutDirection.LEFT
        root.position = QPointF(0, 0)
        self._layout_subtree(root, root.children, QPointF(-self._config.level_spacing, 0))

    def _layout_tree_both(self, root: Node) -> None:
        self._layout_mindmap(root)

    def _layout_radial(self, root: Node) -> None:
        if not root.children:
            return

        root.position = QPointF(0, 0)
        root.size = QRectF(0, 0, self._config.node_width * 1.5, self._config.node_height * 1.5)

        children = root.children
        angle_step = 2 * math.pi / max(len(children), 1)
        radius = self._config.level_spacing

        for i, child in enumerate(children):
            angle = i * angle_step
            x = math.cos(angle) * radius
            y = math.sin(angle) * radius

            child.position = QPointF(x, y)
            child.size = QRectF(0, 0, self._config.node_width, self._config.node_height)

            if child.children and not child.is_collapsed:
                self._layout_radial_subtree(child, angle, angle_step, radius + self._config.level_spacing)

    def _layout_radial_subtree(self, parent: Node, parent_angle: float, angle_range: float, radius: float) -> None:
        if not parent.children or parent.is_collapsed:
            return

        children = parent.children
        angle_step = angle_range / max(len(children), 1)
        start_angle = parent_angle - angle_range / 2 + angle_step / 2

        for i, child in enumerate(children):
            angle = start_angle + i * angle_step
            x = math.cos(angle) * radius
            y = math.sin(angle) * radius

            child.position = QPointF(x, y)
            child.size = QRectF(0, 0, self._config.node_width * 0.85, self._config.node_height * 0.85)

            if child.children and not child.is_collapsed:
                self._layout_radial_subtree(child, angle, angle_step * 0.8, radius + self._config.level_spacing * 0.8)

    def auto_arrange(self) -> None:
        if not self._document:
            return

        root = self._document.root_node
        if not root:
            return

        nodes = self._document.get_all_visible_nodes()
        if len(nodes) < 2:
            return

        min_overlap = float('inf')
        best_layout = LayoutType.MINDMAP

        for layout_type in [LayoutType.MINDMAP, LayoutType.ORG_CHART, LayoutType.TREE_RIGHT]:
            temp_doc = self._document.clone()
            temp_engine = LayoutEngine()
            temp_engine.set_document(temp_doc)
            temp_engine.layout(layout_type)

            overlap = self._calculate_overlap(temp_doc)
            if overlap < min_overlap:
                min_overlap = overlap
                best_layout = layout_type

        self.layout(best_layout)

    def _calculate_overlap(self, document: MindMapDocument) -> float:
        nodes = document.get_all_visible_nodes()
        overlap = 0.0

        for i, node1 in enumerate(nodes):
            for node2 in nodes[i + 1:]:
                rect1 = node1.bounding_rect
                rect2 = node2.bounding_rect
                inter = rect1.intersected(rect2)
                if inter.isValid():
                    overlap += inter.width() * inter.height()

        return overlap

    def align_nodes(self, nodes: List[Node], alignment: str) -> None:
        if not nodes:
            return

        if alignment == 'left':
            min_x = min(n.bounding_rect.left() for n in nodes)
            for node in nodes:
                pos = node.position
                node.position = QPointF(min_x + node.bounding_rect.width() / 2, pos.y())

        elif alignment == 'right':
            max_x = max(n.bounding_rect.right() for n in nodes)
            for node in nodes:
                pos = node.position
                node.position = QPointF(max_x - node.bounding_rect.width() / 2, pos.y())

        elif alignment == 'center':
            center_x = sum(n.position.x() for n in nodes) / len(nodes)
            for node in nodes:
                pos = node.position
                node.position = QPointF(center_x, pos.y())

        elif alignment == 'top':
            min_y = min(n.bounding_rect.top() for n in nodes)
            for node in nodes:
                pos = node.position
                node.position = QPointF(pos.x(), min_y + node.bounding_rect.height() / 2)

        elif alignment == 'bottom':
            max_y = max(n.bounding_rect.bottom() for n in nodes)
            for node in nodes:
                pos = node.position
                node.position = QPointF(pos.x(), max_y - node.bounding_rect.height() / 2)

        elif alignment == 'middle':
            center_y = sum(n.position.y() for n in nodes) / len(nodes)
            for node in nodes:
                pos = node.position
                node.position = QPointF(pos.x(), center_y)

        elif alignment == 'horizontal_distribute':
            nodes_sorted = sorted(nodes, key=lambda n: n.position.x())
            total_width = nodes_sorted[-1].position.x() - nodes_sorted[0].position.x()
            spacing = total_width / max(len(nodes_sorted) - 1, 1)
            for i, node in enumerate(nodes_sorted):
                pos = node.position
                node.position = QPointF(nodes_sorted[0].position.x() + i * spacing, pos.y())

        elif alignment == 'vertical_distribute':
            nodes_sorted = sorted(nodes, key=lambda n: n.position.y())
            total_height = nodes_sorted[-1].position.y() - nodes_sorted[0].position.y()
            spacing = total_height / max(len(nodes_sorted) - 1, 1)
            for i, node in enumerate(nodes_sorted):
                pos = node.position
                node.position = QPointF(pos.x(), nodes_sorted[0].position.y() + i * spacing)

        if self._document:
            self._document.set_modified()
