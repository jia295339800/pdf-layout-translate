# -*- coding: utf-8 -*-
"""audit_vector_labels.py — 矢量轮廓文字标签审计（坑33配套工具）

用途：找出「源PDF里是矢量轮廓（非文本）、成品里也没有文字覆盖」的可疑标签区域。
这类标签对 get_text 扫描和英文残留检查完全隐形，是翻译盲区。

用法：
    python audit_vector_labels.py <source.pdf> <translated.pdf> [--min 5] [--max 120]

输出：逐页列出未覆盖区域坐标（PDF pt），人工渲染裁片目检分类：
  - 公司名/系列名/标注 → 需补译（涂白 + 按原角度重画）
  - 日期/季度/数字刻度 → 按当次口径约定保留
  - 纯图形（图例色块、图标、logo） → 不动
"""
import argparse
import fitz


def label_like(d, min_sz, max_sz):
    """类标签填充路径：深色填充、双向上限、近方形（斜排文字轮廓的几何特征）。"""
    if d.get("type") not in ("f", "fs"):
        return False
    r = d["rect"]
    w, h = r.width, r.height
    if w < min_sz or h < min_sz or w > max_sz or h > max_sz:
        return False
    if max(w, h) / min(w, h) > 4:  # 排除长线条
        return False
    fill = d.get("fill")
    if not fill or sum(fill) > 1.5:  # 排除浅色/白色填充
        return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("translated")
    ap.add_argument("--min", type=float, default=5.0)
    ap.add_argument("--max", type=float, default=120.0)
    args = ap.parse_args()

    src = fitz.open(args.source)
    out = fitz.open(args.translated)
    n_pages = 0
    for pno in range(len(src)):
        cands = [d["rect"] for d in src[pno].get_drawings() if label_like(d, args.min, args.max)]
        if not cands:
            continue
        spans = []
        for b in out[pno].get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    spans.append(fitz.Rect(s["bbox"]))
        unc = []
        for r in cands:
            probe = fitz.Rect(r.x0 - 3, r.y0 - 3, r.x1 + 3, r.y1 + 3)
            if not any(probe.intersects(t) and t.get_area() > 0 for t in spans):
                unc.append(r)
        if unc:
            n_pages += 1
            print(f"page {pno + 1}: {len(unc)} uncovered region(s)")
            for r in unc[:12]:
                print(f"    ({r.x0:.1f}, {r.y0:.1f}, {r.width:.1f}, {r.height:.1f})")
    print(f"done: {n_pages} page(s) with uncovered vector-label candidates")


if __name__ == "__main__":
    main()
