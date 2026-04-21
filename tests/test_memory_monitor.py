# tests/test_memory_monitor.py

from src.memory_monitor import MemoryMonitor


def test_memory_monitor_init():
    """测试MemoryMonitor初始化"""
    monitor = MemoryMonitor(limit_percent=80)

    assert monitor.limit_percent == 80
    assert monitor.gc_count == 0
    assert monitor.peak_mb == 0


def test_memory_monitor_get_stats():
    """测试获取内存统计"""
    monitor = MemoryMonitor()

    stats = monitor.get_stats()

    assert "peak_mb" in stats
    assert "gc_triggered" in stats
    assert "current_percent" in stats


def test_check_and_gc_returns_false_when_below_limit():
    """测试内存未超限时不触发GC"""
    monitor = MemoryMonitor(limit_percent=99)  # 设置很高

    result = monitor.check_and_gc()

    # 当前内存大概率低于99%，所以不触发GC
    assert result is False
    assert monitor.gc_count == 0