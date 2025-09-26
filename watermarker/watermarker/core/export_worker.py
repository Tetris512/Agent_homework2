from PySide6.QtCore import QThread, Signal
from PIL import Image
import os
from .watermark_apply import apply_watermark
import os

class ExportWorker(QThread):
    progress = Signal(int, int)  # current, total
    finished_ok = Signal(int)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, paths, template, out_dir):
        super().__init__()
        self.paths = paths
        self.template = template
        self.out_dir = out_dir
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        total = len(self.paths)
        count = 0
        debug = os.environ.get('WM_DEBUG_EFFECTS')
        for p in self.paths:
            if self._cancel:
                self.cancelled.emit()
                return
            try:
                im = Image.open(p)
                # 尺寸缩放
                mode = self.template.export.resize_mode
                val = self.template.export.resize_value
                if mode != 'none' and val:
                    if mode == 'width':
                        if im.width != val:
                            ratio = val / im.width
                            im = im.resize((val, int(im.height*ratio)), Image.LANCZOS)
                    elif mode == 'height':
                        if im.height != val:
                            ratio = val / im.height
                            im = im.resize((int(im.width*ratio), val), Image.LANCZOS)
                    elif mode == 'scale_percent':
                        ratio = val / 100.0
                        im = im.resize((max(1,int(im.width*ratio)), max(1,int(im.height*ratio))), Image.LANCZOS)
                out_img = apply_watermark(im, self.template)
                if debug and self.template.type == 'text':
                    tc = self.template.text_cfg
                    print(f"[WM_DEBUG][EXPORT] file={p} stroke={tc.stroke} stroke_w={tc.stroke_width} stroke_color={tc.stroke_color} shadow={tc.shadow} shadow_offset={tc.shadow_offset} shadow_blur={tc.shadow_blur} shadow_color={tc.shadow_color} opacity={tc.opacity} font_size={tc.font_size}")
                base, _ = os.path.splitext(os.path.basename(p))
                export_ext = '.jpg' if self.template.export.output_format=='jpeg' else '.png'
                mode = self.template.export.filename_mode
                if mode == 'original':
                    filename = base + export_ext
                elif mode == 'prefix':
                    filename = f"{self.template.export.custom_prefix}{base}{export_ext}"
                else:
                    filename = f"{base}{self.template.export.custom_suffix}{export_ext}"
                save_path = os.path.join(self.out_dir, filename)
                if self.template.export.output_format=='jpeg':
                    out_img.save(save_path, 'JPEG', quality=self.template.export.jpeg_quality)
                else:
                    out_img.save(save_path, 'PNG')
                count += 1
                self.progress.emit(count, total)
            except Exception as e:
                self.failed.emit(f'{p}: {e}')
        self.finished_ok.emit(count)
