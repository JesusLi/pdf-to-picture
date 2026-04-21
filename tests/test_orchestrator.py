# tests/test_orchestrator.py

import tempfile
import os
import fitz
from src.orchestrator import discover_pdf_files


def test_discover_pdf_files():
    """测试发现PDF文件"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # 创建测试PDF文件
        for name in ["test1.pdf", "test2.pdf", "other.txt"]:
            open(os.path.join(tmpdir, name), 'w').close()

        pdf_files = discover_pdf_files(tmpdir)

        assert len(pdf_files) == 2
        assert "test1.pdf" in [os.path.basename(f) for f in pdf_files]
        assert "test2.pdf" in [os.path.basename(f) for f in pdf_files]


def test_process_single_page():
    """测试处理单页PDF"""
    # 创建测试PDF
    doc = fitz.open()
    page = doc.new_page(width=800, height=600)

    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
        doc.save(f.name)
        pdf_path = f.name

    doc.close()

    from src.orchestrator import process_single_page
    from src.config import Config

    config = Config()
    with tempfile.TemporaryDirectory() as output_dir:
        config.set("output_dir", output_dir)

        result = process_single_page(pdf_path, 0, config)

        assert result is not None
        assert result["status"] in ["success", "failed"]
        assert "output_file" in result
        assert "size_kb" in result

    os.unlink(pdf_path)