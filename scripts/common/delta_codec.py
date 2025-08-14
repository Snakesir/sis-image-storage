"""
增量编码模块 - 优先使用xdelta3，回退到bsdiff4
"""
import logging
import subprocess
import tempfile
import os
from pathlib import Path
from typing import Optional, Union
import zlib

logger = logging.getLogger(__name__)

class DeltaCodec:
    """增量编码器统一接口"""
    
    def __init__(self):
        self.xdelta_available = self._check_xdelta()
        if not self.xdelta_available:
            logger.warning("xdelta3不可用，将使用bsdiff4作为回退方案")
    
    def _check_xdelta(self) -> bool:
        """检查xdelta3是否可用"""
        try:
            # 检查系统PATH中的xdelta3
            result = subprocess.run(['xdelta3', '--version'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                logger.info("找到系统xdelta3")
                return True
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        # 检查当前目录下的xdelta3.exe（Windows）
        xdelta_exe = Path("xdelta3.exe")
        if xdelta_exe.exists():
            logger.info("找到本地xdelta3.exe")
            return True
        
        return False
    
    def encode(self, base_bytes: bytes, target_bytes: bytes) -> bytes:
        """编码增量数据"""
        if self.xdelta_available:
            return self._encode_xdelta(base_bytes, target_bytes)
        else:
            return self._encode_bsdiff(base_bytes, target_bytes)
    
    def decode(self, base_bytes: bytes, delta_bytes: bytes) -> bytes:
        """解码增量数据"""
        if self.xdelta_available:
            return self._decode_xdelta(base_bytes, delta_bytes)
        else:
            return self._decode_bsdiff(base_bytes, delta_bytes)
    
    def _encode_xdelta(self, base_bytes: bytes, target_bytes: bytes) -> bytes:
        """使用xdelta3编码"""
        try:
            with tempfile.NamedTemporaryFile(delete=False) as base_file, \
                 tempfile.NamedTemporaryFile(delete=False) as target_file, \
                 tempfile.NamedTemporaryFile(delete=False) as delta_file:
                
                # 写入临时文件
                base_file.write(base_bytes)
                target_file.write(target_bytes)
                base_file.flush()
                target_file.flush()
                
                # 调用xdelta3
                cmd = ['xdelta3', '-e', '-s', base_file.name, target_file.name, delta_file.name]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                
                if result.returncode != 0:
                    logger.warning(f"xdelta3编码失败: {result.stderr}")
                    raise RuntimeError(f"xdelta3编码失败: {result.stderr}")
                
                # 读取增量数据
                delta_file.seek(0)
                delta_bytes = delta_file.read()
                
                # 清理临时文件
                os.unlink(base_file.name)
                os.unlink(target_file.name)
                os.unlink(delta_file.name)
                
                return delta_bytes
                
        except Exception as e:
            logger.error(f"xdelta3编码异常: {e}")
            raise
    
    def _decode_xdelta(self, base_bytes: bytes, delta_bytes: bytes) -> bytes:
        """使用xdelta3解码"""
        try:
            with tempfile.NamedTemporaryFile(delete=False) as base_file, \
                 tempfile.NamedTemporaryFile(delete=False) as delta_file, \
                 tempfile.NamedTemporaryFile(delete=False) as output_file:
                
                # 写入临时文件
                base_file.write(base_bytes)
                delta_file.write(delta_bytes)
                base_file.flush()
                delta_file.flush()
                
                # 调用xdelta3
                cmd = ['xdelta3', '-d', '-s', base_file.name, delta_file.name, output_file.name]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                
                if result.returncode != 0:
                    logger.warning(f"xdelta3解码失败: {result.stderr}")
                    raise RuntimeError(f"xdelta3解码失败: {result.stderr}")
                
                # 读取输出数据
                output_file.seek(0)
                output_bytes = output_file.read()
                
                # 清理临时文件
                os.unlink(base_file.name)
                os.unlink(delta_file.name)
                os.unlink(output_file.name)
                
                return output_bytes
                
        except Exception as e:
            logger.error(f"xdelta3解码异常: {e}")
            raise
    
    def _encode_bsdiff(self, base_bytes: bytes, target_bytes: bytes) -> bytes:
        """使用bsdiff4编码（回退方案）"""
        try:
            import bsdiff4
            
            delta_bytes = bsdiff4.diff(base_bytes, target_bytes)
            logger.debug("使用bsdiff4编码成功")
            return delta_bytes
            
        except ImportError:
            logger.error("bsdiff4未安装，无法进行增量编码")
            raise ImportError("bsdiff4未安装，请安装: pip install bsdiff4")
        except Exception as e:
            logger.error(f"bsdiff4编码失败: {e}")
            raise
    
    def _decode_bsdiff(self, base_bytes: bytes, delta_bytes: bytes) -> bytes:
        """使用bsdiff4解码（回退方案）"""
        try:
            import bsdiff4
            
            output_bytes = bsdiff4.patch(base_bytes, delta_bytes)
            logger.debug("使用bsdiff4解码成功")
            return output_bytes
            
        except ImportError:
            logger.error("bsdiff4未安装，无法进行增量解码")
            raise ImportError("bsdiff4未安装，请安装: pip install bsdiff4")
        except Exception as e:
            logger.error(f"bsdiff4解码失败: {e}")
            raise
    
    def compress(self, data: bytes, level: int = 6) -> bytes:
        """压缩数据（使用zlib）"""
        return zlib.compress(data, level)
    
    def decompress(self, compressed_data: bytes) -> bytes:
        """解压数据（使用zlib）"""
        return zlib.decompress(compressed_data)
    
    def get_compression_ratio(self, original_size: int, compressed_size: int) -> float:
        """计算压缩率"""
        if original_size == 0:
            return 0.0
        return 1.0 - (compressed_size / original_size)

def create_delta_codec() -> DeltaCodec:
    """创建增量编码器实例"""
    return DeltaCodec()
