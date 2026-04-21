"""Config模块测试"""

import pytest
import os
import tempfile


class TestConfigDefaultValues:
    """测试Config默认值"""

    def test_config_default_values(self):
        """测试默认配置值"""
        from src.config import Config

        config = Config()

        assert config.get("dpi") == 300
        assert config.get("target_size_kb") == 200
        assert config.get("output_dir") == "output"
        assert config.get("max_concurrent_pages") == 5
        assert config.get("memory_limit_percent") == 85


class TestConfigYAMLLoading:
    """测试YAML配置加载"""

    def test_config_load_yaml(self):
        """测试YAML文件配置加载"""
        import yaml
        from src.config import Config

        yaml_content = """
dpi: 250
target_size_kb: 150
max_concurrent_pages: 10
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            yaml_path = f.name

        try:
            config = Config(config_file=yaml_path)

            assert config.get("dpi") == 250
            assert config.get("target_size_kb") == 150
            assert config.get("max_concurrent_pages") == 10
        finally:
            os.unlink(yaml_path)


class TestConfigEnvLoading:
    """测试环境变量配置加载"""

    def test_config_load_env(self):
        """测试环境变量配置加载"""
        from src.config import Config

        # 设置环境变量
        os.environ["PDF_DPI"] = "400"
        os.environ["PDF_TARGET_SIZE_KB"] = "300"
        os.environ["PDF_OUTPUT_DIR"] = "custom_output"

        try:
            config = Config()

            assert config.get("dpi") == 400
            assert config.get("target_size_kb") == 300
            assert config.get("output_dir") == "custom_output"
        finally:
            # 清理环境变量
            del os.environ["PDF_DPI"]
            del os.environ["PDF_TARGET_SIZE_KB"]
            del os.environ["PDF_OUTPUT_DIR"]


class TestConfigCLIOverride:
    """测试CLI参数覆盖"""

    def test_config_apply_cli_args(self):
        """测试CLI参数覆盖配置"""
        from src.config import Config

        # 模拟CLI参数对象
        class MockArgs:
            dpi = 350
            output = "custom_output"
            max_size = 180

        config = Config()
        config.apply_cli_args(MockArgs())

        assert config.get("dpi") == 350
        assert config.get("output_dir") == "custom_output"
        assert config.get("target_size_kb") == 180


class TestConfigPriority:
    """测试配置优先级：CLI > ENV > YAML > Default"""

    def test_config_priority_order(self):
        """测试配置优先级顺序"""
        from src.config import Config

        yaml_content = """
dpi: 250
target_size_kb: 150
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            yaml_path = f.name

        # 设置环境变量（高于YAML）
        os.environ["PDF_DPI"] = "380"

        try:
            config = Config(config_file=yaml_path)

            # ENV覆盖YAML
            assert config.get("dpi") == 380
            # YAML覆盖默认值
            assert config.get("target_size_kb") == 150

            # CLI参数覆盖ENV（最高优先级）
            class MockArgs:
                dpi = 420
                max_size = 250

            config.apply_cli_args(MockArgs())

            assert config.get("dpi") == 420
            assert config.get("target_size_kb") == 250
        finally:
            os.unlink(yaml_path)
            del os.environ["PDF_DPI"]


class TestConfigEdgeCases:
    """测试边界情况"""

    def test_config_invalid_env_value(self):
        """测试无效环境变量值时使用默认值"""
        from src.config import Config

        # 设置无效的环境变量值（无法转换为int）
        os.environ["PDF_DPI"] = "invalid_value"

        try:
            config = Config()
            # 应使用默认值，因为转换失败
            assert config.get("dpi") == 300
        finally:
            del os.environ["PDF_DPI"]

    def test_config_set_method(self):
        """测试set方法"""
        from src.config import Config

        config = Config()
        config.set("dpi", 500)
        config.set("custom_key", "custom_value")

        assert config.get("dpi") == 500
        assert config.get("custom_key") == "custom_value"

    def test_config_get_with_default(self):
        """测试get方法带默认值"""
        from src.config import Config

        config = Config()

        # 不存在的key返回None
        assert config.get("nonexistent_key") is None
        # 不存在的key返回指定默认值
        assert config.get("nonexistent_key", default="fallback") == "fallback"