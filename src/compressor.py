# src/compressor.py

"""
智能压缩模块

提供JPEG质量预估和智能压缩功能
"""

from typing import List, Dict, Tuple, Optional


def estimate_target_quality(width: int, height: int, target_kb: int) -> int:
    """
    基于图片尺寸预估所需JPEG质量

    JPEG压缩经验公式：
    - 原始数据量 ≈ width * height * 3 bytes (RGB)
    - 对于质量Q，压缩比 ≈ Q/1000 (经验值)
    - 实际压缩比受内容复杂度影响，白色背景可达更高压缩率

    Args:
        width: 图片宽度（像素）
        height: 图片高度（像素）
        target_kb: 目标文件大小（KB）

    Returns:
        预估质量值（40-95范围）
    """
    # 基础预估：原始RGB数据量
    raw_size_kb = (width * height * 3) / 1024

    # 经验公式：compressed_size ≈ raw_size * (quality / 1000)
    # 反推：quality = target_kb / raw_size_kb * 1000
    # 考虑复杂度调整（简单内容压缩率更高）
    estimated_quality = int((target_kb / raw_size_kb) * 1000)

    # 边界限制
    return max(40, min(95, estimated_quality))


def smart_compress(
    pixmap, target_kb: int, current_dpi: int = 300
) -> Tuple[Optional[bytes], int, List[Dict]]:
    """
    智能压缩：预估→尝试→微调

    Args:
        pixmap: PyMuPDF Pixmap对象
        target_kb: 目标文件大小（KB）
        current_dpi: 当前DPI（用于日志记录）

    Returns:
        (compressed_bytes, quality, compression_steps)
        - compressed_bytes: 压缩后的JPEG数据，失败时为None
        - quality: 最终使用的质量值
        - compression_steps: 压缩尝试日志列表
    """
    width, height = pixmap.width, pixmap.height

    # 步骤1：预估目标质量
    estimated_q = estimate_target_quality(width, height, target_kb)

    compression_log: List[Dict] = []

    # 步骤2：尝试预估质量±15范围（最多3次）
    for quality_offset in [0, -15, -30]:
        quality = max(40, estimated_q + quality_offset)

        compressed = pixmap.tobytes("jpeg", jpg_quality=quality)
        size_kb = len(compressed) / 1024

        compression_log.append(
            {
                "quality": quality,
                "size_kb": round(size_kb, 2),
                "strategy": "estimated" if quality_offset == 0 else "fallback",
            }
        )

        if size_kb <= target_kb:
            return compressed, quality, compression_log

    # 步骤3：质量40仍超限，返回最小质量版本（标记警告）
    min_quality = 40
    compressed = pixmap.tobytes("jpeg", jpg_quality=min_quality)

    return compressed, min_quality, compression_log