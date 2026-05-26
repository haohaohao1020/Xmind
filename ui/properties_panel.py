#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Optional, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QTextEdit,
    QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox, QColorDialog,
    QPushButton, QToolButton, QTabWidget, QFontComboBox,
    QDateEdit, QTimeEdit, QListWidget, QListWidgetItem, QInputDialog,
    QGroupBox, QFormLayout, QSlider
)
from PySide6.QtCore import Qt, Signal, QDate, QTime
from PySide6.QtGui import QColor, QFont, QIcon

from core.models import Node, NodeShape, ConnectionStyle, ArrowStyle, Priority


class PropertiesPanel(QWidget):
    node_changed = Signal(object)
    connection_changed = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._node: Optional[Node] = None
        self._updating: bool = False
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        title = QLabel("属性面板")
        title.setStyleSheet("font-weight: bold; padding: 5px;")
        layout.addWidget(title)

        self.tab_widget = QTabWidget()
        self.tab_widget.addTab(self._create_text_tab(), "文本")
        self.tab_widget.addTab(self._create_style_tab(), "样式")
        self.tab_widget.addTab(self._create_metadata_tab(), "元数据")
        self.tab_widget.addTab(self._create_connection_tab(), "连线")
        layout.addWidget(self.tab_widget)

        self.setEnabled(False)

    def _create_text_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)

        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("输入节点文本...")
        self.text_edit.textChanged.connect(self._on_text_changed)
        layout.addRow("文本:", self.text_edit)

        self.emoji_input = QLineEdit()
        self.emoji_input.setPlaceholderText("输入表情符号 (如: 📌)")
        self.emoji_input.setMaxLength(5)
        self.emoji_input.textChanged.connect(self._on_emoji_changed)
        layout.addRow("表情:", self.emoji_input)

        emoji_layout = QHBoxLayout()
        emojis = ["📌", "📝", "✅", "⚠️", "🔴", "🟡", "🟢", "🔵", "⭐", "💡"]
        for emoji in emojis:
            btn = QToolButton()
            btn.setText(emoji)
            btn.clicked.connect(lambda checked, e=emoji: self.emoji_input.setText(e))
            emoji_layout.addWidget(btn)
        emoji_layout.addStretch()
        layout.addRow("", emoji_layout)

        notes_group = QGroupBox("备注")
        notes_layout = QVBoxLayout(notes_group)
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("输入备注信息...")
        self.notes_edit.textChanged.connect(self._on_notes_changed)
        notes_layout.addWidget(self.notes_edit)
        layout.addRow(notes_group)

        return widget

    def _create_style_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)

        font_group = QGroupBox("字体")
        font_layout = QFormLayout(font_group)

        self.font_combo = QFontComboBox()
        self.font_combo.currentFontChanged.connect(self._on_font_changed)
        font_layout.addRow("字体:", self.font_combo)

        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(6, 72)
        self.font_size_spin.setValue(11)
        self.font_size_spin.valueChanged.connect(self._on_font_size_changed)
        font_layout.addRow("字号:", self.font_size_spin)

        font_style_layout = QHBoxLayout()
        self.bold_btn = QToolButton()
        self.bold_btn.setText("B")
        self.bold_btn.setCheckable(True)
        self.bold_btn.clicked.connect(self._on_bold_changed)
        font_style_layout.addWidget(self.bold_btn)

        self.italic_btn = QToolButton()
        self.italic_btn.setText("I")
        self.italic_btn.setCheckable(True)
        self.italic_btn.clicked.connect(self._on_italic_changed)
        font_style_layout.addWidget(self.italic_btn)

        self.text_color_btn = QToolButton()
        self.text_color_btn.setText("A")
        self.text_color_btn.clicked.connect(self._choose_text_color)
        font_style_layout.addWidget(self.text_color_btn)
        font_style_layout.addStretch()
        font_layout.addRow("样式:", font_style_layout)

        layout.addRow(font_group)

        shape_group = QGroupBox("形状")
        shape_layout = QFormLayout(shape_group)

        self.shape_combo = QComboBox()
        self.shape_combo.addItem("圆角矩形", NodeShape.ROUNDED_RECTANGLE)
        self.shape_combo.addItem("矩形", NodeShape.RECTANGLE)
        self.shape_combo.addItem("椭圆", NodeShape.ELLIPSE)
        self.shape_combo.addItem("菱形", NodeShape.DIAMOND)
        self.shape_combo.addItem("云朵", NodeShape.CLOUD)
        self.shape_combo.addItem("平行四边形", NodeShape.PARALLELOGRAM)
        self.shape_combo.addItem("六边形", NodeShape.HEXAGON)
        self.shape_combo.currentIndexChanged.connect(self._on_shape_changed)
        shape_layout.addRow("形状:", self.shape_combo)

        self.corner_radius_spin = QSpinBox()
        self.corner_radius_spin.setRange(0, 50)
        self.corner_radius_spin.setValue(8)
        self.corner_radius_spin.valueChanged.connect(self._on_corner_radius_changed)
        shape_layout.addRow("圆角:", self.corner_radius_spin)

        color_layout = QHBoxLayout()
        self.bg_color_btn = QToolButton()
        self.bg_color_btn.setText("填充")
        self.bg_color_btn.setMinimumWidth(60)
        self.bg_color_btn.clicked.connect(self._choose_bg_color)
        color_layout.addWidget(self.bg_color_btn)

        self.border_color_btn = QToolButton()
        self.border_color_btn.setText("边框")
        self.border_color_btn.setMinimumWidth(60)
        self.border_color_btn.clicked.connect(self._choose_border_color)
        color_layout.addWidget(self.border_color_btn)
        shape_layout.addRow("颜色:", color_layout)

        self.border_width_spin = QDoubleSpinBox()
        self.border_width_spin.setRange(0, 20)
        self.border_width_spin.setSingleStep(0.5)
        self.border_width_spin.setValue(2)
        self.border_width_spin.valueChanged.connect(self._on_border_width_changed)
        shape_layout.addRow("边框宽度:", self.border_width_spin)

        self.shadow_check = QCheckBox("启用阴影")
        self.shadow_check.setChecked(True)
        self.shadow_check.toggled.connect(self._on_shadow_toggled)
        shape_layout.addRow(self.shadow_check)

        self.gradient_check = QCheckBox("渐变填充")
        self.gradient_check.setChecked(False)
        self.gradient_check.toggled.connect(self._on_gradient_toggled)
        shape_layout.addRow(self.gradient_check)

        layout.addRow(shape_group)

        return widget

    def _create_metadata_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)

        self.priority_combo = QComboBox()
        self.priority_combo.addItem("低", Priority.LOW)
        self.priority_combo.addItem("中", Priority.MEDIUM)
        self.priority_combo.addItem("高", Priority.HIGH)
        self.priority_combo.addItem("紧急", Priority.URGENT)
        self.priority_combo.currentIndexChanged.connect(self._on_priority_changed)
        layout.addRow("优先级:", self.priority_combo)

        self.completed_check = QCheckBox("已完成")
        self.completed_check.toggled.connect(self._on_completed_changed)
        layout.addRow(self.completed_check)

        deadline_group = QGroupBox("截止日期")
        deadline_layout = QHBoxLayout(deadline_group)

        self.has_deadline_check = QCheckBox("启用")
        self.has_deadline_check.toggled.connect(self._on_has_deadline_changed)
        deadline_layout.addWidget(self.has_deadline_check)

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.dateChanged.connect(self._on_date_changed)
        self.date_edit.setEnabled(False)
        deadline_layout.addWidget(self.date_edit)

        self.time_edit = QTimeEdit()
        self.time_edit.setTime(QTime(17, 0))
        self.time_edit.timeChanged.connect(self._on_time_changed)
        self.time_edit.setEnabled(False)
        deadline_layout.addWidget(self.time_edit)

        layout.addRow(deadline_group)

        tags_group = QGroupBox("标签")
        tags_layout = QVBoxLayout(tags_group)

        self.tags_list = QListWidget()
        self.tags_list.addItem("重要")
        tags_layout.addWidget(self.tags_list)

        tag_control_layout = QHBoxLayout()
        self.tag_input = QLineEdit()
        self.tag_input.setPlaceholderText("输入标签...")
        tag_control_layout.addWidget(self.tag_input)

        add_tag_btn = QToolButton()
        add_tag_btn.setText("+")
        add_tag_btn.clicked.connect(self._add_tag)
        tag_control_layout.addWidget(add_tag_btn)

        remove_tag_btn = QToolButton()
        remove_tag_btn.setText("-")
        remove_tag_btn.clicked.connect(self._remove_tag)
        tag_control_layout.addWidget(remove_tag_btn)

        tags_layout.addLayout(tag_control_layout)
        layout.addRow(tags_group)

        links_group = QGroupBox("超链接")
        links_layout = QVBoxLayout(links_group)

        self.links_list = QListWidget()
        links_layout.addWidget(self.links_list)

        link_control_layout = QHBoxLayout()
        self.link_input = QLineEdit()
        self.link_input.setPlaceholderText("输入URL...")
        link_control_layout.addWidget(self.link_input)

        add_link_btn = QToolButton()
        add_link_btn.setText("+")
        add_link_btn.clicked.connect(self._add_link)
        link_control_layout.addWidget(add_link_btn)

        remove_link_btn = QToolButton()
        remove_link_btn.setText("-")
        remove_link_btn.clicked.connect(self._remove_link)
        link_control_layout.addWidget(remove_link_btn)

        links_layout.addLayout(link_control_layout)
        layout.addRow(links_group)

        return widget

    def _create_connection_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)

        select_group = QGroupBox("选择连接")
        select_layout = QVBoxLayout(select_group)

        self.connection_list = QListWidget()
        self.connection_list.currentRowChanged.connect(self._on_connection_selected)
        select_layout.addWidget(self.connection_list)

        layout.addRow(select_group)

        style_group = QGroupBox("连线样式")
        style_layout = QFormLayout(style_group)

        self.connection_style_combo = QComboBox()
        self.connection_style_combo.addItem("直线", ConnectionStyle.STRAIGHT)
        self.connection_style_combo.addItem("曲线", ConnectionStyle.CURVED)
        self.connection_style_combo.addItem("折线", ConnectionStyle.ORTHOGONAL)
        self.connection_style_combo.addItem("虚线", ConnectionStyle.DASHED)
        self.connection_style_combo.addItem("点线", ConnectionStyle.DOTTED)
        self.connection_style_combo.currentIndexChanged.connect(self._on_connection_style_changed)
        style_layout.addRow("样式:", self.connection_style_combo)

        self.connection_color_btn = QToolButton()
        self.connection_color_btn.setText("线条颜色")
        self.connection_color_btn.setMinimumWidth(100)
        self.connection_color_btn.clicked.connect(self._choose_connection_color)
        style_layout.addRow("颜色:", self.connection_color_btn)

        self.connection_width_spin = QDoubleSpinBox()
        self.connection_width_spin.setRange(0.5, 10)
        self.connection_width_spin.setSingleStep(0.5)
        self.connection_width_spin.setValue(2)
        self.connection_width_spin.valueChanged.connect(self._on_connection_width_changed)
        style_layout.addRow("宽度:", self.connection_width_spin)

        self.curvature_slider = QSlider(Qt.Horizontal)
        self.curvature_slider.setRange(0, 100)
        self.curvature_slider.setValue(50)
        self.curvature_slider.valueChanged.connect(self._on_curvature_changed)
        style_layout.addRow("弯曲度:", self.curvature_slider)

        layout.addRow(style_group)

        arrow_group = QGroupBox("箭头")
        arrow_layout = QFormLayout(arrow_group)

        self.start_arrow_combo = QComboBox()
        self.start_arrow_combo.addItem("无", ArrowStyle.NONE)
        self.start_arrow_combo.addItem("箭头", ArrowStyle.ARROW)
        self.start_arrow_combo.addItem("三角形", ArrowStyle.TRIANGLE)
        self.start_arrow_combo.addItem("菱形", ArrowStyle.DIAMOND)
        self.start_arrow_combo.addItem("圆形", ArrowStyle.CIRCLE)
        self.start_arrow_combo.currentIndexChanged.connect(self._on_start_arrow_changed)
        arrow_layout.addRow("起点:", self.start_arrow_combo)

        self.end_arrow_combo = QComboBox()
        self.end_arrow_combo.addItem("无", ArrowStyle.NONE)
        self.end_arrow_combo.addItem("箭头", ArrowStyle.ARROW)
        self.end_arrow_combo.addItem("三角形", ArrowStyle.TRIANGLE)
        self.end_arrow_combo.addItem("菱形", ArrowStyle.DIAMOND)
        self.end_arrow_combo.addItem("圆形", ArrowStyle.CIRCLE)
        self.end_arrow_combo.setCurrentIndex(1)
        self.end_arrow_combo.currentIndexChanged.connect(self._on_end_arrow_changed)
        arrow_layout.addRow("终点:", self.end_arrow_combo)

        layout.addRow(arrow_group)

        self._current_connection = None
        self._connections = []

        return widget

    def set_node(self, node: Optional[Node]):
        self._node = node
        self.setEnabled(node is not None)
        if node:
            self._update_from_node()

    def _update_from_node(self):
        if not self._node:
            return

        self._updating = True

        style = self._node.style
        meta = self._node.metadata

        self.text_edit.setPlainText(self._node.text)
        self.emoji_input.setText(meta.emoji)
        self.notes_edit.setPlainText(meta.notes)

        self.font_combo.setCurrentFont(style.font)
        self.font_size_spin.setValue(style.font.pointSize())
        self.bold_btn.setChecked(style.font.bold())
        self.italic_btn.setChecked(style.font.italic())
        self._update_color_button(self.text_color_btn, style.text_color)

        idx = self.shape_combo.findData(style.shape)
        if idx >= 0:
            self.shape_combo.setCurrentIndex(idx)
        self.corner_radius_spin.setValue(style.corner_radius)
        self._update_color_button(self.bg_color_btn, style.background_color)
        self._update_color_button(self.border_color_btn, style.border_color)
        self.border_width_spin.setValue(style.border_width)
        self.shadow_check.setChecked(style.shadow_enabled)
        self.gradient_check.setChecked(style.gradient_enabled)

        idx = self.priority_combo.findData(meta.priority)
        if idx >= 0:
            self.priority_combo.setCurrentIndex(idx)
        self.completed_check.setChecked(meta.completed)

        self.has_deadline_check.setChecked(meta.deadline is not None)
        self.date_edit.setEnabled(meta.deadline is not None)
        self.time_edit.setEnabled(meta.deadline is not None)

        self.tags_list.clear()
        for tag in meta.tags:
            self.tags_list.addItem(tag)

        self.links_list.clear()
        for link in meta.hyperlinks:
            self.links_list.addItem(link)

        self._update_connection_list()

        self._updating = False

    def _update_connection_list(self):
        if not self._node or not hasattr(self._node, '_document'):
            return

        doc = getattr(self._node, '_document', None)
        if not doc:
            return

        self._connections = []
        self.connection_list.clear()

        for conn in doc.connections:
            if conn.source == self._node or conn.target == self._node:
                self._connections.append(conn)
                direction = "→" if conn.source == self._node else "←"
                other = conn.target if conn.source == self._node else conn.source
                self.connection_list.addItem(f"{direction} {other.text}")

        if self._connections:
            self.connection_list.setCurrentRow(0)
            self._update_connection_controls(self._connections[0])

    def _on_connection_selected(self, index: int):
        if index >= 0 and index < len(self._connections):
            self._current_connection = self._connections[index]
            self._update_connection_controls(self._current_connection)

    def _update_connection_controls(self, conn):
        if not conn:
            return

        self._updating = True
        style = conn.style

        idx = self.connection_style_combo.findData(style.style)
        if idx >= 0:
            self.connection_style_combo.setCurrentIndex(idx)
        self._update_color_button(self.connection_color_btn, style.line_color)
        self.connection_width_spin.setValue(style.line_width)
        self.curvature_slider.setValue(int(style.curvature * 100))

        idx = self.start_arrow_combo.findData(style.start_arrow)
        if idx >= 0:
            self.start_arrow_combo.setCurrentIndex(idx)

        idx = self.end_arrow_combo.findData(style.end_arrow)
        if idx >= 0:
            self.end_arrow_combo.setCurrentIndex(idx)

        self._updating = False

    def _update_color_button(self, button: QToolButton, color: QColor):
        button.setStyleSheet(
            f"QToolButton {{ background-color: {color.name()}; "
            f"color: {'white' if color.lightness() < 128 else 'black'}; "
            f"border: 2px solid #888; padding: 5px; }}"
        )

    def _on_text_changed(self):
        if self._updating or not self._node:
            return
        from core.undo_stack import ChangeNodeTextCommand
        self._node.text = self.text_edit.toPlainText()
        self.node_changed.emit(self._node)

    def _on_emoji_changed(self, text: str):
        if self._updating or not self._node:
            return
        meta = self._node.metadata
        meta.emoji = text
        self._node.metadata = meta
        self.node_changed.emit(self._node)

    def _on_notes_changed(self):
        if self._updating or not self._node:
            return
        meta = self._node.metadata
        meta.notes = self.notes_edit.toPlainText()
        self._node.metadata = meta
        self.node_changed.emit(self._node)

    def _on_font_changed(self, font: QFont):
        if self._updating or not self._node:
            return
        style = self._node.style
        new_font = QFont(font)
        new_font.setPointSize(style.font.pointSize())
        new_font.setBold(style.font.bold())
        new_font.setItalic(style.font.italic())
        style.font = new_font
        self._node.style = style
        self.node_changed.emit(self._node)

    def _on_font_size_changed(self, value: int):
        if self._updating or not self._node:
            return
        style = self._node.style
        font = QFont(style.font)
        font.setPointSize(value)
        style.font = font
        self._node.style = style
        self.node_changed.emit(self._node)

    def _on_bold_changed(self, checked: bool):
        if self._updating or not self._node:
            return
        style = self._node.style
        font = QFont(style.font)
        font.setBold(checked)
        style.font = font
        self._node.style = style
        self.node_changed.emit(self._node)

    def _on_italic_changed(self, checked: bool):
        if self._updating or not self._node:
            return
        style = self._node.style
        font = QFont(style.font)
        font.setItalic(checked)
        style.font = font
        self._node.style = style
        self.node_changed.emit(self._node)

    def _choose_text_color(self):
        if not self._node:
            return
        color = QColorDialog.getColor(self._node.style.text_color, self, "选择文字颜色")
        if color.isValid():
            style = self._node.style
            style.text_color = color
            self._node.style = style
            self._update_color_button(self.text_color_btn, color)
            self.node_changed.emit(self._node)

    def _on_shape_changed(self, index: int):
        if self._updating or not self._node:
            return
        style = self._node.style
        style.shape = self.shape_combo.itemData(index)
        self._node.style = style
        self.node_changed.emit(self._node)

    def _on_corner_radius_changed(self, value: int):
        if self._updating or not self._node:
            return
        style = self._node.style
        style.corner_radius = value
        self._node.style = style
        self.node_changed.emit(self._node)

    def _choose_bg_color(self):
        if not self._node:
            return
        color = QColorDialog.getColor(self._node.style.background_color, self, "选择填充颜色")
        if color.isValid():
            style = self._node.style
            style.background_color = color
            self._node.style = style
            self._update_color_button(self.bg_color_btn, color)
            self.node_changed.emit(self._node)

    def _choose_border_color(self):
        if not self._node:
            return
        color = QColorDialog.getColor(self._node.style.border_color, self, "选择边框颜色")
        if color.isValid():
            style = self._node.style
            style.border_color = color
            self._node.style = style
            self._update_color_button(self.border_color_btn, color)
            self.node_changed.emit(self._node)

    def _on_border_width_changed(self, value: float):
        if self._updating or not self._node:
            return
        style = self._node.style
        style.border_width = value
        self._node.style = style
        self.node_changed.emit(self._node)

    def _on_shadow_toggled(self, checked: bool):
        if self._updating or not self._node:
            return
        style = self._node.style
        style.shadow_enabled = checked
        self._node.style = style
        self.node_changed.emit(self._node)

    def _on_gradient_toggled(self, checked: bool):
        if self._updating or not self._node:
            return
        style = self._node.style
        style.gradient_enabled = checked
        self._node.style = style
        self.node_changed.emit(self._node)

    def _on_priority_changed(self, index: int):
        if self._updating or not self._node:
            return
        meta = self._node.metadata
        meta.priority = self.priority_combo.itemData(index)
        self._node.metadata = meta
        self.node_changed.emit(self._node)

    def _on_completed_changed(self, checked: bool):
        if self._updating or not self._node:
            return
        meta = self._node.metadata
        meta.completed = checked
        self._node.metadata = meta
        self.node_changed.emit(self._node)

    def _on_has_deadline_changed(self, checked: bool):
        if self._updating or not self._node:
            return
        self.date_edit.setEnabled(checked)
        self.time_edit.setEnabled(checked)
        if not checked:
            meta = self._node.metadata
            meta.deadline = None
            self._node.metadata = meta
            self.node_changed.emit(self._node)
        else:
            self._update_deadline()

    def _on_date_changed(self, date: QDate):
        self._update_deadline()

    def _on_time_changed(self, time: QTime):
        self._update_deadline()

    def _update_deadline(self):
        if self._updating or not self._node or not self.has_deadline_check.isChecked():
            return
        import time
        q_dt = self.date_edit.date().toPython()
        q_t = self.time_edit.time().toPython()
        import datetime
        dt = datetime.datetime.combine(q_dt, q_t)
        meta = self._node.metadata
        meta.deadline = dt.timestamp()
        self._node.metadata = meta
        self.node_changed.emit(self._node)

    def _add_tag(self):
        if not self._node:
            return
        tag = self.tag_input.text().strip()
        if tag and tag not in self._node.metadata.tags:
            meta = self._node.metadata
            meta.tags.append(tag)
            self._node.metadata = meta
            self.tags_list.addItem(tag)
            self.tag_input.clear()
            self.node_changed.emit(self._node)

    def _remove_tag(self):
        if not self._node:
            return
        current_item = self.tags_list.currentItem()
        if current_item:
            tag = current_item.text()
            meta = self._node.metadata
            if tag in meta.tags:
                meta.tags.remove(tag)
                self._node.metadata = meta
                self.tags_list.takeItem(self.tags_list.row(current_item))
                self.node_changed.emit(self._node)

    def _add_link(self):
        if not self._node:
            return
        link = self.link_input.text().strip()
        if link and link not in self._node.metadata.hyperlinks:
            meta = self._node.metadata
            meta.hyperlinks.append(link)
            self._node.metadata = meta
            self.links_list.addItem(link)
            self.link_input.clear()
            self.node_changed.emit(self._node)

    def _remove_link(self):
        if not self._node:
            return
        current_item = self.links_list.currentItem()
        if current_item:
            link = current_item.text()
            meta = self._node.metadata
            if link in meta.hyperlinks:
                meta.hyperlinks.remove(link)
                self._node.metadata = meta
                self.links_list.takeItem(self.links_list.row(current_item))
                self.node_changed.emit(self._node)

    def _on_connection_style_changed(self, index: int):
        if self._updating or not self._current_connection:
            return
        style = self._current_connection.style
        style.style = self.connection_style_combo.itemData(index)
        self._current_connection.style = style
        self.connection_changed.emit(self._current_connection)

    def _choose_connection_color(self):
        if not self._current_connection:
            return
        color = QColorDialog.getColor(self._current_connection.style.line_color, self, "选择连线颜色")
        if color.isValid():
            style = self._current_connection.style
            style.line_color = color
            self._current_connection.style = style
            self._update_color_button(self.connection_color_btn, color)
            self.connection_changed.emit(self._current_connection)

    def _on_connection_width_changed(self, value: float):
        if self._updating or not self._current_connection:
            return
        style = self._current_connection.style
        style.line_width = value
        self._current_connection.style = style
        self.connection_changed.emit(self._current_connection)

    def _on_curvature_changed(self, value: int):
        if self._updating or not self._current_connection:
            return
        style = self._current_connection.style
        style.curvature = value / 100.0
        self._current_connection.style = style
        self.connection_changed.emit(self._current_connection)

    def _on_start_arrow_changed(self, index: int):
        if self._updating or not self._current_connection:
            return
        style = self._current_connection.style
        style.start_arrow = self.start_arrow_combo.itemData(index)
        self._current_connection.style = style
        self.connection_changed.emit(self._current_connection)

    def _on_end_arrow_changed(self, index: int):
        if self._updating or not self._current_connection:
            return
        style = self._current_connection.style
        style.end_arrow = self.end_arrow_combo.itemData(index)
        self._current_connection.style = style
        self.connection_changed.emit(self._current_connection)

    def apply_style_to_selected(self, nodes: List[Node]):
        if not self._node or not nodes:
            return

        style = self._node.style
        for node in nodes:
            if node != self._node:
                node.style = style

        self.node_changed.emit(self._node)
