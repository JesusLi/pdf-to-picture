# src/converter.py

import fitz
from pathlib import Path
from typing import Tuple, Optional


def render_pdf_page(
    pdf_path: str, page_num: int, dpi: int = 300
) -> Tuple[Optional[fitz.Pixmap], Optional[int]]:
    """
    渲染PDF单页为图片

    Args:
        pdf_path: PDF文件路径
        page_num: 页码（0-indexed）
        dpi: 渲染DPI

    Returns:
        (pixmap, dpi_used) 或 (None, None) 如果失败
    """
    try:
        doc = fitz.open(pdf_path)
        if page_num >= len(doc):
            doc.close()
            return None, None

        page = doc[page_num]
        pixmap = page.get_pixmap(dpi=dpi)

        doc.close()
        return pixmap, dpi

    except Exception as e:
        return None, None


def get_pdf_page_count(pdf_path: str) -> int:
    """
    获取PDF文件页数

    Returns:
        页数，失败返回0
    """
    try:
        doc = fitz.open(pdf_path)
        count = len(doc)
        doc.close()
        return count
    except Exception:
        return 0