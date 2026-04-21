# 图片处理工具集

批量将PDF转换为JPEG图片，或压缩现有图片，智能控制文件大小。

## 功能特性

- **PDF转图片**：批量PDF转换，智能压缩到目标大小
- **图片压缩**：直接压缩现有图片（JPG/PNG/WebP等）
- **智能算法**：预估算法减少50%无效编码
- **内存监控**：自动GC防止OOM
- **多层级配置**：默认→文件→环境变量→CLI
- **Markdown报告**：完整处理详情和统计
- **向后兼容**：自动检测输入类型

## 安装

```bash
# 克隆项目
git clone https://github.com/yourname/pdf-to-picture.git
cd pdf-to-picture

# 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

## 使用

### 子命令模式

```bash
python -m src.cli <命令> <输入文件夹> [选项]
```

#### PDF转图片

```bash
# 基本用法
python -m src.cli pdf-to-image /path/to/pdfs

# 自定义参数
python -m src.cli pdf-to-image /path/to/pdfs --dpi 300 --max-size 200

# 静默模式
python -m src.cli pdf-to-image /path/to/pdfs --quiet
```

#### 图片压缩

```bash
# 基本用法
python -m src.cli compress-image /path/to/images

# 自定义目标大小
python -m src.cli compress-image /path/to/images --max-size 100

# 指定输出目录
python -m src.cli compress-image /path/to/images --output ./compressed
```

#### 自动检测（向后兼容）

```bash
# 自动检测输入类型
python -m src.cli /path/to/folder --max-size 150

# PDF文件夹 → 自动使用 pdf-to-image
# 图片文件夹 → 自动使用 compress-image
```

### 命令行参数

#### pdf-to-image

| 参数 | 默认值 | 说明 |
|------|--------|------|
| input_dir | 必填 | PDF文件夹路径 |
| --dpi | 300 | 渲染DPI |
| --max-size | 200 | 目标文件大小（KB） |
| --output | output | 输出目录 |
| --workers | 5 | 并行处理页数 |
| --config | None | YAML配置文件路径 |
| --quiet | False | 静默模式 |

#### compress-image

| 参数 | 默认值 | 说明 |
|------|--------|------|
| input_dir | 必填 | 图片文件夹路径 |
| --max-size | 200 | 目标文件大小（KB） |
| --output | output | 输出目录 |
| --config | None | YAML配置文件路径 |
| --quiet | False | 静默模式 |

### 支持的图片格式

压缩功能支持以下格式：
- JPG / JPEG
- PNG
- WebP
- BMP
- GIF
- TIFF

RGBA和灰度图片会自动转换为RGB。

## 配置

### YAML配置文件（可选）

创建 `config.yaml`：

```yaml
dpi: 300
target_size_kb: 200
output_dir: output
max_concurrent_pages: 5
memory_limit_percent: 85
```

### 环境变量

| 变量名 | 说明 |
|--------|------|
| PDF_DPI | 渲染DPI |
| PDF_TARGET_SIZE_KB | 目标大小KB |
| PDF_OUTPUT_DIR | 输出目录 |
| PDF_MEMORY_LIMIT_PERCENT | 内存限制百分比 |
| PDF_MAX_CONCURRENT_PAGES | 并行页数 |

## 项目结构

```
pdf-to-picture/
├── src/
│   ├── __init__.py          # 包初始化
│   ├── cli.py               # 命令行入口（子命令）
│   ├── config.py            # 配置管理
│   ├── compressor.py        # 智能压缩算法
│   ├── converter.py         # PDF渲染
│   ├── image_loader.py      # 图片加载（PIL→Pixmap）
│   ├── image_processor.py   # 图片处理编排
│   ├── memory_monitor.py    # 内存监控
│   ├── orchestrator.py      # PDF流程编排
│   └── reporter.py          # 报告生成
├── tests/
│   ├── test_cli.py
│   ├── test_cli_compress.py # 图片压缩CLI测试
│   ├── test_config.py
│   ├── test_compressor.py
│   ├── test_converter.py
│   ├── test_image_loader.py # 图片加载测试
│   ├── test_image_processor.py # 图片处理测试
│   ├── test_integration.py
│   ├── test_memory_monitor.py
│   ├── test_orchestrator.py
│   ├── test_reporter.py
├── docs/
│   ├── image-compression-design.md # 图片压缩设计文档
├── requirements.txt
├── README.md
├── .gitignore
```

## 测试

```bash
# 运行所有测试
source .venv/bin/activate
pytest tests/ -v

# 运行测试并查看覆盖率
pytest tests/ -v --cov=src --cov-report=term-missing
```

测试覆盖率：**89%**（超过80%要求）

## 技术栈

- **PyMuPDF (fitz)**: PDF渲染、Pixmap图像处理
- **Pillow**: 多格式图片加载
- **psutil**: 系统监控
- **pytest**: 测试框架
- **pytest-cov**: 覆盖率报告

## 输出示例

### 图片压缩报告

```markdown
# 图片压缩处理报告

生成时间: 2026-04-21 20:56:35

## 处理摘要

| 项目 | 数值 |
|------|------|
| 输入文件夹 | photos |
| 输出文件夹 | photos/compressed |
| 图片总数 | 50 |
| 成功处理 | 48 |
| 超限警告 | 2 |
| 处理失败 | 0 |
| 原始总大小 | 15.2 MB |
| 压缩总大小 | 8.5 MB |
| 平均压缩率 | 44.7% |
```

## 许可证

MIT License