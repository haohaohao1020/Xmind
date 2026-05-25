#!/usr/bin/env python3
# -*- coding: utf-8 -*-

class XmindException(Exception):
    def __init__(self, message: str = "", code: int = 0):
        super().__init__(message)
        self._message = message
        self._code = code

    @property
    def message(self) -> str:
        return self._message

    @property
    def code(self) -> int:
        return self._code

    def __str__(self) -> str:
        if self._code:
            return f"[{self._code}] {self._message}"
        return self._message


class DocumentException(XmindException):
    pass


class FileException(XmindException):
    pass


class NodeException(XmindException):
    pass


class LayoutException(XmindException):
    pass


class ThemeException(XmindException):
    pass


class CanvasException(XmindException):
    pass


class ExportException(XmindException):
    pass


class ImportException(XmindException):
    pass


class EncryptionException(XmindException):
    pass


class ValidationException(XmindException):
    pass
