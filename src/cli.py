# src/cli.py

import argparse
import os
import sys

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
    parser.add_argument("--max-size", type=int, default=200, help="目标大小KB（默认200）")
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

            result = process_single_page(pdf_file, page_num, config)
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
    reporter.generate_report(report_path, args.input_dir, output_dir)

    print(f"\n完成摘要:")
    print(f"  成功: {reporter.success_count}页")
    if reporter.warning_count > 0:
        print(f"  警告(超限): {reporter.warning_count}页")
    print(f"  失败: {reporter.failed_count}页")
    print(f"  总耗时: {round(sum(r['elapsed_ms'] for r in reporter.results)/1000, 2)}秒")
    print(f"\n详细报告: {report_path}")


if __name__ == "__main__":
    main()