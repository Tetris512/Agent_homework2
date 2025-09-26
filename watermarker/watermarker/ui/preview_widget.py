from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap

class PreviewWidget(QWidget):
    offsetChanged = Signal(int, int)  # 新增：拖动导致的全局偏移变化 (x,y)

    def __init__(self):
        super().__init__()
        self.label = QLabel('预览')
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet('background:#222; color:#bbb;')
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        self._dragging = False
        self._press_pos = None
        self._orig_offset = None

    def set_pixmap(self, pix: QPixmap):
        if pix:
            self.label.setPixmap(pix.scaled(self.label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self._current_pix = pix

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            mw = self.window()
            tpl = getattr(mw, 'template', None)
            if tpl is None:
                super().mousePressEvent(event)
                return
            self._dragging = True
            self._press_pos = event.position()
            self._orig_offset = tpl.placement.offset
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging and self._current_pix:
            mw = self.window()
            tpl = getattr(mw, 'template', None)
            if tpl is None:
                super().mouseMoveEvent(event)
                return
            tpl.placement.preset = 'custom'
            dx = int(event.position().x() - self._press_pos.x())
            dy = int(event.position().y() - self._press_pos.y())
            ox, oy = self._orig_offset
            new_offset = (ox+dx, oy+dy)
            tpl.placement.offset = new_offset
            # 发射信号以同步面板 SpinBox
            self.offsetChanged.emit(new_offset[0], new_offset[1])
            if hasattr(mw, 'update_preview'):
                mw.update_preview()
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._dragging and event.button() == Qt.LeftButton:
            self._dragging = False
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.label.pixmap():
            self.set_pixmap(self.label.pixmap())
