"""Deterministic line grouping for detected OCR word boxes.

Coordinates are pixel-space boxes in the form (left, top, right, bottom).
The helper deliberately does not infer language or alter recognised text.
"""
from __future__ import annotations

from statistics import median
from typing import Iterable


def group_word_boxes(regions: Iterable[dict]) -> list[list[dict]]:
    """Group word regions into visual lines, then order lines and words.

    Vertical overlap is more reliable than centre-distance alone when fonts
    contain mixed ascenders/descenders or when neighbouring lines vary in
    height. Each region is assigned to the best matching existing line.
    """
    items = list(regions)
    if not items:
        return []

    def bounds(item):
        left, top, right, bottom = item["box"]
        return float(left), float(top), float(right), float(bottom)

    items.sort(key=lambda item: ((bounds(item)[1] + bounds(item)[3]) / 2,
                                 bounds(item)[0]))
    lines: list[dict] = []
    for item in items:
        left, top, right, bottom = bounds(item)
        height = max(1.0, bottom - top)
        best_line = None
        best_score = -1.0
        for line in lines:
            line_top = median(bounds(word)[1] for word in line["words"])
            line_bottom = median(bounds(word)[3] for word in line["words"])
            line_height = max(1.0, line_bottom - line_top)
            overlap = max(0.0, min(bottom, line_bottom) - max(top, line_top))
            overlap_ratio = overlap / min(height, line_height)
            centre_delta = abs((top + bottom) / 2 - (line_top + line_bottom) / 2)
            centre_limit = 0.45 * max(height, line_height)
            if overlap_ratio >= 0.30 or centre_delta <= centre_limit:
                score = max(overlap_ratio, 1.0 - centre_delta / max(centre_limit, 1.0))
                if score > best_score:
                    best_line, best_score = line, score
        if best_line is None:
            lines.append({"words": [item], "top": top, "left": left})
        else:
            best_line["words"].append(item)
            best_line["top"] = median(bounds(word)[1] for word in best_line["words"])
            best_line["left"] = min(bounds(word)[0] for word in best_line["words"])

    lines.sort(key=lambda line: (line["top"], line["left"]))
    return [sorted(line["words"], key=lambda item: bounds(item)[0])
            for line in lines]
