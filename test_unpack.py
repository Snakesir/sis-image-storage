#!/usr/bin/env python3
"""
测试SIS系统解包功能的脚本
"""
import sys
import logging
from pathlib import Path
import json
import numpy as np
from PIL import Image
import io
import hashlib

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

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

def calculate_md5(data: bytes) -> str:
    """计算MD5哈希值"""
    return hashlib.md5(data).hexdigest()

def compare_images(original_path: Path, reconstructed_image: np.ndarray) -> dict:
    """比较原始图像和重建图像"""
    try:
        # 加载原始图像
        from scripts.common.image_io import ImageIO
        original_image = ImageIO.load_image(original_path)
        if original_image is None:
            return {
                'success': False,
                'error': '无法加载原始图像',
                'md5_match': False,
                'pixel_match': False
            }
        
        # 检查尺寸是否匹配
        if original_image.shape != reconstructed_image.shape:
            return {
                'success': False,
                'error': f'尺寸不匹配: 原始{original_image.shape} vs 重建{reconstructed_image.shape}',
                'md5_match': False,
                'pixel_match': False
            }
        
        # 计算MD5
        original_bytes = encode_image_to_bytes(original_image)
        reconstructed_bytes = encode_image_to_bytes(reconstructed_image)
        
        if original_bytes and reconstructed_bytes:
            original_md5 = calculate_md5(original_bytes)
            reconstructed_md5 = calculate_md5(reconstructed_bytes)
            md5_match = (original_md5 == reconstructed_md5)
        else:
            md5_match = False
        
        # 检查像素级匹配
        pixel_match = np.array_equal(original_image, reconstructed_image)
        
        return {
            'success': True,
            'error': None,
            'md5_match': md5_match,
            'pixel_match': pixel_match,
            'original_md5': original_md5 if 'original_md5' in locals() else None,
            'reconstructed_md5': reconstructed_md5 if 'reconstructed_md5' in locals() else None
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': f'比较失败: {e}',
            'md5_match': False,
            'pixel_match': False
        }

def test_unpack_functionality():
    """测试解包功能"""
    logger.info("=" * 60)
    logger.info("SIS系统解包功能测试")
    logger.info("=" * 60)
    
    # 检查目录
    data_store = Path("data_store")
    data_raw = Path("data_raw")
    
    if not data_store.exists():
        logger.error("存储目录不存在")
        return
    
    if not data_raw.exists():
        logger.error("原始图像目录不存在")
        return
    
    # 加载反向映射
    rev_map = load_rev_map(data_store)
    if not rev_map:
        logger.error("无法加载反向映射文件")
        return
    
    objects = rev_map.get('objects', [])
    if len(objects) == 0:
        logger.warning("没有对象需要测试")
        return
    
    logger.info(f"开始测试 {len(objects)} 个对象")
    
    # 按打包文件分组
    pack_groups = {}
    for obj in objects:
        pack_name = obj['pack']
        if pack_name not in pack_groups:
            pack_groups[pack_name] = []
        pack_groups[pack_name].append(obj)
    
    # 测试统计
    total_objects = len(objects)
    successful_tests = 0
    failed_tests = 0
    test_results = []
    
    # 测试每个打包文件
    for pack_name, pack_objects in pack_groups.items():
        pack_path = data_store / pack_name
        if not pack_path.exists():
            logger.error(f"打包文件不存在: {pack_path}")
            failed_tests += len(pack_objects)
            continue
        
        logger.info(f"测试打包文件: {pack_name}")
        
        # 获取基准图像
        base_object = next((obj for obj in pack_objects if obj['type'] == 'base'), None)
        if not base_object:
            logger.error(f"打包文件 {pack_name} 中没有基准图像")
            failed_tests += len(pack_objects)
            continue
        
        # 加载基准图像
        base_path = data_raw / base_object['path']
        base_image = None
        if base_path.exists():
            from scripts.common.image_io import ImageIO
            base_image = ImageIO.load_image(base_path)
        
        if base_image is None:
            logger.error(f"无法加载基准图像: {base_path}")
            failed_tests += len(pack_objects)
            continue
        
        # 测试每个对象
        for obj in pack_objects:
            try:
                logger.info(f"  测试对象: {obj['path']} (ID: {obj['object_id']}, 类型: {obj['type']})")
                
                # 从打包文件提取对象
                from scripts.common.packfile import create_pack_file
                pack_file = create_pack_file(pack_path)
                
                # 读取打包文件信息
                pack_info = pack_file.read_pack()
                if not pack_info:
                    logger.error(f"无法读取打包文件信息: {pack_path}")
                    failed_tests += 1
                    continue
                
                # 提取对象数据
                object_data = pack_file.extract_object(obj['object_id'])
                if object_data is None:
                    logger.error(f"无法提取对象 {obj['object_id']}")
                    failed_tests += 1
                    continue
                
                # 重建图像
                if obj['type'] == 'base':
                    # 基准图像，直接解码
                    reconstructed_image = decode_bytes_to_image(object_data)
                else:
                    # 增量图像，需要重建
                    try:
                        from scripts.common.delta_codec import create_delta_codec
                        delta_codec = create_delta_codec()
                        
                        # 编码基准图像为字节
                        base_bytes = encode_image_to_bytes(base_image)
                        if base_bytes is None:
                            logger.error("编码基准图像失败")
                            failed_tests += 1
                            continue
                        
                        # 应用增量
                        reconstructed_bytes = delta_codec.decode(base_bytes, object_data)
                        if reconstructed_bytes is None:
                            logger.error("应用增量失败")
                            failed_tests += 1
                            continue
                        
                        # 解码重建的图像
                        reconstructed_image = decode_bytes_to_image(reconstructed_bytes)
                        
                    except Exception as e:
                        logger.error(f"重建图像失败: {e}")
                        failed_tests += 1
                        continue
                
                if reconstructed_image is None:
                    logger.error(f"重建图像失败: {obj['path']}")
                    failed_tests += 1
                    continue
                
                # 比较图像
                original_path = data_raw / obj['path']
                comparison_result = compare_images(original_path, reconstructed_image)
                
                if comparison_result['success']:
                    if comparison_result['md5_match'] and comparison_result['pixel_match']:
                        successful_tests += 1
                        logger.info(f"    ✓ 验证成功: MD5匹配, 像素匹配")
                        test_results.append({
                            'object': obj['path'],
                            'status': 'success',
                            'md5_match': True,
                            'pixel_match': True
                        })
                    else:
                        failed_tests += 1
                        logger.warning(f"    ⚠ 图像不匹配: MD5={comparison_result['md5_match']}, 像素={comparison_result['pixel_match']}")
                        test_results.append({
                            'object': obj['path'],
                            'status': 'mismatch',
                            'md5_match': comparison_result['md5_match'],
                            'pixel_match': comparison_result['pixel_match']
                        })
                else:
                    failed_tests += 1
                    logger.error(f"    ✗ 验证失败: {comparison_result['error']}")
                    test_results.append({
                        'object': obj['path'],
                        'status': 'error',
                        'error': comparison_result['error']
                    })
                
            except Exception as e:
                failed_tests += 1
                logger.error(f"    ✗ 测试失败: {e}")
                test_results.append({
                    'object': obj['path'],
                    'status': 'exception',
                    'error': str(e)
                })
    
    # 输出测试结果
    logger.info("\n" + "=" * 60)
    logger.info("解包功能测试完成")
    logger.info(f"总对象数量: {total_objects}")
    logger.info(f"测试成功: {successful_tests}")
    logger.info(f"测试失败: {failed_tests}")
    logger.info(f"成功率: {successful_tests/total_objects*100:.2f}%")
    
    # 详细结果
    logger.info("\n详细测试结果:")
    logger.info("-" * 60)
    
    success_count = 0
    mismatch_count = 0
    error_count = 0
    exception_count = 0
    
    for result in test_results:
        if result['status'] == 'success':
            success_count += 1
            logger.info(f"✓ {result['object']}: 完全匹配")
        elif result['status'] == 'mismatch':
            mismatch_count += 1
            logger.info(f"⚠ {result['object']}: 图像不匹配")
        elif result['status'] == 'error':
            error_count += 1
            logger.info(f"✗ {result['object']}: {result['error']}")
        elif result['status'] == 'exception':
            exception_count += 1
            logger.info(f"✗ {result['object']}: 异常 - {result['error']}")
    
    logger.info("\n统计摘要:")
    logger.info(f"完全成功: {success_count}")
    logger.info(f"图像不匹配: {mismatch_count}")
    logger.info(f"验证错误: {error_count}")
    logger.info(f"系统异常: {exception_count}")
    
    if successful_tests == total_objects:
        logger.info("\n🎉 所有测试通过！SIS系统解包功能完全正常！")
    elif successful_tests > 0:
        logger.info(f"\n⚠️ 部分测试通过 ({successful_tests}/{total_objects})，系统基本可用")
    else:
        logger.error("\n❌ 所有测试失败，系统存在问题")
    
    logger.info("=" * 60)

if __name__ == "__main__":
    test_unpack_functionality()
