from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QSpinBox, QSlider, QColorDialog, QPushButton,
    QComboBox, QFileDialog, QHBoxLayout, QFontComboBox, QInputDialog,
    QGroupBox, QTextEdit
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from ..core.font_finder import find_font_path
from ..core.models import WatermarkTemplate
from ..core.config_manager import list_templates, save_template, load_template


class WatermarkPanel(QWidget):
    """水印配置面板（文本/图片 + 样式 + 模板管理）"""

    def __init__(self, template: WatermarkTemplate):
        super().__init__()
        self.template = template

        layout = QVBoxLayout(self)

        # 类型选择
        type_row = QHBoxLayout()
        type_row.addWidget(QLabel('类型'))
        self.type_box = QComboBox(); self.type_box.addItems(['text', 'image']); self.type_box.setCurrentText(self.template.type)
        self.type_box.currentTextChanged.connect(self._on_type_changed)
        type_row.addWidget(self.type_box)
        layout.addLayout(type_row)

        # 文本内容（支持多行）
        layout.addWidget(QLabel('文本内容(支持换行)'))
        self.text_edit = QTextEdit(); self.text_edit.setPlainText(self.template.text_cfg.text)
        self.text_edit.textChanged.connect(self._on_text_changed)
        self.text_edit.setPlaceholderText('输入水印文本，可多行...')
        layout.addWidget(self.text_edit)

        # 样式组
        self.style_group = QGroupBox('文本样式')  # 去掉可勾选，避免误操作导致内部全部灰化
        style_layout = QVBoxLayout()

        # 字号
        row = QHBoxLayout(); row.addWidget(QLabel('字号'))
        self.size_box = QSpinBox(); self.size_box.setRange(8, 300); self.size_box.setValue(self.template.text_cfg.font_size)
        self.size_box.valueChanged.connect(self._on_font_size); row.addWidget(self.size_box); style_layout.addLayout(row)

        # 字体
        row = QHBoxLayout(); row.addWidget(QLabel('字体'))
        self.font_box = QFontComboBox(); self.font_box.currentFontChanged.connect(self._on_font_changed)
        # 过滤会在 Windows 下触发 DirectWrite CreateFontFaceFromHDC() 错误的旧式位图字体
        self._remove_problem_legacy_fonts()
        if self.template.text_cfg.font_family:
            self.font_box.setCurrentFont(QFont(self.template.text_cfg.font_family))
        row.addWidget(self.font_box); style_layout.addLayout(row)

        # 粗体 / 斜体
        row = QHBoxLayout()
        # （已移除粗体/斜体复选框，如需恢复可在此添加）
        style_layout.addLayout(row)

        # 透明度
        row = QHBoxLayout(); row.addWidget(QLabel('透明度'))
        self.opacity_slider = QSlider(Qt.Horizontal); self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(int((self.template.text_cfg.opacity if self.template.type == 'text' else self.template.image_cfg.opacity) * 100))
        self.opacity_slider.valueChanged.connect(self._on_opacity); row.addWidget(self.opacity_slider); style_layout.addLayout(row)

        # 文字颜色
        row = QHBoxLayout(); self.color_btn = QPushButton('文字颜色'); self.color_btn.clicked.connect(self._choose_color); row.addWidget(self.color_btn)
        self.color_preview = QLabel(); self.color_preview.setFixedSize(20, 20); self._set_preview(self.color_preview, self.template.text_cfg.color)
        self.color_preview.setCursor(Qt.PointingHandCursor)
        self.color_preview.mousePressEvent = lambda e: self._choose_color()
        row.addWidget(self.color_preview)
        style_layout.addLayout(row)

        # 已移除描边设置（统一不使用描边）
        self.template.text_cfg.stroke = False

        # 已移除阴影设置（统一不使用阴影）
        self.template.text_cfg.shadow = False

        self.style_group.setLayout(style_layout)
        layout.addWidget(self.style_group)

        # 位置预设
        layout.addWidget(QLabel('位置预设'))
        self.pos_box = QComboBox(); presets = ['top_left','top_center','top_right','center_left','center','center_right','bottom_left','bottom_center','bottom_right']
        for p in presets: self.pos_box.addItem(p)
        if self.template.placement.preset in presets:
            self.pos_box.setCurrentText(self.template.placement.preset)
        self.pos_box.currentTextChanged.connect(self._on_preset_changed)
        layout.addWidget(self.pos_box)

        # 全局偏移（针对 watermark 整体，不是阴影）
        offset_row = QHBoxLayout(); offset_row.addWidget(QLabel('全局偏移X'))
        self.offset_x = QSpinBox(); self.offset_x.setRange(-2000,2000); self.offset_x.setValue(self.template.placement.offset[0]); self.offset_x.valueChanged.connect(self._on_global_offset_changed); offset_row.addWidget(self.offset_x)
        offset_row.addWidget(QLabel('Y'))
        self.offset_y = QSpinBox(); self.offset_y.setRange(-2000,2000); self.offset_y.setValue(self.template.placement.offset[1]); self.offset_y.valueChanged.connect(self._on_global_offset_changed); offset_row.addWidget(self.offset_y)
        layout.addLayout(offset_row)

        # 图片水印控件
        self.img_select_btn = QPushButton('选择图片水印(PNG)'); self.img_select_btn.clicked.connect(self._choose_image); layout.addWidget(self.img_select_btn)
        self.scale_slider = QSlider(Qt.Horizontal); self.scale_slider.setRange(10, 300); self.scale_slider.setValue(int(self.template.image_cfg.scale * 100)); self.scale_slider.valueChanged.connect(self._on_scale)
        layout.addWidget(QLabel('图片缩放(%)')); layout.addWidget(self.scale_slider)
        # （已移除粗体斜体复选框，保持原始字体样式；如需恢复可重新添加）

        # 模板管理
        layout.addWidget(QLabel('模板'))
        tmpl_row = QHBoxLayout(); self.tmpl_box = QComboBox(); self._reload_templates(); tmpl_row.addWidget(self.tmpl_box)
        btn = QPushButton('加载'); btn.clicked.connect(self._load_template); tmpl_row.addWidget(btn)
        btn = QPushButton('保存当前'); btn.clicked.connect(self._save_template); tmpl_row.addWidget(btn)
        btn = QPushButton('删除'); btn.clicked.connect(self._del_template); tmpl_row.addWidget(btn)
        layout.addLayout(tmpl_row)

        # 调试信息（当前字体文件）
        self.debug_label = QLabel('')
        self.debug_label.setStyleSheet('color:#666; font-size:11px;')
        layout.addWidget(self.debug_label)

        layout.addStretch(1)
        self._sync_visibility()
        self._update_debug_info()

    # ----------------- 辅助 -----------------
    def _main_window(self):
        return self.window()

    def _set_preview(self, label: QLabel, color_tuple):
        r, g, b = color_tuple
        label.setStyleSheet(f'background: rgb({r},{g},{b}); border:1px solid #444;')

    def _remove_problem_legacy_fonts(self):
        """过滤在 Windows 下容易触发 DirectWrite 错误的旧式位图字体。"""
        problematic = {"MS Sans Serif", "MS Serif", "Small Fonts", "System", "Terminal"}
        all_fonts = [self.font_box.itemText(i) for i in range(self.font_box.count())]
        filtered = [f for f in all_fonts if f not in problematic]
        if len(filtered) != len(all_fonts):
            cur = self.template.text_cfg.font_family or ''
            self.font_box.blockSignals(True)
            self.font_box.clear(); self.font_box.addItems(filtered)
            self.font_box.blockSignals(False)
            if cur not in filtered and filtered:
                self.template.text_cfg.font_family = filtered[0]
                self.font_box.setCurrentIndex(0)
                self._update_debug_info()

    # ----------------- UI 状态同步 -----------------
    def _sync_visibility(self):
        is_text = self.template.type == 'text'
        self.text_edit.setEnabled(is_text)
        self.style_group.setEnabled(is_text)
        self.img_select_btn.setVisible(not is_text)
        self.scale_slider.setVisible(not is_text)
        # 调整透明度显示值
        val = int((self.template.text_cfg.opacity if is_text else self.template.image_cfg.opacity) * 100)
        self.opacity_slider.blockSignals(True)
        self.opacity_slider.setValue(val)
        self.opacity_slider.blockSignals(False)

    # ----------------- 事件处理 -----------------
    def _on_type_changed(self, v):
        self.template.type = v
        self._sync_visibility()
        mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()

    def _on_text_changed(self):  # QTextEdit 信号不带参数
        self.template.text_cfg.text = self.text_edit.toPlainText()
        mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()

    def _on_font_size(self, v):
        self.template.text_cfg.font_size = v
        mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()

    def _on_font_changed(self, qfont):
        self.template.text_cfg.font_family = qfont.family()
        mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()
        self._update_debug_info()

    def _on_opacity(self, v):
        if self.template.type == 'text':
            self.template.text_cfg.opacity = v / 100.0
        else:
            self.template.image_cfg.opacity = v / 100.0
        mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()

    def _choose_color(self):
        dlg = QColorDialog(self)
        if dlg.exec():
            c = dlg.currentColor()
            self.template.text_cfg.color = (c.red(), c.green(), c.blue())
            self._set_preview(self.color_preview, self.template.text_cfg.color)
            mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()

    # 已移除描边与阴影相关交互方法

    def _on_preset_changed(self, name):
        self.template.placement.preset = name
        mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()

    def _on_global_offset_changed(self, _):
        self.template.placement.offset = (self.offset_x.value(), self.offset_y.value())
        mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()

    def _update_debug_info(self):
        fam = self.template.text_cfg.font_family
        if fam:
            path = find_font_path(fam, bold=False, italic=False)
        else:
            path = None
        if path:
            short = path
            if len(short) > 55:
                short = '...'+short[-52:]
            if hasattr(self, 'debug_label') and self.debug_label:
                self.debug_label.setText(f'字体: {fam} -> {short}')
        else:
            if hasattr(self, 'debug_label') and self.debug_label:
                self.debug_label.setText(f'字体: {fam} (未找到匹配文件, 将使用默认)')

    def _choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, '选择图片水印', '', 'Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)')
        if path:
            self.template.image_cfg.path = path
            mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()

    def _on_scale(self, v):
        self.template.image_cfg.scale = v / 100.0
        mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()

    def _on_rotate(self, v):
        self.template.placement.rotation = float(v)
        mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview()

    # ----------------- 模板管理 -----------------
    def _load_template(self):
        name = self.tmpl_box.currentText()
        if not name:
            return
        try:
            tmpl = load_template(name)
        except Exception:
            return
        # 由于已移除描边/阴影功能，不再修改 stroke/shadow 标志
        tmpl.text_cfg.stroke = False
        tmpl.text_cfg.shadow = False
        self.template.type = tmpl.type
        self.template.text_cfg = tmpl.text_cfg
        self.template.image_cfg = tmpl.image_cfg
        self.template.placement = tmpl.placement
        # 同步 UI
        self.type_box.blockSignals(True); self.type_box.setCurrentText(self.template.type); self.type_box.blockSignals(False)
        self.text_edit.blockSignals(True); self.text_edit.setPlainText(self.template.text_cfg.text); self.text_edit.blockSignals(False)
        # 字号
        self.size_box.blockSignals(True); self.size_box.setValue(self.template.text_cfg.font_size); self.size_box.blockSignals(False)
        # 字体（若存在则尝试设置）
        if self.template.text_cfg.font_family:
            idx = self.font_box.findText(self.template.text_cfg.font_family)
            if idx >= 0:
                self.font_box.blockSignals(True); self.font_box.setCurrentIndex(idx); self.font_box.blockSignals(False)
        # 颜色相关
        self._set_preview(self.color_preview, self.template.text_cfg.color)
        # 已移除描边/阴影控件，相关 UI 同步逻辑删除
        # 透明度
        self.opacity_slider.blockSignals(True)
        val = int((self.template.text_cfg.opacity if self.template.type == 'text' else self.template.image_cfg.opacity) * 100)
        self.opacity_slider.setValue(val)
        self.opacity_slider.blockSignals(False)
        # 旋转
        # 如果之后恢复旋转 slider，这里同步它
        if hasattr(self, 'rotate_slider'):
            self.rotate_slider.blockSignals(True); self.rotate_slider.setValue(int(self.template.placement.rotation)); self.rotate_slider.blockSignals(False)
        # 位置预设
        if self.template.placement.preset:
            idx = self.pos_box.findText(self.template.placement.preset)
            if idx >= 0:
                self.pos_box.blockSignals(True); self.pos_box.setCurrentIndex(idx); self.pos_box.blockSignals(False)
        self._sync_visibility()
        mw = self._main_window(); hasattr(mw, 'update_preview') and mw.update_preview(); self._update_debug_info()

    # ----------------- 模板管理 -----------------
    def _reload_templates(self):
        self.tmpl_box.clear()
        for name in list_templates():
            self.tmpl_box.addItem(name)

    def _save_template(self):
        import os, re
        if self.template.type == 'image' and self.template.image_cfg.path:
            default_name = os.path.splitext(os.path.basename(self.template.image_cfg.path))[0]
        else:
            txt = self.template.text_cfg.text.strip().splitlines()[0] if self.template.text_cfg.text.strip() else 'template'
            default_name = txt[:40]
        default_name = re.sub(r'[^0-9A-Za-z_\-]+', '_', default_name)
        name, ok = QInputDialog.getText(self, '保存模板', '模板名称:', text=default_name)
        if not ok:
            return
        name = re.sub(r'[^0-9A-Za-z_\-]+', '_', name.strip()) or 'template'
        existing = set(list_templates())
        if name in existing:
            base = name; suffix = 1
            while f"{base}_{suffix}" in existing: suffix += 1
            name = f"{base}_{suffix}"
        save_template(name, self.template)
        self._reload_templates(); idx = self.tmpl_box.findText(name)
        if idx >= 0: self.tmpl_box.setCurrentIndex(idx)

    def _del_template(self):
        name = self.tmpl_box.currentText()
        if not name:
            return
        import os
        from ..core.config_manager import TEMPLATES_DIR
        path = os.path.join(TEMPLATES_DIR, f'{name}.json')
        if os.path.exists(path):
            try: os.remove(path)
            except Exception: pass
        self._reload_templates()
