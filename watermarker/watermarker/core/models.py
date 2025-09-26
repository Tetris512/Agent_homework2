from dataclasses import dataclass, asdict, field
from typing import Optional, Tuple, Literal

PositionPreset = Literal['top_left','top_center','top_right','center_left','center','center_right','bottom_left','bottom_center','bottom_right','custom']
WatermarkType = Literal['text','image']

@dataclass
class TextWatermarkConfig:
    text: str = 'Sample Watermark'
    font_family: str = 'Arial'
    font_size: int = 32
    bold: bool = False
    italic: bool = False
    color: Tuple[int,int,int] = (255,255,255)
    opacity: float = 0.5  # 0-1
    stroke: bool = False
    stroke_color: Tuple[int,int,int] = (0,0,0)
    stroke_width: int = 2
    shadow: bool = False
    shadow_offset: Tuple[int,int] = (2,2)
    shadow_color: Tuple[int,int,int] = (0,0,0)
    shadow_blur: int = 0  # 0=无模糊, >0 高斯模糊半径

@dataclass
class ImageWatermarkConfig:
    path: Optional[str] = None
    scale: float = 1.0  # 相对原始水印图片
    opacity: float = 0.5
    rotation: float = 0.0  # degrees

@dataclass
class WatermarkPlacement:
    preset: PositionPreset = 'bottom_right'
    offset: Tuple[int,int] = (20,20)  # 自定义或在九宫格基础上的偏移
    rotation: float = 0.0

@dataclass
class ExportConfig:
    output_format: Literal['jpeg','png'] = 'png'
    jpeg_quality: int = 90
    filename_mode: Literal['original','prefix','suffix'] = 'suffix'
    custom_prefix: str = 'wm_'
    custom_suffix: str = '_watermarked'
    resize_mode: Literal['none','width','height','scale_percent'] = 'none'
    resize_value: int = 0  # width px / height px / percent

@dataclass
class WatermarkTemplate:
    type: WatermarkType = 'text'
    text_cfg: TextWatermarkConfig = field(default_factory=TextWatermarkConfig)
    image_cfg: ImageWatermarkConfig = field(default_factory=ImageWatermarkConfig)
    placement: WatermarkPlacement = field(default_factory=WatermarkPlacement)
    export: ExportConfig = field(default_factory=ExportConfig)

    def to_dict(self):
        return asdict(self)
