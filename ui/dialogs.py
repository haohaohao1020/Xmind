#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Optional, Dict, List
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QCheckBox, QSpinBox, QDoubleSpinBox,
    QFileDialog, QMessageBox, QTabWidget, QWidget, QListWidget,
    QListWidgetItem, QTableWidget, QTableWidgetItem, QHeaderView,
    QKeySequenceEdit, QGroupBox, QRadioButton, QButtonGroup,
    QColorDialog, QFontDialog, QSlider, QProgressBar
)
from PySide6.QtCore import Qt, Signal, QThread, QObject
from PySide6.QtGui import QIcon, QKeySequence, QColor, QFont

from core.shortcuts import ShortcutManager
from core.models import MindMapDocument
from core.themes import ThemeTemplate, ThemeManager


class PasswordDialog(QDialog):
    def __init__(self, title: str = "输入密码", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self._password = ""
        self._setup_ui()

    def _setup_ui(self):
        layout = QFormLayout(self)

        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.password_edit.setPlaceholderText("请输入密码...")
        layout.addRow("密码:", self.password_edit)

        self.confirm_edit = QLineEdit()
        self.confirm_edit.setEchoMode(QLineEdit.Password)
        self.confirm_edit.setPlaceholderText("确认密码...")
        self.confirm_edit.setVisible(False)
        layout.addRow("确认:", self.confirm_edit)

        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self._on_ok)
        btn_layout.addWidget(ok_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addRow(btn_layout)

    def set_confirm_mode(self, enabled: bool):
        self.confirm_edit.setVisible(enabled)

    def get_password(self) -> str:
        return self._password

    def _on_ok(self):
        password = self.password_edit.text()
        if self.confirm_edit.isVisible():
            if password != self.confirm_edit.text():
                QMessageBox.warning(self, "错误", "两次输入的密码不一致")
                return
        self._password = password
        self.accept()


class ExportDialog(QDialog):
    export_triggered = Signal(str, str, dict)

    def __init__(self, document: MindMapDocument, parent=None):
        super().__init__(parent)
        self.setWindowTitle("导出")
        self._document = document
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        form_layout = QFormLayout()

        self.format_combo = QComboBox()
        self.format_combo.addItem("PNG 图片", "png")
        self.format_combo.addItem("JPG 图片", "jpg")
        self.format_combo.addItem("PDF 文档", "pdf")
        self.format_combo.addItem("SVG 矢量图", "svg")
        self.format_combo.addItem("Markdown", "md")
        self.format_combo.addItem("Excel 大纲", "xlsx")
        self.format_combo.currentIndexChanged.connect(self._on_format_changed)
        form_layout.addRow("格式:", self.format_combo)

        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("选择导出路径...")
        form_layout.addRow("路径:", self.path_edit)

        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._browse_path)
        form_layout.addRow("", browse_btn)

        options_group = QGroupBox("导出选项")
        options_layout = QFormLayout(options_group)

        self.quality_spin = QSpinBox()
        self.quality_spin.setRange(10, 100)
        self.quality_spin.setValue(90)
        options_layout.addRow("JPG 质量:", self.quality_spin)

        self.transparent_check = QCheckBox("透明背景 (PNG)")
        self.transparent_check.setChecked(False)
        options_layout.addRow(self.transparent_check)

        self.high_res_check = QCheckBox("高分辨率")
        self.high_res_check.setChecked(True)
        options_layout.addRow(self.high_res_check)

        layout.addLayout(form_layout)
        layout.addWidget(options_group)

        btn_layout = QHBoxLayout()
        export_btn = QPushButton("导出")
        export_btn.clicked.connect(self._on_export)
        btn_layout.addWidget(export_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)

        self._on_format_changed(0)

    def _on_format_changed(self, index: int):
        fmt = self.format_combo.itemData(index)
        is_image = fmt in ["png", "jpg", "svg"]
        self.quality_spin.setEnabled(fmt == "jpg")
        self.transparent_check.setEnabled(fmt == "png")
        self.high_res_check.setEnabled(is_image)

    def _browse_path(self):
        fmt = self.format_combo.itemData(self.format_combo.currentIndex())
        filters = {
            'png': "PNG 图片 (*.png)",
            'jpg': "JPG 图片 (*.jpg)",
            'pdf': "PDF 文档 (*.pdf)",
            'svg': "SVG 矢量图 (*.svg)",
            'md': "Markdown (*.md)",
            'xlsx': "Excel (*.xlsx)",
        }
        file_filter = filters.get(fmt, "所有文件 (*.*)")

        default_name = f"{self._document.title}.{fmt}"
        path, _ = QFileDialog.getSaveFileName(
            self, "选择导出路径", default_name, file_filter
        )
        if path:
            self.path_edit.setText(path)

    def _on_export(self):
        fmt = self.format_combo.itemData(self.format_combo.currentIndex())
        path = self.path_edit.text().strip()

        if not path:
            QMessageBox.warning(self, "警告", "请选择导出路径")
            return

        options = {
            'quality': self.quality_spin.value(),
            'transparent': self.transparent_check.isChecked(),
            'high_res': self.high_res_check.isChecked(),
        }

        self.export_triggered.emit(fmt, path, options)
        self.accept()


class FindReplaceDialog(QDialog):
    find_triggered = Signal(str, bool, bool)
    replace_triggered = Signal(str, str, bool, bool)
    replace_all_triggered = Signal(str, str, bool, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("查找和替换")
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        form_layout = QFormLayout()

        self.find_edit = QLineEdit()
        self.find_edit.setPlaceholderText("输入要查找的文本...")
        form_layout.addRow("查找:", self.find_edit)

        self.replace_edit = QLineEdit()
        self.replace_edit.setPlaceholderText("输入要替换的文本...")
        form_layout.addRow("替换为:", self.replace_edit)

        self.case_sensitive_check = QCheckBox("区分大小写")
        self.case_sensitive_check.setChecked(False)
        form_layout.addRow(self.case_sensitive_check)

        self.whole_word_check = QCheckBox("全字匹配")
        self.whole_word_check.setChecked(False)
        form_layout.addRow(self.whole_word_check)

        layout.addLayout(form_layout)

        btn_layout = QHBoxLayout()

        find_btn = QPushButton("查找下一个")
        find_btn.clicked.connect(self._on_find)
        btn_layout.addWidget(find_btn)

        replace_btn = QPushButton("替换")
        replace_btn.clicked.connect(self._on_replace)
        btn_layout.addWidget(replace_btn)

        replace_all_btn = QPushButton("全部替换")
        replace_all_btn.clicked.connect(self._on_replace_all)
        btn_layout.addWidget(replace_all_btn)

        cancel_btn = QPushButton("关闭")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)

        self.results_label = QLabel("")
        layout.addWidget(self.results_label)

    def set_results_text(self, text: str):
        self.results_label.setText(text)

    def _on_find(self):
        text = self.find_edit.text()
        if not text:
            return
        self.find_triggered.emit(
            text,
            self.case_sensitive_check.isChecked(),
            self.whole_word_check.isChecked()
        )

    def _on_replace(self):
        find_text = self.find_edit.text()
        replace_text = self.replace_edit.text()
        if not find_text:
            return
        self.replace_triggered.emit(
            find_text,
            replace_text,
            self.case_sensitive_check.isChecked(),
            self.whole_word_check.isChecked()
        )

    def _on_replace_all(self):
        find_text = self.find_edit.text()
        replace_text = self.replace_edit.text()
        if not find_text:
            return
        self.replace_all_triggered.emit(
            find_text,
            replace_text,
            self.case_sensitive_check.isChecked(),
            self.whole_word_check.isChecked()
        )


class ShortcutSettingsDialog(QDialog):
    shortcuts_changed = Signal()

    def __init__(self, shortcut_manager: ShortcutManager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("快捷键设置")
        self._shortcut_manager = shortcut_manager
        self._setup_ui()
        self.resize(600, 500)

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        self.category_combo = QComboBox()
        self.category_combo.addItems(self._shortcut_manager.categories())
        self.category_combo.currentTextChanged.connect(self._refresh_table)
        layout.addWidget(self.category_combo)

        self.shortcuts_table = QTableWidget()
        self.shortcuts_table.setColumnCount(3)
        self.shortcuts_table.setHorizontalHeaderLabels(["操作", "描述", "快捷键"])
        self.shortcuts_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.shortcuts_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.shortcuts_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.shortcuts_table.setEditTriggers(QTableWidget.DoubleClicked)
        layout.addWidget(self.shortcuts_table)

        btn_layout = QHBoxLayout()

        reset_btn = QPushButton("重置选中")
        reset_btn.clicked.connect(self._reset_selected)
        btn_layout.addWidget(reset_btn)

        reset_all_btn = QPushButton("重置全部")
        reset_all_btn.clicked.connect(self._reset_all)
        btn_layout.addWidget(reset_all_btn)

        btn_layout.addStretch()

        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)

        layout.addLayout(btn_layout)

        self._refresh_table(self.category_combo.currentText())

    def _refresh_table(self, category: str):
        shortcuts = self._shortcut_manager.get_shortcuts_by_category(category)
        self.shortcuts_table.setRowCount(len(shortcuts))

        for row, shortcut in enumerate(shortcuts):
            name_item = QTableWidgetItem(shortcut.name)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            self.shortcuts_table.setItem(row, 0, name_item)

            desc_item = QTableWidgetItem(shortcut.description)
            desc_item.setFlags(desc_item.flags() & ~Qt.ItemIsEditable)
            self.shortcuts_table.setItem(row, 1, desc_item)

            key_item = QTableWidgetItem(shortcut.current_key)
            key_item.setData(Qt.UserRole, shortcut.name)
            self.shortcuts_table.setItem(row, 2, key_item)

        self.shortcuts_table.itemDoubleClicked.connect(self._on_item_double_clicked)

    def _on_item_double_clicked(self, item: QTableWidgetItem):
        if item.column() != 2:
            return

        name = item.data(Qt.UserRole)
        shortcut = self._shortcut_manager.get_shortcut(name)
        if not shortcut:
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("设置快捷键")
        layout = QVBoxLayout(dialog)

        key_edit = QKeySequenceEdit(shortcut.current_key)
        layout.addWidget(key_edit)

        conflict_label = QLabel("")
        layout.addWidget(conflict_label)

        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        cancel_btn = QPushButton("取消")
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        def check_conflict():
            new_key = key_edit.keySequence().toString()
            conflicts = self._shortcut_manager.is_key_conflict(new_key, name)
            if conflicts:
                conflict_label.setText(f"⚠️ 与以下快捷键冲突: {', '.join(conflicts)}")
            else:
                conflict_label.setText("")

        key_edit.keySequenceChanged.connect(lambda ks: check_conflict())

        def on_ok():
            new_key = key_edit.keySequence().toString()
            if self._shortcut_manager.set_shortcut_key(name, new_key):
                item.setText(new_key)
                self.shortcuts_changed.emit()
            dialog.accept()

        ok_btn.clicked.connect(on_ok)
        cancel_btn.clicked.connect(dialog.reject)

        dialog.exec()

    def _reset_selected(self):
        current_row = self.shortcuts_table.currentRow()
        if current_row >= 0:
            item = self.shortcuts_table.item(current_row, 2)
            if item:
                name = item.data(Qt.UserRole)
                if self._shortcut_manager.reset_shortcut(name):
                    shortcut = self._shortcut_manager.get_shortcut(name)
                    if shortcut:
                        item.setText(shortcut.current_key)
                        self.shortcuts_changed.emit()

    def _reset_all(self):
        reply = QMessageBox.question(
            self, "确认",
            "确定要重置所有快捷键吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self._shortcut_manager.reset_all_shortcuts()
            self._refresh_table(self.category_combo.currentText())
            self.shortcuts_changed.emit()


class ThemeSelectorDialog(QDialog):
    theme_selected = Signal(str)

    def __init__(self, theme_manager: ThemeManager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("选择主题")
        self._theme_manager = theme_manager
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        self.themes_list = QListWidget()
        self.themes_list.setViewMode(QListWidget.IconMode)
        self.themes_list.setIconSize(self._icon_size())
        self.themes_list.setResizeMode(QListWidget.Adjust)
        self.themes_list.setSpacing(10)
        self.themes_list.setMovement(QListWidget.Static)
        self.themes_list.itemDoubleClicked.connect(self._on_item_double_clicked)

        for theme in self._theme_manager.get_all_themes():
            item = QListWidgetItem(self._create_theme_icon(theme), theme.name)
            item.setData(Qt.UserRole, theme.name)
            item.setToolTip(theme.description)
            self.themes_list.addItem(item)

        layout.addWidget(self.themes_list)

        btn_layout = QHBoxLayout()
        apply_btn = QPushButton("应用")
        apply_btn.clicked.connect(self._on_apply)
        btn_layout.addWidget(apply_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)

    def _icon_size(self):
        from PySide6.QtCore import QSize
        return QSize(120, 80)

    def _create_theme_icon(self, theme: ThemeTemplate) -> QIcon:
        from PySide6.QtGui import QPixmap, QPainter, QBrush, QPen, QColor
        from PySide6.QtCore import QSize, QRect

        size = self._icon_size()
        pixmap = QPixmap(size)
        pixmap.fill(theme.colors.background)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        for i, color in enumerate(theme.node_colors[:3]):
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(color.darker(120), 1))
            x = 10 + i * 35
            y = 10 + (i % 2) * 20
            painter.drawRoundedRect(QRect(x, y, 30, 20), 4, 4)

        painter.end()
        return QIcon(pixmap)

    def _on_item_double_clicked(self, item: QListWidgetItem):
        theme_name = item.data(Qt.UserRole)
        self.theme_selected.emit(theme_name)
        self.accept()

    def _on_apply(self):
        current_item = self.themes_list.currentItem()
        if current_item:
            theme_name = current_item.data(Qt.UserRole)
            self.theme_selected.emit(theme_name)
            self.accept()


class PreferencesDialog(QDialog):
    preferences_changed = Signal(dict)

    def __init__(self, current_settings: dict = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("偏好设置")
        self._settings = current_settings or {}
        self._setup_ui()
        self.resize(500, 400)

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        tab_widget = QTabWidget()
        tab_widget.addTab(self._create_general_tab(), "常规")
        tab_widget.addTab(self._create_appearance_tab(), "外观")
        tab_widget.addTab(self._create_editor_tab(), "编辑器")
        tab_widget.addTab(self._create_backup_tab(), "备份")
        layout.addWidget(tab_widget)

        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self._on_ok)
        btn_layout.addWidget(ok_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)

    def _create_general_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)

        self.language_combo = QComboBox()
        self.language_combo.addItem("简体中文", "zh_CN")
        self.language_combo.addItem("English", "en_US")
        layout.addRow("语言:", self.language_combo)

        self.auto_save_check = QCheckBox("自动保存")
        self.auto_save_check.setChecked(self._settings.get('auto_save', True))
        layout.addRow(self.auto_save_check)

        self.auto_save_interval_spin = QSpinBox()
        self.auto_save_interval_spin.setRange(1, 60)
        self.auto_save_interval_spin.setValue(self._settings.get('auto_save_interval', 5))
        self.auto_save_interval_spin.setSuffix(" 分钟")
        layout.addRow("自动保存间隔:", self.auto_save_interval_spin)

        self.auto_load_check = QCheckBox("自动加载上次文件")
        self.auto_load_check.setChecked(self._settings.get('auto_load', False))
        layout.addRow(self.auto_load_check)

        return widget

    def _create_appearance_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)

        theme_group = QGroupBox("主题")
        theme_layout = QHBoxLayout(theme_group)

        self.light_radio = QRadioButton("浅色")
        self.dark_radio = QRadioButton("深色")
        self.system_radio = QRadioButton("跟随系统")

        theme_group_btn = QButtonGroup(self)
        theme_group_btn.addButton(self.light_radio, 0)
        theme_group_btn.addButton(self.dark_radio, 1)
        theme_group_btn.addButton(self.system_radio, 2)

        theme_mode = self._settings.get('theme_mode', 0)
        if theme_mode == 0:
            self.light_radio.setChecked(True)
        elif theme_mode == 1:
            self.dark_radio.setChecked(True)
        else:
            self.system_radio.setChecked(True)

        theme_layout.addWidget(self.light_radio)
        theme_layout.addWidget(self.dark_radio)
        theme_layout.addWidget(self.system_radio)
        layout.addRow(theme_group)

        self.hdpi_check = QCheckBox("高 DPI 适配")
        self.hdpi_check.setChecked(self._settings.get('hdpi', True))
        layout.addRow(self.hdpi_check)

        self.animations_check = QCheckBox("启用动画效果")
        self.animations_check.setChecked(self._settings.get('animations', True))
        layout.addRow(self.animations_check)

        return widget

    def _create_editor_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)

        self.default_font_combo = QFontComboBox()
        default_font = self._settings.get('default_font', QFont("Microsoft YaHei"))
        self.default_font_combo.setCurrentFont(default_font)
        layout.addRow("默认字体:", self.default_font_combo)

        self.default_font_size_spin = QSpinBox()
        self.default_font_size_spin.setRange(6, 72)
        self.default_font_size_spin.setValue(self._settings.get('default_font_size', 11))
        layout.addRow("默认字号:", self.default_font_size_spin)

        self.snap_check = QCheckBox("自动对齐")
        self.snap_check.setChecked(self._settings.get('snap_to_grid', True))
        layout.addRow(self.snap_check)

        self.grid_size_spin = QSpinBox()
        self.grid_size_spin.setRange(5, 100)
        self.grid_size_spin.setValue(self._settings.get('grid_size', 20))
        layout.addRow("网格大小:", self.grid_size_spin)

        self.guides_check = QCheckBox("显示辅助线")
        self.guides_check.setChecked(self._settings.get('show_guides', True))
        layout.addRow(self.guides_check)

        return widget

    def _create_backup_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)

        self.backup_check = QCheckBox("启用备份")
        self.backup_check.setChecked(self._settings.get('backup_enabled', True))
        layout.addRow(self.backup_check)

        self.backup_keep_days_spin = QSpinBox()
        self.backup_keep_days_spin.setRange(1, 365)
        self.backup_keep_days_spin.setValue(self._settings.get('backup_keep_days', 7))
        layout.addRow("保留天数:", self.backup_keep_days_spin)

        self.backup_interval_spin = QSpinBox()
        self.backup_interval_spin.setRange(1, 60)
        self.backup_interval_spin.setValue(self._settings.get('backup_interval', 5))
        layout.addRow("间隔时间(分钟):", self.backup_interval_spin)

        self.backup_path_edit = QLineEdit()
        self.backup_path_edit.setText(self._settings.get('backup_path', ''))
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._browse_backup_path)
        path_layout = QHBoxLayout()
        path_layout.addWidget(self.backup_path_edit)
        path_layout.addWidget(browse_btn)
        path_widget = QWidget()
        path_widget.setLayout(path_layout)
        layout.addRow("备份路径:", path_widget)

        return widget

    def _browse_backup_path(self):
        path = QFileDialog.getExistingDirectory(self, "选择备份路径")
        if path:
            self.backup_path_edit.setText(path)

    def _on_ok(self):
        self._settings['theme'] = self.theme_combo.currentData()
        self._settings['auto_save'] = self.auto_save_check.isChecked()
        self._settings['auto_save_interval'] = self.auto_save_spin.value()
        self._settings['grid_size'] = self.grid_size_spin.value()
        self._settings['show_guides'] = self.guides_check.isChecked()
        self._settings['backup_enabled'] = self.backup_check.isChecked()
        self._settings['backup_keep_days'] = self.backup_keep_days_spin.value()
        self._settings['backup_interval'] = self.backup_interval_spin.value()
        self._settings['backup_path'] = self.backup_path_edit.text()
        self.preferences_changed.emit(self._settings)
        self.accept()