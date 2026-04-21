# PDF批量转图片工具

批量将PDF文件转换为JPEG图片，智能压缩到200KB以内。

## 功能特性

- **智能压缩**：预估算法减少50%无效编码
- **内存监控**：自动GC防止OOM
- **多层级配置**：默认->文件->环境变量->CLI
- **Markdown报告**：完整处理详情和统计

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

```bash
python -m src.cli <输入文件夹> [选项]

# 基本用法
python -m src.cli /path/to/pdfs

# 自定义参数
python -m src.cli /path/to/pdfs --dpi 250 --max-size 150 --output ./custom_output

# 静默模式
python -m src.cli /path/to/pdfs --quiet
```

### 命令行参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| input_dir | 必填 | PDF文件夹路径 |
| --dpi | 300 | 渲染DPI |
| --max-size | 200 | 目标文件大小（KB） |
| --output | output | 输出目录 |
| --config | None | YAML配置文件路径 |
| --quiet | False | 静默模式 |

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
| PDF_MAX_SIZE | 目标大小KB |
| PDF_OUTPUT_DIR | 输出目录 |

## 项目结构

```
pdf-to-picture/
|-- src/
|   |-- __init__.py      # 包初始化
|   |-- cli.py           # 命令行入口
|   |-- config.py        # 配置管理
|   |-- compressor.py    # 智能压缩
|   |-- converter.py     # PDF渲染
|   |-- memory_monitor.py # 内存监控
|   |-- orchestrator.py  # 流程编排
|   |-- reporter.py      # 报告生成
|-- tests/
|   |-- test_cli.py
|   |-- test_config.py
|   |-- test_compressor.py
|   |-- test_converter.py
|   |-- test_integration.py
|   |-- test_memory_monitor.py
|   |-- test_orchestrator.py
|   |-- test_reporter.py
|-- requirements.txt
|-- README.md
|-- .gitignore
```

## 测试

```bash
# 运行所有测试
.venv/bin/pytest tests/ -v

# 运行测试并查看覆盖率
.venv/bin/pytest tests/ -v --cov=src --cov-report=term-missing
```

## 技术栈

- **PyMuPDF (fitz)**: PDF渲染
- **Pillow**: 图片处理（备用）
- **psutil**: 系统监控
- **pytest**: 测试框架

## 许可证

MIT License