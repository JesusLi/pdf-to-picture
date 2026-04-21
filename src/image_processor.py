# src/image_processor.py

"""图片处理编排模块"""

import os
import time
from typing import Dict, List, Optional, Any
from argparse import Namespace

from .image_loader import load_image_as_pixmap, discover_image_files
from .compressor import smart_compress
from .memory_monitor import MemoryMonitor
from .config import Config


def _init_result(image_path: str) -> Dict[str, Any]:
    """初始化结果字典"""
    image_name = os.path.basename(image_path)
    return {
        "image_name": image_name,
        "status": "failed",
        "output_file": "",
        "original_size_kb": 0,
        "compressed_size_kb": 0,
        "quality": 0,
        "compression_ratio": 0,
        "elapsed_ms": 0,
    }


def _save_compressed(
    compressed_bytes: bytes,
    base_name: str,
    output_dir: str
) -> str:
    """保存压缩后的图片"""
    os.makedirs(output_dir, exist_ok=True)
    output_file = f"{base_name}_compressed.jpg"
    output_path = os.path.join(output_dir, output_file)
    with open(output_path, 'wb') as f:
        f.write(compressed_bytes)
    return output_file


def _calculate_compression_ratio(
    original_size_kb: float,
    compressed_size_kb: float
) -> float:
    """计算压缩率"""
    if original_size_kb > 0:
        return round((1 - compressed_size_kb / original_size_kb) * 100, 1)
    return 0


def process_single_image(
    image_path: str,
    config: Config
) -> Dict[str, Any]:
    """
    处理单张图片：加载 → 压缩 → 保存

    Args:
        image_path: 图片路径
        config: 配置对象

    Returns:
        处理结果字典
    """
    start_time = time.time()
    base_name = os.path.splitext(os.path.basename(image_path))[0]
    result = _init_result(image_path)

    try:
        pixmap, metadata = load_image_as_pixmap(image_path)

        if pixmap is None:
            result["elapsed_ms"] = int((time.time() - start_time) * 1000)
            return result

        result["original_size_kb"] = round(
            metadata.get("original_size_bytes", 0) / 1024, 2
        )

        target_kb = config.get("target_size_kb", 200)
        quality_min = config.get("quality_min", 30)
        quality_max = config.get("quality_max", 85)
        compressed_bytes, quality, log = smart_compress(
            pixmap, target_kb, quality_min=quality_min, quality_max=quality_max
        )

        compressed_size_kb = len(compressed_bytes) / 1024

        output_dir = config.get("output_dir", "output")
        output_file = _save_compressed(compressed_bytes, base_name, output_dir)

        result["output_file"] = output_file
        result["compressed_size_kb"] = round(compressed_size_kb, 2)
        result["quality"] = quality
        result["compression_ratio"] = _calculate_compression_ratio(
            result["original_size_kb"], compressed_size_kb
        )

        result["status"] = (
            "warning:over_size_limit" if compressed_size_kb > target_kb
            else "success"
        )

        result["elapsed_ms"] = int((time.time() - start_time) * 1000)
        return result

    except Exception as e:
        result["status"] = f"failed:{str(e)}"
        result["elapsed_ms"] = int((time.time() - start_time) * 1000)
        return result


def process_image_batch(
    input_dir: str,
    config: Config,
    memory_monitor: Optional[MemoryMonitor] = None
) -> List[Dict[str, Any]]:
    """
    批量处理图片

    Args:
        input_dir: 输入目录路径
        config: 配置对象
        memory_monitor: 内存监控器（可选）

    Returns:
        处理结果列表
    """
    image_files = discover_image_files(input_dir)
    results = []

    for image_file in image_files:
        if memory_monitor:
            memory_monitor.check_and_gc()

        result = process_single_image(image_file, config)
        results.append(result)

    return results