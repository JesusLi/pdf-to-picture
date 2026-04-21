# src/reporter.py

from datetime import datetime
from typing import List, Dict


class Reporter:
    """Markdown报告生成器"""

    def __init__(self):
        self.results: List[Dict] = []
        self.start_time = datetime.now()

    @property
    def total_pages(self) -> int:
        return len(self.results)

    @property
    def success_count(self) -> int:
        # success + warning 都算作成功（文件已生成）
        return sum(1 for r in self.results
                   if r["status"] == "success" or r["status"].startswith("warning"))

    @property
    def warning_count(self) -> int:
        return sum(1 for r in self.results if r["status"].startswith("warning"))

    @property
    def failed_count(self) -> int:
        return sum(1 for r in self.results if r["status"].startswith("failed"))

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
            f"| 总页数 | {self.total_pages} |",
            f"| 成功页数 | {self.success_count} ({self.success_count*100//self.total_pages if self.total_pages>0 else 0}%) |",
            f"| 警告页数 | {self.warning_count} ({self.warning_count*100//self.total_pages if self.total_pages>0 else 0}%) |",
            f"| 失败页数 | {self.failed_count} ({self.failed_count*100//self.total_pages if self.total_pages>0 else 0}%) |",
            f"| 平均文件大小 | {round(sum(r['size_kb'] for r in self.results)/self.total_pages, 1) if self.total_pages>0 else 0}KB |",
            f"| 总耗时 | {round(sum(r['elapsed_ms'] for r in self.results)/1000, 2)}秒 |",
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
                lines.append(
                    f"| {p['page_num']} | {p['output_file']} | "
                    f"{round(p['size_kb'],1)}KB | {p['quality']} | "
                    f"{p['dpi']} | {p['encoding_count']} | "
                    f"{p['status']} | {round(p['elapsed_ms']/1000,2)}s |"
                )
            lines.append("")

        with open(output_path, 'w') as f:
            f.write('\n'.join(lines))