# PDF批量转图片工具设计文档

创建时间: 2026-04-21

## 1. 项目概述

开发一个Python工具，批量将PDF文件转换为高清JPEG图片，并压缩到200KB以内。

**核心需求：**
- 输入：文件夹路径，自动处理其中所有PDF文件
- 输出：JPEG格式，每页生成独立图片文件
- 质量控制：默认300 DPI，分步压缩策略确保文件小于200KB
- 报告：Markdown格式报告，含处理摘要和详情

## 2. 架构设计

```
pdf-to-picture/
├── src/
│   ├── __init__.py
│   ├── converter.py      # 核心转换逻辑
│   ├── compressor.py     # 图片压缩策略
│   ├── config.py         # 配置参数定义
│   ├── reporter.py       # 进度和报告生成
│   └── cli.py            # 命令行入口
├── tests/
│   ├── test_converter.py
│   ├── test_compressor.py
│   ├── test_cli.py
│   └── fixtures/         # 测试用例PDF文件
│       ├── simple.pdf
│       ├── complex.pdf
│       ├── large.pdf
│       └── corrupt.pdf
├── requirements.txt
└── README.md
```

**模块职责：**

| 模块 | 职责 |
|------|------|
| converter.py | PyMuPDF渲染PDF页面，提取图片 |
| compressor.py | 分步压缩策略（降质量→降DPI→失败） |
| config.py | 默认配置和参数定义 |
| reporter.py | Markdown报告生成、终端进度 |
| cli.py | 命令行入口、流程编排 |

## 3. 核心数据流

```
输入文件夹路径
      │
      ▼
文件发现 → 扫描所有.pdf文件 → 文件列表
      │
      ▼
PDF转换 → PyMuPDF渲染每页 → 页面图片列表（原始质量）
      │
      ▼
压缩检查 → 检查文件大小 → 是否超过200KB？
      │
      ├─ 未超过 → 直接保存
      │
      ├─ 超过 →
      │         降JPEG质量 (85→70→55→40)
      │              │
      │              ▼ 仍超过200KB?
      │         降DPI重新渲染 (300→250→200→150)
      │              │
      │              ▼ 仍超过200KB?
      │         标记失败，保存最佳结果
      │
      ▼
报告生成 → 汇总结果 → Markdown报告 + 终端摘要
```

## 4. 配置参数

```python
# config.py - 默认配置

DEFAULT_CONFIG = {
    # 输出设置
    "output_format": "jpeg",
    "output_dir": "output",

    # 质量设置
    "dpi": 300,
    "initial_quality": 85,
    "quality_steps": [85, 70, 55, 40],
    "dpi_steps": [300, 250, 200, 150],

    # 限制
    "max_file_size_kb": 200,

    # 报告设置
    "report_file": "conversion_report.md",
    "progress_bar": True,
}
```

**命令行接口：**

```bash
python -m src.cli <输入文件夹> [选项]

选项：
  --dpi        渲染DPI（默认300）
  --output     输出目录（默认output）
  --max-size   最大文件大小KB（默认200）
  --quiet      静默模式，不显示进度条
  --help       显示帮助信息
```

## 5. 压缩策略

**分步压缩顺序：**

1. **优先降质量**：JPEG质量参数从85逐步降到70→55→40，保持分辨率
2. **次之降DPI**：质量40仍超限，降低DPI重新渲染（300→250→200→150）
3. **失败边界**：DPI降到150仍超200KB，标记失败但保存最佳压缩结果

**实现要点：**
- 使用PyMuPDF的`jpeg_quality`参数控制压缩质量
- 需要降DPI时，重新调用`page.get_pixmap(dpi=new_dpi)`渲染
- 每步记录压缩参数，用于报告输出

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
| 总耗时 | N秒 |
| 配置DPI | 300 |
| 最大限制 | 200KB |

## 文件处理详情

### document1.pdf

| 页码 | 输出文件 | 大小 | 质量 | DPI | 压缩步骤 | 状态 | 耗时 |
|------|----------|------|------|-----|----------|------|------|
| 1 | document1_page1.jpg | 180KB | 85 | 300 | 无 | 成功 | 0.3s |
| 2 | document1_page2.jpg | 210KB | 70 | 300 | 降质量 | 成功 | 0.5s |

## 失败列表

1. `large_doc.pdf` - 第1页 - 超过200KB限制，最终250KB
```

**终端输出：**

```
处理进度: [████████████████░░░] 80% | 8/10 文件 | 36/45 页

完成摘要:
  成功: 42页 (93%)
  失败: 3页 (7%)
  平均大小: 165KB
  总耗时: 12.5秒

详细报告已保存到: conversion_report.md
```

## 7. 错误处理

| 错误类型 | 处理策略 | 报告记录 |
|----------|----------|----------|
| 文件不存在 | 跳过该文件 | 标记跳过，记录原因 |
| PDF损坏 | 跳过该文件 | 标记失败，记录错误信息 |
| 单页渲染失败 | 跳过该页，继续其他页 | 标记该页失败 |
| 压缩无法达标 | 保存最佳结果 | 标记失败，记录最终大小 |
| 输出目录创建失败 | 终止处理 | 提示检查路径和权限 |
| 磁盘空间不足 | 终止处理 | 提示空间不足 |

**核心原则：**
- 文件级错误：跳过单个文件，继续处理其他
- 页面级错误：跳过单页，不影响同一PDF其他页面
- 系统级错误：终止流程，提示用户
- 所有错误都记录在报告中

## 8. 测试策略

**测试文件结构：**

```
tests/
├── test_converter.py     # PDF转换测试
├── test_compressor.py    # 压缩策略测试
├── test_reporter.py      # 报告生成测试
├── test_cli.py           # 命令行测试
└── fixtures/             # 测试用例PDF
    ├── simple.pdf
    ├── complex.pdf
    ├── large.pdf
    └── corrupt.pdf
```

**关键测试用例：**

- 质量降级压缩：300KB图片应降质量到70%以下
- DPI降级：极大图片质量40仍超限，应降DPI
- 失败处理：无法压缩时标记失败但仍保存结果
- 错误恢复：损坏PDF跳过但不影响其他文件

**覆盖率目标：80%+**

## 9. 项目依赖

```text
# requirements.txt

# 核心依赖
PyMuPDF==1.24.0          # PDF渲染、图片处理、质量控制

# 开发依赖
pytest==8.2.0            # 测试框架
pytest-cov==5.0.0        # 测试覆盖率

# 可选依赖
tqdm==4.66.0             # 进度条显示
```

**技术亮点：**
- 单一核心依赖（PyMuPDF），无系统级依赖
- 纯Python实现，跨平台兼容（Windows/Linux/Mac）
- pip安装即可运行，无需额外配置

## 10. 输出文件命名规则

- 每页生成独立图片：`{原PDF文件名}_page{页码}.jpg`
- 例如：`document1.pdf` 第3页 → `document1_page3.jpg`
- 输出到输入文件夹下的`output`子目录

---

**设计确认时间：** 2026-04-21