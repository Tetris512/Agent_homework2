import json
import os
from .models import WatermarkTemplate, TextWatermarkConfig, ImageWatermarkConfig, WatermarkPlacement, ExportConfig
from dataclasses import asdict
from typing import List, Dict, Any

CONFIG_DIR = os.path.join(os.path.expanduser('~'), '.watermarker')
TEMPLATES_DIR = os.path.join(CONFIG_DIR, 'templates')
LAST_TEMPLATE_FILE = os.path.join(CONFIG_DIR, 'last_template.json')
STATE_FILE = os.path.join(CONFIG_DIR, 'state.json')  # 保存窗口尺寸、最后目录等

os.makedirs(TEMPLATES_DIR, exist_ok=True)

def save_template(name: str, tpl: WatermarkTemplate):
    path = os.path.join(TEMPLATES_DIR, f'{name}.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(asdict(tpl), f, ensure_ascii=False, indent=2)


def list_templates() -> List[str]:
    return [os.path.splitext(f)[0] for f in os.listdir(TEMPLATES_DIR) if f.endswith('.json')]


def load_template(name: str) -> WatermarkTemplate:
    path = os.path.join(TEMPLATES_DIR, f'{name}.json')
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return dict_to_template(data)


def dict_to_template(data: dict) -> WatermarkTemplate:
    # 向后兼容：旧模板可能缺失新增字段（stroke_color 等）
    raw_text = data.get('text_cfg', {}) or {}
    text_defaults = TextWatermarkConfig()  # 基准默认
    # 逐字段填充缺失
    filled = {
        'text': raw_text.get('text', text_defaults.text),
        'font_family': raw_text.get('font_family', text_defaults.font_family),
        'font_size': raw_text.get('font_size', text_defaults.font_size),
        'bold': raw_text.get('bold', text_defaults.bold),
        'italic': raw_text.get('italic', text_defaults.italic),
        'color': tuple(raw_text.get('color', text_defaults.color)),
        'opacity': raw_text.get('opacity', text_defaults.opacity),
        'stroke': raw_text.get('stroke', text_defaults.stroke),
        'stroke_color': tuple(raw_text.get('stroke_color', text_defaults.stroke_color)),
        'stroke_width': raw_text.get('stroke_width', text_defaults.stroke_width),
        'shadow': raw_text.get('shadow', text_defaults.shadow),
        'shadow_offset': tuple(raw_text.get('shadow_offset', text_defaults.shadow_offset)),
        'shadow_color': tuple(raw_text.get('shadow_color', text_defaults.shadow_color)),
        'shadow_blur': raw_text.get('shadow_blur', text_defaults.shadow_blur),
    }
    # 规范化布尔/元组（防止外部手动编辑或历史版本字符串化）
    def norm_bool(v, default):
        if isinstance(v, bool):
            return v
        if isinstance(v, str):
            return v.lower() in ('1','true','yes','on')
        return default
    def norm_tuple3(v, default):
        try:
            if isinstance(v, (list, tuple)) and len(v)==3:
                return (int(v[0]), int(v[1]), int(v[2]))
        except Exception:
            pass
        return default
    def norm_tuple2(v, default):
        try:
            if isinstance(v, (list, tuple)) and len(v)==2:
                return (int(v[0]), int(v[1]))
        except Exception:
            pass
        return default

    filled['stroke'] = norm_bool(filled.get('stroke'), text_defaults.stroke)
    filled['shadow'] = norm_bool(filled.get('shadow'), text_defaults.shadow)
    filled['color'] = norm_tuple3(filled.get('color'), text_defaults.color)
    filled['stroke_color'] = norm_tuple3(filled.get('stroke_color'), text_defaults.stroke_color)
    filled['shadow_color'] = norm_tuple3(filled.get('shadow_color'), text_defaults.shadow_color)
    filled['shadow_offset'] = norm_tuple2(filled.get('shadow_offset'), text_defaults.shadow_offset)

    tpl = WatermarkTemplate(
        type=data.get('type','text'),
        text_cfg=TextWatermarkConfig(**filled),
        image_cfg=ImageWatermarkConfig(**data.get('image_cfg',{})),
        placement=WatermarkPlacement(**data.get('placement',{})),
        export=ExportConfig(**data.get('export',{}))
    )
    if os.environ.get('WM_DEBUG_TEMPLATE'):
        try:
            import json
            print('[WM_DEBUG_TEMPLATE] loaded template:', json.dumps({
                'type': tpl.type,
                'stroke': tpl.text_cfg.stroke,
                'stroke_width': tpl.text_cfg.stroke_width,
                'stroke_color': tpl.text_cfg.stroke_color,
                'shadow': tpl.text_cfg.shadow,
                'shadow_offset': tpl.text_cfg.shadow_offset,
                'shadow_blur': tpl.text_cfg.shadow_blur,
                'shadow_color': tpl.text_cfg.shadow_color,
            }, ensure_ascii=False))
        except Exception:
            pass
    return tpl


def save_last_template(tpl: WatermarkTemplate):
    with open(LAST_TEMPLATE_FILE,'w',encoding='utf-8') as f:
        json.dump(asdict(tpl), f, ensure_ascii=False, indent=2)


def load_last_template() -> WatermarkTemplate:
    if os.path.exists(LAST_TEMPLATE_FILE):
        with open(LAST_TEMPLATE_FILE,'r',encoding='utf-8') as f:
            data = json.load(f)
        return dict_to_template(data)
    return WatermarkTemplate()


# ---------------- 应用状态 -----------------
def save_state(state: Dict[str, Any]):
    try:
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_state() -> Dict[str, Any]:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}
