"""
图像哈希计算模块 - 实现aHash、dHash、pHash算法
"""
import logging
import numpy as np
from typing import Union, Tuple
from pathlib import Path
import cv2
from .image_io import ImageIO

logger = logging.getLogger(__name__)

class ImageHash:
    """图像哈希计算类"""
    
    @staticmethod
    def dhash64(image: np.ndarray, hash_size: int = 8) -> int:
        """
        计算dHash64（差异哈希）
        Args:
            image: 输入图像（灰度）
            hash_size: 哈希大小，默认8x8=64位
        Returns:
            64位哈希值
        """
        try:
            # 确保图像是灰度图
            if len(image.shape) == 3:
                image = ImageIO.to_grayscale(image)
            
            # 调整图像大小
            resized = cv2.resize(image, (hash_size + 1, hash_size + 1))
            
            # 计算差异
            diff = resized[:, 1:] > resized[:, :-1]
            
            # 转换为64位整数
            hash_value = 0
            for i in range(hash_size):
                for j in range(hash_size):
                    if diff[i, j]:
                        hash_value |= (1 << (i * hash_size + j))
            
            return hash_value
            
        except Exception as e:
            logger.error(f"计算dHash失败: {e}")
            return 0
    
    @staticmethod
    def dhash64_from_path(image_path: Union[str, Path]) -> int:
        """从文件路径计算dHash64"""
        try:
            image = ImageIO.load_image(image_path)
            if image is None:
                return 0
            
            # 转换为灰度并调整大小
            gray = ImageIO.to_grayscale(image)
            resized = ImageIO.resize_image(gray, (256, 256))
            
            return ImageHash.dhash64(resized)
            
        except Exception as e:
            logger.error(f"从路径计算dHash失败 {image_path}: {e}")
            return 0
    
    @staticmethod
    def hamming_distance(hash1: int, hash2: int) -> int:
        """计算两个哈希值的汉明距离"""
        xor_result = hash1 ^ hash2
        return bin(xor_result).count('1')
    
    @staticmethod
    def ahash64(image: np.ndarray, hash_size: int = 8) -> int:
        """
        计算aHash64（平均哈希）
        Args:
            image: 输入图像（灰度）
            hash_size: 哈希大小，默认8x8=64位
        Returns:
            64位哈希值
        """
        try:
            # 确保图像是灰度图
            if len(image.shape) == 3:
                image = ImageIO.to_grayscale(image)
            
            # 调整图像大小
            resized = cv2.resize(image, (hash_size, hash_size))
            
            # 计算平均值
            avg = resized.mean()
            
            # 生成哈希
            hash_value = 0
            for i in range(hash_size):
                for j in range(hash_size):
                    if resized[i, j] > avg:
                        hash_value |= (1 << (i * hash_size + j))
            
            return hash_value
            
        except Exception as e:
            logger.error(f"计算aHash失败: {e}")
            return 0
    
    @staticmethod
    def phash64(image: np.ndarray, hash_size: int = 8) -> int:
        """
        计算pHash64（感知哈希）
        Args:
            image: 输入图像（灰度）
            hash_size: 哈希大小，默认8x8=64位
        Returns:
            64位哈希值
        """
        try:
            # 确保图像是灰度图
            if len(image.shape) == 3:
                image = ImageIO.to_grayscale(image)
            
            # 调整图像大小
            resized = cv2.resize(image, (32, 32))
            
            # 应用DCT变换
            dct = cv2.dct(np.float32(resized))
            
            # 取低频部分
            dct_low = dct[:hash_size, :hash_size]
            
            # 计算平均值
            avg = dct_low.mean()
            
            # 生成哈希
            hash_value = 0
            for i in range(hash_size):
                for j in range(hash_size):
                    if dct_low[i, j] > avg:
                        hash_value |= (1 << (i * hash_size + j))
            
            return hash_value
            
        except Exception as e:
            logger.error(f"计算pHash失败: {e}")
            return 0
    
    @staticmethod
    def get_hash_bucket(hash_value: int, bucket_bits: int = 12) -> str:
        """获取哈希桶标识（高位比特）"""
        mask = (1 << bucket_bits) - 1
        bucket = (hash_value >> (64 - bucket_bits)) & mask
        return f"{bucket:03x}"  # 12位 = 3个十六进制字符

# 导入cv2（在文件顶部添加）
import cv2
