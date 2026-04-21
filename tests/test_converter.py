# tests/test_converter.py

import fitz
import tempfile
import os
import math
from src.converter import render_pdf_page

def test_render_single_page():
    """测试渲染单页PDF"""
    # 创建测试PDF（1页）
    doc = fitz.open()
    page = doc.new_page(width=800, height=600)

    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
        doc.save(f.name)
        pdf_path = f.name

    doc.close()

    # 渲染第1页
    pixmap, dpi_used = render_pdf_page(pdf_path, 0, dpi=300)

    assert pixmap is not None
    # 渲染后尺寸 = PDF点尺寸 * (DPI / 72)，PyMuPDF使用向上取整
    # 800 * (300/72) = 3333.33 → 3334, 600 * (300/72) = 2500
    expected_width = math.ceil(800 * 300 / 72)
    expected_height = math.ceil(600 * 300 / 72)
    assert pixmap.width == expected_width
    assert pixmap.height == expected_height
    assert dpi_used == 300

    # 清理
    os.unlink(pdf_path)


def test_get_pdf_page_count():
    """测试获取PDF页数"""
    # 创建3页PDF
    doc = fitz.open()
    for _ in range(3):
        doc.new_page(width=800, height=600)

    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
        doc.save(f.name)
        pdf_path = f.name

    doc.close()

    from src.converter import get_pdf_page_count
    count = get_pdf_page_count(pdf_path)

    assert count == 3

    os.unlink(pdf_path)


def test_render_invalid_page():
    """测试渲染无效页码"""
    # 创建1页PDF
    doc = fitz.open()
    doc.new_page()

    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
        doc.save(f.name)
        pdf_path = f.name

    doc.close()

    # 尝试渲染第10页（不存在）
    from src.converter import render_pdf_page
    pixmap, dpi = render_pdf_page(pdf_path, 10, dpi=300)

    assert pixmap is None
    assert dpi is None

    os.unlink(pdf_path)