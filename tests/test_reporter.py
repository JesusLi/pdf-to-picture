# tests/test_reporter.py

from src.reporter import Reporter
import tempfile
import os

def test_reporter_init():
    """测试Reporter初始化"""
    reporter = Reporter()

    assert reporter.total_pages == 0
    assert reporter.success_count == 0
    assert reporter.failed_count == 0

def test_reporter_add_result():
    """测试添加处理结果"""
    reporter = Reporter()

    reporter.add_result(
        pdf_name="test.pdf",
        page_num=1,
        output_file="test_page1.jpg",
        size_kb=180,
        quality=85,
        dpi=300,
        encoding_count=1,
        status="success",
        elapsed_ms=300
    )

    assert reporter.total_pages == 1
    assert reporter.success_count == 1
    assert reporter.failed_count == 0

def test_reporter_generate_markdown():
    """测试Markdown报告生成"""
    reporter = Reporter()

    reporter.add_result(
        pdf_name="test.pdf",
        page_num=1,
        output_file="test_page1.jpg",
        size_kb=180,
        quality=85,
        dpi=300,
        encoding_count=1,
        status="success",
        elapsed_ms=300
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        report_path = os.path.join(tmpdir, "report.md")
        reporter.generate_report(report_path, input_dir="/input", output_dir="/output")

        # 验证报告文件存在
        assert os.path.exists(report_path)

        # 读取内容验证
        with open(report_path) as f:
            content = f.read()

        assert "# PDF转图片处理报告" in content
        assert "test.pdf" in content
        assert "test_page1.jpg" in content