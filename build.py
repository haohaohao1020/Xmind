#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
XMind Pro 构建脚本
用于打包成独立的 exe 程序
"""

import os
import sys
import subprocess
import shutil


def check_dependencies():
    """检查依赖是否安装"""
    print("检查依赖...")

    required_packages = [
        'PySide6',
        'Pillow',
        'reportlab',
        'svglib',
        'openpyxl',
        'markdown',
        'pycryptodome',
        'numpy',
        'pyinstaller',
    ]

    import importlib
    missing = []
    for pkg in required_packages:
        try:
            importlib.import_module(pkg.replace('-', '_'))
            print(f"  ✓ {pkg}")
        except ImportError:
            missing.append(pkg)
            print(f"  ✗ {pkg} - 未安装")

    if missing:
        print(f"\n需要安装以下依赖: {', '.join(missing)}")
        print("运行: pip install " + ' '.join(missing))
        return False

    print("所有依赖已安装\n")
    return True


def run_tests():
    """运行测试"""
    print("运行测试...")
    result = subprocess.run([sys.executable, 'test_app.py'], capture_output=True, text=True)
    print(result.stdout)
    if result.stderr:
        print("错误:", result.stderr)

    if result.returncode != 0:
        print("测试失败，请修复问题后重试")
        return False

    print("测试通过\n")
    return True


def clean_build():
    """清理旧的构建文件"""
    print("清理旧的构建文件...")
    dirs_to_remove = ['build', 'dist', '__pycache__']
    for dir_name in dirs_to_remove:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
            print(f"  ✓ 已删除 {dir_name}")

    files_to_remove = ['XMindPro.spec']
    for file_name in files_to_remove:
        if os.path.exists(file_name) and file_name != 'xmind_pro.spec':
            os.remove(file_name)
            print(f"  ✓ 已删除 {file_name}")

    print("清理完成\n")
    return True


def build_exe():
    """构建 exe 程序"""
    print("开始构建 exe 程序...")

    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--noconfirm',
        '--clean',
        'xmind_pro.spec'
    ]

    print("执行命令:", ' '.join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print("构建失败")
        print("错误输出:", result.stderr)
        return False

    print("构建成功!")
    exe_path = os.path.join('dist', 'XMindPro.exe')
    if os.path.exists(exe_path):
        print(f"可执行文件位置: {os.path.abspath(exe_path)}")
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"文件大小: {size_mb:.1f} MB")

    print()
    return True


def create_portable():
    """创建便携版"""
    print("创建便携版...")

    dist_dir = 'dist'
    if not os.path.exists(dist_dir):
        print("错误: 请先构建 exe")
        return False

    portable_dir = os.path.join(dist_dir, 'XMindPro_Portable')
    if os.path.exists(portable_dir):
        shutil.rmtree(portable_dir)

    os.makedirs(portable_dir)

    exe_path = os.path.join(dist_dir, 'XMindPro.exe')
    if os.path.exists(exe_path):
        shutil.copy(exe_path, portable_dir)
        print("  ✓ 已复制可执行文件")

    readme_content = """XMind Pro - 便携版
=====================

1. 直接双击 XMindPro.exe 即可运行
2. 数据将保存在程序所在目录的 data 文件夹中
3. 首次运行会自动创建必要的目录

系统要求:
- Windows 7/8/10/11 64位
- 至少 2GB 内存
- 至少 500MB 可用磁盘空间
"""
    with open(os.path.join(portable_dir, 'README.txt'), 'w', encoding='utf-8') as f:
        f.write(readme_content)
    print("  ✓ 已创建说明文件")

    # 创建便携版标记文件
    with open(os.path.join(portable_dir, 'portable.ini'), 'w', encoding='utf-8') as f:
        f.write('[Settings]\nPortable=1\n')
    print("  ✓ 已创建便携版标记")

    zip_path = os.path.join(dist_dir, 'XMindPro_Portable.zip')
    if os.path.exists(zip_path):
        os.remove(zip_path)

    print("  ✓ 正在压缩...")
    shutil.make_archive(
        os.path.join(dist_dir, 'XMindPro_Portable'),
        'zip',
        portable_dir
    )

    print(f"便携版创建完成: {os.path.abspath(zip_path)}")
    print()
    return True


def main():
    """主函数"""
    print("=" * 60)
    print("XMind Pro 构建工具")
    print("=" * 60 + "\n")

    if len(sys.argv) > 1:
        command = sys.argv[1].lower()

        if command == 'deps' or command == 'dependencies':
            check_dependencies()
            return

        if command == 'test':
            run_tests()
            return

        if command == 'clean':
            clean_build()
            return

        if command == 'build':
            if not check_dependencies():
                return
            if not run_tests():
                return
            clean_build()
            build_exe()
            return

        if command == 'portable':
            if not check_dependencies():
                return
            if not run_tests():
                return
            clean_build()
            if build_exe():
                create_portable()
            return

        if command == 'all':
            if not check_dependencies():
                return
            if not run_tests():
                return
            clean_build()
            if build_exe():
                create_portable()
            return

        print(f"未知命令: {command}")
        print_help()
        return

    # 默认显示帮助
    print_help()


def print_help():
    """显示帮助信息"""
    print("用法: python build.py [命令]")
    print()
    print("可用命令:")
    print("  deps        - 检查依赖")
    print("  test        - 运行测试")
    print("  clean       - 清理构建文件")
    print("  build       - 构建 exe 程序")
    print("  portable    - 构建便携版 (zip)")
    print("  all         - 完整构建 (包括便携版)")
    print()
    print("示例:")
    print("  python build.py test")
    print("  python build.py build")
    print("  python build.py all")
    print()


if __name__ == "__main__":
    main()
