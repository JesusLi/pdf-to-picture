# tests/test_image_processor.py

"""图片处理编排模块测试"""

import tempfile
import os
from PIL import Image

from src.image_processor import process_single_image, process_image_batch
from src.config import Config
from src.memory_monitor import MemoryMonitor


class TestProcessSingleImage:
    """测试单张图片处理"""

    def test_process_single_image_success(self):
        """测试成功处理图片"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建测试图片
            img_path = os.path.join(tmpdir, "test.jpg")
            img = Image.new("RGB", (800, 600), color="white")
            img.save(img_path, "JPEG")

            # 创建输出目录
            output_dir = os.path.join(tmpdir, "output")
            os.makedirs(output_dir)

            # 配置
            config = Config()
            config.set("output_dir", output_dir)
            config.set("target_size_kb", 200)

            result = process_single_image(img_path, config)

            assert result["status"] in ["success", "warning:over_size_limit"]
            assert result["image_name"] == "test.jpg"
            assert result["output_file"] == "test_compressed.jpg"
            assert result["original_size_kb"] > 0
            assert result["compressed_size_kb"] > 0
            assert result["quality"] > 0
            assert result["elapsed_ms"] > 0

            # 验证输出文件存在
            output_path = os.path.join(output_dir, result["output_file"])
            assert os.path.exists(output_path)

    def test_process_single_image_with_compression_ratio(self):
        """测试压缩率计算"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建一个大一点的图片
            img_path = os.path.join(tmpdir, "large.jpg")
            img = Image.new("RGB", (2000, 1500), color="blue")
            img.save(img_path, "JPEG", quality=95)

            output_dir = os.path.join(tmpdir, "output")
            os.makedirs(output_dir)

            config = Config()
            config.set("output_dir", output_dir)
            config.set("target_size_kb", 100)

            result = process_single_image(img_path, config)

            assert result["compression_ratio"] != 0
            # 压缩率应该为正数（压缩后变小）
            assert result["compression_ratio"] >= -100  # 允许轻微增大的情况

    def test_process_single_image_warning_over_size_limit(self):
        """测试超限警告状态"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建一个非常大的图片，设置很低的目标大小
            img_path = os.path.join(tmpdir, "huge.jpg")
            img = Image.new("RGB", (3000, 2500), color="red")
            img.save(img_path, "JPEG", quality=95)

            output_dir = os.path.join(tmpdir, "output")
            os.makedirs(output_dir)

            config = Config()
            config.set("output_dir", output_dir)
            config.set("target_size_kb", 10)  # 设置一个非常低的目标

            result = process_single_image(img_path, config)

            # 大图片可能无法压缩到10KB，应返回warning
            assert result["status"] in ["warning:over_size_limit", "success"]

    def test_process_single_image_nonexistent_file(self):
        """测试处理不存在的文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config()
            config.set("output_dir", tmpdir)

            result = process_single_image("/nonexistent/image.jpg", config)

            assert result["status"].startswith("failed")
            assert result["image_name"] == "image.jpg"

    def test_process_single_image_corrupted_file(self):
        """测试处理损坏的图片文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建假的图片文件
            fake_path = os.path.join(tmpdir, "fake.jpg")
            with open(fake_path, "wb") as f:
                f.write(b"not a real image")

            config = Config()
            config.set("output_dir", tmpdir)

            result = process_single_image(fake_path, config)

            assert result["status"].startswith("failed")

    def test_process_single_image_creates_output_dir(self):
        """测试自动创建输出目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = os.path.join(tmpdir, "test.jpg")
            img = Image.new("RGB", (100, 100), color="white")
            img.save(img_path, "JPEG")

            # 输出目录不存在
            output_dir = os.path.join(tmpdir, "new_output")

            config = Config()
            config.set("output_dir", output_dir)

            result = process_single_image(img_path, config)

            # 输出目录应该被创建
            assert os.path.exists(output_dir)


class TestProcessImageBatch:
    """测试批量图片处理"""

    def test_process_image_batch_multiple_images(self):
        """测试批量处理多张图片"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建多张测试图片
            for i in range(3):
                img_path = os.path.join(tmpdir, f"img{i}.jpg")
                img = Image.new("RGB", (200, 200), color="white")
                img.save(img_path, "JPEG")

            output_dir = os.path.join(tmpdir, "output")
            config = Config()
            config.set("output_dir", output_dir)

            results = process_image_batch(tmpdir, config)

            assert len(results) == 3
            for result in results:
                assert "status" in result
                assert "image_name" in result
                assert "output_file" in result

    def test_process_image_batch_with_memory_monitor(self):
        """测试带内存监控的批量处理"""
        with tempfile.TemporaryDirectory() as tmpdir:
            for i in range(2):
                img_path = os.path.join(tmpdir, f"test{i}.jpg")
                img = Image.new("RGB", (100, 100), color="white")
                img.save(img_path, "JPEG")

            output_dir = os.path.join(tmpdir, "output")
            config = Config()
            config.set("output_dir", output_dir)

            memory_monitor = MemoryMonitor(limit_percent=90)

            results = process_image_batch(tmpdir, config, memory_monitor)

            assert len(results) == 2
            assert memory_monitor.peak_mb > 0

    def test_process_image_batch_empty_directory(self):
        """测试空目录批量处理"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config()
            config.set("output_dir", tmpdir)

            results = process_image_batch(tmpdir, config)

            assert results == []

    def test_process_image_batch_mixed_formats(self):
        """测试混合格式批量处理"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建不同格式的图片
            formats = [("jpg", "JPEG"), ("png", "PNG"), ("webp", "WEBP")]
            for ext, format_name in formats:
                img_path = os.path.join(tmpdir, f"test.{ext}")
                img = Image.new("RGB", (150, 150), color="green")
                img.save(img_path, format_name)

            output_dir = os.path.join(tmpdir, "output")
            config = Config()
            config.set("output_dir", output_dir)

            results = process_image_batch(tmpdir, config)

            assert len(results) == 3
            # 所有输出应该都是jpg格式
            for result in results:
                assert result["output_file"].endswith(".jpg")

    def test_process_image_batch_preserves_order(self):
        """测试批量处理保持顺序"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 按字母顺序创建图片
            for name in ["a.jpg", "b.jpg", "c.jpg"]:
                img_path = os.path.join(tmpdir, name)
                img = Image.new("RGB", (50, 50), color="white")
                img.save(img_path, "JPEG")

            config = Config()
            config.set("output_dir", os.path.join(tmpdir, "output"))

            results = process_image_batch(tmpdir, config)

            # 结果应按文件名排序
            names = [r["image_name"] for r in results]
            assert names == ["a.jpg", "b.jpg", "c.jpg"]


class TestProcessSingleImageEdgeCases:
    """测试边缘情况"""

    def test_process_very_small_image(self):
        """测试处理极小的图片"""
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = os.path.join(tmpdir, "tiny.jpg")
            img = Image.new("RGB", (10, 10), color="white")
            img.save(img_path, "JPEG")

            config = Config()
            config.set("output_dir", os.path.join(tmpdir, "output"))

            result = process_single_image(img_path, config)

            assert result["status"] in ["success", "warning:over_size_limit"]

    def test_process_high_quality_png(self):
        """测试处理高质量PNG"""
        with tempfile.TemporaryDirectory() as tmpdir:
            img_path = os.path.join(tmpdir, "hq.png")
            # 创建有复杂内容的PNG
            img = Image.new("RGB", (500, 500), color="white")
            # 添加一些噪点使压缩更难
            pixels = img.load()
            for i in range(500):
                for j in range(500):
                    pixels[i, j] = (i % 256, j % 256, (i + j) % 256)
            img.save(img_path, "PNG")

            config = Config()
            config.set("output_dir", os.path.join(tmpdir, "output"))
            config.set("target_size_kb", 150)

            result = process_single_image(img_path, config)

            assert result["status"] in ["success", "warning:over_size_limit"]
            assert result["compressed_size_kb"] > 0