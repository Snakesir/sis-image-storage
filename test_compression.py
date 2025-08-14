#!/usr/bin/env python3
"""
测试SIS压缩效果的脚本
"""
import sys
import logging
from pathlib import Path
import json
import zlib
import base64
from typing import Dict, Any

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def analyze_compression_results():
    """分析压缩结果"""
    logger.info("=" * 60)
    logger.info("SIS压缩效果分析报告")
    logger.info("=" * 60)
    
    # 检查生成的文件
    data_store = Path("data_store")
    
    # 读取最终索引
    final_index_path = data_store / "sis_index_final.json"
    if not final_index_path.exists():
        logger.error("最终索引文件不存在")
        return
    
    with open(final_index_path, 'r', encoding='utf-8') as f:
        final_index = json.load(f)
    
    # 读取反向映射
    rev_map_path = data_store / "rev_map.json"
    if not rev_map_path.exists():
        logger.error("反向映射文件不存在")
        return
    
    with open(rev_map_path, 'r', encoding='utf-8') as f:
        rev_map = json.load(f)
    
    logger.info(f"发现 {len(final_index['sis'])} 个SIS组")
    logger.info(f"总对象数量: {len(rev_map['objects'])}")
    
    # 分析每个SIS组
    total_original_size = 0
    total_compressed_size = 0
    sis_groups_info = []
    
    for sis_group in final_index['sis']:
        group_id = sis_group['sis_id']
        members = sis_group['members']
        
        # 查找对应的打包文件
        pack_file = None
        for obj in rev_map['objects']:
            if obj['pack'].startswith(group_id):
                pack_file = obj['pack']
                break
        
        if pack_file:
            pack_path = data_store / pack_file
            if pack_path.exists():
                pack_size = pack_path.stat().st_size
                
                # 计算原始大小（只计算被压缩的图像）
                original_sizes = []
                for member in members:
                    member_path = Path("data_raw") / member['path']
                    if member_path.exists():
                        original_sizes.append(member_path.stat().st_size)
                
                if original_sizes:
                    group_original_size = sum(original_sizes)
                    group_compressed_size = pack_size
                    compression_ratio = 1.0 - (group_compressed_size / group_original_size)
                    
                    sis_groups_info.append({
                        'group_id': group_id,
                        'members': [m['path'] for m in members],
                        'original_size': group_original_size,
                        'compressed_size': group_compressed_size,
                        'compression_ratio': compression_ratio,
                        'savings': group_original_size - group_compressed_size
                    })
                    
                    total_original_size += group_original_size
                    total_compressed_size += group_compressed_size
    
    # 显示详细结果
    logger.info("\n详细压缩结果:")
    logger.info("-" * 60)
    
    for group_info in sis_groups_info:
        logger.info(f"SIS组: {group_info['group_id'][:8]}...")
        logger.info(f"  成员: {', '.join(group_info['members'])}")
        logger.info(f"  原始大小: {group_info['original_size'] / 1024:.2f} KB")
        logger.info(f"  压缩后: {group_info['compressed_size'] / 1024:.2f} KB")
        logger.info(f"  压缩率: {group_info['compression_ratio'] * 100:.2f}%")
        logger.info(f"  节省空间: {group_info['savings'] / 1024:.2f} KB")
        logger.info("")
    
    # 总体统计（只针对被压缩的图像）
    if total_original_size > 0:
        overall_compression_ratio = 1.0 - (total_compressed_size / total_original_size)
        total_savings = total_original_size - total_compressed_size
        
        logger.info("SIS压缩统计（仅被压缩的图像）:")
        logger.info("-" * 60)
        logger.info(f"被压缩图像原始大小: {total_original_size / 1024 / 1024:.2f} MB")
        logger.info(f"压缩后总大小: {total_compressed_size / 1024 / 1024:.2f} MB")
        logger.info(f"总体压缩率: {overall_compression_ratio * 100:.2f}%")
        logger.info(f"总节省空间: {total_savings / 1024 / 1024:.2f} MB")
        
        # 计算效率指标
        efficiency = (total_savings / total_original_size) * 100
        logger.info(f"存储效率提升: {efficiency:.2f}%")
        
        # 显示压缩效果评级
        if overall_compression_ratio >= 0.8:
            rating = "优秀"
        elif overall_compression_ratio >= 0.6:
            rating = "良好"
        elif overall_compression_ratio >= 0.4:
            rating = "一般"
        else:
            rating = "较差"
        
        logger.info(f"压缩效果评级: {rating}")
    
    # 计算整体存储节省率（包含所有图像）
    logger.info("\n整体存储节省率（包含所有图像）:")
    logger.info("-" * 60)
    
    # 计算所有原始图像的总大小
    all_raw_size = 0
    all_raw_count = 0
    for image_path in Path("data_raw").glob("*"):
        if image_path.is_file() and image_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
            all_raw_size += image_path.stat().st_size
            all_raw_count += 1
    
    # 计算存储目录的总大小
    all_store_size = 0
    for file_path in data_store.rglob("*"):
        if file_path.is_file():
            all_store_size += file_path.stat().st_size
    
    if all_raw_size > 0:
        overall_savings = 1.0 - (all_store_size / all_raw_size)
        logger.info(f"所有原始图像: {all_raw_size / 1024 / 1024:.2f} MB ({all_raw_count} 个)")
        logger.info(f"存储目录总大小: {all_store_size / 1024 / 1024:.2f} MB")
        logger.info(f"整体存储节省率: {overall_savings * 100:.2f}%")
        logger.info(f"总节省空间: {(all_raw_size - all_store_size) / 1024 / 1024:.2f} MB")
    
    logger.info("=" * 60)
    logger.info("分析完成")

if __name__ == "__main__":
    analyze_compression_results()
