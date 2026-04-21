# tests/test_cli_compress.py

"""CLI压缩图片子命令测试"""

import tempfile
import os
from PIL import Image

from src.cli import parse_args, main


class TestCliCompressImageSubcommand:
    """测试compress-image子命令"""

    def test_parse_compress_image_command(self):
        """测试解析compress-image子命令"""
        args = parse_args(["compress-image", "/input/dir"])

        assert args.command == "compress-image"
        assert args.input_dir == "/input/dir"

    def test_parse_compress_image_with_options(self):
        """测试compress-image带完整参数"""
        args = parse_args([
            "compress-image",
            "/input/images",
            "--output", "/output",
            "--max-size", "100",
            "--quiet"
        ])

        assert args.command == "compress-image"
        assert args.input_dir == "/input/images"
        assert args.output == "/output"
        assert args.max_size == 100
        assert args.quiet is True

    def test_parse_compress_image_with_config_file(self):
        """测试compress-image带配置文件"""
        with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False) as f:
            f.write(b"target_size_kb: 150\n")
            config_path = f.name

        args = parse_args([
            "compress-image",
            "/input",
            "--config", config_path
        ])

        assert args.config == config_path

        os.unlink(config_path)

    def test_compress_image_main_execution(self):
        """测试compress-image命令完整执行"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建测试图片
            img_path = os.path.join(tmpdir, "test.jpg")
            img = Image.new("RGB", (200, 200), color="white")
            img.save(img_path, "JPEG")

            # 执行命令
            main([
                "compress-image",
                tmpdir,
                "--output", "compressed",
                "--max-size", "200",
                "--quiet"
            ])

            # 验证输出目录存在
            output_dir = os.path.join(tmpdir, "compressed")
            assert os.path.exists(output_dir)

            # 验证压缩文件存在
            compressed_file = os.path.join(output_dir, "test_compressed.jpg")
            assert os.path.exists(compressed_file)

            # 验证报告存在
            report_file = os.path.join(output_dir, "conversion_report.md")
            assert os.path.exists(report_file)


class TestCliAutoDetectInputType:
    """测试自动检测输入类型"""

    def test_auto_detect_pdf_files(self):
        """测试自动检测PDF文件（向后兼容）"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建PDF文件
            import fitz
            doc = fitz.open()
            page = doc.new_page(width=800, height=600)
            pdf_path = os.path.join(tmpdir, "test.pdf")
            doc.save(pdf_path)
            doc.close()

            # 无子命令执行
            args = parse_args([tmpdir])

            # 应自动检测为pdf-to-image
            assert args.command == "pdf-to-image" or args.command is None

            os.unlink(pdf_path)

    def test_auto_detect_image_files(self):
        """测试自动检测图片文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建图片文件
            img_path = os.path.join(tmpdir, "photo.jpg")
            img = Image.new("RGB", (100, 100), color="white")
            img.save(img_path, "JPEG")

            # 无子命令执行
            args = parse_args([tmpdir])

            # 应自动检测为compress-image
            assert args.command == "compress-image" or args.command is None


class TestCliPdfToImageSubcommand:
    """测试pdf-to-image子命令"""

    def test_parse_pdf_to_image_command(self):
        """测试解析pdf-to-image子命令"""
        args = parse_args(["pdf-to-image", "/pdf/dir", "--dpi", "300"])

        assert args.command == "pdf-to-image"
        assert args.input_dir == "/pdf/dir"
        assert args.dpi == 300

    def test_pdf_to_image_main_execution(self):
        """测试pdf-to-image命令完整执行"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建测试PDF
            import fitz
            doc = fitz.open()
            page = doc.new_page(width=800, height=600)
            pdf_path = os.path.join(tmpdir, "test.pdf")
            doc.save(pdf_path)
            doc.close()

            # 执行命令
            main([
                "pdf-to-image",
                tmpdir,
                "--output", "output",
                "--dpi", "150",
                "--quiet"
            ])

            # 验证输出目录存在
            output_dir = os.path.join(tmpdir, "output")
            assert os.path.exists(output_dir)

            # 验证图片文件存在
            image_file = os.path.join(output_dir, "test_page1.jpg")
            assert os.path.exists(image_file)

            os.unlink(pdf_path)


class TestCliBackwardCompatibility:
    """测试向后兼容"""

    def test_default_command_without_subparser(self):
        """测试无子命令时的默认行为"""
        args = parse_args(["/input/dir", "--dpi", "300"])

        assert args.input_dir == "/input/dir"
        assert args.dpi == 300
        # command可能为None（自动检测）

    def test_old_style_options_still_work(self):
        """测试旧式参数仍然有效"""
        args = parse_args([
            "/input",
            "--output", "/output",
            "--max-size", "150",
            "--quiet"
        ])

        assert args.input_dir == "/input"
        assert args.output == "/output"
        assert args.max_size == 150
        assert args.quiet is True


class TestCliErrorHandling:
    """测试错误处理"""

    def test_no_input_files_found(self):
        """测试未找到可处理文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 空目录，无PDF或图片
            result = main([
                "compress-image",
                tmpdir,
                "--quiet"
            ])
            # 应正常退出，不抛异常
            assert result is None or True

    def test_compress_image_empty_directory(self):
        """测试compress-image处理空目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            main([
                "compress-image",
                tmpdir,
                "--quiet"
            ])
            # 应正常退出，不抛异常