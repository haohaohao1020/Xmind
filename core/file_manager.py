#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import os
import zlib
import base64
import time
import shutil
from typing import Optional, Dict, Any, Tuple, List
from PySide6.QtCore import QObject, Signal, QTimer, QPointF, QRectF
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QMessageBox

try:
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import pad, unpad
    from Crypto.Random import get_random_bytes
    ENCRYPTION_AVAILABLE = True
except ImportError:
    ENCRYPTION_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import Color
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    from openpyxl import Workbook
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from .models import (
    MindMapDocument, Node, Connection, NodeStyle, ConnectionStyleData,
    NodeShape, ConnectionStyle, ArrowStyle, Priority, NodeMetaData
)
from .themes import ThemeManager


class FileManager(QObject):
    save_completed = Signal(str)
    load_completed = Signal(object)
    error_occurred = Signal(str)
    auto_save_triggered = Signal()

    def __init__(self, theme_manager: ThemeManager, parent=None):
        super().__init__(parent)
        self._theme_manager = theme_manager
        self._auto_save_timer = QTimer(self)
        self._auto_save_timer.setInterval(60000)
        self._auto_save_timer.timeout.connect(self._auto_save)
        self._auto_save_enabled = True
        self._backup_dir = os.path.join(os.path.expanduser("~"), ".xmindpro", "backups")
        self._ensure_backup_dir()

    @property
    def auto_save_enabled(self) -> bool:
        return self._auto_save_enabled

    @auto_save_enabled.setter
    def auto_save_enabled(self, value: bool):
        self._auto_save_enabled = value
        if value:
            self._auto_save_timer.start()
        else:
            self._auto_save_timer.stop()

    @property
    def auto_save_interval(self) -> int:
        return self._auto_save_timer.interval()

    @auto_save_interval.setter
    def auto_save_interval(self, value: int):
        self._auto_save_timer.setInterval(value)

    def _ensure_backup_dir(self) -> None:
        os.makedirs(self._backup_dir, exist_ok=True)

    def save_document(self, document: MindMapDocument, file_path: Optional[str] = None, password: Optional[str] = None) -> bool:
        path = file_path or document.file_path
        if not path:
            return False

        try:
            data = self._serialize_document(document)
            json_data = json.dumps(data, ensure_ascii=False, indent=2)

            if password:
                if not ENCRYPTION_AVAILABLE:
                    raise ImportError("pycryptodome is required for encryption")
                json_data = self._encrypt(json_data, password)
                data_bytes = base64.b64encode(json_data).decode('utf-8')
                final_data = json.dumps({'encrypted': True, 'data': data_bytes}, ensure_ascii=False)
            else:
                final_data = json_data

            with open(path, 'w', encoding='utf-8') as f:
                f.write(final_data)

            compressed = zlib.compress(final_data.encode('utf-8'))
            backup_path = self._get_backup_path(path)
            with open(backup_path, 'wb') as f:
                f.write(compressed)

            document.file_path = path
            document.is_modified = False
            document.password = password

            self.save_completed.emit(path)
            return True

        except Exception as e:
            self.error_occurred.emit(f"保存失败: {str(e)}")
            return False

    def save_document_as(self, document: MindMapDocument, file_path: str, password: Optional[str] = None) -> bool:
        old_path = document.file_path
        success = self.save_document(document, file_path, password)
        if not success:
            document.file_path = old_path
        return success

    def load_document(self, file_path: str, password: Optional[str] = None) -> Optional[MindMapDocument]:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            data = json.loads(content)

            if isinstance(data, dict) and data.get('encrypted'):
                if not password:
                    raise ValueError("该文件需要密码")
                if not ENCRYPTION_AVAILABLE:
                    raise ImportError("pycryptodome is required for decryption")
                encrypted_data = base64.b64decode(data['data'])
                decrypted = self._decrypt(encrypted_data, password)
                data = json.loads(decrypted)

            document = self._deserialize_document(data)
            document.file_path = file_path
            document.is_modified = False
            document.password = password

            self.load_completed.emit(document)
            return document

        except Exception as e:
            self.error_occurred.emit(f"加载失败: {str(e)}")
            return None

    def load_from_backup(self, original_path: str) -> Optional[MindMapDocument]:
        backup_path = self._get_backup_path(original_path)
        if not os.path.exists(backup_path):
            return None

        try:
            with open(backup_path, 'rb') as f:
                compressed = f.read()

            decompressed = zlib.decompress(compressed).decode('utf-8')
            data = json.loads(decompressed)

            if isinstance(data, dict) and data.get('encrypted'):
                raise ValueError("备份文件无法解密，请使用原文件")

            document = self._deserialize_document(data)
            document.file_path = original_path
            return document

        except Exception as e:
            self.error_occurred.emit(f"恢复备份失败: {str(e)}")
            return None

    def _auto_save(self) -> None:
        self.auto_save_triggered.emit()

    def _get_backup_path(self, original_path: str) -> str:
        basename = os.path.basename(original_path)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        backup_name = f"{basename}.{timestamp}.bak"
        return os.path.join(self._backup_dir, backup_name)

    def create_backup(self, document: MindMapDocument) -> Optional[str]:
        if not document.file_path:
            return None
        try:
            self._ensure_backup_dir()
            data = self._serialize_document(document)
            json_data = json.dumps(data, ensure_ascii=False, indent=2)
            compressed = zlib.compress(json_data.encode('utf-8'))
            backup_path = self._get_backup_path(document.file_path)
            with open(backup_path, 'wb') as f:
                f.write(compressed)
            return backup_path
        except Exception as e:
            self.error_occurred.emit(f"创建备份失败: {str(e)}")
            return None

    def _serialize_document(self, document: MindMapDocument) -> Dict[str, Any]:
        return {
            'version': '1.0',
            'title': document.title,
            'id': document.id,
            'created_at': document.created_at,
            'updated_at': document.updated_at,
            'metadata': document.metadata,
            'canvas_background': self._serialize_background(document.canvas_background),
            'layers': [self._serialize_layer(layer) for layer in document.layers],
            'active_layer_id': document.active_layer_id,
            'root_node': self._serialize_node(document.root_node) if document.root_node else None,
            'connections': [self._serialize_connection(conn) for conn in document.connections],
        }

    def _serialize_node(self, node: Node) -> Dict[str, Any]:
        return {
            'id': node.id,
            'text': node.text,
            'html_content': node.html_content,
            'position': {'x': node.position.x(), 'y': node.position.y()},
            'size': {'width': node.size.width(), 'height': node.size.height()},
            'style': self._serialize_node_style(node.style),
            'metadata': self._serialize_metadata(node.metadata),
            'is_collapsed': node.is_collapsed,
            'is_folded': node.is_folded,
            'layer_id': node.layer_id,
            'children': [self._serialize_node(child) for child in node.children],
        }

    def _serialize_node_style(self, style: NodeStyle) -> Dict[str, Any]:
        return {
            'background_color': style.background_color.name(QColor.HexArgb),
            'text_color': style.text_color.name(QColor.HexArgb),
            'border_color': style.border_color.name(QColor.HexArgb),
            'border_width': style.border_width,
            'font_family': style.font.family(),
            'font_size': style.font.pointSize(),
            'font_bold': style.font.bold(),
            'font_italic': style.font.italic(),
            'shape': style.shape.name,
            'corner_radius': style.corner_radius,
            'padding': style.padding,
            'shadow_enabled': style.shadow_enabled,
            'shadow_color': style.shadow_color.name(QColor.HexArgb),
            'shadow_offset_x': style.shadow_offset.x(),
            'shadow_offset_y': style.shadow_offset.y(),
            'gradient_enabled': style.gradient_enabled,
            'gradient_color': style.gradient_color.name(QColor.HexArgb),
        }

    def _serialize_metadata(self, meta: NodeMetaData) -> Dict[str, Any]:
        return {
            'created_at': meta.created_at,
            'updated_at': meta.updated_at,
            'priority': meta.priority.value,
            'tags': meta.tags,
            'deadline': meta.deadline,
            'completed': meta.completed,
            'notes': meta.notes,
            'attachments': meta.attachments,
            'hyperlinks': meta.hyperlinks,
            'emoji': meta.emoji,
        }

    def _serialize_connection(self, conn: Connection) -> Dict[str, Any]:
        return {
            'id': conn.id,
            'source_id': conn.source.id,
            'target_id': conn.target.id,
            'style': self._serialize_connection_style(conn.style),
            'control_points': [{'x': p.x(), 'y': p.y()} for p in conn.control_points],
        }

    def _serialize_connection_style(self, style: ConnectionStyleData) -> Dict[str, Any]:
        return {
            'line_color': style.line_color.name(QColor.HexArgb),
            'line_width': style.line_width,
            'style': style.style.name,
            'start_arrow': style.start_arrow.name,
            'end_arrow': style.end_arrow.name,
            'curvature': style.curvature,
        }

    def _serialize_layer(self, layer) -> Dict[str, Any]:
        return {
            'id': layer.id,
            'name': layer.name,
            'visible': layer.visible,
            'locked': layer.locked,
            'opacity': layer.opacity,
            'z_order': layer.z_order,
        }

    def _serialize_background(self, bg: Dict[str, Any]) -> Dict[str, Any]:
        result = bg.copy()
        if isinstance(result.get('color'), QColor):
            result['color'] = result['color'].name(QColor.HexArgb)
        if isinstance(result.get('grid_color'), QColor):
            result['grid_color'] = result['grid_color'].name(QColor.HexArgb)
        return result

    def _deserialize_document(self, data: Dict[str, Any]) -> MindMapDocument:
        doc = MindMapDocument(data.get('title', 'Untitled'))
        doc._id = data.get('id', doc.id)
        doc._created_at = data.get('created_at', doc.created_at)
        doc._updated_at = data.get('updated_at', doc.updated_at)
        doc._metadata = data.get('metadata', {})

        bg = data.get('canvas_background', {})
        if 'color' in bg and isinstance(bg['color'], str):
            bg['color'] = QColor(bg['color'])
        if 'grid_color' in bg and isinstance(bg['grid_color'], str):
            bg['grid_color'] = QColor(bg['grid_color'])
        doc._canvas_background = bg

        from .models import Layer
        doc._layers = []
        for layer_data in data.get('layers', []):
            layer = Layer(layer_data.get('name', 'Layer'))
            layer._id = layer_data.get('id', layer.id)
            layer._visible = layer_data.get('visible', True)
            layer._locked = layer_data.get('locked', False)
            layer._opacity = layer_data.get('opacity', 1.0)
            layer._z_order = layer_data.get('z_order', 0)
            doc._layers.append(layer)

        doc._active_layer_id = data.get('active_layer_id', doc._layers[0].id if doc._layers else '')

        root_data = data.get('root_node')
        if root_data:
            id_map = {}
            doc._root_node = self._deserialize_node(root_data, id_map)

            doc._connections = []
            for conn_data in data.get('connections', []):
                src = id_map.get(conn_data.get('source_id'))
                tgt = id_map.get(conn_data.get('target_id'))
                if src and tgt:
                    conn = doc.add_connection(src, tgt)
                    conn._id = conn_data.get('id', conn.id)
                    conn._style = self._deserialize_connection_style(conn_data.get('style', {}))
                    conn._control_points = [
                        QPointF(p.get('x', 0), p.get('y', 0))
                        for p in conn_data.get('control_points', [])
                    ]

        doc._is_modified = False
        return doc

    def _deserialize_node(self, data: Dict[str, Any], id_map: Dict[str, Node]) -> Node:
        node = Node(
            data.get('text', ''),
            QPointF(data.get('position', {}).get('x', 0), data.get('position', {}).get('y', 0))
        )
        node._id = data.get('id', node.id)
        node._html_content = data.get('html_content', '')

        size = data.get('size', {})
        node._size = QRectF(0, 0, size.get('width', 120), size.get('height', 50))

        node._style = self._deserialize_node_style(data.get('style', {}))
        node._metadata = self._deserialize_metadata(data.get('metadata', {}))
        node._is_collapsed = data.get('is_collapsed', False)
        node._is_folded = data.get('is_folded', False)
        node._layer_id = data.get('layer_id', 'default')

        id_map[node.id] = node

        for child_data in data.get('children', []):
            child = self._deserialize_node(child_data, id_map)
            node.add_child(child)

        return node

    def _deserialize_node_style(self, data: Dict[str, Any]) -> NodeStyle:
        style = NodeStyle()
        if 'background_color' in data:
            style.background_color = QColor(data['background_color'])
        if 'text_color' in data:
            style.text_color = QColor(data['text_color'])
        if 'border_color' in data:
            style.border_color = QColor(data['border_color'])
        style.border_width = data.get('border_width', 2.0)

        font = QFont(
            data.get('font_family', 'Microsoft YaHei'),
            data.get('font_size', 11),
            QFont.Bold if data.get('font_bold', False) else QFont.Normal,
            data.get('font_italic', False)
        )
        style.font = font

        if 'shape' in data:
            style.shape = NodeShape[data['shape']]
        style.corner_radius = data.get('corner_radius', 8)
        style.padding = data.get('padding', 12)
        style.shadow_enabled = data.get('shadow_enabled', True)
        if 'shadow_color' in data:
            style.shadow_color = QColor(data['shadow_color'])
        style.shadow_offset = QPointF(
            data.get('shadow_offset_x', 3),
            data.get('shadow_offset_y', 3)
        )
        style.gradient_enabled = data.get('gradient_enabled', False)
        if 'gradient_color' in data:
            style.gradient_color = QColor(data['gradient_color'])

        return style

    def _deserialize_metadata(self, data: Dict[str, Any]) -> NodeMetaData:
        meta = NodeMetaData()
        meta.created_at = data.get('created_at', meta.created_at)
        meta.updated_at = data.get('updated_at', meta.updated_at)
        meta.priority = Priority(data.get('priority', 1))
        meta.tags = data.get('tags', [])
        meta.deadline = data.get('deadline')
        meta.completed = data.get('completed', False)
        meta.notes = data.get('notes', '')
        meta.attachments = data.get('attachments', [])
        meta.hyperlinks = data.get('hyperlinks', [])
        meta.emoji = data.get('emoji', '')
        return meta

    def _deserialize_connection_style(self, data: Dict[str, Any]) -> ConnectionStyleData:
        style = ConnectionStyleData()
        if 'line_color' in data:
            style.line_color = QColor(data['line_color'])
        style.line_width = data.get('line_width', 2.0)
        if 'style' in data:
            style.style = ConnectionStyle[data['style']]
        if 'start_arrow' in data:
            style.start_arrow = ArrowStyle[data['start_arrow']]
        if 'end_arrow' in data:
            style.end_arrow = ArrowStyle[data['end_arrow']]
        style.curvature = data.get('curvature', 0.5)
        return style

    def _encrypt(self, data: str, password: str) -> bytes:
        key = password.encode('utf-8').ljust(32)[:32]
        iv = get_random_bytes(16)
        cipher = AES.new(key, AES.MODE_CBC, iv)
        encrypted = cipher.encrypt(pad(data.encode('utf-8'), AES.block_size))
        return iv + encrypted

    def _decrypt(self, data: bytes, password: str) -> str:
        key = password.encode('utf-8').ljust(32)[:32]
        iv = data[:16]
        encrypted = data[16:]
        cipher = AES.new(key, AES.MODE_CBC, iv)
        decrypted = unpad(cipher.decrypt(encrypted), AES.block_size)
        return decrypted.decode('utf-8')

    def export_to_png(self, document: MindMapDocument, file_path: str, scene_rect=None) -> bool:
        if not PIL_AVAILABLE:
            self.error_occurred.emit("Pillow is required for PNG export")
            return False

        try:
            from .canvas_widget import CanvasWidget
            canvas = CanvasWidget()
            canvas.set_document(document)

            if scene_rect is None:
                nodes = document.get_all_visible_nodes()
                if nodes:
                    rect = nodes[0].bounding_rect
                    for node in nodes[1:]:
                        rect = rect.united(node.bounding_rect)
                    rect.adjust(-50, -50, 50, 50)
                    scene_rect = rect
                else:
                    scene_rect = QRectF(-200, -200, 400, 400)

            image = QImage(scene_rect.size().toSize(), QImage.Format_ARGB32)
            image.fill(Qt.transparent)

            painter = QPainter(image)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.translate(-scene_rect.topLeft())

            canvas.render(painter)
            painter.end()

            image.save(file_path, "PNG")
            return True

        except Exception as e:
            self.error_occurred.emit(f"导出PNG失败: {str(e)}")
            return False

    def export_to_jpg(self, document: MindMapDocument, file_path: str, quality: int = 90) -> bool:
        if not PIL_AVAILABLE:
            self.error_occurred.emit("Pillow is required for JPG export")
            return False

        try:
            from PySide6.QtCore import Qt
            from .canvas_widget import CanvasWidget
            canvas = CanvasWidget()
            canvas.set_document(document)

            nodes = document.get_all_visible_nodes()
            if nodes:
                rect = nodes[0].bounding_rect
                for node in nodes[1:]:
                    rect = rect.united(node.bounding_rect)
                rect.adjust(-50, -50, 50, 50)
            else:
                rect = QRectF(-200, -200, 400, 400)

            image = QImage(rect.size().toSize(), QImage.Format_RGB32)
            image.fill(Qt.white)

            painter = QPainter(image)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.translate(-rect.topLeft())

            canvas.render(painter)
            painter.end()

            image.save(file_path, "JPG", quality)
            return True

        except Exception as e:
            self.error_occurred.emit(f"导出JPG失败: {str(e)}")
            return False

    def export_to_pdf(self, document: MindMapDocument, file_path: str) -> bool:
        if not PDF_AVAILABLE:
            self.error_occurred.emit("reportlab is required for PDF export")
            return False

        try:
            c = canvas.Canvas(file_path, pagesize=A4)
            width, height = A4

            c.setTitle(document.title)
            c.setFont("Helvetica-Bold", 16)
            c.drawString(50, height - 50, document.title)

            nodes = document.get_all_nodes()
            y_pos = height - 100

            for node in nodes:
                indent = node.depth * 20
                font_size = max(14 - node.depth, 8)
                c.setFont("Helvetica", font_size)
                c.setFillColor(Color(node.style.background_color.red() / 255,
                                    node.style.background_color.green() / 255,
                                    node.style.background_color.blue() / 255))
                c.drawString(50 + indent, y_pos, f"{node.metadata.emoji or ''} {node.text}")
                y_pos -= 25

                if y_pos < 50:
                    c.showPage()
                    y_pos = height - 50

            c.save()
            return True

        except Exception as e:
            self.error_occurred.emit(f"导出PDF失败: {str(e)}")
            return False

    def export_to_svg(self, document: MindMapDocument, file_path: str) -> bool:
        try:
            from PySide6.QtGui import QSvgGenerator
            from .canvas_widget import CanvasWidget

            canvas = CanvasWidget()
            canvas.set_document(document)

            nodes = document.get_all_visible_nodes()
            if nodes:
                rect = nodes[0].bounding_rect
                for node in nodes[1:]:
                    rect = rect.united(node.bounding_rect)
                rect.adjust(-50, -50, 50, 50)
            else:
                rect = QRectF(-200, -200, 400, 400)

            generator = QSvgGenerator()
            generator.setFileName(file_path)
            generator.setSize(rect.size().toSize())
            generator.setViewBox(rect)
            generator.setTitle(document.title)

            painter = QPainter(generator)
            canvas.render(painter)
            painter.end()

            return True

        except Exception as e:
            self.error_occurred.emit(f"导出SVG失败: {str(e)}")
            return False

    def export_to_markdown(self, document: MindMapDocument, file_path: str) -> bool:
        try:
            lines = [f"# {document.title}", ""]

            def write_node(node, depth=1):
                prefix = "#" * min(depth + 1, 6)
                emoji = node.metadata.emoji + " " if node.metadata.emoji else ""
                lines.append(f"{prefix} {emoji}{node.text}")

                if node.metadata.notes:
                    lines.append("")
                    lines.append(f"> {node.metadata.notes}")
                    lines.append("")

                for tag in node.metadata.tags:
                    lines.append(f"`{tag}` ")
                lines.append("")

                for child in node.children:
                    write_node(child, depth + 1)

            if document.root_node:
                write_node(document.root_node)

            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("\n".join(lines))

            return True

        except Exception as e:
            self.error_occurred.emit(f"导出Markdown失败: {str(e)}")
            return False

    def export_to_excel(self, document: MindMapDocument, file_path: str) -> bool:
        if not EXCEL_AVAILABLE:
            self.error_occurred.emit("openpyxl is required for Excel export")
            return False

        try:
            wb = Workbook()
            ws = wb.active
            ws.title = "Mind Map"

            ws['A1'] = "层级"
            ws['B1'] = "主题"
            ws['C1'] = "备注"
            ws['D1'] = "标签"
            ws['E1'] = "优先级"
            ws['F1'] = "截止日期"

            row = 2

            def write_node(node, depth=1):
                nonlocal row
                ws.cell(row=row, column=1, value=depth)
                ws.cell(row=row, column=2, value=node.text)
                ws.cell(row=row, column=3, value=node.metadata.notes)
                ws.cell(row=row, column=4, value=", ".join(node.metadata.tags))
                ws.cell(row=row, column=5, value=node.metadata.priority.name)
                if node.metadata.deadline:
                    import datetime
                    ws.cell(row=row, column=6, value=datetime.datetime.fromtimestamp(node.metadata.deadline))
                row += 1

                for child in node.children:
                    write_node(child, depth + 1)

            if document.root_node:
                write_node(document.root_node)

            for col in ws.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column].width = adjusted_width

            wb.save(file_path)
            return True

        except Exception as e:
            self.error_occurred.emit(f"导出Excel失败: {str(e)}")
            return False

    def import_from_markdown(self, file_path: str) -> Optional[MindMapDocument]:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            import markdown
            doc = MindMapDocument(os.path.basename(file_path))

            lines = content.split('\n')
            root = None
            current_nodes = {}
            h1_count = 0
            first_h1_has_h2_child = False
            first_h1_text = ""

            for line in lines:
                line = line.strip()
                if not line:
                    continue
                if line.startswith('#'):
                    parts = line.split(' ', 1)
                    level = len(parts[0])
                    if level == 1:
                        h1_count += 1
                        if h1_count == 1:
                            first_h1_text = parts[1] if len(parts) > 1 else ''
                    elif level == 2 and h1_count == 1:
                        first_h1_has_h2_child = True

            offset = 0
            if h1_count == 1 and first_h1_has_h2_child:
                doc.title = first_h1_text
                offset = 1

            for line in lines:
                line = line.strip()
                if not line:
                    continue

                if line.startswith('#'):
                    parts = line.split(' ', 1)
                    level = len(parts[0]) - offset
                    if level < 1:
                        continue
                    text = parts[1] if len(parts) > 1 else ''

                    node = Node(text)

                    if level == 1:
                        root = node
                        doc.root_node = root
                    else:
                        parent_level = level - 1
                        while parent_level > 0 and parent_level not in current_nodes:
                            parent_level -= 1
                        if parent_level in current_nodes:
                            current_nodes[parent_level].add_child(node)

                    current_nodes[level] = node

            if not root:
                root = Node("Root")
                doc.root_node = root

            return doc

        except Exception as e:
            self.error_occurred.emit(f"导入Markdown失败: {str(e)}")
            return None

    def upload_file(self, local_path: str, remote_path: str) -> bool:
        try:
            if not os.path.exists(local_path):
                raise FileNotFoundError(f"File not found: {local_path}")

            shutil.copy2(local_path, remote_path)
            return True
        except Exception as e:
            self.error_occurred.emit(f"上传失败: {str(e)}")
            return False

    def download_file(self, remote_path: str, local_path: str) -> bool:
        try:
            if not os.path.exists(remote_path):
                raise FileNotFoundError(f"File not found: {remote_path}")

            shutil.copy2(remote_path, local_path)
            return True
        except Exception as e:
            self.error_occurred.emit(f"下载失败: {str(e)}")
            return False

    def list_backups(self, original_path: str = None) -> List[str]:
        try:
            if not os.path.exists(self._backup_dir):
                return []

            backups = []
            for filename in os.listdir(self._backup_dir):
                if original_path:
                    basename = os.path.basename(original_path)
                    if filename.startswith(basename) and filename.endswith('.bak'):
                        backups.append(os.path.join(self._backup_dir, filename))
                else:
                    if filename.endswith('.bak'):
                        backups.append(os.path.join(self._backup_dir, filename))

            backups.sort(reverse=True)
            return backups

        except Exception as e:
            self.error_occurred.emit(f"获取备份列表失败: {str(e)}")
            return []

    def cleanup_old_backups(self, keep_days: int = 30) -> int:
        try:
            count = 0
            cutoff = time.time() - keep_days * 24 * 3600

            for filename in os.listdir(self._backup_dir):
                filepath = os.path.join(self._backup_dir, filename)
                if os.path.getmtime(filepath) < cutoff:
                    os.remove(filepath)
                    count += 1

            return count

        except Exception as e:
            self.error_occurred.emit(f"清理旧备份失败: {str(e)}")
            return 0
