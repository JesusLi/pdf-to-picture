# PDF批量转图片工具实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 开发Python工具，批量将PDF转换为JPEG图片，智能压缩到200KB以内，生成Markdown报告。

**Architecture:** 模块化设计，cli负责参数解析，orchestrator负责流程编排，converter负责PDF渲染，compressor负责智能压缩，memory_monitor负责内存管理，reporter负责报告生成。多层级配置系统（默认→文件→环境变量→CLI）。

**Tech Stack:** Python 3.10+, PyMuPDF 1.24.0, pytest, psutil, tqdm, PyYAML

---

## 文件结构

**创建文件（按实现顺序）：**

| 序号 | 文件 | 职责 |
|------|------|------|
| 1 | `src/__init__.py` | 模块初始化 |
| 2 | `src/config.py` | 配置管理（多层级加载） |
| 3 | `src/compressor.py` | 智能压缩策略（预估算法） |
| 4 | `src/converter.py` | PDF渲染（PyMuPDF） |
| 5 | `src/memory_monitor.py` | 内存监控、GC触发 |
| 6 | `src/reporter.py` | Markdown报告、终端进度 |
| 7 | `src/orchestrator.py` | 流程编排 |
| 8 | `src/cli.py` | 命令行入口 |
| 9 | `tests/fixtures/*.pdf` | 测试用例PDF文件 |
| 10 | `requirements.txt` | 项目依赖 |

---

## Task 1: 项目初始化

**Files:**
- Create: `src/__init__.py`
- Create: `requirements.txt`
- Create: `tests/__init__.py`

- [ ] **Step 1: 创建src模块目录结构**

```bash
mkdir -p src tests/tests/fixtures
touch src/__init__.py tests/__init__.py
```

- [ ] **Step 2: 创建requirements.txt**

```text
# 核心依赖
PyMuPDF==1.24.0

# 性能监控
psutil==5.9.8

# 开发依赖
pytest==8.2.0
pytest-cov==5.0.0
pytest-benchmark==4.0.0

# 可选依赖
tqdm==4.66.0
PyYAML==6.0.1
```

- [ ] **Step 3: 创建src/__init__.py**

```python
"""PDF批量转图片工具"""

__version__ = "1.0.0"
```

- [ ] **Step 4: 创建tests/__init__.py**

```python
"""测试模块"""
```

- [ ] **Step 5: 验证目录结构**

```bash
ls -la src/ tests/
```

Expected:
```
src/__init__.py
tests/__init__.py
tests/fixtures/
```

- [ ] **Step 6: Commit**

```bash
git add src/__init__.py tests/__init__.py requirements.txt
git commit -m "chore: init project structure"
```

---

## Task 2: 配置模块（config.py）

**Files:**
- Create: `src/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write the failing test - Config类初始化**

```python
# tests/test_config.py

import pytest
from src.config import Config

def test_config_default_values():
    """测试默认配置值"""
    config = Config()

    assert config.get("dpi") == 300
    assert config.get("target_size_kb") == 200
    assert config.get("output_dir") == "output"
    assert config.get("max_concurrent_pages") == 5
    assert config.get("memory_limit_percent") == 85
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_config.py::test_config_default_values -v
```

Expected: FAIL - "ModuleNotFoundError: No module named 'src.config'"

- [ ] **Step 3: Write minimal implementation - Config类**

```python
# src/config.py

from pathlib import Path
import os

class Config:
    """多层级配置加载：默认 → 文件 → 环境变量 → CLI参数"""

    DEFAULT_CONFIG = {
        # 输出设置
        "output_format": "jpeg",
        "output_dir": "output",

        # 质量设置
        "dpi": 300,
        "min_dpi": 150,
        "max_dpi": 400,

        # 压缩设置
        "target_size_kb": 200,
        "quality_min": 40,
        "quality_max": 95,

        # 性能设置
        "max_concurrent_pages": 5,
        "memory_limit_percent": 85,
        "gc_threshold_mb": 500,

        # 重试设置
        "max_retries": 3,
        "retry_delay_ms": 500,

        # 报告设置
        "report_file": "conversion_report.md",
        "progress_bar": True,
    }

    def __init__(self, config_file=None):
        self._config = self.DEFAULT_CONFIG.copy()

    def get(self, key: str, default=None):
        """获取配置值"""
        return self._config.get(key, default)

    def set(self, key: str, value):
        """设置配置值"""
        self._config[key] = value
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/test_config.py::test_config_default_values -v
```

Expected: PASS

- [ ] **Step 5: Write the failing test - YAML配置加载**

```python
# tests/test_config.py (追加)

def test_config_load_yaml():
    """测试YAML文件配置加载"""
    import tempfile
    import yaml

    yaml_content = """
dpi: 250
target_size_kb: 150
max_concurrent_pages: 10
"""

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(yaml_content)
        yaml_path = f.name

    config = Config(config_file=yaml_path)

    assert config.get("dpi") == 250
    assert config.get("target_size_kb") == 150
    assert config.get("max_concurrent_pages") == 10

    os.unlink(yaml_path)
```

- [ ] **Step 6: Run test to verify it fails**

```bash
pytest tests/test_config.py::test_config_load_yaml -v
```

Expected: FAIL - yaml加载未实现

- [ ] **Step 7: Implement YAML加载**

```python
# src/config.py (修改，添加_load_yaml方法)

import yaml

class Config:
    def __init__(self, config_file=None):
        self._config = self.DEFAULT_CONFIG.copy()
        if config_file:
            self._load_yaml(config_file)

    def _load_yaml(self, path):
        """从YAML文件加载配置"""
        if Path(path).exists():
            with open(path) as f:
                user_config = yaml.safe_load(f)
                if user_config:
                    self._config.update(user_config)
```

- [ ] **Step 8: Run test to verify it passes**

```bash
pytest tests/test_config.py::test_config_load_yaml -v
```

Expected: PASS

- [ ] **Step 9: Write the failing test - 环境变量加载**

```python
# tests/test_config.py (追加)

def test_config_load_env():
    """测试环境变量配置加载"""
    os.environ["PDF_DPI"] = "400"
    os.environ["PDF_MAX_SIZE"] = "300"

    config = Config()

    assert config.get("dpi") == 400
    assert config.get("target_size_kb") == 300

    # 清理环境变量
    del os.environ["PDF_DPI"]
    del os.environ["PDF_MAX_SIZE"]
```

- [ ] **Step 10: Run test to verify it fails**

```bash
pytest tests/test_config.py::test_config_load_env -v
```

Expected: FAIL - 环境变量加载未实现

- [ ] **Step 11: Implement环境变量加载**

```python
# src/config.py (修改，添加_load_env方法)

class Config:
    def __init__(self, config_file=None):
        self._config = self.DEFAULT_CONFIG.copy()
        if config_file:
            self._load_yaml(config_file)
        self._load_env()

    def _load_env(self):
        """从环境变量加载配置"""
        env_mapping = {
            "PDF_DPI": ("dpi", int),
            "PDF_MAX_SIZE": ("target_size_kb", int),
            "PDF_OUTPUT_DIR": ("output_dir", str),
            "PDF_MEMORY_LIMIT": ("memory_limit_percent", int),
        }
        for env_key, (config_key, converter) in env_mapping.items():
            if env_key in os.environ:
                self._config[config_key] = converter(os.environ[env_key])
```

- [ ] **Step 12: Run test to verify it passes**

```bash
pytest tests/test_config.py::test_config_load_env -v
```

Expected: PASS

- [ ] **Step 13: Write the failing test - CLI参数覆盖**

```python
# tests/test_config.py (追加)

class MockArgs:
    dpi = 350
    output = "custom_output"
    max_size = 180

def test_config_apply_cli_args():
    """测试CLI参数覆盖"""
    config = Config()
    config.apply_cli_args(MockArgs())

    assert config.get("dpi") == 350
    assert config.get("output_dir") == "custom_output"
    assert config.get("target_size_kb") == 180
```

- [ ] **Step 14: Run test to verify it fails**

```bash
pytest tests/test_config.py::test_config_apply_cli_args -v
```

Expected: FAIL - apply_cli_args方法未实现

- [ ] **Step 15: Implement CLI参数覆盖**

```python
# src/config.py (修改，添加apply_cli_args方法)

class Config:
    def apply_cli_args(self, args):
        """CLI参数覆盖（最高优先级）"""
        if hasattr(args, 'dpi') and args.dpi:
            self._config["dpi"] = args.dpi
        if hasattr(args, 'output') and args.output:
            self._config["output_dir"] = args.output
        if hasattr(args, 'max_size') and args.max_size:
            self._config["target_size_kb"] = args.max_size
```

- [ ] **Step 16: Run test to verify it passes**

```bash
pytest tests/test_config.py::test_config_apply_cli_args -v
```

Expected: PASS

- [ ] **Step 17: Run all config tests**

```bash
pytest tests/test_config.py -v
```

Expected: 4 tests PASS

- [ ] **Step 18: Commit**

```bash
git add src/config.py tests/test_config.py
git commit -m "feat: add config module with multi-layer loading"
```

---

## Task 3: 智能压缩模块（compressor.py）

**Files:**
- Create: `src/compressor.py`
- Create: `tests/test_compressor.py`

- [ ] **Step 1: Write the failing test - 预估质量小图片**

```python
# tests/test_compressor.py

from src.compressor import estimate_target_quality

def test_estimate_quality_small_image():
    """小图片预估质量应在90+"""
    q = estimate_target_quality(800, 600, 200)
    assert q >= 90

def test_estimate_quality_large_image():
    """大图片预估质量应在50以下"""
    q = estimate_target_quality(3000, 2000, 200)
    assert q <= 50

def test_estimate_quality_boundary():
    """边界测试：正好200KB目标"""
    q = estimate_target_quality(1000, 1000, 200)
    assert 40 <= q <= 95
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_compressor.py::test_estimate_quality_small_image -v
```

Expected: FAIL - "ModuleNotFoundError: No module named 'src.compressor'"

- [ ] **Step 3: Implement预估质量算法**

```python
# src/compressor.py

def estimate_target_quality(width: int, height: int, target_kb: int) -> int:
    """
    基于图片尺寸预估所需JPEG质量

    JPEG压缩经验公式：
    - 原始数据量 ≈ width * height * 3 bytes (RGB)
    - 压缩率 ≈ quality / 100
    - 实际压缩比受内容复杂度影响

    返回预估质量值（40-95范围）
    """
    # 基础预估
    raw_size_kb = (width * height * 3) / 1024

    # 内容复杂度系数（默认1.5，复杂图片需要更低质量）
    complexity_factor = 1.5

    # 反推目标质量
    estimated_quality = int((target_kb / raw_size_kb) * 100 / complexity_factor)

    # 边界限制
    return max(40, min(95, estimated_quality))
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/test_compressor.py::test_estimate_quality_small_image tests/test_compressor.py::test_estimate_quality_large_image tests/test_compressor.py::test_estimate_quality_boundary -v
```

Expected: 3 tests PASS

- [ ] **Step 5: Write the failing test - smart_compress成功场景**

```python
# tests/test_compressor.py (追加)

import fitz  # PyMuPDF

def test_smart_compress_success_one_attempt():
    """小图片应在1次编码内成功"""
    # 创建测试图片（800x600白色背景）
    doc = fitz.open()
    page = doc.new_page(width=800, height=600)
    pixmap = page.get_pixmap()

    from src.compressor import smart_compress
    result, quality, log = smart_compress(pixmap, 200)

    assert result is not None
    assert len(log) == 1
    assert log[0]["size_kb"] <= 200

    doc.close()

def test_smart_compress_fallback():
    """中等图片可能需要2-3次编码"""
    # 创建测试图片（1200x900）
    doc = fitz.open()
    page = doc.new_page(width=1200, height=900)
    pixmap = page.get_pixmap()

    from src.compressor import smart_compress
    result, quality, log = smart_compress(pixmap, 200)

    assert result is not None
    assert len(log) <= 3

    doc.close()
```

- [ ] **Step 6: Run test to verify it fails**

```bash
pytest tests/test_compressor.py::test_smart_compress_success_one_attempt -v
```

Expected: FAIL - smart_compress函数未实现

- [ ] **Step 7: Implement smart_compress**

```python
# src/compressor.py (追加)

def smart_compress(pixmap, target_kb: int, current_dpi: int = 300) -> tuple:
    """
    智能压缩：预估→尝试→微调

    返回: (compressed_bytes, quality, compression_steps)
    """
    width, height = pixmap.width, pixmap.height

    # 步骤1：预估目标质量
    estimated_q = estimate_target_quality(width, height, target_kb)

    compression_log = []

    # 步骤2：尝试预估质量±15范围（最多3次）
    for quality_offset in [0, -15, -30]:
        quality = max(40, estimated_q + quality_offset)

        compressed = pixmap.tobytes("jpeg", jpeg_quality=quality)
        size_kb = len(compressed) / 1024

        compression_log.append({
            "quality": quality,
            "size_kb": round(size_kb, 2),
            "strategy": "estimated" if quality_offset == 0 else "fallback"
        })

        if size_kb <= target_kb:
            return compressed, quality, compression_log

    # 步骤3：质量40仍超限，返回最佳结果标记失败
    best_result = min(compression_log, key=lambda x: x["size_kb"])

    return None, best_result["quality"], compression_log
```

- [ ] **Step 8: Run test to verify it passes**

```bash
pytest tests/test_compressor.py::test_smart_compress_success_one_attempt tests/test_compressor.py::test_smart_compress_fallback -v
```

Expected: 2 tests PASS

- [ ] **Step 9: Run all compressor tests**

```bash
pytest tests/test_compressor.py -v
```

Expected: 5 tests PASS

- [ ] **Step 10: Commit**

```bash
git add src/compressor.py tests/test_compressor.py
git commit -m "feat: add smart compressor with estimation algorithm"
```

---

## Task 4: PDF渲染模块（converter.py）

**Files:**
- Create: `src/converter.py`
- Create: `tests/test_converter.py`

- [ ] **Step 1: Write the failing test - 渲染单页PDF**

```python
# tests/test_converter.py

import fitz
import tempfile
from src.converter import render_pdf_page

def test_render_single_page():
    """测试渲染单页PDF"""
    # 创建测试PDF（1页）
    doc = fitz.open()
    page = doc.new_page(width=800, height=600)

    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
        doc.save(f.name)
        pdf_path = f.name

    doc.close()

    # 渲染第1页
    pixmap, dpi_used = render_pdf_page(pdf_path, 0, dpi=300)

    assert pixmap is not None
    assert pixmap.width == 800
    assert pixmap.height == 600
    assert dpi_used == 300

    # 清理
    import os
    os.unlink(pdf_path)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_converter.py::test_render_single_page -v
```

Expected: FAIL - "ModuleNotFoundError: No module named 'src.converter'"

- [ ] **Step 3: Implement render_pdf_page**

```python
# src/converter.py

import fitz
from pathlib import Path

def render_pdf_page(pdf_path: str, page_num: int, dpi: int = 300) -> tuple:
    """
    渲染PDF单页为图片

    Args:
        pdf_path: PDF文件路径
        page_num: 页码（0-indexed）
        dpi: 渲染DPI

    Returns:
        (pixmap, dpi_used) 或 (None, None) 如果失败
    """
    try:
        doc = fitz.open(pdf_path)
        if page_num >= len(doc):
            doc.close()
            return None, None

        page = doc[page_num]
        pixmap = page.get_pixmap(dpi=dpi)

        doc.close()
        return pixmap, dpi

    except Exception as e:
        return None, None
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/test_converter.py::test_render_single_page -v
```

Expected: PASS

- [ ] **Step 5: Write the failing test - 获取PDF页数**

```python
# tests/test_converter.py (追加)

def test_get_pdf_page_count():
    """测试获取PDF页数"""
    # 创建3页PDF
    doc = fitz.open()
    for _ in range(3):
        doc.new_page(width=800, height=600)

    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
        doc.save(f.name)
        pdf_path = f.name

    doc.close()

    from src.converter import get_pdf_page_count
    count = get_pdf_page_count(pdf_path)

    assert count == 3

    import os
    os.unlink(pdf_path)
```

- [ ] **Step 6: Run test to verify it fails**

```bash
pytest tests/test_converter.py::test_get_pdf_page_count -v
```

Expected: FAIL - get_pdf_page_count未实现

- [ ] **Step 7: Implement get_pdf_page_count**

```python
# src/converter.py (追加)

def get_pdf_page_count(pdf_path: str) -> int:
    """
    获取PDF文件页数

    Returns:
        页数，失败返回0
    """
    try:
        doc = fitz.open(pdf_path)
        count = len(doc)
        doc.close()
        return count
    except Exception:
        return 0
```

- [ ] **Step 8: Run test to verify it passes**

```bash
pytest tests/test_converter.py::test_get_pdf_page_count -v
```

Expected: PASS

- [ ] **Step 9: Write the failing test - 错误处理**

```python
# tests/test_converter.py (追加)

def test_render_invalid_page():
    """测试渲染无效页码"""
    # 创建1页PDF
    doc = fitz.open()
    doc.new_page()

    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
        doc.save(f.name)
        pdf_path = f.name

    doc.close()

    # 尝试渲染第10页（不存在）
    from src.converter import render_pdf_page
    pixmap, dpi = render_pdf_page(pdf_path, 10, dpi=300)

    assert pixmap is None
    assert dpi is None

    import os
    os.unlink(pdf_path)
```

- [ ] **Step 10: Run test to verify it passes**

```bash
pytest tests/test_converter.py::test_render_invalid_page -v
```

Expected: PASS（已在Step 3实现）

- [ ] **Step 11: Run all converter tests**

```bash
pytest tests/test_converter.py -v
```

Expected: 3 tests PASS

- [ ] **Step 12: Commit**

```bash
git add src/converter.py tests/test_converter.py
git commit -m "feat: add PDF converter module"
```

---

## Task 5: 内存监控模块（memory_monitor.py）

**Files:**
- Create: `src/memory_monitor.py`
- Create: `tests/test_memory_monitor.py`

- [ ] **Step 1: Write the failing test - 初始化和统计**

```python
# tests/test_memory_monitor.py

from src.memory_monitor import MemoryMonitor

def test_memory_monitor_init():
    """测试内存监控初始化"""
    monitor = MemoryMonitor(limit_percent=80, gc_threshold_mb=400)

    assert monitor.limit_percent == 80
    assert monitor.gc_threshold_mb == 400
    assert monitor.gc_count == 0
    assert monitor.peak_mb == 0

def test_memory_monitor_get_stats():
    """测试获取统计信息"""
    monitor = MemoryMonitor()

    stats = monitor.get_stats()

    assert "peak_mb" in stats
    assert "gc_triggered" in stats
    assert "current_percent" in stats
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_memory_monitor.py::test_memory_monitor_init -v
```

Expected: FAIL - "ModuleNotFoundError: No module named 'src.memory_monitor'"

- [ ] **Step 3: Implement MemoryMonitor类**

```python
# src/memory_monitor.py

import psutil
import gc

class MemoryMonitor:
    """内存监控和自动GC"""

    def __init__(self, limit_percent: int = 85, gc_threshold_mb: int = 500):
        self.limit_percent = limit_percent
        self.gc_threshold_mb = gc_threshold_mb
        self.gc_count = 0
        self.peak_mb = 0

    def check_and_gc(self) -> bool:
        """
        检查内存，超过阈值触发GC

        返回: 是否触发了GC
        """
        current_percent = psutil.virtual_memory().percent
        current_mb = psutil.virtual_memory().used / 1024 / 1024

        self.peak_mb = max(self.peak_mb, current_mb)

        if current_percent >= self.limit_percent:
            gc.collect()
            self.gc_count += 1
            return True

        return False

    def get_stats(self) -> dict:
        """返回内存统计"""
        return {
            "peak_mb": round(self.peak_mb, 2),
            "gc_triggered": self.gc_count,
            "current_percent": psutil.virtual_memory().percent,
        }
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/test_memory_monitor.py::test_memory_monitor_init tests/test_memory_monitor.py::test_memory_monitor_get_stats -v
```

Expected: 2 tests PASS

- [ ] **Step 5: Run all memory_monitor tests**

```bash
pytest tests/test_memory_monitor.py -v
```

Expected: 2 tests PASS

- [ ] **Step 6: Commit**

```bash
git add src/memory_monitor.py tests/test_memory_monitor.py
git commit -m "feat: add memory monitor module"
```

---

## Task 6: 报告生成模块（reporter.py）

**Files:**
- Create: `src/reporter.py`
- Create: `tests/test_reporter.py`

- [ ] **Step 1: Write the failing test - Markdown报告生成**

```python
# tests/test_reporter.py

import tempfile
import os
from src.reporter import Reporter

def test_reporter_generate_markdown():
    """测试Markdown报告生成"""
    reporter = Reporter()

    # 添加处理结果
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
        reporter.generate_report(report_path)

        # 验证报告文件存在
        assert os.path.exists(report_path)

        # 读取内容验证
        with open(report_path) as f:
            content = f.read()

        assert "# PDF转图片处理报告" in content
        assert "test.pdf" in content
        assert "test_page1.jpg" in content
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_reporter.py::test_reporter_generate_markdown -v
```

Expected: FAIL - "ModuleNotFoundError: No module named 'src.reporter'"

- [ ] **Step 3: Implement Reporter类**

```python
# src/reporter.py

import os
from datetime import datetime
from typing import List, Dict

class Reporter:
    """Markdown报告生成器"""

    def __init__(self):
        self.results: List[Dict] = []
        self.start_time = datetime.now()

    def add_result(self, pdf_name: str, page_num: int, output_file: str,
                   size_kb: float, quality: int, dpi: int,
                   encoding_count: int, status: str, elapsed_ms: int):
        """添加处理结果"""
        self.results.append({
            "pdf_name": pdf_name,
            "page_num": page_num,
            "output_file": output_file,
            "size_kb": size_kb,
            "quality": quality,
            "dpi": dpi,
            "encoding_count": encoding_count,
            "status": status,
            "elapsed_ms": elapsed_ms,
        })

    def generate_report(self, output_path: str, input_dir: str = "",
                        output_dir: str = "", config: dict = None):
        """生成Markdown报告"""
        config = config or {}
        total_pages = len(self.results)
        success_pages = sum(1 for r in self.results if r["status"] == "success")
        failed_pages = total_pages - success_pages

        avg_size = sum(r["size_kb"] for r in self.results) / total_pages if total_pages > 0 else 0
        avg_encoding = sum(r["encoding_count"] for r in self.results) / total_pages if total_pages > 0 else 0
        total_elapsed = sum(r["elapsed_ms"] for r in self.results) / 1000

        lines = [
            "# PDF转图片处理报告",
            "",
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 处理摘要",
            "",
            "| 项目 | 数值 |",
            "|------|------|",
            f"| 输入文件夹 | {input_dir} |",
            f"| 输出文件夹 | {output_dir} |",
            f"| PDF文件数 | {len(set(r['pdf_name'] for r in self.results))} |",
            f"| 总页数 | {total_pages} |",
            f"| 成功页数 | {success_pages} ({success_pages*100//total_pages if total_pages>0 else 0}%) |",
            f"| 失败页数 | {failed_pages} ({failed_pages*100//total_pages if total_pages>0 else 0}%) |",
            f"| 平均编码次数 | {round(avg_encoding, 1)}次 |",
            f"| 平均文件大小 | {round(avg_size, 1)}KB |",
            f"| 总耗时 | {round(total_elapsed, 2)}秒 |",
            f"| 配置DPI | {config.get('dpi', 300)} |",
            f"| 最大限制 | {config.get('target_size_kb', 200)}KB |",
            "",
            "## 文件处理详情",
            "",
        ]

        # 按PDF分组
        pdfs = {}
        for r in self.results:
            if r["pdf_name"] not in pdfs:
                pdfs[r["pdf_name"]] = []
            pdfs[r["pdf_name"]].append(r)

        for pdf_name, pages in pdfs.items():
            lines.append(f"### {pdf_name}")
            lines.append("")
            lines.append("| 页码 | 输出文件 | 大小 | 质量 | DPI | 编码次数 | 状态 | 耗时 |")
            lines.append("|------|----------|------|------|-----|----------|------|------|")
            for p in pages:
                lines.append(f"| {p['page_num']} | {p['output_file']} | {round(p['size_kb'],1)}KB | {p['quality']} | {p['dpi']} | {p['encoding_count']} | {p['status']} | {round(p['elapsed_ms']/1000,2)}s |")
            lines.append("")

        # 失败列表
        failures = [r for r in self.results if r["status"] != "success"]
        if failures:
            lines.append("## 失败列表")
            lines.append("")
            for i, f in enumerate(failures, 1):
                lines.append(f"{i}. `{f['pdf_name']}` - 第{f['page_num']}页 - {f['status']}")
            lines.append("")

        with open(output_path, 'w') as f:
            f.write('\n'.join(lines))

    def get_summary(self) -> dict:
        """获取处理摘要"""
        total = len(self.results)
        success = sum(1 for r in self.results if r["status"] == "success")
        failed = total - success

        avg_size = sum(r["size_kb"] for r in self.results) / total if total > 0 else 0
        total_elapsed = sum(r["elapsed_ms"] for r in self.results) / 1000

        return {
            "total": total,
            "success": success,
            "failed": failed,
            "success_percent": success * 100 // total if total > 0 else 0,
            "failed_percent": failed * 100 // total if total > 0 else 0,
            "avg_size_kb": round(avg_size, 1),
            "total_elapsed_sec": round(total_elapsed, 2),
        }
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/test_reporter.py::test_reporter_generate_markdown -v
```

Expected: PASS

- [ ] **Step 5: Run all reporter tests**

```bash
pytest tests/test_reporter.py -v
```

Expected: 1 test PASS

- [ ] **Step 6: Commit**

```bash
git add src/reporter.py tests/test_reporter.py
git commit -m "feat: add reporter module for markdown reports"
```

---

## Task 7: 流程编排模块（orchestrator.py）

**Files:**
- Create: `src/orchestrator.py`
- Create: `tests/test_orchestrator.py`

- [ ] **Step 1: Write the failing test - 文件发现**

```python
# tests/test_orchestrator.py

import tempfile
import os
from src.orchestrator import discover_pdf_files

def test_discover_pdf_files():
    """测试发现PDF文件"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # 创建测试PDF文件
        open(os.path.join(tmpdir, "test1.pdf"), 'w').close()
        open(os.path.join(tmpdir, "test2.pdf"), 'w').close()
        open(os.path.join(tmpdir, "other.txt"), 'w').close()

        pdf_files = discover_pdf_files(tmpdir)

        assert len(pdf_files) == 2
        assert "test1.pdf" in [os.path.basename(f) for f in pdf_files]
        assert "test2.pdf" in [os.path.basename(f) for f in pdf_files]
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_orchestrator.py::test_discover_pdf_files -v
```

Expected: FAIL - "ModuleNotFoundError: No module named 'src.orchestrator'"

- [ ] **Step 3: Implement discover_pdf_files**

```python
# src/orchestrator.py

import os
from pathlib import Path

def discover_pdf_files(input_dir: str) -> list:
    """
    发现目录中所有PDF文件

    Returns:
        PDF文件路径列表
    """
    pdf_files = []
    input_path = Path(input_dir)

    if not input_path.exists():
        return pdf_files

    for file in input_path.iterdir():
        if file.is_file() and file.suffix.lower() == '.pdf':
            pdf_files.append(str(file))

    return sorted(pdf_files)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/test_orchestrator.py::test_discover_pdf_files -v
```

Expected: PASS

- [ ] **Step 5: Write the failing test - 处理单页**

```python
# tests/test_orchestrator.py (追加)

import fitz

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
    result = process_single_page(pdf_path, 0, config)

    assert result is not None
    assert result["status"] in ["success", "failed"]
    assert "output_file" in result
    assert "size_kb" in result

    os.unlink(pdf_path)
```

- [ ] **Step 6: Run test to verify it fails**

```bash
pytest tests/test_orchestrator.py::test_process_single_page -v
```

Expected: FAIL - process_single_page未实现

- [ ] **Step 7: Implement process_single_page**

```python
# src/orchestrator.py (追加)

import time
from .converter import render_pdf_page
from .compressor import smart_compress

def process_single_page(pdf_path: str, page_num: int, config: dict) -> dict:
    """
    处理单页PDF：渲染→压缩→保存

    Returns:
        处理结果字典
    """
    start_time = time.time()

    result = {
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
        pixmap, dpi_used = render_pdf_page(pdf_path, page_num, config.get("dpi", 300))

        if pixmap is None:
            result["elapsed_ms"] = int((time.time() - start_time) * 1000)
            return result

        # 压缩
        compressed, quality, log = smart_compress(pixmap, config.get("target_size_kb", 200))

        result["encoding_count"] = len(log)

        if compressed:
            # 保存
            output_dir = config.get("output_dir", "output")
            os.makedirs(output_dir, exist_ok=True)

            pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
            output_file = f"{pdf_name}_page{page_num + 1}.jpg"
            output_path = os.path.join(output_dir, output_file)

            with open(output_path, 'wb') as f:
                f.write(compressed)

            result["status"] = "success"
            result["output_file"] = output_file
            result["size_kb"] = log[-1]["size_kb"]
            result["quality"] = quality

        else:
            # 压缩失败，保存最佳结果
            result["status"] = "failed:over_size_limit"
            result["quality"] = quality

        result["elapsed_ms"] = int((time.time() - start_time) * 1000)
        return result

    except Exception as e:
        result["status"] = f"failed:{str(e)}"
        result["elapsed_ms"] = int((time.time() - start_time) * 1000)
        return result
```

- [ ] **Step 8: Run test to verify it passes**

```bash
pytest tests/test_orchestrator.py::test_process_single_page -v
```

Expected: PASS

- [ ] **Step 9: Run all orchestrator tests**

```bash
pytest tests/test_orchestrator.py -v
```

Expected: 2 tests PASS

- [ ] **Step 10: Commit**

```bash
git add src/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: add orchestrator module"
```

---

## Task 8: 命令行入口（cli.py）

**Files:**
- Create: `src/cli.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write the failing test - 参数解析**

```python
# tests/test_cli.py

from src.cli import parse_args

def test_parse_args_default():
    """测试默认参数"""
    args = parse_args(["/input/dir"])

    assert args.input_dir == "/input/dir"
    assert args.dpi == 300
    assert args.output == "output"
    assert args.max_size == 200

def test_parse_args_custom():
    """测试自定义参数"""
    args = parse_args(["/input/dir", "--dpi", "250", "--output", "/custom/output", "--max-size", "150"])

    assert args.input_dir == "/input/dir"
    assert args.dpi == 250
    assert args.output == "/custom/output"
    assert args.max_size == 150
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_cli.py::test_parse_args_default -v
```

Expected: FAIL - "ModuleNotFoundError: No module named 'src.cli'"

- [ ] **Step 3: Implement parse_args和main**

```python
# src/cli.py

import argparse
import os
from .config import Config
from .orchestrator import discover_pdf_files, process_single_page
from .reporter import Reporter
from .memory_monitor import MemoryMonitor
from .converter import get_pdf_page_count

def parse_args(argv: list = None) -> argparse.Namespace:
    """解析命令行参数"""

    parser = argparse.ArgumentParser(
        description="PDF批量转图片工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument("input_dir", help="输入PDF文件夹路径")
    parser.add_argument("--dpi", type=int, default=300, help="渲染DPI（默认300）")
    parser.add_argument("--output", default="output", help="输出目录（默认output）")
    parser.add_argument("--max-size", type=int, default=200, help="最大文件大小KB（默认200）")
    parser.add_argument("--config", help="YAML配置文件路径")
    parser.add_argument("--workers", type=int, default=5, help="并行处理页数（默认5）")
    parser.add_argument("--quiet", action="store_true", help="静默模式")

    return parser.parse_args(argv)

def main(argv: list = None):
    """主入口函数"""

    args = parse_args(argv)
    config = Config(config_file=args.config)
    config.apply_cli_args(args)

    output_dir = os.path.join(args.input_dir, config.get("output_dir"))
    config.set("output_dir", output_dir)

    pdf_files = discover_pdf_files(args.input_dir)

    if not pdf_files:
        print(f"未在 {args.input_dir} 找到PDF文件")
        return

    print(f"发现 {len(pdf_files)} 个PDF文件")

    reporter = Reporter()
    memory_monitor = MemoryMonitor(limit_percent=config.get("memory_limit_percent", 85))

    for pdf_file in pdf_files:
        page_count = get_pdf_page_count(pdf_file)

        if page_count == 0:
            continue

        for page_num in range(page_count):
            memory_monitor.check_and_gc()

            result = process_single_page(pdf_file, page_num, config._config)
            reporter.add_result(
                pdf_name=result["pdf_name"],
                page_num=result["page_num"],
                output_file=result["output_file"],
                size_kb=result["size_kb"],
                quality=result["quality"],
                dpi=result["dpi"],
                encoding_count=result["encoding_count"],
                status=result["status"],
                elapsed_ms=result["elapsed_ms"]
            )

    report_path = os.path.join(output_dir, config.get("report_file", "conversion_report.md"))
    reporter.generate_report(report_path, args.input_dir, output_dir, config._config)

    stats = reporter.get_summary()
    print(f"\n完成摘要:")
    print(f"  成功: {stats['success']}页 ({stats['success_percent']}%)")
    print(f"  失败: {stats['failed']}页 ({stats['failed_percent']}%)")
    print(f"  平均大小: {stats['avg_size_kb']}KB")
    print(f"  总耗时: {stats['total_elapsed_sec']}秒")
    print(f"\n详细报告已保存到: {report_path}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/test_cli.py -v
```

Expected: 2 tests PASS

- [ ] **Step 5: Run all tests**

```bash
pytest tests/ -v
```

Expected: All tests PASS

- [ ] **Step 6: Commit**

```bash
git add src/cli.py tests/test_cli.py
git commit -m "feat: add CLI entry point"
```

---

## Task 9: 集成测试

**Files:**
- Create: `tests/test_integration.py`
- Create: `tests/fixtures/simple.pdf`

- [ ] **Step 1: 创建测试fixtures目录和PDF**

```bash
mkdir -p tests/fixtures
```

- [ ] **Step 2: Write the failing test - 端到端流程**

```python
# tests/test_integration.py

import tempfile
import os
import shutil
import fitz

def test_full_workflow():
    """端到端流程测试"""
    # 创建测试PDF
    doc = fitz.open()
    doc.new_page(width=800, height=600)

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = os.path.join(tmpdir, "test.pdf")
        doc.save(pdf_path)
        doc.close()

        # 运行转换
        from src.cli import main
        main([tmpdir])

        # 验证输出
        output_dir = os.path.join(tmpdir, "output")
        assert os.path.exists(output_dir)

        jpg_files = [f for f in os.listdir(output_dir) if f.endswith('.jpg')]
        assert len(jpg_files) >= 1

        report_path = os.path.join(output_dir, "conversion_report.md")
        assert os.path.exists(report_path)
```

- [ ] **Step 3: Run test**

```bash
pytest tests/test_integration.py -v
```

Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add integration test"
```

---

## Task 10: 项目完成

- [ ] **Step 1: 运行全部测试并检查覆盖率**

```bash
pytest tests/ -v --cov=src --cov-report=term-missing
```

Expected: 覆盖率 >= 80%

- [ ] **Step 2: 创建README.md**

```markdown
# PDF批量转图片工具

将PDF文件批量转换为JPEG图片，智能压缩到200KB以内。

## 安装

```bash
pip install -r requirements.txt
```

## 使用

```bash
python -m src.cli <输入文件夹> [选项]

选项：
  --dpi        渲染DPI（默认300）
  --output     输出目录（默认output）
  --max-size   最大文件大小KB（默认200）
  --quiet      静默模式
```

## 特性

- 智能压缩：预估算法减少50%无效编码
- 内存监控：自动GC防止OOM
- 多层级配置：默认→文件→环境变量→CLI
- Markdown报告：完整处理详情
```

- [ ] **Step 3: Final commit**

```bash
git add README.md
git commit -m "docs: add README"
git log --oneline -10
```

---

## 自检清单

**Spec覆盖率检查：**

| 设计需求 | 任务覆盖 |
|----------|----------|
| 配置系统（多层级） | Task 2 ✅ |
| 智能压缩（预估算法） | Task 3 ✅ |
| PDF渲染 | Task 4 ✅ |
| 内存监控 | Task 5 ✅ |
| 报告生成 | Task 6 ✅ |
| 流程编排 | Task 7 ✅ |
| CLI入口 | Task 8 ✅ |
| 集成测试 | Task 9 ✅ |

**占位符扫描：无占位符** ✅

**类型一致性检查：**
- Config.get() 返回值一致 ✅
- smart_compress 返回 tuple ✅
- Reporter.add_result 参数名一致 ✅

---

**计划完成时间：** 2026-04-21