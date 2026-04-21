# tests/test_compressor.py

import fitz  # PyMuPDF

from src.compressor import estimate_target_quality, smart_compress


def test_estimate_quality_small_image():
    """小图片预估质量应在85（最高质量上限）"""
    q = estimate_target_quality(800, 600, 200)
    assert q == 85  # capped by quality_max

def test_estimate_quality_large_image():
    """大图片预估质量应在50以下"""
    q = estimate_target_quality(3000, 2000, 200)
    assert q <= 50

def test_estimate_quality_boundary():
    """边界测试：质量范围30-85"""
    q = estimate_target_quality(1000, 1000, 200)
    assert 30 <= q <= 85


def test_smart_compress_success_one_attempt():
    """小图片应在1次编码内成功"""
    # 创建测试图片（800x600白色背景）
    doc = fitz.open()
    page = doc.new_page(width=800, height=600)
    pixmap = page.get_pixmap()

    result, quality, log = smart_compress(pixmap, 200)

    assert result is not None
    assert len(log) == 1
    assert log[0]["size_kb"] <= 200

    doc.close()


def test_smart_compress_fallback():
    """中等图片可能需要2-3次编码"""
    # 创建测试图片（1200x900）
    doc = fitz.open()
    page = doc.new_page(width=1200, height=900)
    pixmap = page.get_pixmap()

    result, quality, log = smart_compress(pixmap, 200)

    assert result is not None
    assert len(log) <= 3

    doc.close()