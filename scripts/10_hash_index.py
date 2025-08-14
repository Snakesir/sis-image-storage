#!/usr/bin/env python3
"""
哈希索引脚本 - 对data_raw/做dHash粗筛+候选聚合
输出: data_store/sis_index.json
"""
import argparse
import logging
import sys
from pathlib import Path
import uuid
from collections import defaultdict
import os

# 添加common模块路径
sys.path.append(str(Path(__file__).parent / "common"))

from common.image_io import ImageIO
from common.hashing import ImageHash
from common.index_store import create_index_store, generate_photo_id
from common.metrics import Timer, format_bytes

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
    
    # 返回logger实例
    return logging.getLogger(__name__)

def scan_and_hash_images(raw_dir: Path, hamming_threshold: int = 6) -> tuple:
    """扫描图像并计算哈希值"""
    logger.info(f"开始扫描图像目录: {raw_dir}")
    
    # 扫描图像文件
    image_files = ImageIO.scan_images(raw_dir)
    logger.info(f"找到 {len(image_files)} 个图像文件")
    
    photos = []
    hash_buckets = defaultdict(list)
    
    # 处理每个图像
    for img_path in image_files:
        try:
            # 获取文件信息
            file_stat = img_path.stat()
            photo_id = generate_photo_id(img_path, file_stat.st_size, file_stat.st_mtime)
            
            # 获取图像信息
            img_info = ImageIO.get_image_info(img_path)
            if not img_info:
                logger.warning(f"无法获取图像信息: {img_path}")
                continue
            
            # 计算dHash64
            hash64 = ImageHash.dhash64_from_path(img_path)
            if hash64 == 0:
                logger.warning(f"计算哈希失败: {img_path}")
                continue
            
            # 获取哈希桶
            bucket = ImageHash.get_hash_bucket(hash64)
            
            # 创建照片记录
            photo = {
                'photo_id': photo_id,
                'path': str(img_path.relative_to(raw_dir)),
                'w': img_info['width'],
                'h': img_info['height'],
                'hash64': f"{hash64:016x}",
                'bucket': bucket,
                'size_bytes': img_info['size_bytes']
            }
            
            photos.append(photo)
            hash_buckets[bucket].append(photo)
            
        except Exception as e:
            logger.error(f"处理图像失败 {img_path}: {e}")
            continue
    
    logger.info(f"成功处理 {len(photos)} 个图像")
    logger.info(f"哈希桶数量: {len(hash_buckets)}")
    
    # 计算桶统计信息
    bucket_sizes = [len(bucket) for bucket in hash_buckets.values()]
    if bucket_sizes:
        avg_bucket_size = sum(bucket_sizes) / len(bucket_sizes)
        max_bucket_size = max(bucket_sizes)
        logger.info(f"平均桶大小: {avg_bucket_size:.2f}")
        logger.info(f"最大桶大小: {max_bucket_size}")
    
    return photos, hash_buckets

def cluster_similar_images(photos: list, hash_buckets: dict, 
                          hamming_threshold: int = 6) -> list:
    """聚类相似图像"""
    logger.info(f"开始聚类相似图像，汉明距离阈值: {hamming_threshold}")
    
    clusters = []
    processed_photos = set()
    
    # 处理每个哈希桶
    for bucket_id, bucket_photos in hash_buckets.items():
        if len(bucket_photos) < 2:
            continue
        
        logger.debug(f"处理桶 {bucket_id}，包含 {len(bucket_photos)} 个图像")
        
        # 在桶内进行聚类
        bucket_clusters = []
        bucket_processed = set()
        
        for i, photo1 in enumerate(bucket_photos):
            if photo1['photo_id'] in bucket_processed:
                continue
            
            # 创建新聚类
            cluster_members = [photo1['photo_id']]
            bucket_processed.add(photo1['photo_id'])
            
            # 查找相似图像
            hash1 = int(photo1['hash64'], 16)
            
            for j, photo2 in enumerate(bucket_photos):
                if i == j or photo2['photo_id'] in bucket_processed:
                    continue
                
                hash2 = int(photo2['hash64'], 16)
                hamming_dist = ImageHash.hamming_distance(hash1, hash2)
                
                if hamming_dist <= hamming_threshold:
                    cluster_members.append(photo2['photo_id'])
                    bucket_processed.add(photo2['photo_id'])
            
            # 如果聚类有多个成员，添加到结果中
            if len(cluster_members) >= 2:
                cluster = {
                    'cluster_id': str(uuid.uuid4()),
                    'members': cluster_members,
                    'method': 'dhash@64',
                    'threshold': hamming_threshold
                }
                bucket_clusters.append(cluster)
                processed_photos.update(cluster_members)
        
        clusters.extend(bucket_clusters)
    
    # 统计聚类信息
    cluster_sizes = [len(cluster['members']) for cluster in clusters]
    if cluster_sizes:
        logger.info(f"聚类数量: {len(clusters)}")
        logger.info(f"平均聚类大小: {sum(cluster_sizes) / len(cluster_sizes):.2f}")
        logger.info(f"聚类大小分布: {dict(sorted([(size, cluster_sizes.count(size)) for size in set(cluster_sizes)]))}")
    
    return clusters

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='图像哈希索引生成')
    parser.add_argument('--raw', type=str, default='data_raw', 
                       help='原始图像目录')
    parser.add_argument('--out', type=str, default='data_store/sis_index.json',
                       help='输出索引文件路径')
    parser.add_argument('--threshold', type=int, default=6,
                       help='汉明距离阈值')
    parser.add_argument('--log', type=str, default='logs/10_hash_index.log',
                       help='日志文件路径')
    
    args = parser.parse_args()
    
    # 设置路径
    raw_dir = Path(args.raw)
    output_path = Path(args.out)
    log_file = Path(args.log)
    
    # 设置日志
    logger = setup_logging(log_file)
    
    # 检查输入目录
    if not raw_dir.exists():
        logger.error(f"输入目录不存在: {raw_dir}")
        sys.exit(1)
    
    logger.info("=" * 50)
    logger.info("开始执行图像哈希索引生成")
    logger.info(f"输入目录: {raw_dir}")
    logger.info(f"输出文件: {output_path}")
    logger.info(f"汉明距离阈值: {args.threshold}")
    logger.info("=" * 50)
    
    try:
        with Timer("总执行时间"):
            # 扫描图像并计算哈希
            with Timer("图像扫描和哈希计算"):
                photos, hash_buckets = scan_and_hash_images(raw_dir, args.threshold)
            
            # 聚类相似图像
            with Timer("相似图像聚类"):
                clusters = cluster_similar_images(photos, hash_buckets, args.threshold)
            
            # 创建索引数据
            index_data = {
                'version': 1,
                'created_at': None,  # 由IndexStore自动填充
                'photos': photos,
                'coarse_clusters': clusters
            }
            
            # 保存索引
            with Timer("索引保存"):
                index_store = create_index_store(output_path)
                if not index_store.save(index_data):
                    logger.error("保存索引失败")
                    sys.exit(1)
            
            # 输出统计信息
            total_size = sum(photo['size_bytes'] for photo in photos)
            logger.info("=" * 50)
            logger.info("索引生成完成")
            logger.info(f"总图像数量: {len(photos)}")
            logger.info(f"聚类数量: {len(clusters)}")
            logger.info(f"总文件大小: {format_bytes(total_size)}")
            logger.info("=" * 50)
            
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
