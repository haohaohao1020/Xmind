#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Optional
from PySide6.QtWidgets import (
    QToolBar, QWidgetAction, QComboBox, QLabel, QSpinBox,
    QColorDialog, QToolButton, QMenu
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QIcon, QKeySequence, QColor

from core.models import NodeShape, ConnectionStyle
from core.layout_engine import LayoutType


class ToolBar(QToolBar):
    action_triggered = Signal(str)
    layout_selected = Signal(object)
    theme_selected = Signal(str)
    shape_selected = Signal(object)
    zoom_changed = Signal(float)

    def __init__(self, title: str = "工具栏", parent=None):
        super().__init__(title, parent)
        self.setMovable(True)
        self.setFloatable(True)
        self.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.setStyleSheet("""
            QToolBar {
                spacing: 3px;
                padding: 5px;
            }
            QToolButton {
                padding: 6px 12px;
                border-radius: 4px;
                min-width: 60px;
            }
            QToolButton:hover {
                background-color: rgba(100, 180, 255, 30);
            }
            QToolButton:pressed {
                background-color: rgba(100, 180, 255, 50);
            }
        """)

        self._create_file_actions()
        self.addSeparator()
        self._create_edit_actions()
        self.addSeparator()
        self._create_view_actions()
        self.addSeparator()
        self._create_node_actions()
        self.addSeparator()
        self._create_layout_actions()
        self.addSeparator()
        self._create_style_actions()
        self.addSeparator()
        self._create_zoom_actions()

    def _create_file_actions(self):
        self.new_act = QAction("新建", self)
        self.new_act.setShortcut(QKeySequence.New)
        self.new_act.setToolTip("新建思维导图 (Ctrl+N)")
        self.new_act.triggered.connect(lambda: self.action_triggered.emit("new_file"))
        self.addAction(self.new_act)

        self.open_act = QAction("打开", self)
        self.open_act.setShortcut(QKeySequence.Open)
        self.open_act.setToolTip("打开文件 (Ctrl+O)")
        self.open_act.triggered.connect(lambda: self.action_triggered.emit("open_file"))
        self.addAction(self.open_act)

        self.save_act = QAction("保存", self)
        self.save_act.setShortcut(QKeySequence.Save)
        self.save_act.setToolTip("保存文件 (Ctrl+S)")
        self.save_act.triggered.connect(lambda: self.action_triggered.emit("save_file"))
        self.addAction(self.save_act)

        self.save_as_act = QAction("另存为", self)
        self.save_as_act.setShortcut(QKeySequence.SaveAs)
        self.save_as_act.setToolTip("另存为 (Ctrl+Shift+S)")
        self.save_as_act.triggered.connect(lambda: self.action_triggered.emit("save_as"))
        self.addAction(self.save_as_act)

        self.export_act = QAction("导出", self)
        self.export_act.setShortcut("Ctrl+E")
        self.export_act.setToolTip("导出 (Ctrl+E)")
        self.export_act.triggered.connect(lambda: self.action_triggered.emit("export"))
        self.addAction(self.export_act)

    def _create_edit_actions(self):
        self.undo_act = QAction("撤销", self)
        self.undo_act.setShortcut(QKeySequence.Undo)
        self.undo_act.setToolTip("撤销 (Ctrl+Z)")
        self.undo_act.setEnabled(False)
        self.undo_act.triggered.connect(lambda: self.action_triggered.emit("undo"))
        self.addAction(self.undo_act)

        self.redo_act = QAction("重做", self)
        self.redo_act.setShortcut(QKeySequence.Redo)
        self.redo_act.setToolTip("重做 (Ctrl+Y)")
        self.redo_act.setEnabled(False)
        self.redo_act.triggered.connect(lambda: self.action_triggered.emit("redo"))
        self.addAction(self.redo_act)

        self.addSeparator()

        self.cut_act = QAction("剪切", self)
        self.cut_act.setShortcut(QKeySequence.Cut)
        self.cut_act.setToolTip("剪切 (Ctrl+X)")
        self.cut_act.triggered.connect(lambda: self.action_triggered.emit("cut"))
        self.addAction(self.cut_act)

        self.copy_act = QAction("复制", self)
        self.copy_act.setShortcut(QKeySequence.Copy)
        self.copy_act.setToolTip("复制 (Ctrl+C)")
        self.copy_act.triggered.connect(lambda: self.action_triggered.emit("copy"))
        self.addAction(self.copy_act)

        self.paste_act = QAction("粘贴", self)
        self.paste_act.setShortcut(QKeySequence.Paste)
        self.paste_act.setToolTip("粘贴 (Ctrl+V)")
        self.paste_act.triggered.connect(lambda: self.action_triggered.emit("paste"))
        self.addAction(self.paste_act)

        self.delete_act = QAction("删除", self)
        self.delete_act.setShortcut(QKeySequence.Delete)
        self.delete_act.setToolTip("删除 (Delete)")
        self.delete_act.triggered.connect(lambda: self.action_triggered.emit("delete"))
        self.addAction(self.delete_act)

        self.addSeparator()

        self.find_act = QAction("查找", self)
        self.find_act.setShortcut(QKeySequence.Find)
        self.find_act.setToolTip("查找 (Ctrl+F)")
        self.find_act.triggered.connect(lambda: self.action_triggered.emit("find"))
        self.addAction(self.find_act)

    def _create_view_actions(self):
        self.zoom_in_act = QAction("放大", self)
        self.zoom_in_act.setShortcut(QKeySequence.ZoomIn)
        self.zoom_in_act.setToolTip("放大 (Ctrl+=)")
        self.zoom_in_act.triggered.connect(lambda: self.action_triggered.emit("zoom_in"))
        self.addAction(self.zoom_in_act)

        self.zoom_out_act = QAction("缩小", self)
        self.zoom_out_act.setShortcut(QKeySequence.ZoomOut)
        self.zoom_out_act.setToolTip("缩小 (Ctrl+-)")
        self.zoom_out_act.triggered.connect(lambda: self.action_triggered.emit("zoom_out"))
        self.addAction(self.zoom_out_act)

        self.zoom_fit_act = QAction("适应窗口", self)
        self.zoom_fit_act.setShortcut("Ctrl+9")
        self.zoom_fit_act.setToolTip("适应窗口 (Ctrl+9)")
        self.zoom_fit_act.triggered.connect(lambda: self.action_triggered.emit("zoom_fit"))
        self.addAction(self.zoom_fit_act)

        self.zoom_reset_act = QAction("重置缩放", self)
        self.zoom_reset_act.setShortcut("Ctrl+0")
        self.zoom_reset_act.setToolTip("重置缩放 (Ctrl+0)")
        self.zoom_reset_act.triggered.connect(lambda: self.action_triggered.emit("zoom_reset"))
        self.addAction(self.zoom_reset_act)

        self.addSeparator()

        self.grid_act = QAction("显示网格", self)
        self.grid_act.setCheckable(True)
        self.grid_act.setShortcut("Ctrl+G")
        self.grid_act.setToolTip("显示网格 (Ctrl+G)")
        self.grid_act.toggled.connect(lambda v: self.action_triggered.emit("toggle_grid" if v else "hide_grid"))
        self.addAction(self.grid_act)

        self.fullscreen_act = QAction("全屏", self)
        self.fullscreen_act.setShortcut("F11")
        self.fullscreen_act.setToolTip("全屏模式 (F11)")
        self.fullscreen_act.setCheckable(True)
        self.fullscreen_act.toggled.connect(lambda v: self.action_triggered.emit("fullscreen" if v else "exit_fullscreen"))
        self.addAction(self.fullscreen_act)

        self.focus_act = QAction("专注模式", self)
        self.focus_act.setShortcut("F12")
        self.focus_act.setToolTip("专注模式 (F12)")
        self.focus_act.setCheckable(True)
        self.focus_act.toggled.connect(lambda v: self.action_triggered.emit("focus_mode" if v else "exit_focus"))
        self.addAction(self.focus_act)

    def _create_node_actions(self):
        self.add_child_act = QAction("添加子主题", self)
        self.add_child_act.setShortcut("Tab")
        self.add_child_act.setToolTip("添加子主题 (Tab)")
        self.add_child_act.triggered.connect(lambda: self.action_triggered.emit("add_child"))
        self.addAction(self.add_child_act)

        self.add_sibling_act = QAction("添加兄弟主题", self)
        self.add_sibling_act.setShortcut("Enter")
        self.add_sibling_act.setToolTip("添加兄弟主题 (Enter)")
        self.add_sibling_act.triggered.connect(lambda: self.action_triggered.emit("add_sibling"))
        self.addAction(self.add_sibling_act)

        self.addSeparator()

        self.collapse_act = QAction("折叠", self)
        self.collapse_act.setShortcut("Ctrl+-")
        self.collapse_act.setToolTip("折叠 (Ctrl+-)")
        self.collapse_act.triggered.connect(lambda: self.action_triggered.emit("collapse"))
        self.addAction(self.collapse_act)

        self.expand_act = QAction("展开", self)
        self.expand_act.setShortcut("Ctrl++")
        self.expand_act.setToolTip("展开 (Ctrl++)")
        self.expand_act.triggered.connect(lambda: self.action_triggered.emit("expand"))
        self.addAction(self.expand_act)

        self.addSeparator()

        self.edit_text_act = QAction("编辑文本", self)
        self.edit_text_act.setShortcut("F2")
        self.edit_text_act.setToolTip("编辑文本 (F2)")
        self.edit_text_act.triggered.connect(lambda: self.action_triggered.emit("edit_text"))
        self.addAction(self.edit_text_act)

    def _create_layout_actions(self):
        layout_menu = QMenu(self)

        mindmap_act = QAction("思维导图", self)
        mindmap_act.triggered.connect(lambda: self.layout_selected.emit(LayoutType.MINDMAP))
        layout_menu.addAction(mindmap_act)

        orgchart_act = QAction("组织结构图", self)
        orgchart_act.triggered.connect(lambda: self.layout_selected.emit(LayoutType.ORG_CHART))
        layout_menu.addAction(orgchart_act)

        fishbone_act = QAction("鱼骨图", self)
        fishbone_act.triggered.connect(lambda: self.layout_selected.emit(LayoutType.FISHBONE))
        layout_menu.addAction(fishbone_act)

        timeline_act = QAction("时间轴", self)
        timeline_act.triggered.connect(lambda: self.layout_selected.emit(LayoutType.TIMELINE))
        layout_menu.addAction(timeline_act)

        tree_act = QAction("树形图", self)
        tree_act.triggered.connect(lambda: self.layout_selected.emit(LayoutType.TREE_RIGHT))
        layout_menu.addAction(tree_act)

        radial_act = QAction("放射图", self)
        radial_act.triggered.connect(lambda: self.layout_selected.emit(LayoutType.RADIAL))
        layout_menu.addAction(radial_act)

        self.layout_btn = QToolButton(self)
        self.layout_btn.setText("布局")
        self.layout_btn.setToolTip("选择布局方式")
        self.layout_btn.setMenu(layout_menu)
        self.layout_btn.setPopupMode(QToolButton.InstantPopup)
        self.layout_btn.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.addWidget(self.layout_btn)

        self.auto_arrange_act = QAction("自动排列", self)
        self.auto_arrange_act.setShortcut("Ctrl+L")
        self.auto_arrange_act.setToolTip("自动排列 (Ctrl+L)")
        self.auto_arrange_act.triggered.connect(lambda: self.action_triggered.emit("auto_arrange"))
        self.addAction(self.auto_arrange_act)

    def _create_style_actions(self):
        theme_label = QLabel("主题:", self)
        theme_label_action = QWidgetAction(self)
        theme_label_action.setDefaultWidget(theme_label)
        self.addAction(theme_label_action)

        self.theme_combo = QComboBox(self)
        self.theme_combo.setToolTip("选择主题")
        self.theme_combo.addItems(["经典蓝", "海洋蓝", "日落橙", "森林绿", "典雅紫", "暗夜黑", "简约风"])
        self.theme_combo.currentTextChanged.connect(lambda t: self.theme_selected.emit(t))
        theme_action = QWidgetAction(self)
        theme_action.setDefaultWidget(self.theme_combo)
        self.addAction(theme_action)

        self.addSeparator()

        shape_label = QLabel("形状:", self)
        shape_label_action = QWidgetAction(self)
        shape_label_action.setDefaultWidget(shape_label)
        self.addAction(shape_label_action)

        self.shape_combo = QComboBox(self)
        self.shape_combo.setToolTip("选择节点形状")
        self.shape_combo.addItem("圆角矩形", NodeShape.ROUNDED_RECTANGLE)
        self.shape_combo.addItem("矩形", NodeShape.RECTANGLE)
        self.shape_combo.addItem("椭圆", NodeShape.ELLIPSE)
        self.shape_combo.addItem("菱形", NodeShape.DIAMOND)
        self.shape_combo.addItem("云朵", NodeShape.CLOUD)
        self.shape_combo.addItem("平行四边形", NodeShape.PARALLELOGRAM)
        self.shape_combo.addItem("六边形", NodeShape.HEXAGON)
        self.shape_combo.currentIndexChanged.connect(lambda i: self.shape_selected.emit(self.shape_combo.itemData(i)))
        shape_action = QWidgetAction(self)
        shape_action.setDefaultWidget(self.shape_combo)
        self.addAction(shape_action)

        self.addSeparator()

        self.color_btn = QToolButton(self)
        self.color_btn.setText("节点颜色")
        self.color_btn.setToolTip("选择节点颜色")
        self.color_btn.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.color_btn.clicked.connect(self._choose_color)
        self.addWidget(self.color_btn)

    def _create_zoom_actions(self):
        self.zoom_label = QLabel("缩放: ", self)
        zoom_label_action = QWidgetAction(self)
        zoom_label_action.setDefaultWidget(self.zoom_label)
        self.addAction(zoom_label_action)

        self.zoom_spin = QSpinBox(self)
        self.zoom_spin.setRange(10, 500)
        self.zoom_spin.setValue(100)
        self.zoom_spin.setSuffix(" %")
        self.zoom_spin.setToolTip("缩放比例")
        self.zoom_spin.valueChanged.connect(lambda v: self.zoom_changed.emit(v / 100.0))
        zoom_action = QWidgetAction(self)
        zoom_action.setDefaultWidget(self.zoom_spin)
        self.addAction(zoom_action)

    def _choose_color(self):
        color = QColorDialog.getColor(QColor(70, 130, 180), self, "选择节点颜色")
        if color.isValid():
            self.action_triggered.emit(f"color:{color.name()}")

    def set_zoom_value(self, zoom: float) -> None:
        self.zoom_spin.blockSignals(True)
        self.zoom_spin.setValue(int(zoom * 100))
        self.zoom_spin.blockSignals(False)

    def set_undo_enabled(self, enabled: bool) -> None:
        self.undo_act.setEnabled(enabled)

    def set_redo_enabled(self, enabled: bool) -> None:
        self.redo_act.setEnabled(enabled)

    def set_grid_checked(self, checked: bool) -> None:
        self.grid_act.blockSignals(True)
        self.grid_act.setChecked(checked)
        self.grid_act.blockSignals(False)
