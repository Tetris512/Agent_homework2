from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout, QComboBox, QLineEdit, QSpinBox, QPushButton, QFileDialog, QHBoxLayout
from ..core.models import WatermarkTemplate

class ExportPanel(QWidget):
    def __init__(self, template: WatermarkTemplate):
        super().__init__()
        self.template = template
        layout = QVBoxLayout(self)

        fmt_box = QComboBox()
        fmt_box.addItems(['png','jpeg'])
        fmt_box.setCurrentText(self.template.export.output_format)
        fmt_box.currentTextChanged.connect(self._on_fmt)
        layout.addWidget(QLabel('输出格式'))
        layout.addWidget(fmt_box)

        q = QSpinBox()
        q.setRange(10,100)
        q.setValue(self.template.export.jpeg_quality)
        q.valueChanged.connect(self._on_quality)
        layout.addWidget(QLabel('JPEG质量'))
        layout.addWidget(q)

        # 输出目录
        dir_row = QHBoxLayout()
        self.dir_edit = QLineEdit()
        btn_dir = QPushButton('选择目录')
        btn_dir.clicked.connect(self._choose_dir)
        dir_row.addWidget(self.dir_edit)
        dir_row.addWidget(btn_dir)
        layout.addWidget(QLabel('输出目录'))
        layout.addLayout(dir_row)

        # 命名策略
        name_box = QComboBox()
        name_box.addItems(['original','prefix','suffix'])
        name_box.setCurrentText(self.template.export.filename_mode)
        name_box.currentTextChanged.connect(self._on_name_mode)
        layout.addWidget(QLabel('命名模式'))
        layout.addWidget(name_box)

        self.prefix_edit = QLineEdit(self.template.export.custom_prefix)
        self.prefix_edit.setPlaceholderText('前缀')
        self.prefix_edit.textChanged.connect(lambda t: setattr(self.template.export, 'custom_prefix', t))
        self.suffix_edit = QLineEdit(self.template.export.custom_suffix)
        self.suffix_edit.setPlaceholderText('后缀')
        self.suffix_edit.textChanged.connect(lambda t: setattr(self.template.export, 'custom_suffix', t))
        layout.addWidget(self.prefix_edit)
        layout.addWidget(self.suffix_edit)

        # 尺寸缩放
        self.resize_mode = QComboBox()
        self.resize_mode.addItems(['none','width','height','scale_percent'])
        self.resize_mode.setCurrentText(self.template.export.resize_mode)
        self.resize_mode.currentTextChanged.connect(self._on_resize_mode)
        layout.addWidget(QLabel('尺寸调整模式'))
        layout.addWidget(self.resize_mode)

        self.resize_value = QSpinBox()
        self.resize_value.setRange(1,10000)
        self.resize_value.setValue(self.template.export.resize_value or 100)
        self.resize_value.valueChanged.connect(self._on_resize_value)
        layout.addWidget(QLabel('尺寸值(像素或百分比)'))
        layout.addWidget(self.resize_value)

        self.export_btn = QPushButton('批量导出')
        self.export_btn.clicked.connect(self._do_export)
        layout.addWidget(self.export_btn)

        layout.addStretch(1)
        self._sync_name_fields()

    def _on_fmt(self, t):
        self.template.export.output_format = t

    def _on_quality(self, v):
        self.template.export.jpeg_quality = v

    def _choose_dir(self):
        d = QFileDialog.getExistingDirectory(self, '选择输出目录')
        if d:
            self.dir_edit.setText(d)

    def _on_name_mode(self, m):
        self.template.export.filename_mode = m
        self._sync_name_fields()

    def _sync_name_fields(self):
        mode = self.template.export.filename_mode
        self.prefix_edit.setVisible(mode=='prefix')
        self.suffix_edit.setVisible(mode=='suffix')

    def _on_resize_mode(self, m):
        self.template.export.resize_mode = m

    def _on_resize_value(self, v):
        self.template.export.resize_value = v

    def _do_export(self):
        mw = self.window()
        if hasattr(mw, 'start_export'):
            mw.start_export(self.dir_edit.text())
        else:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, '错误', '未找到主窗口导出功能')
