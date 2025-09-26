from PySide6.QtWidgets import QMainWindow, QWidget, QListWidget, QListWidgetItem, QLabel, QFileDialog, QHBoxLayout, QVBoxLayout, QPushButton, QSplitter, QTabWidget, QMessageBox
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap, QImage, QAction
import os
from ..core.image_loader import collect_images, load_thumbnail
from ..core.models import WatermarkTemplate
from ..core.config_manager import load_last_template, save_last_template, load_state, save_state
from ..core.watermark_apply import apply_watermark
import copy
import math
from .preview_widget import PreviewWidget
from .watermark_panel import WatermarkPanel
from .export_panel import ExportPanel
from ..core.export_worker import ExportWorker
from PIL import Image

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Watermarker')
        self.resize(1400, 840)

        state = load_state()
        if 'size' in state:
            try:
                w,h = state['size']
                self.resize(w,h)
            except Exception:
                pass
        self._last_dir = state.get('last_dir','')
        self._restored_images = state.get('recent_images', [])
        self._restored_selected = state.get('selected_index', 0)

        self.template: WatermarkTemplate = load_last_template()

        self.image_list = QListWidget()
        self.image_list.setIconSize(QSize(100,100))
        self.image_list.currentItemChanged.connect(self._on_current_changed)
        # 允许多选以便批量删除
        self.image_list.setSelectionMode(QListWidget.ExtendedSelection)

        self.preview = PreviewWidget()
        # 拖动预览时实时更新面板偏移值
        self.preview.offsetChanged.connect(self._on_preview_offset_changed)

        left_layout = QVBoxLayout()
        btn_add = QPushButton('添加图片/文件夹')
        btn_add.clicked.connect(self.add_images)
        left_layout.addWidget(btn_add)
        btn_del = QPushButton('删除选中')
        btn_del.setToolTip('删除列表中选中的图片项 (不会删除磁盘文件)')
        btn_del.clicked.connect(self.delete_selected_images)
        left_layout.addWidget(btn_del)
        left_layout.addWidget(self.image_list)
        left_widget = QWidget()
        left_widget.setLayout(left_layout)

        self.tabs = QTabWidget()
        self.wm_panel = WatermarkPanel(self.template)
        self.export_panel = ExportPanel(self.template)
        self.tabs.addTab(self.wm_panel, '水印设置')
        self.tabs.addTab(self.export_panel, '导出设置')

        splitter = QSplitter()
        splitter.addWidget(left_widget)
        splitter.addWidget(self.preview)
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(0,0)
        splitter.setStretchFactor(1,1)
        splitter.setStretchFactor(2,0)

        container = QWidget()
        layout = QHBoxLayout(container)
        layout.addWidget(splitter)
        self.setCentralWidget(container)

        self._setup_menu()

        # 恢复之前的图片列表
        if self._restored_images:
            existing = []
            for p in self._restored_images:
                if p and os.path.exists(p):
                    self._add_list_item(p)
                    existing.append(p)
            # 若有可用图片则恢复选中并更新预览
            if existing:
                sel = self._restored_selected if 0 <= self._restored_selected < len(existing) else 0
                self.image_list.setCurrentRow(sel)
                self.update_preview()
            # 更新最近目录
            if existing:
                self._last_dir = os.path.dirname(existing[0])

    def _setup_menu(self):
        bar = self.menuBar()
        file_menu = bar.addMenu('文件')
        act_add = QAction('添加图片/文件夹', self)
        act_add.triggered.connect(self.add_images)
        file_menu.addAction(act_add)
        act_export = QAction('批量导出(占位)', self)
        file_menu.addAction(act_export)
        act_exit = QAction('退出', self)
        act_exit.triggered.connect(self.close)
        file_menu.addAction(act_exit)

    def add_images(self):
        files, _ = QFileDialog.getOpenFileNames(self, '选择图片', self._last_dir or '', 'Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)')
        dir_ = QFileDialog.getExistingDirectory(self, '选择文件夹(可取消)', self._last_dir or '')
        paths = []
        if files:
            paths.extend(files)
        if dir_:
            paths.append(dir_)
        if not paths:
            return
        collected = collect_images(paths)
        for p in collected:
            self._add_list_item(p)
        if self.image_list.count() and not self.image_list.currentItem():
            self.image_list.setCurrentRow(0)
        if collected:
            self._last_dir = os.path.dirname(collected[0])

    def delete_selected_images(self):
        rows = sorted({idx.row() for idx in self.image_list.selectedIndexes()}, reverse=True)
        if not rows:
            return
        current_row = self.image_list.currentRow()
        for r in rows:
            item = self.image_list.takeItem(r)
            del item
        # 决定新的选中
        count = self.image_list.count()
        if count == 0:
            # 清空预览
            if hasattr(self.preview, 'label'):
                self.preview.label.setPixmap(QPixmap())
                self.preview.label.setText('预览')
            return
        # 如果删除了靠后的项，尽量保持相同索引
        new_row = min(current_row, count - 1)
        if new_row >= 0:
            self.image_list.setCurrentRow(new_row)
            self.update_preview()

    def _add_list_item(self, path: str):
        # 避免重复
        for i in range(self.image_list.count()):
            if self.image_list.item(i).data(Qt.UserRole) == path:
                return
        item = QListWidgetItem(os.path.basename(path))
        thumb = load_thumbnail(path)
        if thumb:
            mode = thumb.mode
            if mode not in ('RGB','RGBA'):
                thumb = thumb.convert('RGBA')
            bpl = thumb.width * (4 if thumb.mode == 'RGBA' else 3)
            fmt = QImage.Format_RGBA8888 if thumb.mode=='RGBA' else QImage.Format_RGB888
            qimg = QImage(thumb.tobytes(), thumb.width, thumb.height, bpl, fmt)
            item.setIcon(QPixmap.fromImage(qimg))
        item.setData(Qt.UserRole, path)
        self.image_list.addItem(item)

    def _on_current_changed(self, current, previous):
        if not current:
            return
        self.update_preview()

    def update_preview(self):
        item = self.image_list.currentItem()
        if not item:
            return
        path = item.data(Qt.UserRole)
        if not path or not os.path.exists(path):
            return
        # 读取并应用水印 (为预览按面板尺寸缩小，并按比例缩放文字/描边/阴影参数，提高可见性)
        from PIL import Image
        try:
            im = Image.open(path)
            # 目标显示区域尺寸
            target_w = max(1, self.preview.label.width())
            target_h = max(1, self.preview.label.height())
            if target_w == 0 or target_h == 0:
                return
            # 计算预览缩放比（保持比例）
            scale = min(target_w / im.width, target_h / im.height)
            # 仅在需要缩小时对配置做临时缩放（不改原模板）
            tpl_for_preview = self.template
            base_im = im
            if scale < 1.0:
                # 复制模板并缩放文字参数，使 stroke / shadow 在预览中更明显
                tpl_for_preview = copy.deepcopy(self.template)
                # 缩小原图
                new_size = (max(1, int(im.width * scale)), max(1, int(im.height * scale)))
                base_im = im.resize(new_size, Image.LANCZOS)
                if tpl_for_preview.type == 'text':
                    tcfg = tpl_for_preview.text_cfg
                    # 按比例缩放，使用上取整保证预览仍可见
                    tcfg.font_size = max(6, math.ceil(tcfg.font_size * scale))
                    if tcfg.stroke:
                        tcfg.stroke_width = max(2, math.ceil(tcfg.stroke_width * scale))
                    if tcfg.shadow:
                        offx, offy = tcfg.shadow_offset

                        def scale_signed(val: int, minimum: int = 2) -> int:
                            if val == 0:
                                return 0
                            sign = 1 if val > 0 else -1
                            return sign * max(minimum, math.ceil(abs(val) * scale))

                        tcfg.shadow_offset = (scale_signed(offx), scale_signed(offy))
                        if tcfg.shadow_blur > 0:
                            tcfg.shadow_blur = max(1, math.ceil(tcfg.shadow_blur * scale))
                # 位置偏移也按比例缩放（自定义/预设 offset 对齐），保持方向
                ox, oy = tpl_for_preview.placement.offset

                def scale_offset(val: int) -> int:
                    if val == 0:
                        return 0
                    sign = 1 if val > 0 else -1
                    return sign * max(1, math.ceil(abs(val) * scale))

                tpl_for_preview.placement.offset = (scale_offset(ox), scale_offset(oy))
            out = apply_watermark(base_im, tpl_for_preview)
            # 转 QPixmap
            if out.mode not in ('RGB','RGBA'):
                out = out.convert('RGBA')
            data = out.tobytes()
            bpl = out.width * (4 if out.mode=='RGBA' else 3)
            fmt = QImage.Format_RGBA8888 if out.mode=='RGBA' else QImage.Format_RGB888
            qimg = QImage(data, out.width, out.height, bpl, fmt)
            self.preview.set_pixmap(QPixmap.fromImage(qimg))
        except Exception as e:
            self.preview.label.setText(f'加载失败: {e}')

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_preview()

    def closeEvent(self, event):
        save_last_template(self.template)
        # 保存图片列表和当前选中
        images = [self.image_list.item(i).data(Qt.UserRole) for i in range(self.image_list.count())]
        selected_index = self.image_list.currentRow() if self.image_list.currentRow() >=0 else 0
        state = {
            'size': [self.width(), self.height()],
            'last_dir': getattr(self, '_last_dir', ''),
            'recent_images': images,
            'selected_index': selected_index
        }
        save_state(state)
        return super().closeEvent(event)

    def _on_preview_offset_changed(self, x: int, y: int):
        # 同步面板 spinbox（若存在）
        if hasattr(self.wm_panel, 'offset_x'):
            self.wm_panel.offset_x.blockSignals(True)
            self.wm_panel.offset_x.setValue(x)
            self.wm_panel.offset_x.blockSignals(False)
        if hasattr(self.wm_panel, 'offset_y'):
            self.wm_panel.offset_y.blockSignals(True)
            self.wm_panel.offset_y.setValue(y)
            self.wm_panel.offset_y.blockSignals(False)

    def start_export(self, out_dir: str):
        if not out_dir:
            QMessageBox.warning(self, '提示', '请先选择输出目录')
            return
        if self.image_list.count()==0:
            QMessageBox.information(self, '提示', '没有图片可导出')
            return
        first_path = self.image_list.item(0).data(Qt.UserRole)
        if os.path.dirname(first_path) == out_dir:
            QMessageBox.warning(self, '提示', '为防止覆盖，禁止输出到原图目录')
            return
        if not os.path.exists(out_dir):
            try:
                os.makedirs(out_dir, exist_ok=True)
            except Exception as e:
                QMessageBox.critical(self, '错误', f'无法创建目录: {e}')
                return
        paths = [self.image_list.item(i).data(Qt.UserRole) for i in range(self.image_list.count())]
        self._export_thread = ExportWorker(paths, self.template, out_dir)
        # 传递时 export_worker 内部仍按原图打开，这里不修改。

        from PySide6.QtWidgets import QProgressDialog
        self._progress = QProgressDialog('导出中...', '取消', 0, len(paths), self)
        self._progress.setWindowTitle('批量导出')
        self._progress.setAutoClose(False)
        self._progress.setAutoReset(False)

        def on_progress(cur, total):
            self._progress.setMaximum(total)
            self._progress.setValue(cur)
            self._progress.setLabelText(f'导出中 {cur}/{total}')
        def on_finish(count):
            self._progress.close()
            QMessageBox.information(self, '完成', f'成功导出 {count} 张图片')
        def on_failed(msg):
            print('导出失败:', msg)
        def on_cancel():
            self._progress.close()
            QMessageBox.information(self, '取消', '已取消导出')

        self._export_thread.progress.connect(on_progress)
        self._export_thread.finished_ok.connect(on_finish)
        self._export_thread.failed.connect(on_failed)
        self._export_thread.cancelled.connect(on_cancel)
        self._progress.canceled.connect(self._export_thread.cancel)
        self._export_thread.start()
