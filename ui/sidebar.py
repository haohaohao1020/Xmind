#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Optional, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QTreeWidget, QTreeWidgetItem, QLabel, QLineEdit, QPushButton,
    QMenu, QInputDialog, QMessageBox, QSplitter,
    QToolButton, QCheckBox, QSlider, QColorDialog
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QAction, QIcon, QColor, QBrush

from core.models import MindMapDocument, Node, Layer


class SideBar(QWidget):
    node_selected = Signal(object)
    layer_changed = Signal()
    search_triggered = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._document: Optional[MindMapDocument] = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        splitter = QSplitter(Qt.Vertical, self)

        outline_widget = self._create_outline_panel()
        layer_widget = self._create_layer_panel()
        search_widget = self._create_search_panel()

        splitter.addWidget(search_widget)
        splitter.addWidget(outline_widget)
        splitter.addWidget(layer_widget)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 2)

        layout.addWidget(splitter)

    def _create_search_panel(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        title = QLabel("搜索节点")
        title.setStyleSheet("font-weight: bold; padding: 2px;")
        layout.addWidget(title)

        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入关键词...")
        self.search_input.textChanged.connect(self._on_search_text_changed)
        search_layout.addWidget(self.search_input)

        search_btn = QToolButton()
        search_btn.setText("🔍")
        search_btn.clicked.connect(lambda: self.search_triggered.emit(self.search_input.text()))
        search_layout.addWidget(search_btn)

        layout.addLayout(search_layout)

        self.search_results = QListWidget()
        self.search_results.itemClicked.connect(self._on_search_result_clicked)
        layout.addWidget(self.search_results)

        return widget

    def _create_outline_panel(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        header_layout = QHBoxLayout()
        title = QLabel("大纲视图")
        title.setStyleSheet("font-weight: bold; padding: 2px;")
        header_layout.addWidget(title)
        header_layout.addStretch()

        expand_all_btn = QToolButton()
        expand_all_btn.setText("↔")
        expand_all_btn.setToolTip("全部展开")
        expand_all_btn.clicked.connect(self._expand_all)
        header_layout.addWidget(expand_all_btn)

        collapse_all_btn = QToolButton()
        collapse_all_btn.setText("↕")
        collapse_all_btn.setToolTip("全部折叠")
        collapse_all_btn.clicked.connect(self._collapse_all)
        header_layout.addWidget(collapse_all_btn)

        layout.addLayout(header_layout)

        self.outline_tree = QTreeWidget()
        self.outline_tree.setHeaderLabels(["节点", "状态"])
        self.outline_tree.setColumnWidth(0, 200)
        self.outline_tree.itemClicked.connect(self._on_outline_item_clicked)
        self.outline_tree.itemDoubleClicked.connect(self._on_outline_item_double_clicked)
        self.outline_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.outline_tree.customContextMenuRequested.connect(self._show_outline_context_menu)
        layout.addWidget(self.outline_tree)

        return widget

    def _create_layer_panel(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        header_layout = QHBoxLayout()
        title = QLabel("图层管理")
        title.setStyleSheet("font-weight: bold; padding: 2px;")
        header_layout.addWidget(title)
        header_layout.addStretch()

        add_layer_btn = QToolButton()
        add_layer_btn.setText("+")
        add_layer_btn.setToolTip("添加图层")
        add_layer_btn.clicked.connect(self._add_layer)
        header_layout.addWidget(add_layer_btn)

        remove_layer_btn = QToolButton()
        remove_layer_btn.setText("-")
        remove_layer_btn.setToolTip("删除图层")
        remove_layer_btn.clicked.connect(self._remove_layer)
        header_layout.addWidget(remove_layer_btn)

        layout.addLayout(header_layout)

        self.layer_list = QListWidget()
        self.layer_list.itemChanged.connect(self._on_layer_item_changed)
        self.layer_list.itemDoubleClicked.connect(self._on_layer_double_clicked)
        self.layer_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.layer_list.customContextMenuRequested.connect(self._show_layer_context_menu)
        layout.addWidget(self.layer_list)

        control_layout = QHBoxLayout()

        move_up_btn = QToolButton()
        move_up_btn.setText("↑")
        move_up_btn.setToolTip("上移图层")
        move_up_btn.clicked.connect(self._move_layer_up)
        control_layout.addWidget(move_up_btn)

        move_down_btn = QToolButton()
        move_down_btn.setText("↓")
        move_down_btn.setToolTip("下移图层")
        move_down_btn.clicked.connect(self._move_layer_down)
        control_layout.addWidget(move_down_btn)

        control_layout.addStretch()

        opacity_label = QLabel("透明度:")
        control_layout.addWidget(opacity_label)

        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(100)
        self.opacity_slider.valueChanged.connect(self._on_opacity_changed)
        control_layout.addWidget(self.opacity_slider)

        layout.addLayout(control_layout)

        return widget

    def set_document(self, document: Optional[MindMapDocument]):
        self._document = document
        self.refresh()

    def refresh(self):
        self._refresh_outline()
        self._refresh_layers()

    def _refresh_outline(self):
        self.outline_tree.clear()
        if not self._document or not self._document.root_node:
            return

        def add_node_item(parent_item: Optional[QTreeWidgetItem], node: Node):
            item = QTreeWidgetItem()
            emoji = node.metadata.emoji + " " if node.metadata.emoji else ""
            item.setText(0, emoji + node.text)

            status_text = []
            if node.metadata.completed:
                status_text.append("✓")
            if node.metadata.priority.value > 1:
                status_text.append(f"P{node.metadata.priority.value}")
            if node.is_collapsed and not node.is_leaf:
                status_text.append(f"+{len(node.children)}")
            item.setText(1, " ".join(status_text))

            color = node.style.background_color
            item.setForeground(0, QBrush(node.style.text_color))
            item.setBackground(0, QBrush(color))

            item.setData(0, Qt.UserRole, node.id)
            item.setExpanded(not node.is_collapsed)

            if parent_item:
                parent_item.addChild(item)
            else:
                self.outline_tree.addTopLevelItem(item)

            for child in node.children:
                add_node_item(item, child)

        add_node_item(None, self._document.root_node)

    def _refresh_layers(self):
        self.layer_list.blockSignals(True)
        self.layer_list.clear()

        if not self._document:
            self.layer_list.blockSignals(False)
            return

        for layer in self._document.layers:
            item = QListWidgetItem(layer.name)
            item.setData(Qt.UserRole, layer.id)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsEditable)

            check_state = Qt.Checked if layer.visible else Qt.Unchecked
            item.setCheckState(check_state)

            if layer.locked:
                item.setText(f"🔒 {layer.name}")

            if layer.id == self._document.active_layer_id:
                font = item.font()
                font.setBold(True)
                item.setFont(font)

            self.layer_list.addItem(item)

        self.layer_list.blockSignals(False)

    def _on_search_text_changed(self, text: str):
        if not text or not self._document:
            self.search_results.clear()
            return

        nodes = self._document.find_nodes(text)
        self.search_results.clear()

        for node in nodes:
            item = QListWidgetItem(node.text)
            item.setData(Qt.UserRole, node.id)
            self.search_results.addItem(item)

    def _on_search_result_clicked(self, item: QListWidgetItem):
        node_id = item.data(Qt.UserRole)
        if self._document:
            node = self._document.get_node_by_id(node_id)
            if node:
                self.node_selected.emit(node)

    def _on_outline_item_clicked(self, item: QTreeWidgetItem, column: int):
        node_id = item.data(0, Qt.UserRole)
        if self._document:
            node = self._document.get_node_by_id(node_id)
            if node:
                self.node_selected.emit(node)

    def _on_outline_item_double_clicked(self, item: QTreeWidgetItem, column: int):
        node_id = item.data(0, Qt.UserRole)
        if self._document:
            node = self._document.get_node_by_id(node_id)
            if node and not node.is_leaf:
                node.is_collapsed = not node.is_collapsed
                item.setExpanded(not node.is_collapsed)

    def _show_outline_context_menu(self, pos):
        item = self.outline_tree.itemAt(pos)
        if not item:
            return

        node_id = item.data(0, Qt.UserRole)
        if not self._document:
            return

        node = self._document.get_node_by_id(node_id)
        if not node:
            return

        menu = QMenu(self)

        edit_act = QAction("编辑文本", self)
        edit_act.triggered.connect(lambda: self.node_selected.emit(node))
        menu.addAction(edit_act)

        rename_act = QAction("重命名", self)
        rename_act.triggered.connect(lambda: self._rename_node(node, item))
        menu.addAction(rename_act)

        menu.addSeparator()

        add_child_act = QAction("添加子节点", self)
        add_child_act.triggered.connect(lambda: self._add_child_node(node))
        menu.addAction(add_child_act)

        delete_act = QAction("删除节点", self)
        delete_act.setEnabled(not node.is_root)
        delete_act.triggered.connect(lambda: self._delete_node(node))
        menu.addAction(delete_act)

        menu.exec(self.outline_tree.mapToGlobal(pos))

    def _on_layer_item_changed(self, item: QListWidgetItem):
        if not self._document:
            return

        layer_id = item.data(Qt.UserRole)
        layer = self._document.get_layer_by_id(layer_id)
        if not layer:
            return

        layer.visible = item.checkState() == Qt.Checked
        layer.name = item.text().replace("🔒 ", "")
        self.layer_changed.emit()

    def _on_layer_double_clicked(self, item: QListWidgetItem):
        if not self._document:
            return

        layer_id = item.data(Qt.UserRole)
        self._document.active_layer_id = layer_id
        self._refresh_layers()

    def _show_layer_context_menu(self, pos):
        item = self.layer_list.itemAt(pos)
        if not item or not self._document:
            return

        layer_id = item.data(Qt.UserRole)
        layer = self._document.get_layer_by_id(layer_id)
        if not layer:
            return

        menu = QMenu(self)

        rename_act = QAction("重命名", self)
        rename_act.triggered.connect(lambda: self._rename_layer(layer, item))
        menu.addAction(rename_act)

        lock_act = QAction("锁定/解锁", self)
        lock_act.triggered.connect(lambda: self._toggle_lock_layer(layer))
        menu.addAction(lock_act)

        menu.addSeparator()

        visible_act = QAction("显示/隐藏", self)
        visible_act.triggered.connect(lambda: self._toggle_visible_layer(layer))
        menu.addAction(visible_act)

        menu.exec(self.layer_list.mapToGlobal(pos))

    def _add_layer(self):
        if not self._document:
            return

        name, ok = QInputDialog.getText(self, "新建图层", "图层名称:")
        if ok and name:
            self._document.add_layer(name)
            self._refresh_layers()
            self.layer_changed.emit()

    def _remove_layer(self):
        if not self._document:
            return

        current_item = self.layer_list.currentItem()
        if not current_item:
            return

        layer_id = current_item.data(Qt.UserRole)
        layer = self._document.get_layer_by_id(layer_id)
        if not layer:
            return

        if len(self._document.layers) <= 1:
            QMessageBox.warning(self, "警告", "至少需要保留一个图层")
            return

        reply = QMessageBox.question(
            self, "删除图层",
            f"确定要删除图层 \"{layer.name}\" 吗？\n该图层上的节点将移动到默认图层。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self._document.remove_layer(layer_id)
            self._refresh_layers()
            self.layer_changed.emit()

    def _move_layer_up(self):
        if not self._document:
            return

        current_item = self.layer_list.currentItem()
        if not current_item:
            return

        layer_id = current_item.data(Qt.UserRole)
        if self._document.move_layer_up(layer_id):
            self._refresh_layers()
            self.layer_changed.emit()

    def _move_layer_down(self):
        if not self._document:
            return

        current_item = self.layer_list.currentItem()
        if not current_item:
            return

        layer_id = current_item.data(Qt.UserRole)
        if self._document.move_layer_down(layer_id):
            self._refresh_layers()
            self.layer_changed.emit()

    def _on_opacity_changed(self, value: int):
        if not self._document:
            return

        current_item = self.layer_list.currentItem()
        if not current_item:
            return

        layer_id = current_item.data(Qt.UserRole)
        layer = self._document.get_layer_by_id(layer_id)
        if layer:
            layer.opacity = value / 100.0
            self.layer_changed.emit()

    def _toggle_lock_layer(self, layer: Layer):
        layer.locked = not layer.locked
        self._refresh_layers()
        self.layer_changed.emit()

    def _toggle_visible_layer(self, layer: Layer):
        layer.visible = not layer.visible
        self._refresh_layers()
        self.layer_changed.emit()

    def _rename_layer(self, layer: Layer, item: QListWidgetItem):
        name, ok = QInputDialog.getText(self, "重命名图层", "图层名称:", text=layer.name)
        if ok and name:
            layer.name = name
            self._refresh_layers()
            self.layer_changed.emit()

    def _rename_node(self, node: Node, item: QTreeWidgetItem):
        text, ok = QInputDialog.getText(self, "重命名节点", "节点文本:", text=node.text)
        if ok and text:
            from core.undo_stack import ChangeNodeTextCommand
            old_text = node.text
            node.text = text
            self._refresh_outline()

    def _add_child_node(self, node: Node):
        from core.canvas_widget import CanvasWidget
        text, ok = QInputDialog.getText(self, "添加子节点", "节点文本:")
        if ok and text:
            new_node = Node(text)
            node.add_child(new_node)
            self._refresh_outline()
            self.node_selected.emit(new_node)

    def _delete_node(self, node: Node):
        if node.parent:
            node.parent.remove_child(node)
            self._refresh_outline()
            self.node_selected.emit(None)

    def _expand_all(self):
        if not self._document:
            return
        self._document.expand_all()
        self._refresh_outline()

    def _collapse_all(self):
        if not self._document:
            return
        self._document.collapse_all()
        self._refresh_outline()
