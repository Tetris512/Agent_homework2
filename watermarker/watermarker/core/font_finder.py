"""Simple font finder utility.

Scans platform font directories and returns a matching font file path
for a given family name, or None. Minimal, best-effort implementation.
"""
from __future__ import annotations

import os
import sys
from functools import lru_cache
from typing import Optional, Iterable

VALID_EXT = {".ttf", ".otf", ".ttc"}

def _platform_font_dirs() -> list[str]:
    if sys.platform.startswith("win"):
        return [os.path.join(os.environ.get("WINDIR", r"C:\\Windows"), "Fonts")]
    if sys.platform == "darwin":
        return [
            "/System/Library/Fonts",
            "/Library/Fonts",
            os.path.expanduser("~/Library/Fonts"),
        ]
    return [
        "/usr/share/fonts",
        "/usr/local/share/fonts",
        os.path.expanduser("~/.local/share/fonts"),
        os.path.expanduser("~/.fonts"),
    ]

FONT_DIRS = _platform_font_dirs()

ALIASES = {
    "微软雅黑": ["msyh", "msyhl", "msyhbd"],
    "microsoftyahei": ["msyh", "msyhl", "msyhbd"],
    "黑体": ["simhei"],
    "宋体": ["simsun"],
    "仿宋": ["simfang", "simsun"],
    "楷体": ["simkai"],
    "隶书": ["simli"],
    "幼圆": ["youyuan"],
    "timesnewroman": ["times", "timesnewroman"],
    "couriernew": ["cour", "courier", "couriernew"],
}

def _norm(s: str) -> str:
    return s.lower().replace(" ", "")

@lru_cache(maxsize=1)
def _all_fonts() -> list[str]:
    collected: list[str] = []
    for d in FONT_DIRS:
        if not os.path.isdir(d):
            continue
        for root, _dirs, files in os.walk(d):
            for fn in files:
                ext = os.path.splitext(fn)[1].lower()
                if ext in VALID_EXT:
                    collected.append(os.path.join(root, fn))
    return collected

def _iter_fonts():
    for p in _all_fonts():
        base = _norm(os.path.splitext(os.path.basename(p))[0])
        yield p, base

def find_font_path(family: str, bold: bool=False, italic: bool=False) -> Optional[str]:  # noqa: ARG001
    if not family:
        return None
    fam_norm = _norm(family)
    prefixes = ALIASES.get(fam_norm, [fam_norm])
    # 1. prefix
    for path, base in _iter_fonts():
        if any(base.startswith(pref) for pref in prefixes):
            return path
    # 2. substring
    for path, base in _iter_fonts():
        if any(pref in base for pref in prefixes):
            return path
    # 3. fallback
    head = fam_norm[:3]
    for path, base in _iter_fonts():
        if head and head in base:
            return path
    return None

def _clear_font_cache():  # debug helper
    _all_fonts.cache_clear()  # type: ignore[attr-defined]

