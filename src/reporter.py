# src/reporter.py

from datetime import datetime
from typing import List, Dict, Any, Optional


def _get_status_icon(status: str) -> str:
    """获取状态图标（共享函数）"""
    if status == "success":
        return "OK"
    if "warning" in status:
        return "WARN"
    return "FAIL"


class Reporter:
    """Markdown报告生成器"""

    def __init__(self, mode: str = "pdf"):
        self.results: List[Dict] = []
        self.start_time = datetime.now()
        self.mode = mode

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
        """添加PDF处理结果"""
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

    def add_image_result(self, result: Dict[str, Any]) -> None:
        """添加图片处理结果"""
        self.results.append(result)

    def generate_report(self, output_path: str, input_dir: str = "",
                        output_dir: str = "", config: dict = None):
        """生成Markdown报告"""
        if self.mode == "pdf":
            return self._generate_pdf_report(output_path, input_dir, output_dir, config)
        else:
            return self._generate_image_report(output_path, input_dir, output_dir, config)

    def _generate_pdf_report(self, output_path: str, input_dir: str = "",
                             output_dir: str = "", config: dict = None):
        """生成PDF处理报告"""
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

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        return output_path

    def _generate_image_report(self, output_path: str, input_dir: str = "",
                               output_dir: str = "", config: dict = None):
        """生成图片处理报告"""
        config = config or {}

        success = sum(1 for r in self.results if r["status"] == "success")
        warning = sum(1 for r in self.results if "warning" in r["status"])
        failed = sum(1 for r in self.results if "failed" in r["status"])

        total_original = sum(r.get("original_size_kb", 0) for r in self.results)
        total_compressed = sum(r.get("compressed_size_kb", 0) for r in self.results)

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
            "| 图片 | 原始大小 | 压缩后 | 质量 | 压缩率 | 状态 |",
            "|------|----------|--------|------|--------|------|",
        ]

        for r in self.results:
            icon = _get_status_icon(r["status"])
            lines.append(
                f"| {r.get('image_name', 'N/A')} | {r.get('original_size_kb', 0)}KB | "
                f"{r.get('compressed_size_kb', 0)}KB | {r.get('quality', 0)} | "
                f"{r.get('compression_ratio', 0)}% | {icon} |"
            )

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        return output_path