"""配置模块 - 多层级配置加载"""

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

        # 压缩设置
        "target_size_kb": 200,
        "quality_min": 40,
        "quality_max": 95,

        # 性能设置
        "max_concurrent_pages": 5,
        "memory_limit_percent": 85,
        "gc_threshold_mb": 100,

        # 重试设置
        "max_retries": 3,
        "retry_delay_ms": 500,

        # 报告设置
        "report_file": "conversion_report.json",
        "progress_bar": True,
    }

    # 环境变量映射: env_name -> (config_key, converter)
    ENV_MAPPING = {
        "PDF_DPI": ("dpi", int),
        "PDF_TARGET_SIZE_KB": ("target_size_kb", int),
        "PDF_OUTPUT_DIR": ("output_dir", str),
        "PDF_MEMORY_LIMIT_PERCENT": ("memory_limit_percent", int),
        "PDF_MAX_CONCURRENT_PAGES": ("max_concurrent_pages", int),
    }

    def __init__(self, config_file: str | None = None):
        """初始化配置"""
        self._config = self.DEFAULT_CONFIG.copy()
        if config_file:
            self._load_yaml(config_file)
        self._load_env()

    def _load_yaml(self, path: str):
        """从YAML文件加载配置"""
        yaml_path = Path(path)
        if yaml_path.exists():
            with open(yaml_path, 'r', encoding='utf-8') as f:
                user_config = yaml.safe_load(f)
                if user_config:
                    self._config.update(user_config)

    def _load_env(self):
        """从环境变量加载配置"""
        for env_name, (config_key, converter) in self.ENV_MAPPING.items():
            if env_name in os.environ:
                value = os.environ[env_name]
                try:
                    self._config[config_key] = converter(value)
                except ValueError:
                    # 转换失败时跳过
                    pass

    def get(self, key: str, default=None):
        """获取配置值"""
        return self._config.get(key, default)

    def set(self, key: str, value):
        """设置配置值"""
        self._config[key] = value

    def apply_cli_args(self, args):
        """应用CLI参数覆盖（最高优先级）"""
        if hasattr(args, 'dpi') and args.dpi is not None:
            self._config["dpi"] = args.dpi
        if hasattr(args, 'output') and args.output is not None:
            self._config["output_dir"] = args.output
        if hasattr(args, 'max_size') and args.max_size is not None:
            self._config["target_size_kb"] = args.max_size