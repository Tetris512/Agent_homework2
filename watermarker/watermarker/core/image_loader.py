import os
from typing import List
from PIL import Image

SUPPORTED_INPUTS = {'.jpg','.jpeg','.png','.bmp','.tif','.tiff'}

def collect_images(paths: List[str]) -> List[str]:
    result = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in files:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in SUPPORTED_INPUTS:
                        result.append(os.path.join(root, f))
        else:
            ext = os.path.splitext(p)[1].lower()
            if ext in SUPPORTED_INPUTS:
                result.append(p)
    return sorted(list(dict.fromkeys(result)))


def load_thumbnail(path: str, size=(160,160)):
    try:
        im = Image.open(path)
        im.thumbnail(size)
        return im
    except Exception:
        return None
