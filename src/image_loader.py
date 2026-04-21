# src/image_loader.py

"""图片加载模块：将常见图片格式转换为PyMuPDF Pixmap"""

import fitz  # PyMuPDF
from pathlib import Path
from typing import Tuple, Optional, List
from PIL import Image

__all__ = ["load_image_as_pixmap", "discover_image_files", "SUPPORTED_FORMATS"]

SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.webp'}


def load_image_as_pixmap(image_path: str) -> Tuple[Optional[fitz.Pixmap], dict]:
    """
    加载图片并转换为PyMuPDF Pixmap

    Args:
        image_path: 图片文件路径

    Returns:
        (pixmap, metadata) 或 (None, {"error": str})
    """
    path = Path(image_path)

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        return None, {"error": f"不支持的格式: {path.suffix}"}

    if not path.exists():
        return None, {"error": f"文件不存在: {image_path}"}

    try:
        img = Image.open(image_path)

        # 转换为RGB模式（PyMuPDF Pixmap要求）
        if img.mode != 'RGB':
            img = img.convert('RGB')

        # 获取图像数据
        width, height = img.size
        samples = img.tobytes()

        # 创建 Pixmap (alpha=0 表示无透明通道)
        pix = fitz.Pixmap(fitz.csRGB, width, height, samples, False)

        metadata = {
            "width": width,
            "height": height,
            "original_format": img.format or path.suffix.upper().replace('.', ''),
            "original_size_bytes": path.stat().st_size,
        }

        # 显式关闭 PIL Image 以释放内存
        img.close()

        return pix, metadata

    except Exception as e:
        return None, {"error": str(e)}


def discover_image_files(input_dir: str) -> List[str]:
    """
    发现目录中所有支持的图片文件

    Args:
        input_dir: 输入目录路径

    Returns:
        按文件名排序的图片路径列表
    """
    input_path = Path(input_dir)

    if not input_path.exists():
        return []

    if not input_path.is_dir():
        return []

    images = []

    for file in input_path.iterdir():
        if file.is_file() and file.suffix.lower() in SUPPORTED_FORMATS:
            images.append(str(file))

    return sorted(images)