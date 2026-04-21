# 图片压缩功能设计文档

## 概述

为 `pdf-to-picture` 项目新增图片压缩功能，通过 CLI 子命令模式提供入口，复用现有的压缩算法和配置系统。

---

## 1. 架构分析

### 1.1 现有项目结构

```
pdf-to-picture/
├── src/
│   ├── cli.py           # CLI入口（argparse）
│   ├── config.py        # 多层级配置管理
│   ├── compressor.py    # 智能压缩算法
│   ├── converter.py     # PDF渲染
│   ├── orchestrator.py  # PDF流程编排
│   ├── reporter.py      # Markdown报告生成
│   └── memory_monitor.py # 内存监控
└── tests/
```

### 1.2 核心流程

```
CLI入口 (cli.py)
    │
    ▼
orchestrator.process_single_page()
    │
    ├── converter.render_pdf_page()  # PDF → Pixmap
    │
    ┼── compressor.smart_compress()   # Pixmap → JPEG bytes
    │
    ▼
保存文件 + 报告生成
```

### 1.3 可复用模块评估

| 模块 | 复用程度 | 说明 |
|------|----------|------|
| `compressor.py` | **高** | `smart_compress()` 接收 `fitz.Pixmap`，完全通用 |
| `config.py` | **高** | 配置层级、CLI参数映射、YAML加载均可复用 |
| `reporter.py` | **高** | 报告结构相同，仅字段名调整 |
| `memory_monitor.py` | **高** | 内存监控逻辑通用 |
| `orchestrator.py` | **中** | 需新增图片处理编排函数 |
| `converter.py` | **低** | PDF专用，需新增图片加载模块 |

---

## 2. 设计方案

### 2.1 CLI 子命令结构

使用 `argparse.subparsers` 实现多命令支持：

```bash
# 向后兼容（默认命令）
python -m src.cli <input_dir> [options]

# 显式子命令
python -m src.cli pdf-to-image <input_dir> [options]
python -m src.cli compress-image <input_dir> [options]
```

**命令参数对比**：

| 参数 | pdf-to-image | compress-image |
|------|--------------|----------------|
| `input_dir` | PDF文件夹 | 图片文件夹 |
| `--output` | 输出目录 | 输出目录 |
| `--max-size` | 目标大小KB | 目标大小KB |
| `--dpi` | ✓ (渲染DPI) | ✗ (无需) |
| `--config` | ✓ | ✓ |
| `--quiet` | ✓ | ✓ |

### 2.2 新增模块设计

#### 2.2.1 image_loader.py

**职责**：将常见图片格式转换为 PyMuPDF Pixmap

```python
# 核心函数签名

SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.webp'}

def load_image_as_pixmap(image_path: str) -> Tuple[fitz.Pixmap, dict]:
    """
    加载图片并转换为 Pixmap

    Args:
        image_path: 图片文件路径

    Returns:
        (pixmap, metadata) 元组
        metadata 包含: width, height, format, original_size_bytes
    """
    pass

def discover_image_files(input_dir: str) -> List[str]:
    """
    发现目录中的所有图片文件

    Returns:
        按名称排序的图片路径列表
    """
    pass
```

**实现要点**：
- 使用 PIL `Image.open()` 加载各种格式
- 转换为 RGB 模式（PyMuPDF 要求）
- 通过 `fitz.Pixmap()` 构造函数创建 Pixmap

#### 2.2.2 image_processor.py

**职责**：图片处理流程编排

```python
def process_single_image(image_path: str, config: Config) -> dict:
    """
    处理单张图片：加载 → 压缩 → 保存

    Args:
        image_path: 图片路径
        config: 配置对象

    Returns:
        {
            "image_name": str,
            "status": "success" | "warning:over_size_limit" | "failed",
            "original_size_kb": float,
            "compressed_size_kb": float,
            "quality": int,
            "compression_ratio": float,
            "elapsed_ms": int,
        }
    """
    pass
```

**流程**：
1. `load_image_as_pixmap()` 加载图片
2. `smart_compress()` 压缩（复用）
3. 保存为 `{name}_compressed.jpg`
4. 返回结果字典

### 2.3 数据流图

```
┌─────────────────────────────────────────────────────────────────────┐
│                         cli.py                                      │
│                                                                     │
│   subparsers                                                        │
│   ├── "pdf-to-image"  ──► handle_pdf_to_image()                     │
│   └── "compress-image" ──► handle_compress_image()                  │
└─────────────────────────────────────────────────────────────────────┘
                    │                           │
                    ▼                           ▼
┌─────────────────────────┐     ┌─────────────────────────────────────┐
│   orchestrator.py       │     │        image_processor.py           │
│   (PDF处理)             │     │        (图片处理)                   │
│                         │     │                                     │
│   discover_pdf_files()  │     │        discover_image_files()       │
│   process_single_page() │     │        process_single_image()       │
└─────────────────────────┘     └─────────────────────────────────────┘
                    │                           │
                    └───────────┬───────────────┘
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      compressor.py (复用)                           │
│                                                                     │
│   smart_compress(pixmap, target_kb) → (bytes, quality, log)        │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      reporter.py (扩展)                             │
│                                                                     │
│   mode="pdf"  ──► _generate_pdf_report()                            │
│   mode="image" ──► _generate_image_report()                         │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. 详细实现

### 3.1 image_loader.py 完整实现

```python
"""图片加载模块：将常见图片格式转换为PyMuPDF Pixmap"""

import fitz  # PyMuPDF
from pathlib import Path
from typing import Tuple, Optional, List
from PIL import Image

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
        if img.mode not in ('RGB', 'L'):
            img = img.convert('RGB')

        # 获取图像数据
        width, height = img.size
        samples = img.tobytes()

        # 创建 Pixmap
        if img.mode == 'RGB':
            pix = fitz.Pixmap(fitz.csRGB, width, height, samples)
        else:  # 'L' 灰度
            img_rgb = img.convert('RGB')
            pix = fitz.Pixmap(fitz.csRGB, width, height, img_rgb.tobytes())

        metadata = {
            "width": width,
            "height": height,
            "original_format": img.format or path.suffix.upper(),
            "original_size_bytes": path.stat().st_size,
        }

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
```

### 3.2 image_processor.py 完整实现

```python
"""图片处理编排模块"""

import os
import time
from typing import Dict, List

from .image_loader import load_image_as_pixmap, discover_image_files
from .compressor import smart_compress
from .memory_monitor import MemoryMonitor


def process_single_image(image_path: str, config) -> Dict:
    """
    处理单张图片：加载 → 压缩 → 保存

    Args:
        image_path: 图片路径
        config: 配置对象（支持 get() 方法）

    Returns:
        处理结果字典
    """
    start_time = time.time()

    result: Dict = {
        "image_name": os.path.basename(image_path),
        "status": "failed",
        "output_file": "",
        "original_size_kb": 0,
        "compressed_size_kb": 0,
        "quality": 0,
        "compression_ratio": 0,
        "elapsed_ms": 0,
    }

    try:
        pixmap, metadata = load_image_as_pixmap(image_path)

        if pixmap is None:
            result["elapsed_ms"] = int((time.time() - start_time) * 1000)
            return result

        original_size_bytes = metadata.get("original_size_bytes", 0)
        result["original_size_kb"] = round(original_size_bytes / 1024, 2)

        target_kb = config.get("target_size_kb", 200)
        compressed_bytes, quality, log = smart_compress(pixmap, target_kb)

        compressed_size_kb = len(compressed_bytes) / 1024
        is_over_limit = compressed_size_kb > target_kb

        output_dir = config.get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)

        image_name = os.path.splitext(os.path.basename(image_path))[0]
        output_file = f"{image_name}_compressed.jpg"
        output_path = os.path.join(output_dir, output_file)

        with open(output_path, 'wb') as f:
            f.write(compressed_bytes)

        result["output_file"] = output_file
        result["compressed_size_kb"] = round(compressed_size_kb, 2)
        result["quality"] = quality

        if result["original_size_kb"] > 0:
            ratio = (1 - compressed_size_kb / result["original_size_kb"]) * 100
            result["compression_ratio"] = round(ratio, 1)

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


def process_image_batch(
    input_dir: str,
    config,
    memory_monitor: MemoryMonitor = None
) -> List[Dict]:
    """
    批量处理图片
    """
    image_files = discover_image_files(input_dir)
    results = []

    for image_file in image_files:
        if memory_monitor:
            memory_monitor.check_and_gc()

        result = process_single_image(image_file, config)
        results.append(result)

    return results
```

### 3.3 cli.py 修改方案

```python
# 在现有 cli.py 中添加的内容

from .image_processor import discover_image_files, process_image_batch


def create_parser() -> argparse.ArgumentParser:
    """创建参数解析器（修改版）"""
    parser = argparse.ArgumentParser(
        description="图片处理工具集",
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # pdf-to-image 子命令
    pdf_parser = subparsers.add_parser("pdf-to-image", help="PDF转图片并压缩")
    pdf_parser.add_argument("input_dir", help="PDF文件夹路径")
    pdf_parser.add_argument("--dpi", type=int, default=300)
    pdf_parser.add_argument("--output", default="output")
    pdf_parser.add_argument("--max-size", type=int, default=200)
    pdf_parser.add_argument("--config")
    pdf_parser.add_argument("--quiet", action="store_true")

    # compress-image 子命令
    img_parser = subparsers.add_parser("compress-image", help="压缩现有图片")
    img_parser.add_argument("input_dir", help="图片文件夹路径")
    img_parser.add_argument("--output", default="output")
    img_parser.add_argument("--max-size", type=int, default=200)
    img_parser.add_argument("--config")
    img_parser.add_argument("--quiet", action="store_true")

    # 向后兼容参数
    parser.add_argument("input_dir", nargs="?")
    parser.add_argument("--dpi", type=int, default=300)
    parser.add_argument("--output", default="output")
    parser.add_argument("--max-size", type=int, default=200)
    parser.add_argument("--config")
    parser.add_argument("--quiet", action="store_true")

    return parser


def handle_compress_image(args, config):
    """处理图片压缩命令"""
    output_dir = os.path.join(args.input_dir, config.get("output_dir"))
    config.set("output_dir", output_dir)

    image_files = discover_image_files(args.input_dir)

    if not image_files:
        print(f"未在 {args.input_dir} 找到支持的图片文件")
        return

    if not args.quiet:
        print(f"发现 {len(image_files)} 个图片文件")

    reporter = Reporter(mode="image")
    memory_monitor = MemoryMonitor(limit_percent=85)

    results = process_image_batch(args.input_dir, config, memory_monitor)

    for result in results:
        reporter.add_result(result)
        if not args.quiet:
            icon = "✓" if result["status"] == "success" else "⚠" if "warning" in result["status"] else "✗"
            print(f"{icon} {result['image_name']}: {result['compressed_size_kb']}KB")

    report_path = os.path.join(output_dir, "report.md")
    reporter.generate_report(report_path, args.input_dir, output_dir, config)


def main(argv: list = None):
    """主入口"""
    parser = create_parser()
    args = parser.parse_args(argv)

    # 向后兼容：无子命令时自动检测
    if args.command is None and args.input_dir:
        pdf_files = discover_pdf_files(args.input_dir)
        image_files = discover_image_files(args.input_dir)

        if pdf_files and not image_files:
            args.command = "pdf-to-image"
        elif image_files and not pdf_files:
            args.command = "compress-image"
        elif pdf_files:
            args.command = "pdf-to-image"
        else:
            print(f"未找到可处理的文件")
            return

    config = Config(config_file=getattr(args, 'config', None))
    config.apply_cli_args(args)

    if args.command == "pdf-to-image":
        handle_pdf_to_image(args, config)
    elif args.command == "compress-image":
        handle_compress_image(args, config)
```

### 3.4 reporter.py 扩展

```python
# Reporter 类扩展

class Reporter:
    def __init__(self, mode: str = "pdf"):
        self.results = []
        self.start_time = datetime.now()
        self.mode = mode

    def generate_report(self, output_path, input_dir="", output_dir="", config=None):
        if self.mode == "pdf":
            return self._generate_pdf_report(output_path, input_dir, output_dir, config)
        else:
            return self._generate_image_report(output_path, input_dir, output_dir, config)

    def _generate_image_report(self, output_path, input_dir, output_dir, config):
        success = sum(1 for r in self.results if r["status"] == "success")
        warning = sum(1 for r in self.results if "warning" in r["status"])
        failed = sum(1 for r in self.results if "failed" in r["status"])

        total_original = sum(r["original_size_kb"] for r in self.results)
        total_compressed = sum(r["compressed_size_kb"] for r in self.results)

        avg_ratio = 0
        if total_original > 0:
            avg_ratio = round((1 - total_compressed / total_original) * 100, 1)

        lines = [
            "# 图片压缩处理报告",
            "",
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 处理摘要",
            "",
            "| 项目 | 数值 |",
            "|------|------|",
            f"| 输入文件夹 | {input_dir} |",
            f"| 输出文件夹 | {output_dir} |",
            f"| 图片总数 | {len(self.results)} |",
            f"| 成功处理 | {success} |",
            f"| 超限警告 | {warning} |",
            f"| 处理失败 | {failed} |",
            f"| 原始总大小 | {round(total_original, 2)} KB |",
            f"| 压缩总大小 | {round(total_compressed, 2)} KB |",
            f"| 平均压缩率 | {avg_ratio}% |",
            "",
            "## 处理详情",
            "",
            "| 图片 | 原始 | 压缩后 | 质量 | 压缩率 | 状态 |",
            "|------|------|--------|------|--------|------|",
        ]

        for r in self.results:
            icon = "✓" if r["status"] == "success" else "⚠" if "warning" in r["status"] else "✗"
            lines.append(
                f"| {r['image_name']} | {r['original_size_kb']}KB | "
                f"{r['compressed_size_kb']}KB | {r['quality']} | "
                f"{r['compression_ratio']}% | {icon} |"
            )

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        return output_path
```

---

## 4. 测试计划

### 4.1 新增测试文件

```
tests/
├── test_image_loader.py
├── test_image_processor.py
└── test_cli_compress.py
```

### 4.2 核心测试用例

- `load_image_as_pixmap()` - 支持 jpg/png/webp，转换 RGBA→RGB
- `discover_image_files()` - 正确过滤和排序
- `process_single_image()` - 压缩成功、超限警告、失败处理
- CLI 子命令 - 参数解析、向后兼容自动检测

---

## 5. 工作量估算

| 任务 | 预估时间 |
|------|----------|
| 创建 `image_loader.py` | 10 分钟 |
| 创建 `image_processor.py` | 15 分钟 |
| 修改 `cli.py` | 10 分钟 |
| 扩展 `reporter.py` | 5 分钟 |
| 编写基础测试 | 15 分钟 |
| **总计** | **55 分钟** |

---

## 6. 架构决策记录 (ADR)

### ADR-001: 子命令模式

**决策**: 使用 `argparse.subparsers` 实现多命令支持

**理由**:
- 单一入口点
- 功能分离清晰
- 向后兼容（自动检测输入类型）

---

### ADR-002: Pixmap 统一接口

**决策**: 图片处理通过 `fitz.Pixmap` 对象传递

**理由**:
- 完全复用 `compressor.smart_compress()`
- 最小化改动

---

### ADR-003: 模块分离

**决策**: 新增 `image_loader.py` 和 `image_processor.py`

**理由**:
- 单一职责原则
- `orchestrator.py` 保持专注 PDF
- 独立测试边界

---

## 7. 使用示例

```bash
# 压缩目录中的所有图片
python -m src.cli compress-image ./photos --max-size 100 --output ./compressed

# 自动检测输入类型
python -m src.cli ./mixed_folder --max-size 150

# 使用配置文件
python -m src.cli compress-image ./images --config settings.yaml
```

---

## 8. 依赖

新增依赖：`Pillow`（加载多种图片格式）

```bash
pip install Pillow
```

现有 `PyMuPDF` 已包含 Pixmap 支持。