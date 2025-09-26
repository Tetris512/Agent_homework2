from PySide6.QtWidgets import QApplication
import sys, os

"""应用入口：兼容以下场景
1. python -m watermarker.app               (包执行)
2. python watermarker/watermarker/app.py   (脚本执行)
3. PyInstaller 冻结后运行 Watermarker.exe (frozen)
"""

def _import_main_window():
    # 冻结环境下优先使用绝对导入（包名存在于 sys.modules）
    try:
        from watermarker.ui.main_window import MainWindow  # type: ignore
        return MainWindow
    except Exception:
        pass
    # 包内相对导入
    try:
        from .ui.main_window import MainWindow  # type: ignore
        return MainWindow
    except Exception:
        pass
    # 脚本直接执行：补上父目录后再试一次绝对导入
    this_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(this_dir)
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    try:
        from watermarker.ui.main_window import MainWindow  # type: ignore
        return MainWindow
    except Exception as e:
        raise ImportError('无法导入 watermarker.ui.main_window; 请在项目根目录运行 "python -m watermarker.app" 或使用正确的打包入口') from e

MainWindow = _import_main_window()

def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    main()
