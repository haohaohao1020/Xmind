#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Optional, List
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QStatusBar, QLabel, QMessageBox, QFileDialog, QApplication,
    QMenuBar, QMenu
)
from PySide6.QtCore import Qt, Signal, QTimer, QSize
from PySide6.QtGui import QAction, QKeySequence, QIcon, QColor

from core.models import MindMapDocument, Node, NodeShape
from core.layout_engine import LayoutType
from core.canvas_widget import CanvasWidget
from core.file_manager import FileManager
from core.themes import ThemeManager
from core.shortcuts import ShortcutManager
from core.undo_stack import (
    UndoStack, AddNodeCommand, RemoveNodeCommand,
    ChangeNodePositionCommand, BatchMoveNodesCommand
)
from utils.helpers import EventBus, Event
from .toolbar import ToolBar
from .sidebar import SideBar
from .properties_panel import PropertiesPanel
from .tab_widget import TabWidget
from .dialogs import (
    ExportDialog, FindReplaceDialog, ShortcutSettingsDialog,
    ThemeSelectorDialog, PreferencesDialog, PasswordDialog
)


class MainWindow(QMainWindow):
    document_changed = Signal(object)

    def __init__(self):
        super().__init__()
        self._theme_manager = ThemeManager()
        self._file_manager = FileManager(self._theme_manager)
        self._shortcut_manager = ShortcutManager()
        self._event_bus = EventBus()
        self._clipboard: List[Node] = []
        self._settings = self._load_default_settings()
        self._is_fullscreen = False
        self._is_focus_mode = False

        self._setup_window()
        self._create_menus()
        self._setup_ui()
        self._setup_connections()
        self._setup_shortcuts()
        self._new_document()
        self._apply_theme()

    def _setup_window(self):
        self.setWindowTitle("XMind Pro - 专业思维导图")
        self.resize(1400, 900)
        self.setMinimumSize(800, 600)
        self.setDockNestingEnabled(True)

    def _load_default_settings(self) -> dict:
        return {
            'theme': 'classic',
            'auto_save': True,
            'auto_save_interval': 5,
            'grid_size': 20,
            'show_guides': True,
            'backup_enabled': True,
            'backup_keep_days': 7,
            'backup_interval': 5,
            'backup_path': '',
            'show_grid': True
        }

    def _create_menus(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件(&F)")
        file_menu.addAction(self._create_action("新建(&N)", QKeySequence.New, self._new_document))
        file_menu.addAction(self._create_action("打开(&O)...", QKeySequence.Open, self._open_document))
        file_menu.addSeparator()
        file_menu.addAction(self._create_action("保存(&S)", QKeySequence.Save, self._save_document))
        file_menu.addAction(self._create_action("另存为(&A)...", QKeySequence.SaveAs, self._save_document_as))
        file_menu.addSeparator()
        file_menu.addAction(self._create_action("导入(&I)...", "Ctrl+I", self._import_document))
        file_menu.addAction(self._create_action("导出(&E)...", "Ctrl+E", self._export_document))
        file_menu.addSeparator()
        file_menu.addAction(self._create_action("关闭标签(&C)", "Ctrl+W", self._close_current_tab))
        file_menu.addAction(self._create_action("退出(&X)", QKeySequence.Quit, self.close))

        edit_menu = menubar.addMenu("编辑(&E)")
        edit_menu.addAction(self._create_action("撤销(&U)", QKeySequence.Undo, self._undo))
        edit_menu.addAction(self._create_action("重做(&R)", QKeySequence.Redo, self._redo))
        edit_menu.addSeparator()
        edit_menu.addAction(self._create_action("剪切(&T)", QKeySequence.Cut, self._cut))
        edit_menu.addAction(self._create_action("复制(&C)", QKeySequence.Copy, self._copy))
        edit_menu.addAction(self._create_action("粘贴(&P)", QKeySequence.Paste, self._paste))
        edit_menu.addAction(self._create_action("删除(&D)", QKeySequence.Delete, self._delete))
        edit_menu.addSeparator()
        edit_menu.addAction(self._create_action("查找(&F)...", QKeySequence.Find, self._show_find_dialog))
        edit_menu.addAction(self._create_action("查找替换(&H)...", QKeySequence.Replace, self._show_find_replace_dialog))
        edit_menu.addSeparator()
        edit_menu.addAction(self._create_action("全选(&A)", QKeySequence.SelectAll, self._select_all))

        view_menu = menubar.addMenu("视图(&V)")
        view_menu.addAction(self._create_action("放大(&I)", QKeySequence.ZoomIn, self._zoom_in))
        view_menu.addAction(self._create_action("缩小(&O)", QKeySequence.ZoomOut, self._zoom_out))
        view_menu.addAction(self._create_action("适应窗口(&F)", "Ctrl+9", self._zoom_fit))
        view_menu.addAction(self._create_action("重置缩放(&R)", "Ctrl+0", self._zoom_reset))
        view_menu.addSeparator()
        view_menu.addAction(self._create_action("显示网格(&G)", "Ctrl+G", self._toggle_grid, checkable=True, checked=self._settings['show_grid']))
        view_menu.addSeparator()
        view_menu.addAction(self._create_action("全屏(&S)", "F11", self._toggle_fullscreen, checkable=True))
        view_menu.addAction(self._create_action("专注模式(&Z)", "F12", self._toggle_focus_mode, checkable=True))

        insert_menu = menubar.addMenu("插入(&N)")
        insert_menu.addAction(self._create_action("添加子主题(&C)", "Tab", self._add_child_node))
        insert_menu.addAction(self._create_action("添加兄弟主题(&S)", "Enter", self._add_sibling_node))

        format_menu = menubar.addMenu("格式(&M)")
        format_menu.addAction(self._create_action("主题(&T)...", "Ctrl+Shift+T", self._show_theme_dialog))
        format_menu.addAction(self._create_action("偏好设置(&P)...", "Ctrl+,", self._show_preferences_dialog))

        window_menu = menubar.addMenu("窗口(&W)")
        window_menu.addAction(self._create_action("下一个标签(&N)", "Ctrl+Tab", self._next_tab))
        window_menu.addAction(self._create_action("上一个标签(&P)", "Ctrl+Shift+Tab", self._prev_tab))

        help_menu = menubar.addMenu("帮助(&H)")
        help_menu.addAction(self._create_action("快捷键(&K)...", "Ctrl+K", self._show_shortcut_dialog))
        help_menu.addAction(self._create_action("关于(&A)...", "F1", self._show_about))

    def _create_action(self, text: str, shortcut: str, slot, checkable: bool = False, checked: bool = False) -> QAction:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(shortcut)
        if checkable:
            action.setCheckable(True)
            action.setChecked(checked)
        action.triggered.connect(slot)
        return action

    def _setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.toolbar = ToolBar("主工具栏", self)
        self.addToolBar(Qt.TopToolBarArea, self.toolbar)

        splitter = QSplitter(Qt.Horizontal, central_widget)

        self.sidebar = SideBar(self)
        self.sidebar.setMinimumWidth(250)
        splitter.addWidget(self.sidebar)

        center_widget = QWidget()
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(0, 0, 0, 0)
        self.tab_widget = TabWidget(self)
        center_layout.addWidget(self.tab_widget)
        splitter.addWidget(center_widget)

        self.properties_panel = PropertiesPanel(self)
        self.properties_panel.setMinimumWidth(300)
        splitter.addWidget(self.properties_panel)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 4)
        splitter.setStretchFactor(2, 1)

        main_layout.addWidget(splitter)

        self.statusbar = QStatusBar(self)
        self.setStatusBar(self.statusbar)
        self.status_label = QLabel("就绪")
        self.statusbar.addWidget(self.status_label)
        self.zoom_label = QLabel("100%")
        self.statusbar.addPermanentWidget(self.zoom_label)
        self.nodes_label = QLabel("节点: 1")
        self.statusbar.addPermanentWidget(self.nodes_label)

    def _setup_connections(self):
        self.toolbar.action_triggered.connect(self._on_toolbar_action)
        self.toolbar.layout_selected.connect(self._on_layout_selected)
        self.toolbar.theme_selected.connect(self._on_theme_selected)
        self.toolbar.shape_selected.connect(self._on_shape_selected)
        self.toolbar.zoom_changed.connect(self._on_zoom_changed)

        self.sidebar.node_selected.connect(self._on_node_selected)
        self.sidebar.layer_changed.connect(self._on_layer_changed)
        self.sidebar.search_triggered.connect(self._on_search)

        self.properties_panel.node_changed.connect(self._on_node_changed)

        self.tab_widget.document_switched.connect(self._on_document_switched)
        self.tab_widget.document_closed.connect(self._on_document_closed)

        self._event_bus.subscribe('node_moved', self._on_node_moved_event)
        self._event_bus.subscribe('document_modified', self._on_document_modified_event)

    def _setup_shortcuts(self):
        shortcuts = self._shortcut_manager.get_all_shortcuts()
        for action_name, shortcut in shortcuts.items():
            method = getattr(self, f"_shortcut_{action_name}", None)
            if method and shortcut:
                action = QAction(self)
                action.setShortcut(shortcut)
                action.triggered.connect(method)
                self.addAction(action)

    def _get_current_canvas(self) -> Optional[CanvasWidget]:
        return self.tab_widget.get_current_canvas()

    def _get_current_document(self) -> Optional[MindMapDocument]:
        return self.tab_widget.get_current_document()

    def _new_document(self):
        document = MindMapDocument()
        document.title = "未命名思维导图"
        root_node = Node("中心主题")
        document.root_node = root_node
        document.add_node(root_node)

        canvas = CanvasWidget(document, self._theme_manager, self._event_bus)
        canvas.undo_stack.can_undo_changed.connect(self.toolbar.set_undo_enabled)
        canvas.undo_stack.can_redo_changed.connect(self.toolbar.set_redo_enabled)
        canvas.zoom_changed.connect(self._on_canvas_zoom_changed)
        canvas.nodes_selected.connect(self._on_nodes_selected)
        canvas.node_double_clicked.connect(self._on_node_double_clicked)

        index = self.tab_widget.add_document(document, canvas)
        self.tab_widget.setCurrentIndex(index)
        self._update_ui_for_document(document)
        self._set_status("新建思维导图")

    def _open_document(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开思维导图", "",
            "XMind Pro 文件 (*.xmindpro);;所有文件 (*.*)"
        )
        if file_path:
            existing_doc = self.tab_widget.find_document_by_path(file_path)
            if existing_doc:
                self.tab_widget.switch_to_document(existing_doc)
                return

            try:
                document = self._file_manager.load_document(file_path)
                if document:
                    canvas = CanvasWidget(document, self._theme_manager, self._event_bus)
                    canvas.undo_stack.undo_available.connect(self.toolbar.set_undo_enabled)
                    canvas.undo_stack.redo_available.connect(self.toolbar.set_redo_enabled)
                    canvas.zoom_changed.connect(self._on_canvas_zoom_changed)
                    canvas.nodes_selected.connect(self._on_nodes_selected)
                    canvas.node_double_clicked.connect(self._on_node_double_clicked)

                    index = self.tab_widget.add_document(document, canvas)
                    self.tab_widget.setCurrentIndex(index)
                    self._update_ui_for_document(document)
                    self._set_status(f"已打开: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "打开失败", f"无法打开文件:\n{str(e)}")

    def _save_document(self):
        document = self._get_current_document()
        if not document:
            return

        if not document.file_path:
            self._save_document_as()
            return

        try:
            if self._file_manager.save_document(document):
                document.is_modified = False
                self.tab_widget.update_tab_title(document)
                self._set_status("保存成功")
        except Exception as e:
            QMessageBox.critical(self, "保存失败", f"无法保存文件:\n{str(e)}")

    def _save_document_as(self):
        document = self._get_current_document()
        if not document:
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "另存为", f"{document.title}.xmindpro",
            "XMind Pro 文件 (*.xmindpro)"
        )
        if file_path:
            try:
                if self._file_manager.save_document_as(document, file_path):
                    document.is_modified = False
                    self.tab_widget.update_tab_title(document)
                    self._set_status(f"已保存到: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "保存失败", f"无法保存文件:\n{str(e)}")

    def _import_document(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "导入", "",
            "Markdown 文件 (*.md);;OPML 文件 (*.opml);;所有文件 (*.*)"
        )
        if file_path:
            try:
                document = self._file_manager.import_from_markdown(file_path)
                if document:
                    canvas = CanvasWidget(document, self._theme_manager, self._event_bus)
                    canvas.undo_stack.undo_available.connect(self.toolbar.set_undo_enabled)
                    canvas.undo_stack.redo_available.connect(self.toolbar.set_redo_enabled)
                    canvas.zoom_changed.connect(self._on_canvas_zoom_changed)
                    canvas.nodes_selected.connect(self._on_nodes_selected)
                    canvas.node_double_clicked.connect(self._on_node_double_clicked)

                    index = self.tab_widget.add_document(document, canvas)
                    self.tab_widget.setCurrentIndex(index)
                    self._update_ui_for_document(document)
                    self._set_status(f"已导入: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "导入失败", f"无法导入文件:\n{str(e)}")

    def _export_document(self):
        document = self._get_current_document()
        canvas = self._get_current_canvas()
        if not document or not canvas:
            return

        dialog = ExportDialog(document, canvas, self)
        if dialog.exec():
            self._set_status(f"已导出到: {dialog.export_path}")

    def _close_current_tab(self):
        self.tab_widget.close_current_tab()

    def _undo(self):
        canvas = self._get_current_canvas()
        if canvas and canvas.undo_stack.can_undo():
            canvas.undo_stack.undo()
            self._set_status("已撤销")

    def _redo(self):
        canvas = self._get_current_canvas()
        if canvas and canvas.undo_stack.can_redo():
            canvas.undo_stack.redo()
            self._set_status("已重做")

    def _cut(self):
        self._copy()
        self._delete()

    def _copy(self):
        canvas = self._get_current_canvas()
        if not canvas:
            return

        selected_nodes = canvas.get_selected_nodes()
        if selected_nodes:
            self._clipboard = [node for node in selected_nodes]
            self._set_status(f"已复制 {len(self._clipboard)} 个节点")

    def _paste(self):
        canvas = self._get_current_canvas()
        document = self._get_current_document()
        if not canvas or not document or not self._clipboard:
            return

        selected_nodes = canvas.get_selected_nodes()
        target_parent = selected_nodes[0] if selected_nodes else document.root_node

        for node in self._clipboard:
            new_node = Node(node.text)
            new_node.style = node.style.clone()
            new_node.metadata = node.metadata.clone()
            new_node.position = QPointF(node.position.x() + 50, node.position.y() + 50)

            if target_parent:
                target_parent.add_child(new_node)
            else:
                document.add_node(new_node)

            canvas.add_node_item(new_node)

        document.is_modified = True
        self.tab_widget.update_tab_title(document)
        self._set_status(f"已粘贴 {len(self._clipboard)} 个节点")

    def _delete(self):
        canvas = self._get_current_canvas()
        document = self._get_current_document()
        if not canvas or not document:
            return

        selected_nodes = canvas.get_selected_nodes()
        if not selected_nodes:
            return

        if document.root_node in selected_nodes:
            QMessageBox.warning(self, "无法删除", "不能删除根节点")
            return

        from core.undo_stack import MacroCommand
        macro = MacroCommand("删除节点")
        for node in selected_nodes:
            if node != document.root_node:
                macro.add(RemoveNodeCommand(document, node))

        canvas.undo_stack.push(macro)
        canvas.update_scene()
        self._set_status(f"已删除 {len(selected_nodes)} 个节点")

    def _select_all(self):
        canvas = self._get_current_canvas()
        if canvas:
            canvas.select_all()

    def _show_find_dialog(self):
        document = self._get_current_document()
        canvas = self._get_current_canvas()
        if document and canvas:
            dialog = FindReplaceDialog(document, canvas, self)
            dialog.exec()

    def _show_find_replace_dialog(self):
        document = self._get_current_document()
        canvas = self._get_current_canvas()
        if document and canvas:
            dialog = FindReplaceDialog(document, canvas, self, show_replace=True)
            dialog.exec()

    def _zoom_in(self):
        canvas = self._get_current_canvas()
        if canvas:
            canvas.zoom_in()

    def _zoom_out(self):
        canvas = self._get_current_canvas()
        if canvas:
            canvas.zoom_out()

    def _zoom_fit(self):
        canvas = self._get_current_canvas()
        if canvas:
            canvas.zoom_to_fit()

    def _zoom_reset(self):
        canvas = self._get_current_canvas()
        if canvas:
            canvas.reset_zoom()

    def _toggle_grid(self, checked: bool):
        self._settings['show_grid'] = checked
        canvas = self._get_current_canvas()
        if canvas:
            canvas.set_grid_visible(checked)
        self.toolbar.set_grid_checked(checked)

    def _toggle_fullscreen(self, checked: bool):
        self._is_fullscreen = checked
        if checked:
            self.showFullScreen()
        else:
            self.showNormal()

    def _toggle_focus_mode(self, checked: bool):
        self._is_focus_mode = checked
        self.sidebar.setVisible(not checked)
        self.properties_panel.setVisible(not checked)
        self.toolbar.setVisible(not checked)
        self.statusbar.setVisible(not checked)
        self.menuBar().setVisible(not checked)

    def _add_child_node(self):
        canvas = self._get_current_canvas()
        document = self._get_current_document()
        if not canvas or not document:
            return

        selected_nodes = canvas.get_selected_nodes()
        parent = selected_nodes[0] if selected_nodes else document.root_node

        if parent:
            text, ok = self._get_node_text("新节点")
            if ok:
                new_node = canvas.add_node(parent, text=text)
                if new_node:
                    canvas.start_edit_node(new_node)
                    self._set_status("已添加子节点")

    def _add_sibling_node(self):
        canvas = self._get_current_canvas()
        document = self._get_current_document()
        if not canvas or not document:
            return

        selected_nodes = canvas.get_selected_nodes()
        if not selected_nodes or selected_nodes[0] == document.root_node:
            self._add_child_node()
            return

        sibling = selected_nodes[0]
        parent = sibling.parent

        if parent:
            text, ok = self._get_node_text("新节点")
            if ok:
                from core.models import Node
                from core.undo_stack import AddNodeCommand
                new_node = Node(text)
                position = canvas._get_default_child_position(parent, offset=1)
                new_node.position = position
                cmd = AddNodeCommand(document, parent, new_node)
                canvas.undo_stack.push(cmd)
                canvas._add_node_to_scene(new_node)
                canvas.clear_selection()
                canvas.select_node(new_node)
                canvas.start_edit_node(new_node)
                canvas.document_changed.emit()
                self._set_status("已添加兄弟节点")

    def _get_node_text(self, default: str = "") -> tuple:
        from PySide6.QtWidgets import QInputDialog
        return QInputDialog.getText(self, "节点文本", "请输入节点文本:", text=default)

    def _on_toolbar_action(self, action: str):
        action_map = {
            'new_file': self._new_document,
            'open_file': self._open_document,
            'save_file': self._save_document,
            'save_as': self._save_document_as,
            'export': self._export_document,
            'undo': self._undo,
            'redo': self._redo,
            'cut': self._cut,
            'copy': self._copy,
            'paste': self._paste,
            'delete': self._delete,
            'find': self._show_find_dialog,
            'zoom_in': self._zoom_in,
            'zoom_out': self._zoom_out,
            'zoom_fit': self._zoom_fit,
            'zoom_reset': self._zoom_reset,
            'toggle_grid': lambda: self._toggle_grid(True),
            'hide_grid': lambda: self._toggle_grid(False),
            'fullscreen': lambda: self._toggle_fullscreen(True),
            'exit_fullscreen': lambda: self._toggle_fullscreen(False),
            'focus_mode': lambda: self._toggle_focus_mode(True),
            'exit_focus': lambda: self._toggle_focus_mode(False),
            'add_child': self._add_child_node,
            'add_sibling': self._add_sibling_node,
            'collapse': self._collapse_selected,
            'expand': self._expand_selected,
            'edit_text': self._edit_selected_text,
            'auto_arrange': self._auto_arrange,
        }

        if action.startswith('color:'):
            color = QColor(action.split(':', 1)[1])
            self._set_node_color(color)
        else:
            handler = action_map.get(action)
            if handler:
                handler()

    def _on_layout_selected(self, layout_type: LayoutType):
        canvas = self._get_current_canvas()
        document = self._get_current_document()
        if canvas and document:
            canvas.apply_layout(layout_type)
            self._set_status(f"已应用布局: {layout_type.name}")

    def _on_theme_selected(self, theme_name: str):
        theme_map = {
            '经典蓝': 'classic',
            '海洋蓝': 'ocean',
            '日落橙': 'sunset',
            '森林绿': 'forest',
            '典雅紫': 'elegant',
            '暗夜黑': 'dark',
            '简约风': 'minimal'
        }
        theme_id = theme_map.get(theme_name, 'classic')
        self._apply_theme(theme_id)

    def _on_shape_selected(self, shape: NodeShape):
        canvas = self._get_current_canvas()
        document = self._get_current_document()
        if not canvas or not document:
            return

        selected_nodes = canvas.get_selected_nodes()
        if not selected_nodes:
            return

        from core.undo_stack import ChangeNodeStyleCommand
        for node in selected_nodes:
            new_style = node.style.clone()
            new_style.shape = shape
            cmd = ChangeNodeStyleCommand(node, node.style, new_style)
            canvas.undo_stack.push(cmd)

        canvas.update_scene()

    def _on_zoom_changed(self, zoom: float):
        canvas = self._get_current_canvas()
        if canvas:
            canvas.set_zoom(zoom)

    def _on_canvas_zoom_changed(self, zoom: float):
        self.toolbar.set_zoom_value(zoom)
        self.zoom_label.setText(f"{int(zoom * 100)}%")

    def _on_nodes_selected(self, nodes: List[Node]):
        if nodes:
            self.properties_panel.set_node(nodes[0])
            self.nodes_label.setText(f"节点: {len(nodes)} 选中 / {self._get_current_document().get_all_nodes().__len__()} 总计")
        else:
            self.properties_panel.set_node(None)

    def _on_node_selected(self, node: Node):
        canvas = self._get_current_canvas()
        if canvas and node:
            canvas.set_selected_node(node)
            canvas.center_on_node(node)
            self.properties_panel.set_node(node)

    def _on_node_changed(self, node: Node):
        canvas = self._get_current_canvas()
        document = self._get_current_document()
        if canvas and document:
            canvas.update_node_item(node)
            canvas.refresh_from_document()
            document.is_modified = True
            self.tab_widget.update_tab_title(document)
            self.sidebar.refresh()

    def _on_node_double_clicked(self, node: Node):
        canvas = self._get_current_canvas()
        if canvas:
            canvas.start_edit_node(node)

    def _on_layer_changed(self):
        canvas = self._get_current_canvas()
        if canvas:
            canvas.update_scene()

    def _on_search(self, keyword: str):
        canvas = self._get_current_canvas()
        document = self._get_current_document()
        if canvas and document and keyword:
            nodes = document.find_nodes(keyword)
            canvas.highlight_nodes(nodes)
            self._set_status(f"找到 {len(nodes)} 个匹配节点")

    def _on_document_switched(self, document: MindMapDocument):
        self._update_ui_for_document(document)
        self.sidebar.set_document(document)

    def _on_document_closed(self, document: MindMapDocument):
        if self.tab_widget.count() == 0:
            self._new_document()

    def _on_node_moved_event(self, event: Event):
        document = self._get_current_document()
        if document:
            document.is_modified = True
            self.tab_widget.update_tab_title(document)

    def _on_document_modified_event(self, event: Event):
        document = self._get_current_document()
        if document:
            document.is_modified = True
            self.tab_widget.update_tab_title(document)

    def _update_ui_for_document(self, document: MindMapDocument):
        self.sidebar.set_document(document)
        canvas = self._get_current_canvas()
        if canvas:
            self.toolbar.set_undo_enabled(canvas.undo_stack.can_undo())
            self.toolbar.set_redo_enabled(canvas.undo_stack.can_redo())
            self.toolbar.set_zoom_value(canvas.get_zoom())
            self.toolbar.set_grid_checked(self._settings['show_grid'])

        total_nodes = len(document.get_all_nodes())
        self.nodes_label.setText(f"节点: {total_nodes}")

    def _set_node_color(self, color: QColor):
        canvas = self._get_current_canvas()
        document = self._get_current_document()
        if not canvas or not document:
            return

        selected_nodes = canvas.get_selected_nodes()
        if not selected_nodes:
            return

        from core.undo_stack import ChangeNodeStyleCommand
        for node in selected_nodes:
            new_style = node.style.clone()
            new_style.background_color = color
            cmd = ChangeNodeStyleCommand(node, node.style, new_style)
            canvas.undo_stack.push(cmd)

        canvas.update_scene()

    def _collapse_selected(self):
        canvas = self._get_current_canvas()
        if not canvas:
            return

        selected_nodes = canvas.get_selected_nodes()
        for node in selected_nodes:
            if not node.is_leaf:
                node.is_collapsed = True
        canvas.update_scene()
        self.sidebar.refresh()

    def _expand_selected(self):
        canvas = self._get_current_canvas()
        if not canvas:
            return

        selected_nodes = canvas.get_selected_nodes()
        for node in selected_nodes:
            if not node.is_leaf:
                node.is_collapsed = False
        canvas.update_scene()
        self.sidebar.refresh()

    def _edit_selected_text(self):
        canvas = self._get_current_canvas()
        if not canvas:
            return

        selected_nodes = canvas.get_selected_nodes()
        if selected_nodes:
            canvas.start_edit_node(selected_nodes[0])

    def _auto_arrange(self):
        canvas = self._get_current_canvas()
        if canvas:
            canvas.apply_layout(LayoutType.MINDMAP)
            self._set_status("已自动排列")

    def _next_tab(self):
        next_index = (self.tab_widget.currentIndex() + 1) % self.tab_widget.count()
        self.tab_widget.setCurrentIndex(next_index)

    def _prev_tab(self):
        prev_index = (self.tab_widget.currentIndex() - 1) % self.tab_widget.count()
        self.tab_widget.setCurrentIndex(prev_index)

    def _show_theme_dialog(self):
        dialog = ThemeSelectorDialog(self._theme_manager, self)
        dialog.theme_selected.connect(self._apply_theme)
        dialog.exec()

    def _show_preferences_dialog(self):
        dialog = PreferencesDialog(self._settings, self)
        dialog.preferences_changed.connect(self._apply_preferences)
        dialog.exec()

    def _show_shortcut_dialog(self):
        dialog = ShortcutSettingsDialog(self._shortcut_manager, self)
        dialog.exec()

    def _show_about(self):
        QMessageBox.about(
            self, "关于 XMind Pro",
            "<h2>XMind Pro</h2>"
            "<p>专业级思维导图软件</p>"
            "<p>版本: 1.0.0</p>"
            "<p>基于 PySide6 开发</p>"
            "<p>© 2024 XMind Pro Team</p>"
        )

    def _apply_theme(self, theme_id: str = None):
        if theme_id:
            self._settings['theme'] = theme_id

        theme = self._theme_manager.get_theme(self._settings['theme'])
        if not theme:
            return

        from PySide6.QtGui import QPalette
        palette = QApplication.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(theme.colors['background']))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(theme.colors['text']))
        palette.setColor(QPalette.ColorRole.Base, QColor(theme.colors['background']))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(theme.colors['background']))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(theme.colors['node_bg']))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor(theme.colors['node_text']))
        palette.setColor(QPalette.ColorRole.Text, QColor(theme.colors['text']))
        palette.setColor(QPalette.ColorRole.Button, QColor(theme.colors['node_bg']))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(theme.colors['node_text']))
        palette.setColor(QPalette.ColorRole.BrightText, Qt.red)
        palette.setColor(QPalette.ColorRole.Link, QColor(theme.colors['primary']))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(theme.colors['primary']))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(theme.colors['node_text']))
        QApplication.setPalette(palette)

        canvas = self._get_current_canvas()
        document = self._get_current_document()
        if canvas and document:
            self._theme_manager.apply_theme(document, theme)
            canvas.refresh_from_document()

        self._set_status(f"已应用主题: {theme.name}")

    def _apply_preferences(self, settings: dict):
        self._settings.update(settings)
        self._apply_theme()
        canvas = self._get_current_canvas()
        if canvas:
            canvas.set_grid_size(settings.get('grid_size', 20))
            canvas.set_guides_visible(settings.get('show_guides', True))

    def _set_status(self, message: str):
        self.status_label.setText(message)
        QTimer.singleShot(3000, lambda: self.status_label.setText("就绪"))

    def _shortcut_new(self): self._new_document()
    def _shortcut_open(self): self._open_document()
    def _shortcut_save(self): self._save_document()
    def _shortcut_save_as(self): self._save_document_as()
    def _shortcut_export(self): self._export_document()
    def _shortcut_undo(self): self._undo()
    def _shortcut_redo(self): self._redo()
    def _shortcut_cut(self): self._cut()
    def _shortcut_copy(self): self._copy()
    def _shortcut_paste(self): self._paste()
    def _shortcut_delete(self): self._delete()
    def _shortcut_find(self): self._show_find_dialog()
    def _shortcut_select_all(self): self._select_all()
    def _shortcut_zoom_in(self): self._zoom_in()
    def _shortcut_zoom_out(self): self._zoom_out()
    def _shortcut_zoom_fit(self): self._zoom_fit()
    def _shortcut_zoom_reset(self): self._zoom_reset()
    def _shortcut_toggle_grid(self): self._toggle_grid(not self._settings['show_grid'])
    def _shortcut_fullscreen(self): self._toggle_fullscreen(not self._is_fullscreen)
    def _shortcut_focus_mode(self): self._toggle_focus_mode(not self._is_focus_mode)
    def _shortcut_add_child(self): self._add_child_node()
    def _shortcut_add_sibling(self): self._add_sibling_node()
    def _shortcut_collapse(self): self._collapse_selected()
    def _shortcut_expand(self): self._expand_selected()
    def _shortcut_edit_text(self): self._edit_selected_text()
    def _shortcut_auto_arrange(self): self._auto_arrange()

    def closeEvent(self, event):
        if self.tab_widget.has_unsaved_changes():
            reply = QMessageBox.question(
                self, "退出",
                "有未保存的更改，确定要退出吗？",
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
                QMessageBox.Cancel
            )
            if reply == QMessageBox.Cancel:
                event.ignore()
                return
            elif reply == QMessageBox.Yes:
                self._save_all()

        self._file_manager.cleanup_old_backups()
        event.accept()

    def _save_all(self):
        for document in self.tab_widget.all_documents():
            if document.is_modified:
                try:
                    self._file_manager.save_document(document)
                except:
                    pass
