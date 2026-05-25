#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
XMind Pro 测试脚本
"""

import sys
import os
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_models():
    """测试数据模型"""
    print("=" * 60)
    print("测试数据模型...")

    from core.models import Node, MindMapDocument, NodeShape, Connection

    # 测试节点创建
    root = Node("中心主题")
    assert root.text == "中心主题"
    assert root.is_root
    assert root.is_leaf
    print("✓ 节点创建成功")

    # 测试添加子节点
    child1 = Node("子节点1")
    child2 = Node("子节点2")
    root.add_child(child1)
    root.add_child(child2)

    assert len(root.children) == 2
    assert child1.parent == root
    assert not root.is_leaf
    print("✓ 添加子节点成功")

    # 测试文档创建
    doc = MindMapDocument("测试文档")
    doc.root_node = root
    doc.add_node(root)

    all_nodes = doc.get_all_nodes()
    assert len(all_nodes) == 3
    print("✓ 文档创建成功")

    # 测试节点形状
    root.style.shape = NodeShape.ROUNDED_RECTANGLE
    assert root.style.shape == NodeShape.ROUNDED_RECTANGLE
    print("✓ 节点样式设置成功")

    # 测试连接
    conn = Connection(root, child1)
    assert conn.source == root
    assert conn.target == child1
    assert conn.source_id == root.id
    assert conn.target_id == child1.id
    print("✓ 连接创建成功")

    # 测试查找节点
    found = doc.find_nodes("子节点")
    assert len(found) == 2
    print("✓ 节点查找成功")

    # 测试样式克隆
    style_clone = root.style.clone()
    assert style_clone is not root.style
    assert style_clone.background_color == root.style.background_color
    print("✓ 样式克隆成功")

    # 测试元数据
    root.metadata.priority = root.metadata.priority.HIGH
    root.metadata.completed = True
    assert root.metadata.completed
    print("✓ 元数据设置成功")

    print("✓ 数据模型测试通过")
    return True


def test_undo_stack():
    """测试撤销重做栈"""
    print("=" * 60)
    print("测试撤销重做栈...")

    from core.models import Node, MindMapDocument
    from core.undo_stack import UndoStack, AddNodeCommand, RemoveNodeCommand

    doc = MindMapDocument()
    root = Node("中心主题")
    doc.root_node = root
    doc.add_node(root)

    undo_stack = UndoStack()

    # 测试添加节点命令
    child = Node("子节点")
    cmd = AddNodeCommand(doc, root, child)
    undo_stack.push(cmd)

    assert len(root.children) == 1
    assert undo_stack.can_undo()
    assert not undo_stack.can_redo()
    print("✓ 添加节点命令执行成功")

    # 测试撤销
    undo_stack.undo()
    assert len(root.children) == 0
    assert not undo_stack.can_undo()
    assert undo_stack.can_redo()
    print("✓ 撤销成功")

    # 测试重做
    undo_stack.redo()
    assert len(root.children) == 1
    assert undo_stack.can_undo()
    assert not undo_stack.can_redo()
    print("✓ 重做成功")

    # 测试删除节点命令
    cmd2 = RemoveNodeCommand(doc, child)
    undo_stack.push(cmd2)
    assert len(root.children) == 0
    print("✓ 删除节点命令执行成功")

    undo_stack.undo()
    assert len(root.children) == 1
    print("✓ 删除撤销成功")

    print("✓ 撤销重做栈测试通过")
    return True


def test_layout_engine():
    """测试布局引擎"""
    print("=" * 60)
    print("测试布局引擎...")

    from core.models import Node, MindMapDocument
    from core.layout_engine import LayoutEngine, LayoutType

    doc = MindMapDocument()
    root = Node("中心主题")
    doc.root_node = root
    doc.add_node(root)

    for i in range(5):
        child = Node(f"子节点{i+1}")
        root.add_child(child)
        for j in range(2):
            grandchild = Node(f"孙节点{i+1}-{j+1}")
            child.add_child(grandchild)

    engine = LayoutEngine()

    # 测试思维导图布局
    engine.apply_layout(doc, LayoutType.MINDMAP)
    nodes = doc.get_all_nodes()
    assert all(node.position.x() != 0 or node.position.y() != 0 for node in nodes if not node.is_root)
    print("✓ 思维导图布局成功")

    # 测试组织结构图布局
    engine.apply_layout(doc, LayoutType.ORG_CHART)
    print("✓ 组织结构图布局成功")

    # 测试鱼骨图布局
    engine.apply_layout(doc, LayoutType.FISHBONE)
    print("✓ 鱼骨图布局成功")

    # 测试时间轴布局
    engine.apply_layout(doc, LayoutType.TIMELINE)
    print("✓ 时间轴布局成功")

    # 测试树形布局
    engine.apply_layout(doc, LayoutType.TREE_RIGHT)
    print("✓ 树形布局成功")

    # 测试放射图布局
    engine.apply_layout(doc, LayoutType.RADIAL)
    print("✓ 放射图布局成功")

    print("✓ 布局引擎测试通过")
    return True


def test_themes():
    """测试主题系统"""
    print("=" * 60)
    print("测试主题系统...")

    from core.models import Node, MindMapDocument
    from core.themes import ThemeManager

    doc = MindMapDocument()
    root = Node("中心主题")
    doc.root_node = root
    doc.add_node(root)

    child = Node("子节点")
    root.add_child(child)

    theme_manager = ThemeManager()

    # 测试获取所有主题
    themes = theme_manager.get_all_themes()
    assert len(themes) >= 7
    print(f"✓ 获取到 {len(themes)} 个主题")

    # 测试应用主题
    classic_theme = theme_manager.get_theme('classic')
    assert classic_theme is not None
    theme_manager.apply_theme(doc, classic_theme)
    assert root.style.background_color == classic_theme.node_colors[0]
    print("✓ 经典主题应用成功")

    # 测试暗色主题
    dark_theme = theme_manager.get_theme('dark')
    assert dark_theme is not None
    theme_manager.apply_theme(doc, dark_theme)
    assert root.style.background_color == dark_theme.node_colors[0] if dark_theme.node_colors else dark_theme.colors['node_bg']
    print("✓ 暗色主题应用成功")

    # 测试海洋主题
    ocean_theme = theme_manager.get_theme('ocean')
    assert ocean_theme is not None
    theme_manager.apply_theme(doc, ocean_theme)
    assert root.style.background_color == ocean_theme.node_colors[0 % len(ocean_theme.node_colors)]
    print("✓ 海洋主题应用成功")

    print("✓ 主题系统测试通过")
    return True


def test_file_manager():
    """测试文件管理器"""
    print("=" * 60)
    print("测试文件管理器...")

    from core.models import Node, MindMapDocument
    from core.themes import ThemeManager
    from core.file_manager import FileManager

    theme_manager = ThemeManager()
    file_manager = FileManager(theme_manager)

    # 创建测试文档
    doc = MindMapDocument("测试文档")
    root = Node("中心主题")
    doc.root_node = root
    doc.add_node(root)

    child1 = Node("子节点1")
    child2 = Node("子节点2")
    root.add_child(child1)
    root.add_child(child2)

    # 创建临时文件
    with tempfile.NamedTemporaryFile(suffix='.xmindpro', delete=False) as f:
        temp_path = f.name

    try:
        # 测试保存
        success = file_manager.save_document_as(doc, temp_path)
        assert success
        assert os.path.exists(temp_path)
        print("✓ 文件保存成功")

        # 测试加载
        loaded_doc = file_manager.load_document(temp_path)
        assert loaded_doc is not None
        assert loaded_doc.title == "测试文档"
        assert loaded_doc.root_node.text == "中心主题"
        assert len(loaded_doc.root_node.children) == 2
        print("✓ 文件加载成功")

        # 测试导出Markdown
        md_path = temp_path.replace('.xmindpro', '.md')
        success = file_manager.export_to_markdown(loaded_doc, md_path)
        assert success
        assert os.path.exists(md_path)
        with open(md_path, 'r', encoding='utf-8') as f:
            content = f.read()
            assert "# 中心主题" in content
            assert "## 子节点1" in content
        print("✓ 导出Markdown成功")

        # 测试导入Markdown
        imported_doc = file_manager.import_from_markdown(md_path)
        assert imported_doc is not None
        assert imported_doc.root_node.text == "中心主题"
        print("✓ 导入Markdown成功")

        # 测试自动备份
        backup_path = file_manager.create_backup(doc)
        assert backup_path is not None
        assert os.path.exists(backup_path)
        print("✓ 自动备份成功")

        # 测试文件加密保存
        doc.password = "test123"
        encrypted_path = temp_path.replace('.xmindpro', '_encrypted.xmindpro')
        success = file_manager.save_document_as(doc, encrypted_path)
        assert success
        print("✓ 加密保存成功")

        # 测试加载加密文件
        loaded_encrypted = file_manager.load_document(encrypted_path, password="test123")
        assert loaded_encrypted is not None
        assert loaded_encrypted.root_node.text == "中心主题"
        print("✓ 加载加密文件成功")

        # 清理
        os.remove(md_path)
        os.remove(encrypted_path)
        if backup_path and os.path.exists(backup_path):
            os.remove(backup_path)

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    print("✓ 文件管理器测试通过")
    return True


def test_shortcuts():
    """测试快捷键系统"""
    print("=" * 60)
    print("测试快捷键系统...")

    from core.shortcuts import ShortcutManager, ShortcutAction

    manager = ShortcutManager()

    # 测试获取快捷键
    new_shortcut = manager.get_shortcut('new_file')
    assert new_shortcut is not None
    print(f"✓ 'new_file' 快捷键: {new_shortcut}")

    # 测试设置快捷键
    manager.set_shortcut('new_file', 'Ctrl+Shift+N')
    assert manager.get_shortcut('new_file') == 'Ctrl+Shift+N'
    print("✓ 快捷键设置成功")

    # 测试获取所有快捷键
    all_shortcuts = manager.get_all_shortcuts()
    assert len(all_shortcuts) > 0
    print(f"✓ 获取到 {len(all_shortcuts)} 个快捷键")

    # 测试按分类获取
    file_shortcuts = manager.get_shortcuts_by_category('文件操作')
    assert len(file_shortcuts) > 0
    print(f"✓ 文件分类有 {len(file_shortcuts)} 个快捷键")

    # 测试重置
    manager.reset_shortcut('new_file')
    assert manager.get_shortcut('new_file') == 'Ctrl+N'
    print("✓ 快捷键重置成功")

    # 测试重置所有
    manager.set_shortcut('save_file', 'Ctrl+Shift+S')
    manager.reset_all_shortcuts()
    assert manager.get_shortcut('save_file') == 'Ctrl+S'
    print("✓ 所有快捷键重置成功")

    # 测试冲突检测
    conflict = manager.check_conflict('Ctrl+N')
    assert conflict is not None
    print(f"✓ 冲突检测成功: {conflict}")

    # 测试导出导入
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
        temp_path = f.name

    try:
        success = manager.export_shortcuts(temp_path)
        assert success
        print("✓ 快捷键导出成功")

        manager.set_shortcut('new_file', 'Ctrl+Shift+N')
        success = manager.import_shortcuts(temp_path)
        assert success
        assert manager.get_shortcut('new_file') == 'Ctrl+N'
        print("✓ 快捷键导入成功")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    print("✓ 快捷键系统测试通过")
    return True


def run_all_tests():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("XMind Pro 测试套件")
    print("=" * 60 + "\n")

    tests = [
        ("数据模型", test_models),
        ("撤销重做栈", test_undo_stack),
        ("布局引擎", test_layout_engine),
        ("主题系统", test_themes),
        ("文件管理器", test_file_manager),
        ("快捷键系统", test_shortcuts),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            failed += 1
            print(f"✗ {name} 测试失败: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 60)
    print(f"测试结果: {passed} 通过, {failed} 失败")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
