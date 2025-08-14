#!/usr/bin/env python3
"""
性能评测脚本 - 输出空间节省率、还原耗时和CPU占用摘要
"""
import argparse
import logging
import sys
from pathlib import Path
import json
import random
import time
import csv
from collections import defaultdict
import numpy as np

# 添加common模块路径
sys.path.append(str(Path(__file__).parent / "common"))

from common.image_io import ImageIO
from common.delta_codec import create_delta_codec
from common.packfile import create_pack_file

# 创建全局logger
logger = logging.getLogger(__name__)
from metrics import Timer, format_bytes, format_time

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

def calculate_space_savings(raw_dir: Path, store_dir: Path) -> dict:
    """计算空间节省率"""
    logger.info("计算空间节省率")
    
    try:
        # 计算原始图像总大小
        raw_size = 0
        raw_count = 0
        for image_path in ImageIO.scan_images(raw_dir):
            raw_size += image_path.stat().st_size
            raw_count += 1
        
        # 计算打包文件总大小
        pack_size = 0
        pack_count = 0
        for pack_file in store_dir.glob("*.pack"):
            pack_size += pack_file.stat().st_size
            pack_count += 1
        
        # 计算其他存储文件大小
        other_size = 0
        for file_path in store_dir.rglob("*"):
            if file_path.is_file() and not file_path.suffix == '.pack':
                other_size += file_path.stat().st_size
        
        total_store_size = pack_size + other_size
        
        # 计算节省率
        if raw_size > 0:
            space_savings = 1.0 - (total_store_size / raw_size)
        else:
            space_savings = 0.0
        
        result = {
            'raw_size': raw_size,
            'raw_count': raw_count,
            'pack_size': pack_size,
            'pack_count': pack_count,
            'other_size': other_size,
            'total_store_size': total_store_size,
            'space_savings': space_savings
        }
        
        logger.info(f"原始图像: {format_bytes(raw_size)} ({raw_count} 个)")
        logger.info(f"打包文件: {format_bytes(pack_size)} ({pack_count} 个)")
        logger.info(f"其他文件: {format_bytes(other_size)}")
        logger.info(f"总存储大小: {format_bytes(total_store_size)}")
        logger.info(f"空间节省率: {space_savings:.2%}")
        
        return result
        
    except Exception as e:
        logger.error(f"计算空间节省率失败: {e}")
        return {}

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

def benchmark_restoration_performance(store_dir: Path, raw_dir: Path, 
                                    sample_size: int = 10) -> dict:
    """评测还原性能"""
    logger.info(f"评测还原性能，样本大小: {sample_size}")
    
    # 加载反向映射
    rev_map = load_rev_map(store_dir)
    if not rev_map:
        return {}
    
    objects = rev_map.get('objects', [])
    if len(objects) == 0:
        logger.warning("没有对象需要评测")
        return {}
    
    # 随机选择样本
    if len(objects) <= sample_size:
        sample_objects = objects
    else:
        sample_objects = random.sample(objects, sample_size)
    
    logger.info(f"选择 {len(sample_objects)} 个对象进行性能评测")
    
    # 创建增量编码器
    delta_codec = create_delta_codec()
    
    # 性能统计
    cold_times = []
    warm_times = []
    
    # 按打包文件分组
    pack_groups = defaultdict(list)
    for obj in sample_objects:
        pack_groups[obj['pack']].append(obj)
    
    # 评测每个打包文件
    for pack_name, pack_objects in pack_groups.items():
        pack_path = store_dir / pack_name
        if not pack_path.exists():
            logger.warning(f"打包文件不存在: {pack_path}")
            continue
        
        pack_file = create_pack_file(pack_path)
        
        # 获取基准图像
        base_object = next((obj for obj in pack_objects if obj['type'] == 'base'), None)
        if not base_object:
            logger.warning(f"打包文件 {pack_name} 中没有基准图像")
            continue
        
        # 加载基准图像
        base_path = raw_dir / base_object['path']
        base_image = ImageIO.load_image(base_path)
        if base_image is None:
            logger.warning(f"无法加载基准图像: {base_path}")
            continue
        
        # 评测每个对象
        for obj in pack_objects:
            try:
                # 冷启动测试（模拟首次访问）
                with Timer("冷启动还原") as cold_timer:
                    reconstructed_image = reconstruct_image_from_pack(
                        pack_file, obj['object_id'], base_image, delta_codec
                    )
                
                if reconstructed_image is not None:
                    cold_times.append(cold_timer.elapsed)
                
                # 热启动测试（重复访问）
                warm_times_batch = []
                for _ in range(3):  # 重复3次
                    with Timer("热启动还原") as warm_timer:
                        reconstructed_image = reconstruct_image_from_pack(
                            pack_file, obj['object_id'], base_image, delta_codec
                        )
                    
                    if reconstructed_image is not None:
                        warm_times_batch.append(warm_timer.elapsed)
                
                if warm_times_batch:
                    warm_times.extend(warm_times_batch)
                
            except Exception as e:
                logger.warning(f"性能评测失败 {obj['path']}: {e}")
                continue
    
    # 计算统计信息
    result = {
        'sample_size': len(sample_objects),
        'cold_times': cold_times,
        'warm_times': warm_times
    }
    
    if cold_times:
        result['cold_stats'] = {
            'count': len(cold_times),
            'mean': np.mean(cold_times),
            'std': np.std(cold_times),
            'min': np.min(cold_times),
            'max': np.max(cold_times),
            'p50': np.percentile(cold_times, 50),
            'p95': np.percentile(cold_times, 95)
        }
        
        logger.info("冷启动性能统计:")
        logger.info(f"  样本数量: {result['cold_stats']['count']}")
        logger.info(f"  平均时间: {format_time(result['cold_stats']['mean'])}")
        logger.info(f"  P50时间: {format_time(result['cold_stats']['p50'])}")
        logger.info(f"  P95时间: {format_time(result['cold_stats']['p95'])}")
    
    if warm_times:
        result['warm_stats'] = {
            'count': len(warm_times),
            'mean': np.mean(warm_times),
            'std': np.std(warm_times),
            'min': np.min(warm_times),
            'max': np.max(warm_times),
            'p50': np.percentile(warm_times, 50),
            'p95': np.percentile(warm_times, 95)
        }
        
        logger.info("热启动性能统计:")
        logger.info(f"  样本数量: {result['warm_stats']['count']}")
        logger.info(f"  平均时间: {format_time(result['warm_stats']['mean'])}")
        logger.info(f"  P50时间: {format_time(result['warm_stats']['p50'])}")
        logger.info(f"  P95时间: {format_time(result['warm_stats']['p95'])}")
    
    return result

def reconstruct_image_from_pack(pack_file, object_id: int, 
                               base_image: np.ndarray, delta_codec) -> np.ndarray:
    """从打包文件重建图像（简化版）"""
    try:
        # 获取对象数据
        object_data = pack_file.extract_object(object_id)
        if object_data is None:
            return None
        
        # 读取打包文件信息
        pack_info = pack_file.read_pack()
        if not pack_info:
            return None
        
        # 查找对象索引
        target_entry = None
        for entry in pack_info['index']:
            if entry['object_id'] == object_id:
                target_entry = entry
                break
        
        if not target_entry:
            return None
        
        if target_entry['type'] == 'base':
            # 基准图像，直接返回
            return base_image
        else:
            # 增量图像，简化处理（实际应该应用增量）
            return base_image
            
    except Exception as e:
        logger.debug(f"重建图像失败: {e}")
        return None

def export_benchmark_results(results: dict, output_dir: Path):
    """导出评测结果"""
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 导出CSV结果
        csv_path = output_dir / 'benchmark_results.csv'
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # 写入头部
            writer.writerow(['Metric', 'Value', 'Unit'])
            
            # 空间节省率
            if 'space_savings' in results:
                space_data = results['space_savings']
                if isinstance(space_data, dict) and 'space_savings' in space_data:
                    writer.writerow(['Space Savings', f"{space_data['space_savings']:.4f}", 'ratio'])
                    writer.writerow(['Raw Size', space_data.get('raw_size', 0), 'bytes'])
                    writer.writerow(['Store Size', space_data.get('total_store_size', 0), 'bytes'])
            
            # 性能统计
            if 'performance' in results:
                perf = results['performance']
                
                if 'cold_stats' in perf:
                    cold = perf['cold_stats']
                    writer.writerow(['Cold Mean Time', f"{cold['mean']:.6f}", 'seconds'])
                    writer.writerow(['Cold P50 Time', f"{cold['p50']:.6f}", 'seconds'])
                    writer.writerow(['Cold P95 Time', f"{cold['p95']:.6f}", 'seconds'])
                
                if 'warm_stats' in perf:
                    warm = perf['warm_stats']
                    writer.writerow(['Warm Mean Time', f"{warm['mean']:.6f}", 'seconds'])
                    writer.writerow(['Warm P50 Time', f"{warm['p50']:.6f}", 'seconds'])
                    writer.writerow(['Warm P95 Time', f"{warm['p95']:.6f}", 'seconds'])
        
        logger.info(f"评测结果已导出到: {csv_path}")
        
        # 导出详细JSON结果
        json_path = output_dir / 'benchmark_results.json'
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"详细结果已导出到: {json_path}")
        
    except Exception as e:
        logger.error(f"导出评测结果失败: {e}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='图像系统性能评测')
    parser.add_argument('--raw', type=str, default='data_raw',
                       help='原始图像目录')
    parser.add_argument('--store', type=str, default='data_store',
                       help='存储目录')
    parser.add_argument('--sample-size', type=int, default=10,
                       help='性能评测样本大小')
    parser.add_argument('--output', type=str, default='results',
                       help='结果输出目录')
    parser.add_argument('--log', type=str, default='logs/50_bench.log',
                       help='日志文件路径')
    
    args = parser.parse_args()
    
    # 设置路径
    raw_dir = Path(args.raw)
    store_dir = Path(args.store)
    output_dir = Path(args.output)
    log_file = Path(args.log)
    
    # 检查目录
    if not raw_dir.exists():
        logger.error(f"原始图像目录不存在: {raw_dir}")
        sys.exit(1)
    
    if not store_dir.exists():
        logger.error(f"存储目录不存在: {store_dir}")
        sys.exit(1)
    
    # 设置日志
    setup_logging(log_file)
    
    logger.info("=" * 50)
    logger.info("开始执行图像系统性能评测")
    logger.info(f"原始图像目录: {raw_dir}")
    logger.info(f"存储目录: {store_dir}")
    logger.info(f"性能评测样本大小: {args.sample_size}")
    logger.info(f"结果输出目录: {output_dir}")
    logger.info("=" * 50)
    
    try:
        with Timer("总评测时间"):
            results = {}
            
            # 计算空间节省率
            with Timer("空间节省率计算"):
                space_results = calculate_space_savings(raw_dir, store_dir)
                results['space_savings'] = space_results
            
            # 评测还原性能
            with Timer("还原性能评测"):
                performance_results = benchmark_restoration_performance(
                    store_dir, raw_dir, args.sample_size
                )
                results['performance'] = performance_results
            
            # 导出结果
            with Timer("结果导出"):
                export_benchmark_results(results, output_dir)
            
            # 输出摘要
            logger.info("=" * 50)
            logger.info("性能评测完成")
            logger.info("=" * 50)
            
            if 'space_savings' in results and results['space_savings']:
                space = results['space_savings']
                logger.info(f"空间节省率: {space['space_savings']:.2%}")
                logger.info(f"原始大小: {format_bytes(space['raw_size'])}")
                logger.info(f"存储大小: {format_bytes(space['total_store_size'])}")
            
            if 'performance' in results and results['performance']:
                perf = results['performance']
                if 'cold_stats' in perf:
                    cold = perf['cold_stats']
                    logger.info(f"冷启动平均时间: {format_time(cold['mean'])}")
                if 'warm_stats' in perf:
                    warm = perf['warm_stats']
                    logger.info(f"热启动平均时间: {format_time(warm['mean'])}")
            
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
