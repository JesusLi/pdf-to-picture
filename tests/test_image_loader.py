# tests/test_image_loader.py

"""图片加载模块测试"""

import tempfile
import os
import fitz  # PyMuPDF
from PIL import Image

from src.image_loader import (
    load_image_as_pixmap,
    discover_image_files,
    SUPPORTED_FORMATS,
)


class TestLoadImageAsPixmap:
    """测试图片加载和Pixmap转换"""

    def test_load_jpg_image(self):
        """测试加载JPG图片"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建测试JPG图片
            img_path = os.path.join(tmpdir, "test.jpg")
            img = Image.new("RGB", (800, 600), color="white")
            img.save(img_path, "JPEG")

            pixmap, metadata = load_image_as_pixmap(img_path)

            assert pixmap is not None
            assert pixmap.width == 800
            assert pixmap.height == 600
            assert metadata["width"] == 800
            assert metadata["height"] == 600
            assert metadata["original_format"] == "JPEG"
            assert metadata["original_size_bytes"] > 0

    def test_load_png_image(self):
        """测试加载PNG图片"""
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = os.path.join(tmpdir, "test.png")
            img = Image.new("RGB", (400, 300), color="blue")
            img.save(img_path, "PNG")

            pixmap, metadata = load_image_as_pixmap(img_path)

            assert pixmap is not None
            assert pixmap.width == 400
            assert pixmap.height == 300

    def test_load_png_rgba_to_rgb_conversion(self):
        """测试RGBA PNG自动转换为RGB"""
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = os.path.join(tmpdir, "rgba.png")
            # 创建RGBA图片（带透明度）
            img = Image.new("RGBA", (200, 200), color=(255, 0, 0, 128))
            img.save(img_path, "PNG")

            pixmap, metadata = load_image_as_pixmap(img_path)

            assert pixmap is not None
            # Pixmap应该是RGB格式
            assert pixmap.n >= 3  # RGB需要至少3个通道

    def test_load_webp_image(self):
        """测试加载WebP图片"""
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = os.path.join(tmpdir, "test.webp")
            img = Image.new("RGB", (500, 400), color="green")
            img.save(img_path, "WEBP")

            pixmap, metadata = load_image_as_pixmap(img_path)

            assert pixmap is not None
            assert pixmap.width == 500

    def test_load_grayscale_image(self):
        """测试灰度图片自动转换为RGB"""
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = os.path.join(tmpdir, "gray.png")
            img = Image.new("L", (100, 100), color=128)  # 灰度模式
            img.save(img_path, "PNG")

            pixmap, metadata = load_image_as_pixmap(img_path)

            assert pixmap is not None
            # 应转换为RGB
            assert pixmap.n >= 3

    def test_load_bmp_image(self):
        """测试加载BMP图片"""
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = os.path.join(tmpdir, "test.bmp")
            img = Image.new("RGB", (300, 200), color="yellow")
            img.save(img_path, "BMP")

            pixmap, metadata = load_image_as_pixmap(img_path)

            assert pixmap is not None
            assert pixmap.width == 300

    def test_load_gif_image(self):
        """测试加载GIF图片"""
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = os.path.join(tmpdir, "test.gif")
            img = Image.new("RGB", (100, 100), color="cyan")
            img.save(img_path, "GIF")

            pixmap, metadata = load_image_as_pixmap(img_path)

            assert pixmap is not None

    def test_load_tiff_image(self):
        """测试加载TIFF图片"""
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = os.path.join(tmpdir, "test.tiff")
            img = Image.new("RGB", (200, 150), color="magenta")
            img.save(img_path, "TIFF")

            pixmap, metadata = load_image_as_pixmap(img_path)

            assert pixmap is not None

    def test_nonexistent_file_returns_error(self):
        """测试不存在的文件返回错误"""
        pixmap, metadata = load_image_as_pixmap("/nonexistent/path/image.jpg")

        assert pixmap is None
        assert "error" in metadata

    def test_unsupported_format_returns_error(self):
        """测试不支持的格式返回错误"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建一个txt文件
            txt_path = os.path.join(tmpdir, "test.txt")
            with open(txt_path, "w") as f:
                f.write("not an image")

            pixmap, metadata = load_image_as_pixmap(txt_path)

            assert pixmap is None
            assert "error" in metadata

    def test_corrupted_image_returns_error(self):
        """测试损坏的图片返回错误"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建一个假的jpg文件（实际不是图片数据）
            fake_path = os.path.join(tmpdir, "fake.jpg")
            with open(fake_path, "wb") as f:
                f.write(b"not valid jpeg data")

            pixmap, metadata = load_image_as_pixmap(fake_path)

            assert pixmap is None
            assert "error" in metadata


class TestDiscoverImageFiles:
    """测试图片文件发现"""

    def test_discover_images_in_directory(self):
        """测试发现目录中的图片"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建多种格式的图片
            for name in ["img1.jpg", "img2.png", "img3.webp", "doc.txt"]:
                path = os.path.join(tmpdir, name)
                if name.endswith(".txt"):
                    with open(path, "w") as f:
                        f.write("text")
                else:
                    img = Image.new("RGB", (100, 100), color="white")
                    img.save(path)

            images = discover_image_files(tmpdir)

            assert len(images) == 3
            # 应按名称排序
            basenames = [os.path.basename(img) for img in images]
            assert basenames == ["img1.jpg", "img2.png", "img3.webp"]

    def test_discover_empty_directory(self):
        """测试空目录返回空列表"""
        with tempfile.TemporaryDirectory() as tmpdir:
            images = discover_image_files(tmpdir)

            assert images == []

    def test_discover_no_images_directory(self):
        """测试只有非图片文件的目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            for name in ["doc.txt", "data.csv", "report.md"]:
                path = os.path.join(tmpdir, name)
                with open(path, "w") as f:
                    f.write("content")

            images = discover_image_files(tmpdir)

            assert images == []

    def test_discover_nonexistent_directory(self):
        """测试不存在的目录返回空列表"""
        images = discover_image_files("/nonexistent/directory")

        assert images == []

    def test_discover_file_not_directory(self):
        """测试传入文件路径而非目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建一个文件
            file_path = os.path.join(tmpdir, "test.txt")
            with open(file_path, "w") as f:
                f.write("content")

            # 传入文件路径而非目录
            images = discover_image_files(file_path)

            assert images == []

    def test_discover_case_insensitive_extensions(self):
        """测试扩展名大小写不敏感"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建不同大小写扩展名的图片
            for name in ["upper.JPG", "lower.jpg", "mixed.Jpeg"]:
                path = os.path.join(tmpdir, name)
                img = Image.new("RGB", (50, 50), color="white")
                img.save(path)

            images = discover_image_files(tmpdir)

            assert len(images) == 3


class TestSupportedFormats:
    """测试支持的格式集合"""

    def test_supported_formats_contains_expected(self):
        """测试支持的格式包含预期值"""
        expected = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff", ".webp"}

        for ext in expected:
            assert ext.lower() in SUPPORTED_FORMATS

    def test_supported_formats_excludes_unexpected(self):
        """测试不支持非图片格式"""
        assert ".txt" not in SUPPORTED_FORMATS
        assert ".pdf" not in SUPPORTED_FORMATS
        assert ".doc" not in SUPPORTED_FORMATS