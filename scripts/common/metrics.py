"""
度量模块 - 包含MD5、PSNR计算和计时器功能
"""
import logging
import hashlib
import time
import numpy as np
from pathlib import Path
from typing import Union, Optional, Tuple
import cv2

logger = logging.getLogger(__name__)

class Metrics:
    """度量计算类"""
    
    @staticmethod
    def calculate_md5(data: Union[bytes, str, Path]) -> str:
        """计算MD5哈希值"""
        try:
            if isinstance(data, (str, Path)):
                path = Path(data)
                if path.exists():
                    with open(path, 'rb') as f:
                        data_bytes = f.read()
                else:
                    data_bytes = str(data).encode('utf-8')
            else:
                data_bytes = data
            
            return hashlib.md5(data_bytes).hexdigest()
            
        except Exception as e:
            logger.error(f"计算MD5失败: {e}")
            return ""
    
    @staticmethod
    def calculate_psnr(img1: np.ndarray, img2: np.ndarray) -> float:
        """计算PSNR（峰值信噪比）"""
        try:
            if img1.shape != img2.shape:
                logger.error("图像尺寸不匹配，无法计算PSNR")
                return 0.0
            
            # 转换为float32
            img1 = img1.astype(np.float32)
            img2 = img2.astype(np.float32)
            
            # 计算MSE
            mse = np.mean((img1 - img2) ** 2)
            
            if mse == 0:
                return float('inf')  # 完全相同的图像
            
            # 计算PSNR
            max_pixel = 255.0
            psnr = 20 * np.log10(max_pixel / np.sqrt(mse))
            
            return psnr
            
        except Exception as e:
            logger.error(f"计算PSNR失败: {e}")
            return 0.0
    
    @staticmethod
    def calculate_ssim(img1: np.ndarray, img2: np.ndarray) -> float:
        """计算SSIM（结构相似性指数）"""
        try:
            if img1.shape != img2.shape:
                logger.error("图像尺寸不匹配，无法计算SSIM")
                return 0.0
            
            # 转换为uint8
            if img1.dtype != np.uint8:
                img1 = np.clip(img1, 0, 255).astype(np.uint8)
            if img2.dtype != np.uint8:
                img2 = np.clip(img2, 0, 255).astype(np.uint8)
            
            # 转换为灰度图
            if len(img1.shape) == 3:
                img1_gray = cv2.cvtColor(img1, cv2.COLOR_RGB2GRAY)
            else:
                img1_gray = img1
            
            if len(img2.shape) == 3:
                img2_gray = cv2.cvtColor(img2, cv2.COLOR_RGB2GRAY)
            else:
                img2_gray = img2
            
            # 使用OpenCV计算SSIM
            ssim = cv2.compareSSIM(img1_gray, img2_gray)
            return ssim
            
        except Exception as e:
            logger.error(f"计算SSIM失败: {e}")
            return 0.0
    
    @staticmethod
    def images_equal(img1: np.ndarray, img2: np.ndarray, tolerance: float = 0.0) -> bool:
        """检查两个图像是否相等（支持容差）"""
        try:
            if img1.shape != img2.shape:
                return False
            
            if tolerance == 0.0:
                # 精确比较
                return np.array_equal(img1, img2)
            else:
                # 容差比较
                diff = np.abs(img1.astype(np.float32) - img2.astype(np.float32))
                return np.all(diff <= tolerance)
                
        except Exception as e:
            logger.error(f"图像比较失败: {e}")
            return False
    
    @staticmethod
    def calculate_image_stats(image: np.ndarray) -> dict:
        """计算图像统计信息"""
        try:
            stats = {
                'shape': image.shape,
                'dtype': str(image.dtype),
                'min_value': float(np.min(image)),
                'max_value': float(np.max(image)),
                'mean_value': float(np.mean(image)),
                'std_value': float(np.std(image))
            }
            
            if len(image.shape) == 3:
                # 彩色图像
                for i, channel in enumerate(['R', 'G', 'B']):
                    stats[f'{channel}_mean'] = float(np.mean(image[:, :, i]))
                    stats[f'{channel}_std'] = float(np.std(image[:, :, i]))
            
            return stats
            
        except Exception as e:
            logger.error(f"计算图像统计信息失败: {e}")
            return {}

class Timer:
    """计时器类"""
    
    def __init__(self, name: str = "Timer"):
        self.name = name
        self.start_time = None
        self.end_time = None
        self.elapsed = None
    
    def start(self):
        """开始计时"""
        self.start_time = time.perf_counter()
        self.end_time = None
        self.elapsed = None
    
    def stop(self) -> float:
        """停止计时并返回耗时（秒）"""
        if self.start_time is None:
            logger.warning("计时器未启动")
            return 0.0
        
        self.end_time = time.perf_counter()
        self.elapsed = self.end_time - self.start_time
        return self.elapsed
    
    def get_elapsed(self) -> float:
        """获取当前耗时（秒）"""
        if self.start_time is None:
            return 0.0
        
        if self.elapsed is not None:
            return self.elapsed
        
        return time.perf_counter() - self.start_time
    
    def __enter__(self):
        """上下文管理器入口"""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.stop()

class PerformanceMonitor:
    """性能监控类"""
    
    def __init__(self):
        self.timers = {}
        self.counters = {}
        self.memory_usage = {}
    
    def start_timer(self, name: str) -> Timer:
        """启动计时器"""
        if name not in self.timers:
            self.timers[name] = Timer(name)
        else:
            self.timers[name].start()
        return self.timers[name]
    
    def stop_timer(self, name: str) -> float:
        """停止计时器"""
        if name in self.timers:
            return self.timers[name].stop()
        return 0.0
    
    def get_timer_stats(self) -> dict:
        """获取计时器统计信息"""
        stats = {}
        for name, timer in self.timers.items():
            if timer.elapsed is not None:
                stats[name] = {
                    'elapsed': timer.elapsed,
                    'elapsed_ms': timer.elapsed * 1000
                }
        return stats
    
    def increment_counter(self, name: str, value: int = 1):
        """增加计数器"""
        if name not in self.counters:
            self.counters[name] = 0
        self.counters[name] += value
    
    def get_counter_stats(self) -> dict:
        """获取计数器统计信息"""
        return self.counters.copy()
    
    def reset(self):
        """重置所有统计信息"""
        self.timers.clear()
        self.counters.clear()
        self.memory_usage.clear()

def format_time(seconds: float) -> str:
    """格式化时间显示"""
    if seconds < 1:
        return f"{seconds*1000:.2f}ms"
    elif seconds < 60:
        return f"{seconds:.2f}s"
    else:
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        return f"{minutes}m {remaining_seconds:.2f}s"

def format_bytes(bytes_value: int) -> str:
    """格式化字节大小显示"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.2f}{unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.2f}TB"
