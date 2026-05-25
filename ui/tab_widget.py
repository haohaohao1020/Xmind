#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import List, Optional
from PySide6.QtWidgets import QTabWidget, QWidget, QMessageBox
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QIcon

from core.models import MindMapDocument


class TabWidget(QTabWidget):
    document_closed = Signal(object)
    document_switched = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTabsClosable(True)
        self.setMovable(True)
        self.setDocumentMode(True)
        self.setTabPosition(QTabWidget.North)

        self._canvases = {}
        self._documents = {}

        self.tabCloseRequested.connect(self._on_tab_close_requested)
        self.currentChanged.connect(self._on_current_changed)

    def add_document(self, document: MindMapDocument, canvas_widget) -> int:
        from core.canvas_widget import CanvasWidget

        tab_widget = QWidget()
        layout = type('DummyLayout', (), {})()

        index = self.addTab(canvas_widget, document.title)
        self.setTabToolTip(index, document.file_path or "未保存")

        if document.is_modified:
            self.setTabText(index, f"*{document.title}")

        self._canvases[index] = canvas_widget
        self._documents[index] = document

        return index

    def get_current_document(self) -> Optional[MindMapDocument]:
        index = self.currentIndex()
        return self._documents.get(index)

    def get_current_canvas(self):
        index = self.currentIndex()
        return self._canvases.get(index)

    def get_document(self, index: int) -> Optional[MindMapDocument]:
        return self._documents.get(index)

    def get_canvas(self, index: int):
        return self._canvases.get(index)

    def all_documents(self) -> List[MindMapDocument]:
        return list(self._documents.values())

    def all_canvases(self):
        return list(self._canvases.values())

    def update_tab_title(self, document: MindMapDocument) -> None:
        for index, doc in self._documents.items():
            if doc == document:
                title = document.title
                if document.is_modified:
                    title = f"*{title}"
                self.setTabText(index, title)
                self.setTabToolTip(index, document.file_path or "未保存")
                break

    def close_document(self, document: MindMapDocument) -> bool:
        for index, doc in self._documents.items():
            if doc == document:
                return self._close_tab(index)
        return False

    def close_current_tab(self) -> bool:
        return self._close_tab(self.currentIndex())

    def close_all_tabs(self) -> bool:
        while self.count() > 0:
            if not self._close_tab(0):
                return False
        return True

    def _close_tab(self, index: int) -> bool:
        if index < 0 or index >= self.count():
            return False

        document = self._documents.get(index)
        if not document:
            return False

        if document.is_modified:
            reply = QMessageBox.question(
                self,
                "未保存的更改",
                f'"{document.title}" 有未保存的更改，是否保存？',
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
                QMessageBox.Yes
            )

            if reply == QMessageBox.Cancel:
                return False
            elif reply == QMessageBox.Yes:
                from core.file_manager import FileManager
                from core.themes import ThemeManager
                fm = FileManager(ThemeManager())
                if not fm.save_document(document):
                    return False

        self.removeTab(index)
        self.document_closed.emit(document)

        if index in self._canvases:
            del self._canvases[index]
        if index in self._documents:
            del self._documents[index]

        self._reindex_tabs()
        return True

    def _reindex_tabs(self) -> None:
        new_canvases = {}
        new_documents = {}
        for i in range(self.count()):
            for old_idx, canvas in self._canvases.items():
                if self.widget(old_idx) == canvas:
                    new_canvases[i] = canvas
                    new_documents[i] = self._documents[old_idx]
                    break
        self._canvases = new_canvases
        self._documents = new_documents

    def _on_tab_close_requested(self, index: int) -> None:
        self._close_tab(index)

    def _on_current_changed(self, index: int) -> None:
        document = self._documents.get(index)
        if document:
            self.document_switched.emit(document)

    def find_document_by_path(self, file_path: str) -> Optional[MindMapDocument]:
        for doc in self._documents.values():
            if doc.file_path == file_path:
                return doc
        return None

    def switch_to_document(self, document: MindMapDocument) -> bool:
        for index, doc in self._documents.items():
            if doc == document:
                self.setCurrentIndex(index)
                return True
        return False

    def has_unsaved_changes(self) -> bool:
        return any(doc.is_modified for doc in self._documents.values())
