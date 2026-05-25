#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import time
import uuid
import math
from typing import List, Tuple, Callable, Any, Dict, Optional
from PySide6.QtCore import QPointF, QRectF, QLineF
from PySide6.QtGui import QColor, QPainterPath, QFontMetrics
from dataclasses import dataclass, field
from enum import Enum


class GeometryHelper:
    @staticmethod
    def distance(p1: QPointF, p2: QPointF) -> float:
        dx = p2.x() - p1.x()
        dy = p2.y() - p1.y()
        return math.sqrt(dx * dx + dy * dy)

    @staticmethod
    def snap_to_grid(point: QPointF, grid_size: int) -> QPointF:
        x = round(point.x() / grid_size) * grid_size
        y = round(point.y() / grid_size) * grid_size
        return QPointF(x, y)

    @staticmethod
    def snap_to_value(value: float, grid_size: int) -> float:
        return round(value / grid_size) * grid_size

    @staticmethod
    def get_aligned_positions(nodes, snap_threshold: float = 10.0) -> Dict[str, QPointF]:
        alignments = {}
        if len(nodes) < 2:
            return alignments

        for i, node in enumerate(nodes):
            node_rect = node.bounding_rect
            center_x = node.position.x()
            center_y = node.position.y()

            for other in nodes[i+1:]:
                other_rect = other.bounding_rect
                other_center_x = other.position.x()
                other_center_y = other.position.y()

                if abs(node_rect.left() - other_rect.left()) < snap_threshold:
                    align_x = (node_rect.left() + other_rect.left()) / 2
                    if node.id not in alignments:
                        alignments[node.id] = QPointF(node.position)
                    if other.id not in alignments:
                        alignments[other.id] = QPointF(other.position)
                    alignments[node.id].setX(align_x + node_rect.width() / 2)
                    alignments[other.id].setX(align_x + other_rect.width() / 2)

                if abs(node_rect.right() - other_rect.right()) < snap_threshold:
                    align_x = (node_rect.right() + other_rect.right()) / 2
                    if node.id not in alignments:
                        alignments[node.id] = QPointF(node.position)
                    if other.id not in alignments:
                        alignments[other.id] = QPointF(other.position)
                    alignments[node.id].setX(align_x - node_rect.width() / 2)
                    alignments[other.id].setX(align_x - other_rect.width() / 2)

                if abs(node_rect.top() - other_rect.top()) < snap_threshold:
                    align_y = (node_rect.top() + other_rect.top()) / 2
                    if node.id not in alignments:
                        alignments[node.id] = QPointF(node.position)
                    if other.id not in alignments:
                        alignments[other.id] = QPointF(other.position)
                    alignments[node.id].setY(align_y + node_rect.height() / 2)
                    alignments[other.id].setY(align_y + other_rect.height() / 2)

                if abs(node_rect.bottom() - other_rect.bottom()) < snap_threshold:
                    align_y = (node_rect.bottom() + other_rect.bottom()) / 2
                    if node.id not in alignments:
                        alignments[node.id] = QPointF(node.position)
                    if other.id not in alignments:
                        alignments[other.id] = QPointF(other.position)
                    alignments[node.id].setY(align_y - node_rect.height() / 2)
                    alignments[other.id].setY(align_y - other_rect.height() / 2)

                if abs(center_x - other_center_x) < snap_threshold:
                    align_x = (center_x + other_center_x) / 2
                    if node.id not in alignments:
                        alignments[node.id] = QPointF(node.position)
                    if other.id not in alignments:
                        alignments[other.id] = QPointF(other.position)
                    alignments[node.id].setX(align_x)
                    alignments[other.id].setX(align_x)

                if abs(center_y - other_center_y) < snap_threshold:
                    align_y = (center_y + other_center_y) / 2
                    if node.id not in alignments:
                        alignments[node.id] = QPointF(node.position)
                    if other.id not in alignments:
                        alignments[other.id] = QPointF(other.position)
                    alignments[node.id].setY(align_y)
                    alignments[other.id].setY(align_y)

        return alignments

    @staticmethod
    def calculate_node_size(text: str, font, padding: int = 12, min_width: int = 80, min_height: int = 40) -> Tuple[int, int]:
        metrics = QFontMetrics(font)
        lines = text.split('\n')
        max_width = min_width
        total_height = 0

        for line in lines:
            width = metrics.horizontalAdvance(line) + padding * 2
            max_width = max(max_width, width)
            total_height += metrics.height()

        total_height = max(total_height + padding * 2, min_height)
        return max_width, total_height

    @staticmethod
    def get_connection_points(source_rect: QRectF, target_rect: QRectF) -> Tuple[QPointF, QPointF]:
        src_center = source_rect.center()
        tgt_center = target_rect.center()

        dx = tgt_center.x() - src_center.x()
        dy = tgt_center.y() - src_center.y()

        if abs(dx) > abs(dy):
            if dx > 0:
                src_point = QPointF(source_rect.right(), src_center.y())
                tgt_point = QPointF(target_rect.left(), tgt_center.y())
            else:
                src_point = QPointF(source_rect.left(), src_center.y())
                tgt_point = QPointF(target_rect.right(), tgt_center.y())
        else:
            if dy > 0:
                src_point = QPointF(src_center.x(), source_rect.bottom())
                tgt_point = QPointF(tgt_center.x(), target_rect.top())
            else:
                src_point = QPointF(src_center.x(), source_rect.top())
                tgt_point = QPointF(tgt_center.x(), target_rect.bottom())

        return src_point, tgt_point

    @staticmethod
    def point_to_line_distance(point: QPointF, line_start: QPointF, line_end: QPointF) -> float:
        line = QLineF(line_start, line_end)
        return line.distanceToPoint(point)

    @staticmethod
    def combine_rects(rects: List[QRectF]) -> QRectF:
        if not rects:
            return QRectF()
        result = rects[0]
        for rect in rects[1:]:
            result = result.united(rect)
        return result

    @staticmethod
    def expand_rect(rect: QRectF, margin: float) -> QRectF:
        return QRectF(
            rect.x() - margin,
            rect.y() - margin,
            rect.width() + margin * 2,
            rect.height() + margin * 2
        )

    @staticmethod
    def rotate_point(point: QPointF, center: QPointF, angle_degrees: float) -> QPointF:
        angle_rad = math.radians(angle_degrees)
        cos = math.cos(angle_rad)
        sin = math.sin(angle_rad)

        dx = point.x() - center.x()
        dy = point.y() - center.y()

        return QPointF(
            center.x() + dx * cos - dy * sin,
            center.y() + dx * sin + dy * cos
        )


class StringHelper:
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        invalid_chars = r'[<>:"/\\|?*\x00-\x1f]'
        sanitized = re.sub(invalid_chars, '_', filename)
        return sanitized.strip().strip('.') or 'untitled'

    @staticmethod
    def truncate_text(text: str, max_length: int, ellipsis: str = '...') -> str:
        if len(text) <= max_length:
            return text
        return text[:max_length - len(ellipsis)] + ellipsis

    @staticmethod
    def strip_html(html: str) -> str:
        return re.sub(r'<[^>]*>', '', html)

    @staticmethod
    def count_words(text: str) -> int:
        text = StringHelper.strip_html(text)
        words = re.findall(r'\w+', text, re.UNICODE)
        return len(words)

    @staticmethod
    def generate_slug(text: str) -> str:
        text = text.lower().strip()
        text = re.sub(r'[^a-z0-9\u4e00-\u9fff]+', '-', text)
        text = re.sub(r'-+', '-', text).strip('-')
        return text or 'untitled'

    @staticmethod
    def parse_emoji(text: str) -> List[str]:
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"
            "\U0001F300-\U0001F5FF"
            "\U0001F680-\U0001F6FF"
            "\U0001F1E0-\U0001F1FF"
            "\U00002500-\U00002BEF"
            "\U00002702-\U000027B0"
            "\U0001f926-\U0001f937"
            "\U00010000-\U0010ffff"
            "\u2640-\u2642"
            "\u2600-\u2B55"
            "\u200d"
            "\u23cf"
            "\u23e9"
            "\u231a"
            "\ufe0f"
            "\u3030"
            "]+",
            flags=re.UNICODE
        )
        return emoji_pattern.findall(text)

    @staticmethod
    def remove_emoji(text: str) -> str:
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"
            "\U0001F300-\U0001F5FF"
            "\U0001F680-\U0001F6FF"
            "\U0001F1E0-\U0001F1FF"
            "]+",
            flags=re.UNICODE
        )
        return emoji_pattern.sub(r'', text)

    @staticmethod
    def format_number(num: float, decimals: int = 2) -> str:
        if num == int(num):
            return str(int(num))
        return f"{num:.{decimals}f}"


class TimeHelper:
    @staticmethod
    def timestamp() -> float:
        return time.time()

    @staticmethod
    def format_timestamp(timestamp: float, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
        return time.strftime(fmt, time.localtime(timestamp))

    @staticmethod
    def format_date(timestamp: float, fmt: str = "%Y-%m-%d") -> str:
        return time.strftime(fmt, time.localtime(timestamp))

    @staticmethod
    def format_time(timestamp: float, fmt: str = "%H:%M:%S") -> str:
        return time.strftime(fmt, time.localtime(timestamp))

    @staticmethod
    def parse_date(date_str: str, fmt: str = "%Y-%m-%d") -> Optional[float]:
        try:
            return time.mktime(time.strptime(date_str, fmt))
        except ValueError:
            return None

    @staticmethod
    def time_ago(timestamp: float) -> str:
        now = time.time()
        diff = now - timestamp

        if diff < 60:
            return "刚刚"
        elif diff < 3600:
            return f"{int(diff / 60)} 分钟前"
        elif diff < 86400:
            return f"{int(diff / 3600)} 小时前"
        elif diff < 604800:
            return f"{int(diff / 86400)} 天前"
        elif diff < 2592000:
            return f"{int(diff / 604800)} 周前"
        elif diff < 31536000:
            return f"{int(diff / 2592000)} 个月前"
        else:
            return f"{int(diff / 31536000)} 年前"

    @staticmethod
    def is_today(timestamp: float) -> bool:
        today = time.localtime()
        t = time.localtime(timestamp)
        return (t.tm_year == today.tm_year and
                t.tm_mon == today.tm_mon and
                t.tm_mday == today.tm_mday)

    @staticmethod
    def is_this_week(timestamp: float) -> bool:
        now = time.time()
        start_of_week = now - time.localtime(now).tm_wday * 86400
        start_of_week = time.mktime(time.strptime(
            time.strftime("%Y-%m-%d", time.localtime(start_of_week)),
            "%Y-%m-%d"
        ))
        return timestamp >= start_of_week

    @staticmethod
    def is_overdue(timestamp: float) -> bool:
        if not timestamp:
            return False
        return timestamp < time.time()


class ColorHelper:
    @staticmethod
    def hex_to_color(hex_str: str) -> QColor:
        return QColor(hex_str)

    @staticmethod
    def color_to_hex(color: QColor, include_alpha: bool = True) -> str:
        return color.name(QColor.HexArgb if include_alpha else QColor.HexRgb)

    @staticmethod
    def lighten(color: QColor, factor: float = 0.2) -> QColor:
        h, s, l, a = color.getHsl()
        l = min(255, int(l * (1 + factor)))
        result = QColor()
        result.setHsl(h, s, l, a)
        return result

    @staticmethod
    def darken(color: QColor, factor: float = 0.2) -> QColor:
        h, s, l, a = color.getHsl()
        l = max(0, int(l * (1 - factor)))
        result = QColor()
        result.setHsl(h, s, l, a)
        return result

    @staticmethod
    def saturate(color: QColor, factor: float = 0.2) -> QColor:
        h, s, l, a = color.getHsl()
        s = min(255, int(s * (1 + factor)))
        result = QColor()
        result.setHsl(h, s, l, a)
        return result

    @staticmethod
    def desaturate(color: QColor, factor: float = 0.2) -> QColor:
        h, s, l, a = color.getHsl()
        s = max(0, int(s * (1 - factor)))
        result = QColor()
        result.setHsl(h, s, l, a)
        return result

    @staticmethod
    def set_alpha(color: QColor, alpha: int) -> QColor:
        result = QColor(color)
        result.setAlpha(max(0, min(255, alpha)))
        return result

    @staticmethod
    def mix(color1: QColor, color2: QColor, ratio: float = 0.5) -> QColor:
        r = int(color1.red() * (1 - ratio) + color2.red() * ratio)
        g = int(color1.green() * (1 - ratio) + color2.green() * ratio)
        b = int(color1.blue() * (1 - ratio) + color2.blue() * ratio)
        a = int(color1.alpha() * (1 - ratio) + color2.alpha() * ratio)
        return QColor(r, g, b, a)

    @staticmethod
    def is_dark(color: QColor) -> bool:
        luminance = (0.299 * color.red() + 0.587 * color.green() + 0.114 * color.blue()) / 255
        return luminance < 0.5

    @staticmethod
    def contrast_color(color: QColor) -> QColor:
        return QColor(0, 0, 0) if not ColorHelper.is_dark(color) else QColor(255, 255, 255)

    @staticmethod
    def generate_palette(base_color: QColor, count: int = 5) -> List[QColor]:
        palette = []
        h, s, l, a = base_color.getHsl()

        for i in range(count):
            lightness = max(30, min(230, l + (i - count // 2) * 30))
            color = QColor()
            color.setHsl(h, s, lightness, a)
            palette.append(color)

        return palette

    @staticmethod
    def random_color(seed: Optional[int] = None) -> QColor:
        import random
        if seed is not None:
            random.seed(seed)

        h = random.randint(0, 360)
        s = random.randint(60, 90)
        l = random.randint(45, 65)

        color = QColor()
        color.setHsl(h, s, l)
        return color


class IdGenerator:
    @staticmethod
    def uuid() -> str:
        return str(uuid.uuid4())

    @staticmethod
    def short_uuid() -> str:
        return uuid.uuid4().hex[:12]

    @staticmethod
    def sequential(prefix: str = "") -> str:
        timestamp = int(time.time() * 1000)
        return f"{prefix}{timestamp}"

    @staticmethod
    def node_id() -> str:
        return f"node_{IdGenerator.short_uuid()}"

    @staticmethod
    def connection_id() -> str:
        return f"conn_{IdGenerator.short_uuid()}"

    @staticmethod
    def layer_id() -> str:
        return f"layer_{IdGenerator.short_uuid()}"


class EventType(Enum):
    DOCUMENT_CHANGED = "document_changed"
    NODE_ADDED = "node_added"
    NODE_REMOVED = "node_removed"
    NODE_MODIFIED = "node_modified"
    SELECTION_CHANGED = "selection_changed"
    LAYOUT_CHANGED = "layout_changed"
    THEME_CHANGED = "theme_changed"
    UNDO_STACK_CHANGED = "undo_stack_changed"
    FILE_SAVED = "file_saved"
    FILE_LOADED = "file_loaded"
    ERROR_OCCURRED = "error_occurred"


@dataclass
class Event:
    type: EventType
    data: Any = None
    source: Any = None
    timestamp: float = field(default_factory=time.time)


class EventListener:
    def __init__(self, callback: Callable[[Event], None], event_type: Optional[EventType] = None):
        self._callback = callback
        self._event_type = event_type
        self._enabled = True

    def handle_event(self, event: Event) -> None:
        if self._enabled and (self._event_type is None or event.type == self._event_type):
            self._callback(event)

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        self._enabled = value


class EventBus:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._listeners: Dict[EventType, List[EventListener]] = {}
            cls._instance._global_listeners: List[EventListener] = []
        return cls._instance

    def subscribe(self, event_type: Optional[EventType], callback: Callable[[Event], None]) -> EventListener:
        listener = EventListener(callback, event_type)

        if event_type is None:
            self._global_listeners.append(listener)
        else:
            if event_type not in self._listeners:
                self._listeners[event_type] = []
            self._listeners[event_type].append(listener)

        return listener

    def unsubscribe(self, listener: EventListener) -> None:
        if listener in self._global_listeners:
            self._global_listeners.remove(listener)

        for event_type, listeners in self._listeners.items():
            if listener in listeners:
                listeners.remove(listener)

    def publish(self, event: Event) -> None:
        for listener in self._global_listeners:
            try:
                listener.handle_event(event)
            except Exception as e:
                print(f"Event listener error: {e}")

        if event.type in self._listeners:
            for listener in self._listeners[event.type]:
                try:
                    listener.handle_event(event)
                except Exception as e:
                    print(f"Event listener error: {e}")

    def clear(self) -> None:
        self._listeners.clear()
        self._global_listeners.clear()
