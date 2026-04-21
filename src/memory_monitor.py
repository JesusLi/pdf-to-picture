# src/memory_monitor.py

import psutil
import gc


class MemoryMonitor:
    """内存监控和自动GC"""

    def __init__(self, limit_percent: int = 85, gc_threshold_mb: int = 500):
        self.limit_percent = limit_percent
        self.gc_threshold_mb = gc_threshold_mb
        self.gc_count = 0
        self.peak_mb = 0

    def check_and_gc(self) -> bool:
        """检查内存，超过阈值触发GC"""
        current_percent = psutil.virtual_memory().percent
        current_mb = psutil.virtual_memory().used / 1024 / 1024

        self.peak_mb = max(self.peak_mb, current_mb)

        if current_percent >= self.limit_percent:
            gc.collect()
            self.gc_count += 1
            return True

        return False

    def get_stats(self) -> dict:
        """返回内存统计"""
        return {
            "peak_mb": round(self.peak_mb, 2),
            "gc_triggered": self.gc_count,
            "current_percent": psutil.virtual_memory().percent,
        }