#!/usr/bin/env python3
"""
嵌入细筛脚本 - 用TFLite MobileNetV3 feature-vector做细筛
输出: data_store/sis_index_final.json
"""
import argparse
import logging
import sys
from pathlib import Path
import uuid
import numpy as np
from collections import defaultdict
import yaml

# 添加common模块路径
sys.path.append(str(Path(__file__).parent / "common"))

from common.image_io import ImageIO
from common.embeddings import create_embedding_extractor, cosine_similarity
from common.index_store import create_index_store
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

def load_config(config_path: Path) -> dict:
    """加载配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        logger.info(f"配置文件加载成功: {config_path}")
        return config
    except Exception as e:
        logger.error(f"加载配置文件失败: {e}")
        return {}

def load_coarse_index(index_path: Path) -> dict:
    """加载粗筛索引"""
    try:
        index_store = create_index_store(index_path)
        index_data = index_store.load()
        if not index_data:
            logger.error("无法加载粗筛索引")
            return {}
        
        logger.info(f"粗筛索引加载成功: {len(index_data.get('photos', []))} 个图像")
        return index_data
    except Exception as e:
        logger.error(f"加载粗筛索引失败: {e}")
        return {}

def extract_features_for_cluster(cluster: dict, photos: list, 
                               extractor, raw_dir: Path) -> tuple:
    """为聚类提取特征向量"""
    cluster_photos = []
    cluster_images = []
    
    # 收集聚类中的图像
    for member_id in cluster['members']:
        photo = next((p for p in photos if p['photo_id'] == member_id), None)
        if not photo:
            logger.warning(f"未找到照片: {member_id}")
            continue
        
        image_path = raw_dir / photo['path']
        if not image_path.exists():
            logger.warning(f"图像文件不存在: {image_path}")
            continue
        
        # 加载图像
        image = ImageIO.load_image(image_path)
        if image is None:
            logger.warning(f"无法加载图像: {image_path}")
            continue
        
        cluster_photos.append(photo)
        cluster_images.append(image)
    
    if not cluster_images:
        return [], []
    
    try:
        # 提取特征向量
        features = extractor.extract_features(cluster_images)
        return cluster_photos, features
    except Exception as e:
        logger.error(f"提取特征失败: {e}")
        return [], []

def refine_clusters_with_embeddings(clusters: list, photos: list, 
                                   extractor, raw_dir: Path,
                                   cosine_threshold: float = 0.95) -> list:
    """使用嵌入向量细筛聚类"""
    logger.info(f"开始细筛聚类，余弦相似度阈值: {cosine_threshold}")
    
    sis_groups = []
    processed_photos = set()
    
    for cluster_idx, cluster in enumerate(clusters):
        logger.info(f"处理聚类 {cluster_idx + 1}/{len(clusters)}: {len(cluster['members'])} 个成员")
        
        # 提取特征向量
        cluster_photos, features = extract_features_for_cluster(
            cluster, photos, extractor, raw_dir
        )
        
        if len(cluster_photos) < 2:
            logger.warning(f"聚类 {cluster_idx} 有效成员不足，跳过")
            continue
        
        # 构建相似度图
        n_photos = len(cluster_photos)
        similarity_matrix = np.zeros((n_photos, n_photos))
        
        for i in range(n_photos):
            for j in range(i + 1, n_photos):
                sim = cosine_similarity(features[i], features[j])
                similarity_matrix[i, j] = sim
                similarity_matrix[j, i] = sim
        
        # 使用连通分量算法找到SIS
        sis_groups_in_cluster = find_connected_components(
            cluster_photos, similarity_matrix, cosine_threshold
        )
        
        # 添加到结果中
        for sis_group in sis_groups_in_cluster:
            if len(sis_group) >= 2:  # 至少2个成员
                sis_id = str(uuid.uuid4())
                
                # 计算统计信息
                widths = [p['w'] for p in sis_group]
                heights = [p['h'] for p in sis_group]
                
                sis_data = {
                    'sis_id': sis_id,
                    'members': [
                        {
                            'photo_id': p['photo_id'],
                            'path': p['path'],
                            'w': p['w'],
                            'h': p['h']
                        }
                        for p in sis_group
                    ],
                    'cosine_threshold': cosine_threshold,
                    'stats': {
                        'n': len(sis_group),
                        'w_med': int(np.median(widths)),
                        'h_med': int(np.median(heights))
                    }
                }
                
                sis_groups.append(sis_data)
                processed_photos.update(p['photo_id'] for p in sis_group)
    
    logger.info(f"细筛完成，生成 {len(sis_groups)} 个SIS组")
    
    # 统计SIS大小分布
    sis_sizes = [sis['stats']['n'] for sis in sis_groups]
    if sis_sizes:
        logger.info(f"平均SIS大小: {sum(sis_sizes) / len(sis_sizes):.2f}")
        logger.info(f"SIS大小分布: {dict(sorted([(size, sis_sizes.count(size)) for size in set(sis_sizes)]))}")
    
    return sis_groups

def find_connected_components(photos: list, similarity_matrix: np.ndarray, 
                             threshold: float) -> list:
    """找到连通分量（SIS组）"""
    n_photos = len(photos)
    visited = [False] * n_photos
    components = []
    
    def dfs(node: int, component: list):
        visited[node] = True
        component.append(photos[node])
        
        for neighbor in range(n_photos):
            if not visited[neighbor] and similarity_matrix[node, neighbor] >= threshold:
                dfs(neighbor, component)
    
    # 对每个未访问的节点进行DFS
    for i in range(n_photos):
        if not visited[i]:
            component = []
            dfs(i, component)
            if len(component) >= 2:  # 至少2个成员
                components.append(component)
    
    return components

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='图像嵌入向量细筛')
    parser.add_argument('--cfg', type=str, default='conf/config.yaml',
                       help='配置文件路径')
    parser.add_argument('--index', type=str, default='data_store/sis_index.json',
                       help='粗筛索引文件路径')
    parser.add_argument('--out', type=str, default='data_store/sis_index_final.json',
                       help='输出细筛索引文件路径')
    parser.add_argument('--raw', type=str, default='data_raw',
                       help='原始图像目录')
    parser.add_argument('--log', type=str, default='logs/20_embed_refine.log',
                       help='日志文件路径')
    
    args = parser.parse_args()
    
    # 设置路径
    config_path = Path(args.cfg)
    index_path = Path(args.index)
    output_path = Path(args.out)
    raw_dir = Path(args.raw)
    log_file = Path(args.log)
    
    # 检查文件
    if not config_path.exists():
        logger.error(f"配置文件不存在: {config_path}")
        sys.exit(1)
    
    if not index_path.exists():
        logger.error(f"粗筛索引文件不存在: {index_path}")
        sys.exit(1)
    
    if not raw_dir.exists():
        logger.error(f"原始图像目录不存在: {raw_dir}")
        sys.exit(1)
    
    # 设置日志
    setup_logging(log_file)
    
    logger.info("=" * 50)
    logger.info("开始执行图像嵌入向量细筛")
    logger.info(f"配置文件: {config_path}")
    logger.info(f"粗筛索引: {index_path}")
    logger.info(f"输出文件: {output_path}")
    logger.info(f"原始图像目录: {raw_dir}")
    logger.info("=" * 50)
    
    try:
        with Timer("总执行时间"):
            # 加载配置
            with Timer("配置加载"):
                config = load_config(config_path)
                if not config:
                    sys.exit(1)
            
            # 加载粗筛索引
            with Timer("粗筛索引加载"):
                index_data = load_coarse_index(index_path)
                if not index_data:
                    sys.exit(1)
            
            # 创建特征提取器
            with Timer("模型加载"):
                model_path = Path(config.get('embed', {}).get('model', 'models/mobilenet_v3_small_featurevec.tflite'))
                if not model_path.exists():
                    logger.warning(f"模型文件不存在: {model_path}")
                    logger.info("请将模型文件放置在正确位置，或使用其他后端")
                
                extractor = create_embedding_extractor(model_path)
                if not extractor:
                    logger.error("无法创建特征提取器")
                    sys.exit(1)
            
            # 细筛聚类
            with Timer("嵌入向量细筛"):
                cosine_threshold = config.get('embed', {}).get('cosine_threshold', 0.95)
                sis_groups = refine_clusters_with_embeddings(
                    index_data['coarse_clusters'],
                    index_data['photos'],
                    extractor,
                    raw_dir,
                    cosine_threshold
                )
            
            # 创建最终索引数据
            final_index_data = {
                'version': 1,
                'created_at': None,  # 由IndexStore自动填充
                'sis': sis_groups
            }
            
            # 保存最终索引
            with Timer("最终索引保存"):
                index_store = create_index_store(output_path)
                if not index_store.save(final_index_data):
                    logger.error("保存最终索引失败")
                    sys.exit(1)
            
            # 输出统计信息
            total_sis_members = sum(sis['stats']['n'] for sis in sis_groups)
            logger.info("=" * 50)
            logger.info("嵌入向量细筛完成")
            logger.info(f"SIS组数量: {len(sis_groups)}")
            logger.info(f"总成员数量: {total_sis_members}")
            logger.info(f"余弦相似度阈值: {cosine_threshold}")
            logger.info("=" * 50)
            
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
