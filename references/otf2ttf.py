#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""otf2ttf.py — CFF 轮廓转 TrueType 轮廓（坑32 落地工具，2026-11-29）

背景：pyftsubset 产出的 CFF 子集字体在 MuPDF 1.27 渲染中文全部空白
（文本提取正常、cmap 完整，极具欺骗性）。子集后必须转 TrueType 轮廓，
fitz 只用转换后的 TTF。

用法：
    python3 otf2ttf.py <输入.otf> <输出.ttf>

依赖：fontTools（含 cu2qu）。
"""
import sys

from fontTools.ttLib import TTFont, newTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen


def otf2ttf(src, dst, max_err=1.0):
    """CFF → glyf 转换。max_err 单位为字体单位（em=1000/2048 视字体而定），
    1.0 对 Noto CJK 足够（视觉无差）。"""
    font = TTFont(src)
    glyph_order = font.getGlyphOrder()
    glyf = newTable('glyf')
    glyf.glyphOrder = glyph_order
    glyf.glyphs = {}
    glyph_set = font.getGlyphSet()
    for name in glyph_order:
        pen = TTGlyphPen(glyph_set)
        c2q = Cu2QuPen(pen, max_err, reverse_direction=True)
        glyph_set[name].draw(c2q)
        glyf.glyphs[name] = pen.glyph()
    for tag in ('CFF ', 'VORG'):
        if tag in font:
            del font[tag]
    font['glyf'] = glyf
    font['loca'] = newTable('loca')
    # maxp 必须整体换成 1.0 版并补全字段，只改 tableVersion 会 KeyError: maxZones
    maxp = newTable('maxp')
    maxp.tableVersion = 0x00010000
    for k, v in dict(maxZones=1, maxTwilightPoints=0, maxStorage=0,
                     maxFunctionDefs=0, maxInstructionDefs=0,
                     maxStackElements=256, maxSizeOfInstructions=0,
                     maxComponentElements=0, maxComponentDepth=0,
                     maxPoints=0, maxContours=0,
                     maxCompositePoints=0, maxCompositeContours=0).items():
        setattr(maxp, k, v)
    maxp.numGlyphs = len(glyph_order)
    font['maxp'] = maxp
    font.sfntVersion = '\x00\x01\x00\x00'
    font['head'].indexToLocFormat = 1
    font.save(dst)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    otf2ttf(sys.argv[1], sys.argv[2])
    print(f'converted: {sys.argv[1]} -> {sys.argv[2]}')
