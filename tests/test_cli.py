# tests/test_cli.py

from src.cli import parse_args

def test_parse_args_default():
    """测试默认参数"""
    args = parse_args(["/input/dir"])

    assert args.input_dir == "/input/dir"
    assert args.dpi is None
    assert args.output is None
    assert args.max_size is None

def test_parse_args_custom():
    """测试自定义参数"""
    args = parse_args(["/input/dir", "--dpi", "250", "--output", "/custom", "--max-size", "150"])

    assert args.input_dir == "/input/dir"
    assert args.dpi == 250
    assert args.output == "/custom"
    assert args.max_size == 150