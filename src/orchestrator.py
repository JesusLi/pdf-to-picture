# src/orchestrator.py

import os
import time
from pathlib import Path
from typing import Dict

from .converter import render_pdf_page, get_pdf_page_count
from .compressor import smart_compress


def discover_pdf_files(input_dir: str) -> list:
    """发现目录中所有PDF文件"""
    pdf_files = []
    input_path = Path(input_dir)

    if not input_path.exists():
        return pdf_files

    for file in input_path.iterdir():
        if file.is_file() and file.suffix.lower() == '.pdf':
            pdf_files.append(str(file))

    return sorted(pdf_files)


def process_single_page(pdf_path: str, page_num: int, config) -> Dict:
    """处理单页PDF：渲染→压缩→保存

    Args:
        pdf_path: PDF文件路径
        page_num: 页码（0-indexed）
        config: 配置对象

    Returns:
        处理结果字典，包含状态、输出文件、大小等
    """
    start_time = time.time()

    result: Dict = {
        "pdf_name": os.path.basename(pdf_path),
        "page_num": page_num + 1,
        "status": "failed",
        "output_file": "",
        "size_kb": 0,
        "quality": 0,
        "dpi": config.get("dpi", 300),
        "encoding_count": 0,
        "elapsed_ms": 0,
    }

    try:
        # 渲染
        pixmap, dpi_used = render_pdf_page(
            pdf_path, page_num, config.get("dpi", 300)
        )

        if pixmap is None:
            result["elapsed_ms"] = int((time.time() - start_time) * 1000)
            return result

        # 压缩
        compressed, quality, log = smart_compress(
            pixmap, config.get("target_size_kb", 200)
        )

        # 检查是否超限（压缩器现在总是返回结果）
        final_size_kb = len(compressed) / 1024
        is_over_limit = final_size_kb > config.get("target_size_kb", 200)

        # 保存文件
        output_dir = config.get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)

        pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
        output_file = f"{pdf_name}_page{page_num + 1}.jpg"
        output_path = os.path.join(output_dir, output_file)

        with open(output_path, 'wb') as f:
            f.write(compressed)

        result["encoding_count"] = len(log)
        result["output_file"] = output_file
        result["size_kb"] = round(final_size_kb, 2)
        result["quality"] = quality

        if is_over_limit:
            result["status"] = "warning:over_size_limit"
        else:
            result["status"] = "success"

        result["elapsed_ms"] = int((time.time() - start_time) * 1000)
        return result

    except Exception as e:
        result["status"] = f"failed:{str(e)}"
        result["elapsed_ms"] = int((time.time() - start_time) * 1000)
        return result