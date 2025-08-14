"""
打包文件模块 - 处理.pack文件的读写和校验
"""
import logging
import struct
import zlib
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Union, Tuple
from datetime import datetime
import hashlib

logger = logging.getLogger(__name__)

class PackFile:
    """打包文件处理类"""
    
    def __init__(self, file_path: Union[str, Path]):
        self.file_path = Path(file_path)
    
    def create_pack(self, base_image: bytes, delta_images: List[bytes], 
                    metadata: Dict[str, Any]) -> bool:
        """创建打包文件"""
        try:
            # 将bytes转换为base64字符串以便JSON序列化
            import base64
            
            # 准备数据
            pack_data = {
                'base_image': base64.b64encode(base_image).decode('utf-8'),
                'delta_images': [base64.b64encode(delta).decode('utf-8') for delta in delta_images],
                'metadata': metadata,
                'created_at': datetime.now().isoformat()
            }
            
            # 压缩数据
            compressed_data = zlib.compress(json.dumps(pack_data, ensure_ascii=False).encode('utf-8'), level=6)
            
            # 写入文件
            with open(self.file_path, 'wb') as f:
                f.write(compressed_data)
            
            logger.info(f"打包文件创建成功: {self.file_path}")
            return True
            
        except Exception as e:
            logger.error(f"创建打包文件失败: {e}")
            return False
    
    def get_pack_info(self) -> Optional[Dict[str, Any]]:
        """获取打包文件信息"""
        try:
            if not self.file_path.exists():
                return None
            
            file_size = self.file_path.stat().st_size
            
            # 计算原始大小（估算）
            with open(self.file_path, 'rb') as f:
                compressed_data = f.read()
                try:
                    decompressed = zlib.decompress(compressed_data)
                    pack_data = json.loads(decompressed.decode('utf-8'))
                    
                    # 计算原始大小
                    base_size = len(pack_data['base_image'])
                    delta_sizes = [len(delta) for delta in pack_data['delta_images']]
                    total_original_size = base_size + sum(delta_sizes)
                    
                    # 计算压缩率
                    compression_ratio = 1.0 - (file_size / total_original_size) if total_original_size > 0 else 0.0
                    
                    return {
                        'file_size': file_size,
                        'original_size': total_original_size,
                        'compression_ratio': compression_ratio,
                        'base_size': base_size,
                        'delta_count': len(pack_data['delta_images']),
                        'delta_sizes': delta_sizes
                    }
                    
                except Exception as e:
                    logger.warning(f"无法解析打包文件内容: {e}")
                    return {
                        'file_size': file_size,
                        'original_size': 0,
                        'compression_ratio': 0.0,
                        'base_size': 0,
                        'delta_count': 0,
                        'delta_sizes': []
                    }
                    
        except Exception as e:
            logger.error(f"获取打包文件信息失败: {e}")
            return None
    
    def extract_object(self, object_id: int) -> Optional[bytes]:
        """提取指定对象"""
        try:
            if not self.file_path.exists():
                return None
            
            # 读取打包文件
            with open(self.file_path, 'rb') as f:
                compressed_data = f.read()
            
            # 解压数据
            decompressed = zlib.decompress(compressed_data)
            pack_data = json.loads(decompressed.decode('utf-8'))
            
            # 根据对象ID返回相应数据
            if object_id == 0:
                # 基准图像
                import base64
                return base64.b64decode(pack_data['base_image'])
            elif object_id > 0 and object_id <= len(pack_data['delta_images']):
                # 增量图像
                import base64
                return base64.b64decode(pack_data['delta_images'][object_id - 1])
            else:
                logger.error(f"无效的对象ID: {object_id}")
                return None
                
        except Exception as e:
            logger.error(f"提取对象失败: {e}")
            return None
    
    def read_pack(self) -> Optional[Dict[str, Any]]:
        """读取打包文件信息"""
        try:
            if not self.file_path.exists():
                return None
            
            # 读取打包文件
            with open(self.file_path, 'rb') as f:
                compressed_data = f.read()
            
            # 解压数据
            decompressed = zlib.decompress(compressed_data)
            pack_data = json.loads(decompressed.decode('utf-8'))
            
            # 构建索引结构
            index_entries = []
            
            # 基准图像索引
            base_size = len(pack_data['base_image'])
            index_entries.append({
                'object_id': 0,
                'type': 'base',
                'size': base_size,
                'compressed': True
            })
            
            # 增量图像索引
            for i, delta in enumerate(pack_data['delta_images']):
                delta_size = len(delta)
                index_entries.append({
                    'object_id': i + 1,
                    'type': 'delta',
                    'size': delta_size,
                    'compressed': True
                })
            
            return {
                'index': index_entries,
                'metadata': pack_data.get('metadata', {}),
                'created_at': pack_data.get('created_at', ''),
                'base_size': base_size,
                'delta_count': len(pack_data['delta_images'])
            }
            
        except Exception as e:
            logger.error(f"读取打包文件失败: {e}")
            return None

def create_pack_file(file_path: Union[str, Path]) -> PackFile:
    """创建打包文件实例"""
    return PackFile(file_path)
