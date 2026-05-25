#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import List, Dict, Optional
from dataclasses import dataclass, field
from PySide6.QtGui import QColor, QFont
from enum import Enum, auto

from .models import NodeStyle, ConnectionStyleData, NodeShape, ConnectionStyle


class ThemeMode(Enum):
    LIGHT = auto()
    DARK = auto()
    SYSTEM = auto()


@dataclass
class ThemeColors:
    background: QColor = field(default_factory=lambda: QColor(250, 250, 250))
    surface: QColor = field(default_factory=lambda: QColor(255, 255, 255))
    primary: QColor = field(default_factory=lambda: QColor(70, 130, 180))
    secondary: QColor = field(default_factory=lambda: QColor(100, 180, 230))
    accent: QColor = field(default_factory=lambda: QColor(255, 140, 0))
    text: QColor = field(default_factory=lambda: QColor(30, 30, 30))
    text_secondary: QColor = field(default_factory=lambda: QColor(100, 100, 100))
    border: QColor = field(default_factory=lambda: QColor(220, 220, 220))
    grid: QColor = field(default_factory=lambda: QColor(230, 230, 230))
    selection: QColor = field(default_factory=lambda: QColor(100, 180, 255, 100))
    success: QColor = field(default_factory=lambda: QColor(80, 200, 120))
    warning: QColor = field(default_factory=lambda: QColor(255, 200, 80))
    error: QColor = field(default_factory=lambda: QColor(255, 100, 100))

    def clone(self) -> 'ThemeColors':
        new_colors = ThemeColors()
        for attr in self.__dataclass_fields__:
            value = getattr(self, attr)
            if isinstance(value, QColor):
                setattr(new_colors, attr, QColor(value))
        return new_colors

    def __getitem__(self, key: str) -> QColor:
        alias_map = {
            'node_bg': 'surface',
            'node_text': 'text',
            'canvas_bg': 'background',
            'grid_line': 'grid',
            'border_line': 'border',
        }
        actual_key = alias_map.get(key, key)
        if hasattr(self, actual_key):
            return getattr(self, actual_key)
        raise KeyError(f"Color key '{key}' not found")


@dataclass
class ThemeTemplate:
    name: str
    description: str = ""
    mode: ThemeMode = ThemeMode.LIGHT
    colors: ThemeColors = field(default_factory=ThemeColors)
    node_colors: List[QColor] = field(default_factory=list)
    default_node_style: NodeStyle = field(default_factory=NodeStyle)
    default_connection_style: ConnectionStyleData = field(default_factory=ConnectionStyleData)
    font_family: str = "Microsoft YaHei"
    base_font_size: int = 11

    def clone(self) -> 'ThemeTemplate':
        new_theme = ThemeTemplate(self.name)
        new_theme.description = self.description
        new_theme.mode = self.mode
        new_theme.colors = self.colors.clone()
        new_theme.node_colors = [QColor(c) for c in self.node_colors]
        new_theme.default_node_style = self.default_node_style.clone()
        new_theme.default_connection_style = self.default_connection_style.clone()
        new_theme.font_family = self.font_family
        new_theme.base_font_size = self.base_font_size
        return new_theme

    def get_node_color(self, depth: int) -> QColor:
        if not self.node_colors:
            return self.default_node_style.background_color
        return QColor(self.node_colors[depth % len(self.node_colors)])

    def apply_to_node(self, node, depth: int = 0) -> None:
        style = node.style
        style.background_color = self.get_node_color(depth)
        style.font.setFamily(self.font_family)
        style.font.setPointSize(max(self.base_font_size - depth, 8))

        for i, child in enumerate(node.children):
            self.apply_to_node(child, depth + 1)


class ThemeManager:
    def __init__(self):
        self._themes: Dict[str, ThemeTemplate] = {}
        self._current_theme: Optional[ThemeTemplate] = None
        self._init_default_themes()

    def _init_default_themes(self) -> None:
        classic = ThemeTemplate(
            name="经典蓝",
            description="经典商务风格，蓝色主调",
            mode=ThemeMode.LIGHT,
        )
        classic.node_colors = [
            QColor(70, 130, 180),
            QColor(100, 160, 220),
            QColor(130, 180, 240),
            QColor(160, 200, 255),
            QColor(190, 220, 255),
        ]
        classic.default_node_style.shape = NodeShape.ROUNDED_RECTANGLE
        classic.default_connection_style.style = ConnectionStyle.CURVED
        self._themes["classic"] = classic

        ocean = ThemeTemplate(
            name="海洋蓝",
            description="清新海洋风格",
            mode=ThemeMode.LIGHT,
        )
        ocean.colors.background = QColor(240, 248, 255)
        ocean.node_colors = [
            QColor(0, 105, 148),
            QColor(0, 150, 199),
            QColor(0, 191, 255),
            QColor(64, 224, 255),
            QColor(127, 255, 255),
        ]
        ocean.default_node_style.shape = NodeShape.RECTANGLE
        self._themes["ocean"] = ocean

        sunset = ThemeTemplate(
            name="日落橙",
            description="温暖日落风格",
            mode=ThemeMode.LIGHT,
        )
        sunset.colors.background = QColor(255, 250, 245)
        sunset.node_colors = [
            QColor(220, 80, 50),
            QColor(255, 127, 80),
            QColor(255, 165, 100),
            QColor(255, 200, 130),
            QColor(255, 220, 160),
        ]
        sunset.default_node_style.shape = NodeShape.ELLIPSE
        self._themes["sunset"] = sunset

        forest = ThemeTemplate(
            name="森林绿",
            description="自然清新风格",
            mode=ThemeMode.LIGHT,
        )
        forest.colors.background = QColor(245, 250, 245)
        forest.node_colors = [
            QColor(34, 139, 34),
            QColor(60, 179, 113),
            QColor(85, 200, 130),
            QColor(120, 220, 160),
            QColor(155, 240, 190),
        ]
        forest.default_node_style.shape = NodeShape.CLOUD
        self._themes["forest"] = forest

        elegant = ThemeTemplate(
            name="典雅紫",
            description="优雅高贵风格",
            mode=ThemeMode.LIGHT,
        )
        elegant.colors.background = QColor(250, 245, 255)
        elegant.node_colors = [
            QColor(128, 0, 128),
            QColor(153, 50, 204),
            QColor(186, 85, 211),
            QColor(218, 112, 214),
            QColor(238, 130, 238),
        ]
        elegant.default_node_style.shape = NodeShape.DIAMOND
        self._themes["elegant"] = elegant

        dark = ThemeTemplate(
            name="暗夜黑",
            description="护眼暗色模式",
            mode=ThemeMode.DARK,
        )
        dark.colors.background = QColor(30, 30, 35)
        dark.colors.surface = QColor(45, 45, 50)
        dark.colors.text = QColor(230, 230, 230)
        dark.colors.text_secondary = QColor(180, 180, 180)
        dark.colors.border = QColor(60, 60, 70)
        dark.colors.grid = QColor(50, 50, 55)
        dark.node_colors = [
            QColor(100, 149, 237),
            QColor(135, 180, 250),
            QColor(160, 200, 255),
            QColor(185, 215, 255),
            QColor(200, 230, 255),
        ]
        dark.default_node_style.text_color = QColor(255, 255, 255)
        dark.default_connection_style.line_color = QColor(150, 150, 150)
        self._themes["dark"] = dark

        minimal = ThemeTemplate(
            name="简约风",
            description="极简黑白风格",
            mode=ThemeMode.LIGHT,
        )
        minimal.colors.background = QColor(255, 255, 255)
        minimal.node_colors = [
            QColor(50, 50, 50),
            QColor(80, 80, 80),
            QColor(110, 110, 110),
            QColor(140, 140, 140),
            QColor(170, 170, 170),
        ]
        minimal.default_node_style.shape = NodeShape.RECTANGLE
        minimal.default_node_style.corner_radius = 0
        minimal.default_connection_style.style = ConnectionStyle.STRAIGHT
        self._themes["minimal"] = minimal

        self._current_theme = classic

    @property
    def current_theme(self) -> Optional[ThemeTemplate]:
        return self._current_theme

    def set_current_theme(self, name: str) -> bool:
        if name in self._themes:
            self._current_theme = self._themes[name]
            return True
        return False

    def get_theme(self, name: str) -> Optional[ThemeTemplate]:
        return self._themes.get(name)

    def get_all_themes(self) -> List[ThemeTemplate]:
        return list(self._themes.values())

    def get_theme_names(self) -> List[str]:
        return list(self._themes.keys())

    def add_theme(self, theme: ThemeTemplate) -> None:
        self._themes[theme.name] = theme

    def remove_theme(self, name: str) -> bool:
        if name in self._themes:
            del self._themes[name]
            if self._current_theme and self._current_theme.name == name:
                self._current_theme = next(iter(self._themes.values()))
            return True
        return False

    def apply_theme(self, document, theme=None) -> None:
        if theme:
            self._current_theme = theme
        if not self._current_theme or not document.root_node:
            return

        self._current_theme.apply_to_node(document.root_node)
        document.set_modified()

    def is_dark_mode(self) -> bool:
        return self._current_theme and self._current_theme.mode == ThemeMode.DARK

    def export_themes(self) -> List[Dict]:
        result = []
        for name, theme in self._themes.items():
            result.append({
                'name': theme.name,
                'description': theme.description,
                'mode': theme.mode.value,
                'font_family': theme.font_family,
                'base_font_size': theme.base_font_size,
            })
        return result
