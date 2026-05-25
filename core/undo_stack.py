#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from typing import List, Any, Callable, Optional
from PySide6.QtCore import QObject, Signal
from dataclasses import dataclass, field
import copy


class UndoCommand:
    def __init__(self, description: str = ""):
        self._description = description
        self._is_obsolete = False

    def undo(self) -> None:
        raise NotImplementedError

    def redo(self) -> None:
        raise NotImplementedError

    @property
    def description(self) -> str:
        return self._description

    @property
    def is_obsolete(self) -> bool:
        return self._is_obsolete

    def set_obsolete(self, obsolete: bool) -> None:
        self._is_obsolete = obsolete

    def merge_with(self, other: 'UndoCommand') -> bool:
        return False


class LambdaCommand(UndoCommand):
    def __init__(self, description: str, undo_func: Callable, redo_func: Callable):
        super().__init__(description)
        self._undo_func = undo_func
        self._redo_func = redo_func

    def undo(self) -> None:
        self._undo_func()

    def redo(self) -> None:
        self._redo_func()


class AddNodeCommand(UndoCommand):
    def __init__(self, document, parent_node, new_node, index: int = -1):
        super().__init__("Add Node")
        self._document = document
        self._parent_node = parent_node
        self._new_node = new_node
        self._index = index

    def undo(self) -> None:
        if self._parent_node:
            self._parent_node.remove_child(self._new_node)
        self._document.set_modified()

    def redo(self) -> None:
        if self._parent_node:
            self._parent_node.add_child(self._new_node, self._index)
        self._document.set_modified()


class RemoveNodeCommand(UndoCommand):
    def __init__(self, document, node):
        super().__init__("Remove Node")
        self._document = document
        self._node = node
        self._parent = node.parent
        self._index = self._parent.children.index(node) if self._parent else -1

    def undo(self) -> None:
        if self._parent:
            self._parent.add_child(self._node, self._index)
        self._document.set_modified()

    def redo(self) -> None:
        if self._parent:
            self._parent.remove_child(self._node)
        self._document.set_modified()


class MoveNodeCommand(UndoCommand):
    def __init__(self, node, new_parent, old_parent, new_index: int, old_index: int):
        super().__init__("Move Node")
        self._node = node
        self._new_parent = new_parent
        self._old_parent = old_parent
        self._new_index = new_index
        self._old_index = old_index

    def undo(self) -> None:
        if self._new_parent:
            self._new_parent.remove_child(self._node)
        if self._old_parent:
            self._old_parent.add_child(self._node, self._old_index)

    def redo(self) -> None:
        if self._old_parent:
            self._old_parent.remove_child(self._node)
        if self._new_parent:
            self._new_parent.add_child(self._node, self._new_index)


class ChangeNodeTextCommand(UndoCommand):
    def __init__(self, node, old_text: str, new_text: str):
        super().__init__("Edit Node Text")
        self._node = node
        self._old_text = old_text
        self._new_text = new_text

    def undo(self) -> None:
        self._node.text = self._old_text

    def redo(self) -> None:
        self._node.text = self._new_text

    def merge_with(self, other: 'UndoCommand') -> bool:
        if isinstance(other, ChangeNodeTextCommand) and other._node == self._node:
            self._new_text = other._new_text
            return True
        return False


class ChangeNodePositionCommand(UndoCommand):
    def __init__(self, node, old_pos, new_pos):
        super().__init__("Move Node")
        self._node = node
        self._old_pos = old_pos
        self._new_pos = new_pos

    def undo(self) -> None:
        self._node.position = self._old_pos

    def redo(self) -> None:
        self._node.position = self._new_pos

    def merge_with(self, other: 'UndoCommand') -> bool:
        if isinstance(other, ChangeNodePositionCommand) and other._node == self._node:
            self._new_pos = other._new_pos
            return True
        return False


class ChangeNodeStyleCommand(UndoCommand):
    def __init__(self, node, old_style, new_style):
        super().__init__("Change Node Style")
        self._node = node
        self._old_style = old_style
        self._new_style = new_style

    def undo(self) -> None:
        self._node.style = self._old_style

    def redo(self) -> None:
        self._node.style = self._new_style


class ChangeNodeCollapseCommand(UndoCommand):
    def __init__(self, node, old_state: bool, new_state: bool):
        super().__init__("Toggle Collapse")
        self._node = node
        self._old_state = old_state
        self._new_state = new_state

    def undo(self) -> None:
        self._node.is_collapsed = self._old_state

    def redo(self) -> None:
        self._node.is_collapsed = self._new_state


class BatchMoveNodesCommand(UndoCommand):
    def __init__(self, nodes, old_positions, new_positions):
        super().__init__("Move Nodes")
        self._nodes = nodes
        self._old_positions = old_positions
        self._new_positions = new_positions

    def undo(self) -> None:
        for node, pos in zip(self._nodes, self._old_positions):
            node.position = pos

    def redo(self) -> None:
        for node, pos in zip(self._nodes, self._new_positions):
            node.position = pos


class UndoStack(QObject):
    can_undo_changed = Signal(bool)
    can_redo_changed = Signal(bool)
    undo_text_changed = Signal(str)
    redo_text_changed = Signal(str)
    index_changed = Signal(int)
    clean_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._commands: List[UndoCommand] = []
        self._index: int = 0
        self._clean_index: int = 0
        self._macro_stack: List[List[UndoCommand]] = []
        self._macro_descriptions: List[str] = []
        self._is_active: bool = True
        self._merge_timeout: int = 0

    @property
    def is_active(self) -> bool:
        return self._is_active

    def set_active(self, active: bool) -> None:
        self._is_active = active

    def clear(self) -> None:
        self._commands.clear()
        self._index = 0
        self._clean_index = 0
        self._macro_stack.clear()
        self._macro_descriptions.clear()
        self.can_undo_changed.emit(False)
        self.can_redo_changed.emit(False)
        self.undo_text_changed.emit("")
        self.redo_text_changed.emit("")
        self.index_changed.emit(0)
        self.clean_changed.emit(True)

    def push(self, command: UndoCommand) -> None:
        if not self._is_active:
            command.redo()
            return

        if self._macro_stack:
            self._macro_stack[-1].append(command)
            command.redo()
            return

        if self._index < len(self._commands):
            del self._commands[self._index:]
            if self._clean_index > self._index:
                self._clean_index = -1

        if self._commands and self._index > 0 and self._commands[-1].merge_with(command):
            command.redo()
        else:
            self._commands.append(command)
            command.redo()
            self._index += 1

        self._emit_signals()

    def undo(self) -> None:
        if not self.can_undo():
            return

        if self._macro_stack:
            return

        self._index -= 1
        self._commands[self._index].undo()
        self._emit_signals()

    def redo(self) -> None:
        if not self.can_redo():
            return

        if self._macro_stack:
            return

        self._commands[self._index].redo()
        self._index += 1
        self._emit_signals()

    def can_undo(self) -> bool:
        return self._index > 0 and not self._macro_stack

    def can_redo(self) -> bool:
        return self._index < len(self._commands) and not self._macro_stack

    def undo_text(self) -> str:
        if self.can_undo():
            return self._commands[self._index - 1].description
        return ""

    def redo_text(self) -> str:
        if self.can_redo():
            return self._commands[self._index].description
        return ""

    def index(self) -> int:
        return self._index

    def count(self) -> int:
        return len(self._commands)

    def set_clean(self) -> None:
        old_clean = self.is_clean()
        self._clean_index = self._index
        if old_clean != self.is_clean():
            self.clean_changed.emit(self.is_clean())

    def is_clean(self) -> bool:
        return self._clean_index == self._index

    def begin_macro(self, description: str = "") -> None:
        self._macro_stack.append([])
        self._macro_descriptions.append(description)

    def end_macro(self) -> None:
        if not self._macro_stack:
            return

        commands = self._macro_stack.pop()
        description = self._macro_descriptions.pop()

        if commands:
            if self._index < len(self._commands):
                del self._commands[self._index:]
                if self._clean_index > self._index:
                    self._clean_index = -1

            macro = MacroCommand(description, commands)
            self._commands.append(macro)
            self._index += 1
            self._emit_signals()

    def _emit_signals(self) -> None:
        self.can_undo_changed.emit(self.can_undo())
        self.can_redo_changed.emit(self.can_redo())
        self.undo_text_changed.emit(self.undo_text())
        self.redo_text_changed.emit(self.redo_text())
        self.index_changed.emit(self._index)
        self.clean_changed.emit(self.is_clean())


class MacroCommand(UndoCommand):
    def __init__(self, description: str, commands: List[UndoCommand]):
        super().__init__(description)
        self._commands = commands

    def undo(self) -> None:
        for command in reversed(self._commands):
            command.undo()

    def redo(self) -> None:
        for command in self._commands:
            command.redo()
