#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import Dict, Callable, Optional, List
from PySide6.QtCore import QObject, Signal, Qt
from PySide6.QtGui import QKeySequence, QShortcut, QKeyEvent
from PySide6.QtWidgets import QWidget


class ShortcutAction:
    def __init__(self, name: str, description: str, default_key: str, callback: Callable = None):
        self._name = name
        self._description = description
        self._default_key = default_key
        self._current_key = default_key
        self._callback = callback
        self._shortcut: Optional[QShortcut] = None

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def default_key(self) -> str:
        return self._default_key

    @property
    def current_key(self) -> str:
        return self._current_key

    @current_key.setter
    def current_key(self, value: str):
        self._current_key = value
        if self._shortcut:
            self._shortcut.setKey(QKeySequence(value))

    @property
    def callback(self) -> Optional[Callable]:
        return self._callback

    @callback.setter
    def callback(self, value: Callable):
        self._callback = value

    def bind(self, parent: QWidget) -> None:
        if self._shortcut:
            self._shortcut.deleteLater()

        self._shortcut = QShortcut(QKeySequence(self._current_key), parent)
        if self._callback:
            self._shortcut.activated.connect(self._callback)
        self._shortcut.setContext(Qt.WindowShortcut)

    def unbind(self) -> None:
        if self._shortcut:
            self._shortcut.deleteLater()
            self._shortcut = None

    def set_enabled(self, enabled: bool) -> None:
        if self._shortcut:
            self._shortcut.setEnabled(enabled)


class ShortcutManager(QObject):
    shortcuts_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._actions: Dict[str, ShortcutAction] = {}
        self._categories: Dict[str, List[str]] = {
            "编辑操作": [],
            "节点操作": [],
            "视图操作": [],
            "布局操作": [],
            "文件操作": [],
            "其他操作": [],
        }
        self._parent_widget: Optional[QWidget] = None
        self._init_default_shortcuts()

    def _init_default_shortcuts(self) -> None:
        defaults = [
            ("文件操作", "new_file", "新建文件", "Ctrl+N"),
            ("文件操作", "open_file", "打开文件", "Ctrl+O"),
            ("文件操作", "save_file", "保存文件", "Ctrl+S"),
            ("文件操作", "save_as", "另存为", "Ctrl+Shift+S"),
            ("文件操作", "export", "导出", "Ctrl+E"),
            ("文件操作", "print", "打印", "Ctrl+P"),
            ("文件操作", "close_tab", "关闭标签", "Ctrl+W"),

            ("编辑操作", "undo", "撤销", "Ctrl+Z"),
            ("编辑操作", "redo", "重做", "Ctrl+Y"),
            ("编辑操作", "cut", "剪切", "Ctrl+X"),
            ("编辑操作", "copy", "复制", "Ctrl+C"),
            ("编辑操作", "paste", "粘贴", "Ctrl+V"),
            ("编辑操作", "duplicate", "复制节点", "Ctrl+D"),
            ("编辑操作", "delete", "删除", "Delete"),
            ("编辑操作", "select_all", "全选", "Ctrl+A"),
            ("编辑操作", "find", "查找", "Ctrl+F"),
            ("编辑操作", "find_next", "查找下一个", "F3"),
            ("编辑操作", "find_prev", "查找上一个", "Shift+F3"),
            ("编辑操作", "replace", "替换", "Ctrl+H"),

            ("节点操作", "add_child", "添加子节点", "Tab"),
            ("节点操作", "add_sibling", "添加兄弟节点", "Enter"),
            ("节点操作", "add_parent", "添加父节点", "Shift+Tab"),
            ("节点操作", "edit_text", "编辑文本", "F2"),
            ("节点操作", "move_up", "上移节点", "Ctrl+Up"),
            ("节点操作", "move_down", "下移节点", "Ctrl+Down"),
            ("节点操作", "move_left", "左移节点", "Ctrl+Left"),
            ("节点操作", "move_right", "右移节点", "Ctrl+Right"),
            ("节点操作", "collapse", "折叠节点", "Ctrl+-"),
            ("节点操作", "expand", "展开节点", "Ctrl++"),
            ("节点操作", "collapse_all", "全部折叠", "Ctrl+Shift+-"),
            ("节点操作", "expand_all", "全部展开", "Ctrl+Shift++"),
            ("节点操作", "navigate_up", "上导航", "Up"),
            ("节点操作", "navigate_down", "下导航", "Down"),
            ("节点操作", "navigate_left", "左导航", "Left"),
            ("节点操作", "navigate_right", "右导航", "Right"),
            ("节点操作", "increase_indent", "增加缩进", "Alt+Right"),
            ("节点操作", "decrease_indent", "减少缩进", "Alt+Left"),

            ("视图操作", "zoom_in", "放大", "Ctrl+="),
            ("视图操作", "zoom_out", "缩小", "Ctrl+-"),
            ("视图操作", "zoom_reset", "重置缩放", "Ctrl+0"),
            ("视图操作", "zoom_fit", "适应窗口", "Ctrl+9"),
            ("视图操作", "zoom_selection", "缩放选中", "Ctrl+8"),
            ("视图操作", "fullscreen", "全屏模式", "F11"),
            ("视图操作", "focus_mode", "专注模式", "F12"),
            ("视图操作", "toggle_grid", "显示网格", "Ctrl+G"),
            ("视图操作", "screenshot", "截图", "PrintScreen"),

            ("布局操作", "layout_mindmap", "思维导图布局", "Ctrl+1"),
            ("布局操作", "layout_orgchart", "组织结构图", "Ctrl+2"),
            ("布局操作", "layout_fishbone", "鱼骨图", "Ctrl+3"),
            ("布局操作", "layout_timeline", "时间轴", "Ctrl+4"),
            ("布局操作", "layout_tree", "树形图", "Ctrl+5"),
            ("布局操作", "layout_radial", "放射图", "Ctrl+6"),
            ("布局操作", "auto_arrange", "自动排列", "Ctrl+L"),
            ("布局操作", "align_left", "左对齐", "Alt+L"),
            ("布局操作", "align_center", "水平居中", "Alt+C"),
            ("布局操作", "align_right", "右对齐", "Alt+R"),
            ("布局操作", "align_top", "顶对齐", "Alt+T"),
            ("布局操作", "align_middle", "垂直居中", "Alt+M"),
            ("布局操作", "align_bottom", "底对齐", "Alt+B"),
            ("布局操作", "distribute_horizontal", "水平分布", "Alt+H"),
            ("布局操作", "distribute_vertical", "垂直分布", "Alt+V"),

            ("其他操作", "refresh", "刷新", "F5"),
            ("其他操作", "preferences", "设置", "Ctrl+,",),
            ("其他操作", "help", "帮助", "F1"),
        ]

        for category, name, description, key in defaults:
            self.add_shortcut(category, name, description, key)

    def add_shortcut(self, category: str, name: str, description: str, default_key: str, callback: Callable = None) -> ShortcutAction:
        action = ShortcutAction(name, description, default_key, callback)
        self._actions[name] = action

        if category not in self._categories:
            self._categories[category] = []
        if name not in self._categories[category]:
            self._categories[category].append(name)

        if self._parent_widget:
            action.bind(self._parent_widget)

        self.shortcuts_changed.emit()
        return action

    def remove_shortcut(self, name: str) -> bool:
        if name in self._actions:
            self._actions[name].unbind()
            del self._actions[name]

            for category in self._categories:
                if name in self._categories[category]:
                    self._categories[category].remove(name)

            self.shortcuts_changed.emit()
            return True
        return False

    def get_shortcut(self, name: str) -> Optional[ShortcutAction]:
        return self._actions.get(name)

    def set_shortcut_callback(self, name: str, callback: Callable) -> bool:
        if name in self._actions:
            self._actions[name].callback = callback
            if self._parent_widget and not self._actions[name]._shortcut:
                self._actions[name].bind(self._parent_widget)
            return True
        return False

    def set_shortcut_key(self, name: str, key_sequence: str) -> bool:
        if name in self._actions:
            self._actions[name].current_key = key_sequence
            self.shortcuts_changed.emit()
            return True
        return False

    def reset_shortcut(self, name: str) -> bool:
        if name in self._actions:
            action = self._actions[name]
            action.current_key = action.default_key
            self.shortcuts_changed.emit()
            return True
        return False

    def reset_all_shortcuts(self) -> None:
        for action in self._actions.values():
            action.current_key = action.default_key
        self.shortcuts_changed.emit()

    def bind_all(self, parent_widget: QWidget) -> None:
        self._parent_widget = parent_widget
        for action in self._actions.values():
            action.bind(parent_widget)

    def unbind_all(self) -> None:
        for action in self._actions.values():
            action.unbind()
        self._parent_widget = None

    def set_all_enabled(self, enabled: bool) -> None:
        for action in self._actions.values():
            action.set_enabled(enabled)

    def categories(self) -> List[str]:
        return list(self._categories.keys())

    def get_shortcuts_by_category(self, category: str) -> List[ShortcutAction]:
        names = self._categories.get(category, [])
        return [self._actions[name] for name in names if name in self._actions]

    def all_shortcuts(self) -> List[ShortcutAction]:
        return list(self._actions.values())

    def is_key_conflict(self, key_sequence: str, exclude_name: str = None) -> List[str]:
        conflicts = []
        for name, action in self._actions.items():
            if name == exclude_name:
                continue
            if action.current_key == key_sequence:
                conflicts.append(name)
        return conflicts

    def to_dict(self) -> Dict:
        return {
            name: action.current_key
            for name, action in self._actions.items()
        }

    def from_dict(self, data: Dict) -> None:
        for name, key in data.items():
            if name in self._actions:
                self._actions[name].current_key = key
        self.shortcuts_changed.emit()

    def handle_key_event(self, event: QKeyEvent) -> bool:
        key = QKeySequence(event.keyCombination()).toString()
        for name, action in self._actions.items():
            if action.current_key == key and action.callback:
                action.callback()
                return True
        return False

    def get_shortcut(self, name: str) -> Optional[str]:
        action = self._actions.get(name)
        return action.current_key if action else None

    def set_shortcut(self, name: str, key_sequence: str) -> bool:
        return self.set_shortcut_key(name, key_sequence)

    def get_all_shortcuts(self) -> Dict[str, str]:
        return {
            name: action.current_key
            for name, action in self._actions.items()
        }

    def get_shortcuts_by_category(self, category: str) -> Dict[str, str]:
        names = self._categories.get(category, [])
        return {
            name: self._actions[name].current_key
            for name in names
            if name in self._actions
        }

    def check_conflict(self, key_sequence: str) -> Optional[str]:
        conflicts = self.is_key_conflict(key_sequence)
        return conflicts[0] if conflicts else None

    def export_shortcuts(self, file_path: str) -> bool:
        import json
        try:
            data = self.to_dict()
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    def import_shortcuts(self, file_path: str) -> bool:
        import json
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.from_dict(data)
            return True
        except Exception:
            return False
