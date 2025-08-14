#!/usr/bin/env python3
"""
解包校验脚本 - 从.pack文件还原并与原始图像核对
"""
import argparse
import logging
import sys
from pathlib import Path
import json
import numpy as np
from PIL import Image
import io

# 添加common模块路径
sys.path.append(str(Path(__file__).parent / "common"))

from common.image_io import ImageIO
from common.delta_codec import create_delta_codec
from common.packfile import create_pack_file
from common.metrics import Timer, Metrics, format_bytes

# 创建全局logger
logger = logging.getLogger(__name__)

def setup_logging(log_file: Path):
    """设置日志"""
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )

def load_rev_map(store_dir: Path) -> dict:
    """加载反向映射文件"""
    rev_map_path = store_dir / 'rev_map.json'
    try:
        with open(rev_map_path, 'r', encoding='utf-8') as f:
            rev_map = json.load(f)
        logger.info(f"反向映射文件加载成功: {len(rev_map.get('objects', []))} 个对象")
        return rev_map
    except Exception as e:
        logger.error(f"加载反向映射文件失败: {e}")
        return {}

def decode_bytes_to_image(data_bytes: bytes) -> np.ndarray:
    """将字节流解码为图像"""
    try:
        # 从PNG字节流创建PIL图像
        pil_image = Image.open(io.BytesIO(data_bytes))
        
        # 转换为numpy数组
        image_array = np.array(pil_image)
        
        return image_array
        
    except Exception as e:
        logger.error(f"图像解码失败: {e}")
        return None

def reconstruct_image_from_pack(pack_file, object_id: int, 
                               base_image: np.ndarray, delta_codec) -> np.ndarray:
    """从打包文件重建图像"""
    try:
        # 获取对象数据
        object_data = pack_file.extract_object(object_id)
        if object_data is None:
            logger.error(f"无法提取对象 {object_id}")
            return None
        
        # 读取打包文件信息
        pack_info = pack_file.read_pack()
        if not pack_info:
            logger.error("无法读取打包文件信息")
            return None
        
        # 查找对象索引
        target_entry = None
        for entry in pack_info['index']:
            if entry['object_id'] == object_id:
                target_entry = entry
                break
        
        if not target_entry:
            logger.error(f"未找到对象 {object_id} 的索引")
            return None
        
        if target_entry['type'] == 'base':
            # 基准图像
            return decode_bytes_to_image(object_data)
        else:
            # 增量图像，需要重建
            try:
                # 解码基准图像为字节
                base_bytes = encode_image_to_bytes(base_image)
                if base_bytes is None:
                    logger.error("编码基准图像失败")
                    return None
                
                # 应用增量
                reconstructed_bytes = delta_codec.decode(base_bytes, object_data)
                if reconstructed_bytes is None:
                    logger.error("应用增量失败")
                    return None
                
                # 解码重建的图像
                return decode_bytes_to_image(reconstructed_bytes)
                
            except Exception as e:
                logger.error(f"重建图像失败: {e}")
                return None
                
    except Exception as e:
        logger.error(f"从打包文件重建图像失败: {e}")
        return None

def encode_image_to_bytes(image: np.ndarray) -> bytes:
    """将图像编码为字节流（PNG格式）"""
    try:
        # 转换为PIL图像
        if len(image.shape) == 3:
            pil_image = Image.fromarray(image, 'RGB')
        else:
            pil_image = Image.fromarray(image, 'L')
        
        # 编码为PNG字节流
        buffer = io.BytesIO()
        pil_image.save(buffer, format='PNG')
        return buffer.getvalue()
        
    except Exception as e:
        logger.error(f"图像编码失败: {e}")
        return None

def compare_images(original_path: Path, reconstructed_image: np.ndarray, 
                  tolerance: float = 0.0) -> dict:
    """比较原始图像和重建图像"""
    try:
        # 加载原始图像
        original_image = ImageIO.load_image(original_path)
        if original_image is None:
            return {
                'success': False,
                'error': '无法加载原始图像',
                'md5_match': False,
                'pixel_match': False,
                'psnr': 0.0
            }
        
        # 检查尺寸是否匹配
        if original_image.shape != reconstructed_image.shape:
            return {
                'success': False,
                'error': f'尺寸不匹配: 原始{original_image.shape} vs 重建{reconstructed_image.shape}',
                'md5_match': False,
                'pixel_match': False,
                'psnr': 0.0
            }
        
        # 计算MD5
        original_md5 = Metrics.calculate_md5(original_path)
        reconstructed_bytes = encode_image_to_bytes(reconstructed_image)
        if reconstructed_bytes:
            reconstructed_md5 = hashlib.md5(reconstructed_bytes).hexdigest()
            md5_match = (original_md5 == reconstructed_md5)
        else:
            md5_match = False
        
        # 检查像素级匹配
        pixel_match = Metrics.images_equal(original_image, reconstructed_image, tolerance)
        
        # 计算PSNR
        psnr = Metrics.calculate_psnr(original_image, reconstructed_image)
        
        return {
            'success': True,
            'error': None,
            'md5_match': md5_match,
            'pixel_match': pixel_match,
            'psnr': psnr,
            'original_md5': original_md5,
            'reconstructed_md5': reconstructed_md5 if reconstructed_bytes else None
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': f'比较失败: {e}',
            'md5_match': False,
            'pixel_match': False,
            'psnr': 0.0
        }

def verify_pack_files(store_dir: Path, raw_dir: Path, 
                      max_errors: int = 10) -> dict:
    """验证打包文件"""
    logger.info("开始验证打包文件")
    
    # 加载反向映射
    rev_map = load_rev_map(store_dir)
    if not rev_map:
        return {'success': False, 'error': '无法加载反向映射'}
    
    objects = rev_map.get('objects', [])
    logger.info(f"需要验证 {len(objects)} 个对象")
    
    # 按打包文件分组
    pack_groups = {}
    for obj in objects:
        pack_name = obj['pack']
        if pack_name not in pack_groups:
            pack_groups[pack_name] = []
        pack_groups[pack_name].append(obj)
    
    # 创建增量编码器
    delta_codec = create_delta_codec()
    
    # 验证统计
    total_objects = len(objects)
    successful_verifications = 0
    failed_verifications = 0
    errors = []
    
    # 验证每个打包文件
    for pack_name, pack_objects in pack_groups.items():
        pack_path = store_dir / pack_name
        if not pack_path.exists():
            logger.error(f"打包文件不存在: {pack_path}")
            failed_verifications += len(pack_objects)
            continue
        
        logger.info(f"验证打包文件: {pack_name}")
        pack_file = create_pack_file(pack_path)
        
        # 获取基准图像
        base_object = next((obj for obj in pack_objects if obj['type'] == 'base'), None)
        if not base_object:
            logger.error(f"打包文件 {pack_name} 中没有基准图像")
            failed_verifications += len(pack_objects)
            continue
        
        # 加载基准图像
        base_path = raw_dir / base_object['path']
        base_image = ImageIO.load_image(base_path)
        if base_image is None:
            logger.error(f"无法加载基准图像: {base_path}")
            failed_verifications += len(pack_objects)
            continue
        
        # 验证每个对象
        for obj in pack_objects:
            try:
                # 重建图像
                reconstructed_image = reconstruct_image_from_pack(
                    pack_file, obj['object_id'], base_image, delta_codec
                )
                
                if reconstructed_image is None:
                    error_msg = f"重建图像失败: {obj['path']}"
                    errors.append(error_msg)
                    failed_verifications += 1
                    logger.error(error_msg)
                    continue
                
                # 比较图像
                original_path = raw_dir / obj['path']
                comparison_result = compare_images(original_path, reconstructed_image)
                
                if comparison_result['success']:
                    if comparison_result['md5_match'] and comparison_result['pixel_match']:
                        successful_verifications += 1
                        logger.debug(f"验证成功: {obj['path']}")
                    else:
                        error_msg = f"图像不匹配: {obj['path']}, MD5: {comparison_result['md5_match']}, 像素: {comparison_result['pixel_match']}, PSNR: {comparison_result['psnr']:.2f}"
                        errors.append(error_msg)
                        failed_verifications += 1
                        logger.warning(error_msg)
                else:
                    error_msg = f"验证失败: {obj['path']} - {comparison_result['error']}"
                    errors.append(error_msg)
                    failed_verifications += 1
                    logger.error(error_msg)
                
                # 限制错误数量
                if len(errors) >= max_errors:
                    logger.warning(f"错误数量达到上限 {max_errors}，停止详细记录")
                    break
                    
            except Exception as e:
                error_msg = f"处理对象失败 {obj['path']}: {e}"
                errors.append(error_msg)
                failed_verifications += 1
                logger.error(error_msg)
    
    # 输出验证结果
    logger.info("=" * 50)
    logger.info("打包文件验证完成")
    logger.info(f"总对象数量: {total_objects}")
    logger.info(f"验证成功: {successful_verifications}")
    logger.info(f"验证失败: {failed_verifications}")
    logger.info(f"成功率: {successful_verifications/total_objects*100:.2f}%")
    
    if errors:
        logger.info(f"错误详情 (最多{max_errors}条):")
        for i, error in enumerate(errors[:max_errors]):
            logger.info(f"  {i+1}. {error}")
    
    return {
        'success': failed_verifications == 0,
        'total_objects': total_objects,
        'successful_verifications': successful_verifications,
        'failed_verifications': failed_verifications,
        'success_rate': successful_verifications / total_objects if total_objects > 0 else 0.0,
        'errors': errors[:max_errors]
    }

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='图像打包文件验证')
    parser.add_argument('--store', type=str, default='data_store',
                       help='存储目录')
    parser.add_argument('--raw', type=str, default='data_raw',
                       help='原始图像目录')
    parser.add_argument('--max-errors', type=int, default=10,
                       help='最大错误显示数量')
    parser.add_argument('--log', type=str, default='logs/40_unpack_check.log',
                       help='日志文件路径')
    
    args = parser.parse_args()
    
    # 设置路径
    store_dir = Path(args.store)
    raw_dir = Path(args.raw)
    log_file = Path(args.log)
    
    # 检查目录
    if not store_dir.exists():
        logger.error(f"存储目录不存在: {store_dir}")
        sys.exit(1)
    
    if not raw_dir.exists():
        logger.error(f"原始图像目录不存在: {raw_dir}")
        sys.exit(1)
    
    # 设置日志
    setup_logging(log_file)
    
    logger.info("=" * 50)
    logger.info("开始执行图像打包文件验证")
    logger.info(f"存储目录: {store_dir}")
    logger.info(f"原始图像目录: {raw_dir}")
    logger.info(f"最大错误显示数量: {args.max_errors}")
    logger.info("=" * 50)
    
    try:
        with Timer("总验证时间"):
            # 验证打包文件
            verification_result = verify_pack_files(
                store_dir, raw_dir, args.max_errors
            )
            
            if verification_result['success']:
                logger.info("所有图像验证通过！")
                sys.exit(0)
            else:
                logger.error("部分图像验证失败")
                sys.exit(1)
                
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()

# 导入必要的模块
import hashlib
