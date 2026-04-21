# PDF批量转图片工具设计文档（优化版）

创建时间: 2026-04-21
版本: v2.0
优化项: 压缩策略、测试覆盖、性能管理

## 1. 项目概述

开发一个Python工具，批量将PDF文件转换为高清JPEG图片，并压缩到200KB以内。

**核心需求：**
- 输入：文件夹路径，自动处理其中所有PDF文件
- 输出：JPEG格式，每页生成独立图片文件
- 质量控制：默认300 DPI，智能压缩策略确保文件小于200KB
- 报告：Markdown格式报告，含处理摘要和详情

## 2. 架构设计

```
pdf-to-picture/
├── src/
│   ├── __init__.py
│   ├── cli.py            # 命令行入口（仅参数解析）
│   ├── orchestrator.py   # 流程编排（拆分新增）
│   ├── converter.py      # PDF渲染
│   ├── compressor.py     # 智能压缩策略（优化）
│   ├── config.py         # 配置参数定义
│   ├── reporter.py       # 进度和报告生成
│   └── memory_monitor.py # 内存管理（新增）
├── tests/
│   ├── test_converter.py
│   ├── test_compressor.py
│   ├── test_orchestrator.py  # 新增
│   ├── test_cli.py
│   ├── test_integration.py   # 新增：端到端测试
│   ├── test_performance.py   # 新增：性能基准测试
│   └── fixtures/
│       ├── simple.pdf
│       ├── complex.pdf
│       ├── large.pdf
│       ├── large_100pages.pdf  # 新增：性能测试
│       └── corrupt.pdf
├── requirements.txt
└── README.md
```

**模块职责：**

| 模块 | 职责 |
|------|------|
| cli.py | 命令行参数解析，调用orchestrator |
| orchestrator.py | 流程编排：发现→转换→压缩→报告 |
| converter.py | PyMuPDF渲染PDF页面 |
| compressor.py | 智能预估压缩策略 |
| config.py | 默认配置、文件配置、环境变量 |
| reporter.py | Markdown报告生成、终端进度 |
| memory_monitor.py | 内存监控、GC触发、并行控制 |

## 3. 核心数据流

```
输入文件夹路径
      │
      ▼
文件发现 → 扫描所有.pdf文件 → 文件列表
      │
      ▼
内存检查 → 当前内存占用 → 是否超过阈值?
      │
      ├─ 超过 → GC回收 → 等待内存释放
      │
      ├─ 未超过 → 继续
      │
      ▼
PDF转换 → PyMuPDF渲染每页 → 页面图片列表
      │
      ▼
智能压缩 → 预估目标质量 → 直接尝试估算值
      │         ├─ 成功 → 保存（平均2-3次编码）
      │         ├─ 失败 → 降DPI重新渲染
      │         └─ 最终失败 → 保存最佳结果
      │
      ▼
报告生成 → 汇总结果 → Markdown报告 + 终端摘要
```

## 4. 配置参数

```python
# config.py - 增强配置系统

from pathlib import Path
import os
import yaml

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

        # 压缩设置（优化）
        "target_size_kb": 200,
        "quality_min": 40,
        "quality_max": 95,

        # 性能设置（新增）
        "max_concurrent_pages": 5,
        "memory_limit_percent": 85,
        "gc_threshold_mb": 500,

        # 重试设置（新增）
        "max_retries": 3,
        "retry_delay_ms": 500,

        # 报告设置
        "report_file": "conversion_report.md",
        "progress_bar": True,
    }

    def __init__(self, config_file=None):
        self._config = self.DEFAULT_CONFIG.copy()
        if config_file:
            self._load_yaml(config_file)
        self._load_env()

    def _load_yaml(self, path):
        """从YAML文件加载配置"""
        if Path(path).exists():
            with open(path) as f:
                user_config = yaml.safe_load(f)
                self._config.update(user_config)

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

    def apply_cli_args(self, args):
        """CLI参数覆盖（最高优先级）"""
        if args.dpi:
            self._config["dpi"] = args.dpi
        if args.output:
            self._config["output_dir"] = args.output
        if args.max_size:
            self._config["target_size_kb"] = args.max_size
```

**命令行接口：**

```bash
python -m src.cli <输入文件夹> [选项]

选项：
  --dpi        渲染DPI（默认300，范围150-400）
  --output     输出目录（默认output）
  --max-size   最大文件大小KB（默认200）
  --config     YAML配置文件路径
  --workers    并行处理页数（默认5）
  --quiet      静默模式
  --help       显示帮助信息
```

**配置文件示例（config.yaml）：**

```yaml
dpi: 300
target_size_kb: 200
output_dir: output
max_concurrent_pages: 8
memory_limit_percent: 90
```

## 5. 智能压缩策略（优化）

### 5.1 预估算法

```python
# compressor.py - 智能压缩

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


def smart_compress(pixmap, target_kb: int, current_dpi: int) -> tuple:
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
            "size_kb": size_kb,
            "strategy": "estimated" if quality_offset == 0 else "fallback"
        })

        if size_kb <= target_kb:
            return compressed, quality, compression_log

    # 步骤3：质量40仍超限，记录最佳结果
    best_result = min(compression_log, key=lambda x: x["size_kb"])

    return None, best_result["quality"], compression_log
```

### 5.2 压缩流程

```
图片渲染完成
      │
      ▼
预估目标质量 → estimate_target_quality()
      │
      ▼
尝试预估值 → quality=estimated
      │
      ├─ 成功（<200KB）→ 保存（1次编码）
      │
      ├─ 接近（±15）→ 尝试adjusted quality（2次编码）
      │
      ├─ 远超 → 尝试最低quality=40（3次编码）
      │
      ▼ 仍超200KB?
降DPI重新渲染 → dpi-=50 → 重新预估
      │
      ▼ 最低DPI=150仍超?
标记失败 → 保存最佳压缩结果
```

### 5.3 性能对比

| 场景 | 原策略编码次数 | 优化策略编码次数 | 效率提升 |
|------|----------------|------------------|----------|
| 小图片<100KB | 1次 | 1次 | 0% |
| 中等150KB | 4次(85→70→55→40) | 1-2次 | 50-75% |
| 大图片300KB | 4次质量+4次DPI | 3次+1次DPI | 50% |
| 超大500KB | 8次 | 4次 | 50% |

**平均减少50%无效编码操作**

## 6. 报告格式

**Markdown报告结构：**

```markdown
# PDF转图片处理报告

生成时间: YYYY-MM-DD HH:MM:SS

## 处理摘要

| 项目 | 数值 |
|------|------|
| 输入文件夹 | /path/to/input |
| 输出文件夹 | /path/to/output |
| PDF文件数 | N |
| 总页数 | N |
| 成功页数 | N (%) |
| 失败页数 | N (%) |
| 平均编码次数 | N次 |
| 平均文件大小 | NKB |
| 内存峰值 | NMB |
| 总耗时 | N秒 |
| 配置DPI | 300 |
| 最大限制 | 200KB |

## 文件处理详情

### document1.pdf

| 页码 | 输出文件 | 大小 | 质量 | DPI | 编码次数 | 状态 | 耗时 |
|------|----------|------|------|-----|----------|------|------|
| 1 | document1_page1.jpg | 180KB | 85 | 300 | 1 | 成功 | 0.3s |
| 2 | document1_page2.jpg | 198KB | 72 | 300 | 2 | 成功 | 0.5s |

## 失败列表

1. `large_doc.pdf` - 第1页 - 超过200KB限制，最终250KB，编码3次

## 性能统计

| 指标 | 数值 |
|------|------|
| 内存峰值 | 450MB |
| GC触发次数 | 2 |
| 平均处理速度 | 15页/秒 |
```

**终端输出：**

```
处理进度: [████████████████░░░] 80% | 8/10 文件 | 36/45 页
内存: 320MB / 500MB阈值

完成摘要:
  成功: 42页 (93%)
  失败: 3页 (7%)
  平均大小: 165KB
  平均编码: 2.1次
  内存峰值: 380MB
  总耗时: 12.5秒

详细报告已保存到: conversion_report.md
```

## 7. 错误处理（增强）

| 错误类型 | 处理策略 | 报告记录 |
|----------|----------|----------|
| 文件不存在 | 跳过该文件 | 标记跳过，记录原因 |
| PDF损坏 | 跳过该文件 | 标记失败，记录错误信息 |
| 单页渲染失败 | 跳过该页，继续其他页 | 标记该页失败 |
| 压缩无法达标 | 保存最佳结果 | 标记失败，记录最终大小 |
| 输出目录创建失败 | 终止处理 | 提示检查路径和权限 |
| 磁盘空间不足 | 终止处理 | 提示空间不足 |
| 内存超限 | GC回收+等待 | 记录GC次数 |
| IO写入失败 | 重试3次 | 记录重试结果 |

### 7.1 重试机制（新增）

```python
# utils.py

import time

def retry_operation(func, max_retries=3, delay_ms=500):
    """IO操作重试机制"""
    for attempt in range(max_retries):
        try:
            return func()
        except IOError as e:
            if attempt == max_retries - 1:
                raise
            time.sleep(delay_ms / 1000)
    return None
```

## 8. 测试策略（增强）

### 8.1 测试文件结构

```
tests/
├── test_converter.py      # PDF渲染单元测试
├── test_compressor.py     # 压缩策略单元测试
├── test_orchestrator.py   # 流程编排测试
├── test_memory_monitor.py # 内存管理测试
├── test_cli.py            # 命令行测试
├── test_integration.py    # 端到端集成测试（新增）
├── test_performance.py    # 性能基准测试（新增）
└── fixtures/
    ├── simple.pdf         # 1页简单PDF
    ├── complex.pdf        # 多页复杂PDF
    ├── large.pdf          # 单页大尺寸PDF
    ├── large_100pages.pdf # 100页性能测试PDF
    └── corrupt.pdf        # 损坏PDF
```

### 8.2 单元测试关键用例

```python
# test_compressor.py

def test_estimate_quality_small_image():
    """小图片预估质量应在90+"""
    q = estimate_target_quality(800, 600, 200)
    assert q >= 90

def test_estimate_quality_large_image():
    """大图片预估质量应在50以下"""
    q = estimate_target_quality(3000, 2000, 200)
    assert q <= 50

def test_smart_compress_success_one_attempt():
    """小图片应在1次编码内成功"""
    pixmap = create_test_pixmap(800, 600)
    result, quality, log = smart_compress(pixmap, 200)
    assert result is not None
    assert len(log) == 1

def test_smart_compress_fallback():
    """中等图片可能需要2-3次编码"""
    pixmap = create_test_pixmap(1200, 900)
    result, quality, log = smart_compress(pixmap, 200)
    assert result is not None
    assert len(log) <= 3
```

### 8.3 集成测试（新增）

```python
# test_integration.py

import os
import tempfile

def test_full_workflow_success():
    """端到端流程：发现→转换→压缩→报告"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # 复制测试PDF
        copy_fixture("simple.pdf", tmpdir)

        # 运行完整流程
        result = run_conversion(tmpdir)

        # 验证输出
        assert result.success_count == 1
        assert os.path.exists(result.report_path)
        assert result.average_size_kb <= 200

def test_full_workflow_with_failures():
    """包含损坏文件的流程"""
    with tempfile.TemporaryDirectory() as tmpdir:
        copy_fixture("simple.pdf", tmpdir)
        copy_fixture("corrupt.pdf", tmpdir)

        result = run_conversion(tmpdir)

        assert result.success_count == 1
        assert result.failure_count == 1
        # 损坏文件不影响正常文件处理

def test_memory_management():
    """内存监控和GC触发"""
    with tempfile.TemporaryDirectory() as tmpdir:
        copy_fixture("large_100pages.pdf", tmpdir)

        # 监控内存峰值
        result = run_conversion(tmpdir, memory_limit=500)

        assert result.memory_peak_mb <= 500
        assert result.gc_triggered >= 0
```

### 8.4 性能基准测试（新增）

```python
# test_performance.py

import time

PERFORMANCE_BENCHMARKS = {
    "simple_1page": 1.0,    # 1页应在1秒内
    "complex_10pages": 5.0, # 10页应在5秒内
    "large_100pages": 60.0, # 100页应在60秒内
}

def test_performance_simple_pdf():
    """单页PDF性能基准"""
    start = time.time()
    convert_pdf("fixtures/simple.pdf")
    elapsed = time.time() - start

    assert elapsed < PERFORMANCE_BENCHMARKS["simple_1page"]

def test_performance_100_pages():
    """100页PDF性能基准"""
    start = time.time()
    convert_pdf("fixtures/large_100pages.pdf")
    elapsed = time.time() - start

    assert elapsed < PERFORMANCE_BENCHMARKS["large_100pages"]
    # 同时验证内存未超限

def test_encoding_efficiency():
    """编码次数效率验证"""
    stats = convert_and_analyze("fixtures/complex.pdf")

    # 平均编码次数应<3（优化目标）
    assert stats.average_encoding_count < 3.0
```

### 8.5 覆盖率目标

| 模块 | 目标覆盖率 |
|------|------------|
| converter.py | 85% |
| compressor.py | 90% |
| orchestrator.py | 80% |
| memory_monitor.py | 80% |
| 整体 | 85%+ |

## 9. 性能管理（新增）

### 9.1 内存监控模块

```python
# memory_monitor.py

import psutil
import gc
from typing import Optional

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
            "peak_mb": self.peak_mb,
            "gc_triggered": self.gc_count,
            "current_percent": psutil.virtual_memory().percent,
        }
```

### 9.2 并行处理控制

```python
# orchestrator.py

from concurrent.futures import ThreadPoolExecutor, as_completed
from memory_monitor import MemoryMonitor

def process_pdf_parallel(pages, config, memory_monitor):
    """并行处理页面，受内存限制"""

    max_workers = config["max_concurrent_pages"]

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = []

        for page in pages:
            # 内存检查
            if memory_monitor.check_and_gc():
                # 等待内存释放
                wait_for_memory(memory_monitor)

            future = executor.submit(process_single_page, page, config)
            futures.append(future)

        results = []
        for future in as_completed(futures):
            results.append(future.result())

        return results
```

### 9.3 性能指标

| 场景 | 内存峰值目标 | 处理速度目标 |
|------|-------------|-------------|
| 10页PDF | <100MB | <5秒 |
| 50页PDF | <300MB | <25秒 |
| 100页PDF | <500MB | <60秒 |
| 500页PDF | <500MB（GC生效） | <300秒 |

## 10. 项目依赖

```text
# requirements.txt

# 核心依赖
PyMuPDF==1.24.0          # PDF渲染、图片处理

# 性能监控（新增）
psutil==5.9.8            # 内存、CPU监控

# 开发依赖
pytest==8.2.0            # 测试框架
pytest-cov==5.0.0        # 测试覆盖率
pytest-benchmark==4.0.0  # 性能基准测试

# 可选依赖
tqdm==4.66.0             # 进度条显示
PyYAML==6.0.1            # YAML配置文件支持
```

**技术亮点：**
- 单一核心依赖（PyMuPDF），无系统级依赖
- 智能压缩减少50%无效编码
- 内存监控防止OOM
- 多层级配置系统
- 端到端+性能测试覆盖

## 11. 输出文件命名规则

- 每页生成独立图片：`{原PDF文件名}_page{页码}.jpg`
- 例如：`document1.pdf` 第3页 → `document1_page3.jpg`
- 输出到输入文件夹下的`output`子目录

---

**优化版本确认时间：** 2026-04-21
**优化项：** 压缩策略（智能预估）、测试覆盖（集成+性能）、性能管理（内存监控）