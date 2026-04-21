# src/cli.py

import argparse
import os
import sys
from typing import Optional, List

from .config import Config
from .orchestrator import discover_pdf_files, process_single_page
from .image_processor import discover_image_files, process_image_batch
from .reporter import Reporter
from .memory_monitor import MemoryMonitor
from .converter import get_pdf_page_count


def _get_status_icon(status: str) -> str:
    """获取状态图标"""
    if status == "success":
        return "OK"
    if "warning" in status:
        return "WARN"
    return "FAIL"


def create_parser() -> argparse.ArgumentParser:
    """创建参数解析器（支持子命令）"""
    parser = argparse.ArgumentParser(
        description="图片处理工具集",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # 子命令
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # pdf-to-image 子命令
    pdf_parser = subparsers.add_parser("pdf-to-image", help="PDF转图片并压缩")
    pdf_parser.add_argument("input_dir", help="PDF文件夹路径")
    pdf_parser.add_argument("--dpi", type=int, default=300, help="渲染DPI（默认300）")
    pdf_parser.add_argument("--output", default="output", help="输出目录（默认output）")
    pdf_parser.add_argument("--max-size", type=int, default=200, help="目标大小KB（默认200）")
    pdf_parser.add_argument("--config", help="YAML配置文件路径")
    pdf_parser.add_argument("--workers", type=int, default=5, help="并行处理页数（默认5）")
    pdf_parser.add_argument("--quiet", action="store_true", help="静默模式")

    # compress-image 子命令
    img_parser = subparsers.add_parser("compress-image", help="压缩现有图片")
    img_parser.add_argument("input_dir", help="图片文件夹路径")
    img_parser.add_argument("--output", default="output", help="输出目录（默认output）")
    img_parser.add_argument("--max-size", type=int, default=200, help="目标大小KB（默认200）")
    img_parser.add_argument("--config", help="YAML配置文件路径")
    img_parser.add_argument("--quiet", action="store_true", help="静默模式")

    # 向后兼容的参数（仅用于选项，不添加 positional input_dir）
    parser.add_argument("--dpi", type=int, default=300, help="渲染DPI（默认300）")
    parser.add_argument("--output", default="output", help="输出目录（默认output）")
    parser.add_argument("--max-size", type=int, default=200, help="目标大小KB（默认200）")
    parser.add_argument("--config", help="YAML配置文件路径")
    parser.add_argument("--workers", type=int, default=5, help="并行处理页数（默认5）")
    parser.add_argument("--quiet", action="store_true", help="静默模式")

    return parser


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """解析命令行参数（支持向后兼容）"""
    if argv is None:
        argv = sys.argv[1:]

    parser = create_parser()
    commands = ["pdf-to-image", "compress-image"]

    # 检测是否使用了子命令
    if argv and argv[0] in commands:
        # 使用子命令解析
        return parser.parse_args(argv)
    else:
        # 向后兼容：无子命令时，将第一个参数作为 input_dir
        # 构造一个假的子命令参数然后解析
        # 首先提取 input_dir（第一个非选项参数）
        input_dir = None
        remaining_args = []
        i = 0
        while i < len(argv):
            arg = argv[i]
            if arg.startswith("--"):
                # 跳过选项及其值
                remaining_args.append(arg)
                i += 1
                if i < len(argv) and not argv[i].startswith("--"):
                    remaining_args.append(argv[i])
                    i += 1
            elif not arg.startswith("--") and input_dir is None:
                # 第一个非选项参数作为 input_dir
                input_dir = arg
                i += 1
            else:
                remaining_args.append(arg)
                i += 1

        # 使用 pdf-to-image 子命令解析（默认行为）
        if input_dir:
            new_argv = ["pdf-to-image", input_dir] + remaining_args
        else:
            # 没有 input_dir，直接解析（可能会出错）
            new_argv = ["pdf-to-image"] + remaining_args

        args = parser.parse_args(new_argv)
        # 标记为自动检测模式
        args.command = None
        return args


def handle_pdf_to_image(args: argparse.Namespace, config: Config) -> None:
    """处理PDF转图片命令"""
    output_dir = os.path.join(args.input_dir, config.get("output_dir"))
    config.set("output_dir", output_dir)

    pdf_files = discover_pdf_files(args.input_dir)

    if not pdf_files:
        print(f"未在 {args.input_dir} 找到PDF文件")
        return

    if not args.quiet:
        print(f"发现 {len(pdf_files)} 个PDF文件")

    reporter = Reporter(mode="pdf")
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
    reporter.generate_report(report_path, args.input_dir, output_dir, config)

    if not args.quiet:
        print(f"\n完成摘要:")
        print(f"  成功: {reporter.success_count}页")
        if reporter.warning_count > 0:
            print(f"  警告(超限): {reporter.warning_count}页")
        print(f"  失败: {reporter.failed_count}页")
        print(f"  总耗时: {round(sum(r['elapsed_ms'] for r in reporter.results)/1000, 2)}秒")
        print(f"\n详细报告: {report_path}")


def handle_compress_image(args: argparse.Namespace, config: Config) -> None:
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
    memory_monitor = MemoryMonitor(limit_percent=config.get("memory_limit_percent", 85))

    results = process_image_batch(args.input_dir, config, memory_monitor)

    for result in results:
        reporter.add_image_result(result)
        if not args.quiet:
            icon = _get_status_icon(result["status"])
            print(f"  [{icon}] {result['image_name']}: {result['compressed_size_kb']}KB")

    report_path = os.path.join(output_dir, config.get("report_file", "conversion_report.md"))
    reporter.generate_report(report_path, args.input_dir, output_dir, config)

    if not args.quiet:
        print(f"\n详细报告: {report_path}")


def main(argv: Optional[List[str]] = None) -> None:
    """主入口函数"""
    args = parse_args(argv)
    config = Config(config_file=args.config)
    config.apply_cli_args(args)

    # 自动检测命令（向后兼容）
    if args.command is None and args.input_dir:
        pdf_files = discover_pdf_files(args.input_dir)
        image_files = discover_image_files(args.input_dir)

        if pdf_files and not image_files:
            args.command = "pdf-to-image"
        elif image_files and not pdf_files:
            args.command = "compress-image"
        elif pdf_files:
            # 优先处理PDF
            args.command = "pdf-to-image"
        else:
            print(f"未找到可处理的文件")
            return

    # 路由到对应处理函数
    if args.command == "pdf-to-image":
        handle_pdf_to_image(args, config)
    elif args.command == "compress-image":
        handle_compress_image(args, config)


if __name__ == "__main__":
    main()