# tests/test_integration.py

import tempfile
import os
import fitz


def test_full_workflow_single_page():
    """端到端流程测试：单页PDF"""
    # 创建测试PDF（1页）
    doc = fitz.open()
    doc.new_page(width=800, height=600)

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = os.path.join(tmpdir, "test.pdf")
        doc.save(pdf_path)
        doc.close()

        # 运行CLI main函数
        from src.cli import main
        main([tmpdir])

        # 验证输出目录存在
        output_dir = os.path.join(tmpdir, "output")
        assert os.path.exists(output_dir)

        # 验证JPEG文件存在
        jpg_files = [f for f in os.listdir(output_dir) if f.endswith('.jpg')]
        assert len(jpg_files) >= 1

        # 验证报告文件存在（默认为 conversion_report.json）
        report_path = os.path.join(output_dir, "conversion_report.json")
        assert os.path.exists(report_path)


def test_full_workflow_multi_page():
    """端到端流程测试：多页PDF"""
    # 创建3页PDF
    doc = fitz.open()
    for _ in range(3):
        doc.new_page(width=800, height=600)

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = os.path.join(tmpdir, "multi.pdf")
        doc.save(pdf_path)
        doc.close()

        from src.cli import main
        main([tmpdir])

        output_dir = os.path.join(tmpdir, "output")

        # 验证输出3张图片
        jpg_files = [f for f in os.listdir(output_dir) if f.endswith('.jpg')]
        assert len(jpg_files) == 3


def test_full_workflow_multiple_pdfs():
    """端到端流程测试：多个PDF文件"""
    # 创建两个PDF文件
    doc1 = fitz.open()
    doc1.new_page(width=800, height=600)
    doc2 = fitz.open()
    doc2.new_page(width=800, height=600)
    doc2.new_page(width=800, height=600)

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf1_path = os.path.join(tmpdir, "doc1.pdf")
        pdf2_path = os.path.join(tmpdir, "doc2.pdf")
        doc1.save(pdf1_path)
        doc1.close()
        doc2.save(pdf2_path)
        doc2.close()

        from src.cli import main
        main([tmpdir])

        output_dir = os.path.join(tmpdir, "output")

        # 验证输出3张图片（doc1: 1页，doc2: 2页）
        jpg_files = [f for f in os.listdir(output_dir) if f.endswith('.jpg')]
        assert len(jpg_files) == 3

        # 验证每个PDF都有对应的输出
        doc1_files = [f for f in jpg_files if f.startswith('doc1')]
        doc2_files = [f for f in jpg_files if f.startswith('doc2')]
        assert len(doc1_files) == 1
        assert len(doc2_files) == 2


def test_output_size_under_limit():
    """验证输出图片大小在限制范围内"""
    # 创建简单PDF
    doc = fitz.open()
    doc.new_page(width=800, height=600)

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = os.path.join(tmpdir, "size_test.pdf")
        doc.save(pdf_path)
        doc.close()

        from src.cli import main
        # 使用200KB限制
        main([tmpdir, "--max-size", "200"])

        output_dir = os.path.join(tmpdir, "output")
        jpg_files = [f for f in os.listdir(output_dir) if f.endswith('.jpg')]

        for jpg_file in jpg_files:
            file_path = os.path.join(output_dir, jpg_file)
            file_size_kb = os.path.getsize(file_path) / 1024
            # 允许一定容差，因为压缩算法可能无法精确达到目标
            assert file_size_kb <= 220  # 允许10%容差