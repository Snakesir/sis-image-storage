#!/usr/bin/env python3
"""
打包构建脚本 - 选择基准并用xdelta生成.pack文件
输出: data_store/<sis_id>.pack + rev_map.json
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

def load_final_index(index_path: Path) -> dict:
    """加载最终索引"""
    try:
        with open(index_path, 'r', encoding='utf-8') as f:
            index_data = json.load(f)
        logger.info(f"最终索引加载成功: {len(index_data.get('sis', []))} 个SIS组")
        return index_data
    except Exception as e:
        logger.error(f"加载最终索引失败: {e}")
        return {}

def select_base_image(sis_group: dict, raw_dir: Path) -> tuple:
    """选择基准图像（选择中位分辨率的成员）"""
    members = sis_group['members']
    
    if len(members) == 0:
        return None, None
    
    # 过滤掉太小的图像（小于500KB的不进行增量编码）
    MIN_SIZE_FOR_DELTA = 500 * 1024  # 500KB
    valid_members = []
    
    for member in members:
        member_path = raw_dir / member['path']
        if member_path.exists():
            file_size = member_path.stat().st_size
            if file_size >= MIN_SIZE_FOR_DELTA:
                valid_members.append(member)
            else:
                logger.info(f"跳过小文件 {member['path']} ({file_size/1024:.1f}KB < {MIN_SIZE_FOR_DELTA/1024:.1f}KB)")
    
    if len(valid_members) < 2:
        logger.warning(f"SIS组 {sis_group['sis_id']} 中有效文件数量不足，跳过")
        return None, None
    
    # 计算每个成员的分辨率
    resolutions = []
    for member in valid_members:
        resolution = member['w'] * member['h']
        resolutions.append((resolution, member))
    
    # 按分辨率排序
    resolutions.sort(key=lambda x: x[0])
    
    # 选择中位数
    median_idx = len(resolutions) // 2
    base_member = resolutions[median_idx][1]
    
    # 加载基准图像
    base_path = raw_dir / base_member['path']
    if not base_path.exists():
        logger.error(f"基准图像不存在: {base_path}")
        return None, None
    
    base_image = ImageIO.load_image(base_path)
    if base_image is None:
        logger.error(f"无法加载基准图像: {base_path}")
        return None, None
    
    logger.info(f"选择基准图像: {base_member['path']} ({base_member['w']}x{base_member['h']})")
    return base_member, base_image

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

def create_pack_for_sis(sis_group: dict, raw_dir: Path, 
                        store_dir: Path, delta_codec) -> dict:
    """为SIS组创建打包文件"""
    sis_id = sis_group['sis_id']
    members = sis_group['members']
    
    logger.info(f"为SIS {sis_id} 创建打包文件，成员数量: {len(members)}")
    
    # 选择基准图像
    base_member, base_image = select_base_image(sis_group, raw_dir)
    if base_member is None or base_image is None:
        logger.error(f"无法选择基准图像，跳过SIS {sis_id}")
        return None
    
    # 编码基准图像
    base_bytes = encode_image_to_bytes(base_image)
    if base_bytes is None:
        logger.error(f"编码基准图像失败，跳过SIS {sis_id}")
        return None
    
    # 处理其他成员
    delta_images = []
    pack_objects = []
    
    # 添加基准图像到对象列表
    pack_objects.append({
        'path': str(base_member['path']),
        'pack': f"{sis_id}.pack",
        'object_id': 0,
        'type': 'base'
    })
    
    for i, member in enumerate(members):
        if member['photo_id'] == base_member['photo_id']:
            continue  # 跳过基准图像
        
        try:
            # 加载目标图像
            target_path = raw_dir / member['path']
            if not target_path.exists():
                logger.warning(f"目标图像不存在: {target_path}")
                continue
            
            target_image = ImageIO.load_image(target_path)
            if target_image is None:
                logger.warning(f"无法加载目标图像: {target_path}")
                continue
            
            # 编码目标图像
            target_bytes = encode_image_to_bytes(target_image)
            if target_bytes is None:
                logger.warning(f"编码目标图像失败: {target_path}")
                continue
            
            # 计算增量
            try:
                delta_bytes = delta_codec.encode(base_bytes, target_bytes)
                delta_images.append(delta_bytes)
                
                # 添加到对象列表
                pack_objects.append({
                    'path': str(member['path']),
                    'pack': f"{sis_id}.pack",
                    'object_id': i + 1,
                    'type': 'delta'
                })
                
                logger.debug(f"成功处理成员 {i+1}: {member['path']}")
                
            except Exception as e:
                logger.warning(f"计算增量失败 {member['path']}: {e}")
                continue
                
        except Exception as e:
            logger.warning(f"处理成员失败 {member['path']}: {e}")
            continue
    
    if not delta_images:
        logger.warning(f"SIS {sis_id} 没有有效的增量图像")
        return None
    
    # 创建打包文件
    pack_path = store_dir / f"{sis_id}.pack"
    pack_file = create_pack_file(pack_path)
    
    # 准备元数据
    metadata = {
        'sis_id': sis_id,
        'base_image': {
            'path': str(base_member['path']),
            'width': base_member['w'],
            'height': base_member['h']
        },
        'total_members': len(members),
        'delta_count': len(delta_images),
        'created_at': None  # 由PackFile自动填充
    }
    
    # 创建打包文件
    if not pack_file.create_pack(base_bytes, delta_images, metadata):
        logger.error(f"创建打包文件失败: {pack_path}")
        return None
    
    # 获取打包文件信息
    pack_info = pack_file.get_pack_info()
    if pack_info:
        logger.info(f"打包文件创建成功: {pack_path}")
        logger.info(f"文件大小: {format_bytes(pack_info['file_size'])}")
        logger.info(f"压缩率: {pack_info['compression_ratio']:.2%}")
    
    return {
        'sis_id': sis_id,
        'pack_path': str(pack_path),
        'pack_objects': pack_objects,
        'pack_info': pack_info
    }

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='图像打包文件生成')
    parser.add_argument('--index', type=str, default='data_store/sis_index_final.json',
                       help='最终索引文件路径')
    parser.add_argument('--store', type=str, default='data_store',
                       help='存储目录')
    parser.add_argument('--raw', type=str, default='data_raw',
                       help='原始图像目录')
    parser.add_argument('--log', type=str, default='logs/30_build_pack.log',
                       help='日志文件路径')
    
    args = parser.parse_args()
    
    # 设置路径
    index_path = Path(args.index)
    store_dir = Path(args.store)
    raw_dir = Path(args.raw)
    log_file = Path(args.log)
    
    # 检查文件
    if not index_path.exists():
        logger.error(f"最终索引文件不存在: {index_path}")
        sys.exit(1)
    
    if not raw_dir.exists():
        logger.error(f"原始图像目录不存在: {raw_dir}")
        sys.exit(1)
    
    # 创建存储目录
    store_dir.mkdir(parents=True, exist_ok=True)
    
    # 设置日志
    setup_logging(log_file)
    
    logger.info("=" * 50)
    logger.info("开始执行图像打包文件生成")
    logger.info(f"最终索引: {index_path}")
    logger.info(f"存储目录: {store_dir}")
    logger.info(f"原始图像目录: {raw_dir}")
    logger.info("=" * 50)
    
    try:
        with Timer("总执行时间"):
            # 加载最终索引
            with Timer("最终索引加载"):
                index_data = load_final_index(index_path)
                if not index_data:
                    sys.exit(1)
            
            # 创建增量编码器
            with Timer("增量编码器初始化"):
                delta_codec = create_delta_codec()
            
            # 处理每个SIS组
            sis_groups = index_data.get('sis', [])
            logger.info(f"开始处理 {len(sis_groups)} 个SIS组")
            
            successful_packs = []
            failed_sis = []
            
            for i, sis_group in enumerate(sis_groups):
                logger.info(f"处理SIS组 {i+1}/{len(sis_groups)}: {sis_group['sis_id']}")
                
                try:
                    pack_result = create_pack_for_sis(
                        sis_group, raw_dir, store_dir, delta_codec
                    )
                    
                    if pack_result:
                        successful_packs.append(pack_result)
                    else:
                        failed_sis.append(sis_group['sis_id'])
                        
                except Exception as e:
                    logger.error(f"处理SIS组失败 {sis_group['sis_id']}: {e}")
                    failed_sis.append(sis_group['sis_id'])
                    continue
            
            # 创建反向映射文件
            with Timer("反向映射文件创建"):
                rev_map = {
                    'version': 1,
                    'objects': []
                }
                
                for pack_result in successful_packs:
                    rev_map['objects'].extend(pack_result['pack_objects'])
                
                rev_map_path = store_dir / 'rev_map.json'
                with open(rev_map_path, 'w', encoding='utf-8') as f:
                    json.dump(rev_map, f, indent=2, ensure_ascii=False)
                
                logger.info(f"反向映射文件已保存: {rev_map_path}")
            
            # 输出统计信息
            total_objects = len(rev_map['objects'])
            total_pack_size = sum(
                pack_result['pack_info']['file_size'] 
                for pack_result in successful_packs 
                if pack_result['pack_info']
            )
            
            logger.info("=" * 50)
            logger.info("图像打包文件生成完成")
            logger.info(f"成功打包SIS组: {len(successful_packs)}")
            logger.info(f"失败SIS组: {len(failed_sis)}")
            logger.info(f"总对象数量: {total_objects}")
            logger.info(f"总打包文件大小: {format_bytes(total_pack_size)}")
            
            if failed_sis:
                logger.info(f"失败的SIS组: {failed_sis}")
            logger.info("=" * 50)
            
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
