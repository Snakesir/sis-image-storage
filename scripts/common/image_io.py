"""
图像I/O模块 - 统一处理图像读取、缩放和色彩转换
"""
import os
import logging
from pathlib import Path
from typing import Tuple, Optional, Union
import numpy as np
from PIL import Image, ImageOps
import cv2

logger = logging.getLogger(__name__)

class ImageIO:
    """图像I/O统一接口"""
    
    SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
    
    @staticmethod
    def is_supported_image(path: Union[str, Path]) -> bool:
        """检查是否为支持的图像格式"""
        path = Path(path)
        return path.suffix.lower() in ImageIO.SUPPORTED_FORMATS
    
    @staticmethod
    def load_image(path: Union[str, Path]) -> Optional[np.ndarray]:
        """加载图像为RGB numpy数组"""
        try:
            path = Path(path)
            if not path.exists():
                logger.error(f"图像文件不存在: {path}")
                return None
                
            # 使用PIL加载图像
            with Image.open(path) as img:
                # 转换为RGB模式
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                return np.array(img)
                
        except Exception as e:
            logger.error(f"加载图像失败 {path}: {e}")
            return None
    
    @staticmethod
    def resize_image(image: np.ndarray, target_size: Tuple[int, int] = (256, 256), 
                     keep_aspect: bool = True) -> np.ndarray:
        """调整图像大小，保持纵横比"""
        if not keep_aspect:
            return cv2.resize(image, target_size)
        
        h, w = image.shape[:2]
        target_w, target_h = target_size
        
        # 计算缩放比例
        scale = min(target_w / w, target_h / h)
        new_w, new_h = int(w * scale), int(h * scale)
        
        # 缩放图像
        resized = cv2.resize(image, (new_w, new_h))
        
        # 确定输出图像的通道数
        if len(image.shape) == 3:
            channels = image.shape[2]
            result = np.zeros((target_h, target_w, channels), dtype=np.uint8)
        else:
            # 灰度图像
            result = np.zeros((target_h, target_w), dtype=np.uint8)
        
        # 计算居中位置
        y_offset = (target_h - new_h) // 2
        x_offset = (target_w - new_w) // 2
        
        # 将缩放后的图像放在中心
        if len(image.shape) == 3:
            result[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = resized
        else:
            result[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = resized
        
        return result
    
    @staticmethod
    def to_grayscale(image: np.ndarray) -> np.ndarray:
        """转换为灰度图像"""
        if len(image.shape) == 3:
            return cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        return image
    
    @staticmethod
    def get_image_info(path: Union[str, Path]) -> Optional[dict]:
        """获取图像基本信息"""
        try:
            path = Path(path)
            with Image.open(path) as img:
                return {
                    'width': img.width,
                    'height': img.height,
                    'mode': img.mode,
                    'format': img.format,
                    'size_bytes': path.stat().st_size
                }
        except Exception as e:
            logger.error(f"获取图像信息失败 {path}: {e}")
            return None
    
    @staticmethod
    def scan_images(directory: Union[str, Path], recursive: bool = True) -> list:
        """扫描目录中的图像文件"""
        directory = Path(directory)
        images = []
        
        if recursive:
            pattern = "**/*"
        else:
            pattern = "*"
            
        for file_path in directory.glob(pattern):
            if file_path.is_file() and ImageIO.is_supported_image(file_path):
                images.append(file_path)
                
        return sorted(images)
