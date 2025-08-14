#!/usr/bin/env python3
"""
系统测试脚本 - 验证所有模块是否正常工作
"""
import sys
import logging
from pathlib import Path

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_imports():
    """测试模块导入"""
    logger.info("测试模块导入...")
    
    try:
        # 添加common模块路径
        sys.path.append(str(Path(__file__).parent / "scripts" / "common"))
        
        # 测试基础模块
        import image_io
        logger.info("✓ image_io 模块导入成功")
        
        import hashing
        logger.info("✓ hashing 模块导入成功")
        
        import index_store
        logger.info("✓ index_store 模块导入成功")
        
        import embeddings
        logger.info("✓ embeddings 模块导入成功")
        
        import delta_codec
        logger.info("✓ delta_codec 模块导入成功")
        
        import packfile
        logger.info("✓ packfile 模块导入成功")
        
        import metrics
        logger.info("✓ metrics 模块导入成功")
        
        return True
        
    except ImportError as e:
        logger.error(f"✗ 模块导入失败: {e}")
        return False

def test_basic_functionality():
    """测试基本功能"""
    logger.info("测试基本功能...")
    
    try:
        from image_io import ImageIO
        from hashing import ImageHash
        from metrics import Timer
        
        # 测试计时器
        with Timer("测试计时器") as timer:
            import time
            time.sleep(0.1)
        
        logger.info(f"✓ 计时器测试通过: {timer.elapsed:.3f}s")
        
        # 测试哈希计算
        test_hash = ImageHash.dhash64_from_path(__file__)
        logger.info(f"✓ 哈希计算测试通过: {test_hash:016x}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ 基本功能测试失败: {e}")
        return False

def test_configuration():
    """测试配置文件"""
    logger.info("测试配置文件...")
    
    try:
        config_path = Path("conf/config.yaml")
        if config_path.exists():
            logger.info("✓ 配置文件存在")
            
            import yaml
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            logger.info(f"✓ 配置文件加载成功: {list(config.keys())}")
            return True
        else:
            logger.warning("⚠ 配置文件不存在")
            return False
            
    except Exception as e:
        logger.error(f"✗ 配置文件测试失败: {e}")
        return False

def test_directories():
    """测试目录结构"""
    logger.info("测试目录结构...")
    
    required_dirs = [
        "conf",
        "models", 
        "scripts",
        "scripts/common",
        "data_raw",
        "data_store",
        "data_tmp",
        "logs"
    ]
    
    missing_dirs = []
    for dir_path in required_dirs:
        if not Path(dir_path).exists():
            missing_dirs.append(dir_path)
    
    if missing_dirs:
        logger.warning(f"⚠ 缺失目录: {missing_dirs}")
        return False
    else:
        logger.info("✓ 所有必需目录都存在")
        return True

def test_dependencies():
    """测试依赖包"""
    logger.info("测试依赖包...")
    
    dependencies = [
        ('numpy', 'numpy'),
        ('PIL', 'Pillow'),
        ('cv2', 'opencv-python'),
        ('yaml', 'PyYAML'),
        ('tqdm', 'tqdm')
    ]
    
    missing_deps = []
    for module_name, package_name in dependencies:
        try:
            __import__(module_name)
            logger.info(f"✓ {package_name} 可用")
        except ImportError:
            missing_deps.append(package_name)
            logger.warning(f"⚠ {package_name} 不可用")
    
    if missing_deps:
        logger.warning(f"缺失依赖包: {missing_deps}")
        logger.info("请运行: pip install " + " ".join(missing_deps))
        return False
    else:
        logger.info("✓ 所有基础依赖包都可用")
        return True

def main():
    """主测试函数"""
    logger.info("=" * 50)
    logger.info("开始系统测试")
    logger.info("=" * 50)
    
    tests = [
        ("目录结构", test_directories),
        ("依赖包", test_dependencies),
        ("配置文件", test_configuration),
        ("模块导入", test_imports),
        ("基本功能", test_basic_functionality)
    ]
    
    results = []
    for test_name, test_func in tests:
        logger.info(f"\n--- {test_name} ---")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"测试 {test_name} 异常: {e}")
            results.append((test_name, False))
    
    # 输出测试结果摘要
    logger.info("\n" + "=" * 50)
    logger.info("测试结果摘要")
    logger.info("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        logger.info(f"{test_name}: {status}")
        if result:
            passed += 1
    
    logger.info(f"\n总体结果: {passed}/{total} 测试通过")
    
    if passed == total:
        logger.info("🎉 所有测试通过！系统可以正常使用。")
        return 0
    else:
        logger.warning("⚠ 部分测试失败，请检查上述问题。")
        return 1

if __name__ == "__main__":
    sys.exit(main())
