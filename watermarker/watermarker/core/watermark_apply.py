from PIL import Image, ImageDraw, ImageFont, ImageFilter
from watermarker.core.models import WatermarkTemplate, TextWatermarkConfig, ImageWatermarkConfig, WatermarkPlacement
from watermarker.core.font_finder import find_font_path
import math
import os
from typing import Tuple

# 简化：字体路径可后续通过系统字体获取

def apply_watermark(base: Image.Image, tpl: WatermarkTemplate) -> Image.Image:
    img = base.convert('RGBA')
    wm_layer = Image.new('RGBA', img.size, (0,0,0,0))

    if tpl.type == 'text':
        _draw_text(wm_layer, tpl.text_cfg, tpl.placement)
    else:
        _draw_image(wm_layer, tpl.image_cfg, tpl.placement)

    result = Image.alpha_composite(img, wm_layer)
    if tpl.export.output_format == 'jpeg':
        return result.convert('RGB')
    return result

def _calc_position(w: int, h: int, box_w: int, box_h: int, placement: WatermarkPlacement) -> Tuple[int,int]:
    preset = placement.preset
    margin_x, margin_y = placement.offset
    mapping = {
        'top_left': (0+margin_x, 0+margin_y),
        'top_center': ((w - box_w)//2+margin_x, 0+margin_y),
        'top_right': (w - box_w - margin_x, 0+margin_y),
        'center_left': (0+margin_x, (h - box_h)//2+margin_y),
        'center': ((w - box_w)//2+margin_x, (h - box_h)//2+margin_y),
        'center_right': (w - box_w - margin_x, (h - box_h)//2+margin_y),
        'bottom_left': (0+margin_x, h - box_h - margin_y),
        'bottom_center': ((w - box_w)//2+margin_x, h - box_h - margin_y),
        'bottom_right': (w - box_w - margin_x, h - box_h - margin_y),
        'custom': (margin_x, margin_y)
    }
    return mapping.get(preset, mapping['bottom_right'])


def _draw_text(layer: Image.Image, cfg: TextWatermarkConfig, placement: WatermarkPlacement):
    base_draw = ImageDraw.Draw(layer)
    # 1. 尝试获取风格匹配字体
    font_path_variant = None
    chosen_font_path = None
    try:
        if cfg.font_family:
            font_path_variant = find_font_path(cfg.font_family, bold=cfg.bold, italic=cfg.italic)
        if font_path_variant:
            chosen_font_path = font_path_variant
            font = ImageFont.truetype(font_path_variant, cfg.font_size)
        else:
            # 回退普通字体
            fallback = find_font_path(cfg.font_family, bold=False, italic=False) if cfg.font_family else None
            if fallback:
                chosen_font_path = fallback
                font = ImageFont.truetype(fallback, cfg.font_size)
            else:
                chosen_font_path = 'arial.ttf (builtin fallback)'
                font = ImageFont.truetype('arial.ttf', cfg.font_size)
    except Exception:
        chosen_font_path = 'load_default()'
        font = ImageFont.load_default()

    simulate_bold = cfg.bold and (not font_path_variant)
    simulate_italic = cfg.italic and (not font_path_variant)

    # 2. 多行拆分
    lines = (cfg.text or '').split('\n')
    stroke_w = cfg.stroke_width if cfg.stroke else 0
    line_metrics = []
    max_w = 0; total_h = 0
    for line in lines:
        if line == '':
            w = 0; h = cfg.font_size
        else:
            bbox = base_draw.textbbox((0,0), line, font=font, stroke_width=stroke_w)
            w = bbox[2]-bbox[0]; h = bbox[3]-bbox[1]
        line_metrics.append((line, w, h)); max_w = max(max_w, w); total_h += h
    line_spacing = int(cfg.font_size * 0.15)
    total_h += line_spacing * (len(lines)-1 if len(lines)>1 else 0)

    padding = 24
    tw, th = max_w, total_h 
    text_layer = Image.new('RGBA', (tw+padding, th+padding), (0,0,0,0))
    text_draw = ImageDraw.Draw(text_layer)
    x0 = padding//2; y0 = padding//2
    base_alpha = int(max(0.0, min(1.0, cfg.opacity)) * 255)
    fill_color = (*cfg.color, base_alpha)
    stroke_alpha = 255 if cfg.stroke else base_alpha
    shadow_alpha = max(base_alpha, 160) if cfg.shadow else base_alpha
    stroke_rgba = (*cfg.stroke_color, stroke_alpha)
    shadow_rgba = (*cfg.shadow_color, shadow_alpha)

    debug = os.environ.get('WM_DEBUG_EFFECTS')
    if debug:
        print('[WM_DEBUG] font_path=', chosen_font_path, 'simulate_bold=', simulate_bold, 'simulate_italic=', simulate_italic,
              'stroke=', cfg.stroke, 'stroke_w=', stroke_w, 'stroke_rgba=', stroke_rgba,
              'shadow=', cfg.shadow, 'shadow_offset=', cfg.shadow_offset, 'shadow_blur=', cfg.shadow_blur,
              'shadow_rgba=', shadow_rgba, 'font_size=', cfg.font_size, 'opacity=', cfg.opacity)

    # ---- 构建用于手工描边的偏移表（替代 Pillow 内置 stroke 以提升可见性，并兼容 load_default() 字体） ----
    manual_stroke_offsets = []
    if cfg.stroke and stroke_w > 0:
        r = stroke_w
        r2 = r * r
        # 粗略圆形范围，外圈优先（保证厚度）
        for dx in range(-r, r+1):
            for dy in range(-r, r+1):
                if dx*dx + dy*dy <= r2:
                    manual_stroke_offsets.append((dx, dy))
        # 去重（理论上不会重复）
        # 不使用内置 stroke: 后续绘制 fill 时不再传 stroke_width/stroke_fill

    # 3. 单独阴影层（只含阴影，避免模糊影响主体）
    if cfg.shadow:
        shadow_layer = Image.new('RGBA', text_layer.size, (0,0,0,0))
        shadow_draw = ImageDraw.Draw(shadow_layer)
        cy = y0
        for line, lw, lh in line_metrics:
            sx = x0 + cfg.shadow_offset[0]
            sy = cy + cfg.shadow_offset[1]
            if cfg.stroke and manual_stroke_offsets:
                # 阴影层描边（与之前语义保持：若勾选 stroke 则阴影一起加粗）
                for ox, oy in manual_stroke_offsets:
                    shadow_draw.text((sx+ox, sy+oy), line, font=font, fill=shadow_rgba)
            shadow_draw.text((sx, sy), line, font=font, fill=shadow_rgba)
            cy += lh + line_spacing
        if cfg.shadow_blur > 0:
            shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=cfg.shadow_blur))
        text_layer = Image.alpha_composite(text_layer, shadow_layer)

    # 4. 主体文字（含模拟粗体）
    def draw_line(line, xp, yp):
        if cfg.stroke and manual_stroke_offsets:
            for ox, oy in manual_stroke_offsets:
                text_draw.text((xp+ox, yp+oy), line, font=font, fill=stroke_rgba)
        text_draw.text((xp, yp), line, font=font, fill=fill_color)

    cy = y0
    for line, lw, lh in line_metrics:
        if simulate_bold:
            # 多偏移叠加模拟粗体
            offsets = [(0,0),(1,0),(0,1),(1,1),(-1,0),(0,-1)]
            for ox, oy in offsets:
                draw_line(line, x0+ox, cy+oy)
        else:
            draw_line(line, x0, cy)
        cy += lh + line_spacing

    # 5. 斜体模拟：仿射 shearing (仅在需要模拟时)
    if simulate_italic:
        shear = 0.25
        w0, h0 = text_layer.size
        shift = int(h0 * shear)
        sheared = Image.new('RGBA', (w0+shift, h0), (0,0,0,0))
        sheared.paste(text_layer, (shift,0))
        sheared = sheared.transform((w0+shift, h0), Image.AFFINE, (1, shear, 0, 0, 1, 0), resample=Image.BICUBIC)
        text_layer = sheared

    # 6. 旋转
    if placement.rotation:
        text_layer = text_layer.rotate(placement.rotation, expand=True, resample=Image.BICUBIC)

    x, y = _calc_position(layer.width, layer.height, text_layer.width, text_layer.height, placement)
    layer.alpha_composite(text_layer, (x, y))


def _draw_image(layer: Image.Image, cfg: ImageWatermarkConfig, placement: WatermarkPlacement):
    if not cfg.path or not os.path.exists(cfg.path):
        return
    wm = Image.open(cfg.path).convert('RGBA')
    if cfg.scale != 1.0:
        new_size = (max(1,int(wm.width*cfg.scale)), max(1,int(wm.height*cfg.scale)))
        wm = wm.resize(new_size, Image.LANCZOS)
    if placement.rotation:
        wm = wm.rotate(placement.rotation, expand=True, resample=Image.BICUBIC)
    if cfg.opacity < 1.0:
        alpha = wm.split()[3]
        alpha = alpha.point(lambda p: int(p*cfg.opacity))
        wm.putalpha(alpha)
    x,y = _calc_position(layer.width, layer.height, wm.width, wm.height, placement)
    layer.alpha_composite(wm, (x,y))
