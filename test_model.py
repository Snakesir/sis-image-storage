#!/usr/bin/env python3
"""
测试MobileNet模型是否能正常工作的脚本
"""
import sys
import logging
from pathlib import Path
import numpy as np
import cv2

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_tflite_model():
    """测试TFLite模型"""
    logger.info("测试TFLite模型...")
    
    try:
        import tflite_runtime.interpreter as tflite
        logger.info("✓ tflite_runtime 可用")
        
        model_path = Path("models/mobilenet_v3_small_featurevec.tflite")
        if not model_path.exists():
            logger.error(f"✗ TFLite模型文件不存在: {model_path}")
            return False
        
        # 加载模型
        interpreter = tflite.Interpreter(model_path=str(model_path))
        interpreter.allocate_tensors()
        
        # 获取输入输出信息
        input_details = interpreter.get_input_details()
        output_details = interpreter.get_output_details()
        
        input_shape = input_details[0]['shape']
        output_shape = output_details[0]['shape']
        
        logger.info(f"✓ TFLite模型加载成功")
        logger.info(f"  输入形状: {input_shape}")
        logger.info(f"  输出形状: {output_shape}")
        
        # 创建测试图像
        test_image = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        
        # 预处理
        input_data = test_image.astype(np.float32) / 255.0
        input_data = np.expand_dims(input_data, axis=0)
        
        # 推理
        interpreter.set_tensor(input_details[0]['index'], input_data)
        interpreter.invoke()
        
        # 获取输出
        output_data = interpreter.get_tensor(output_details[0]['index'])
        
        logger.info(f"✓ 推理成功，输出特征维度: {output_data.shape}")
        logger.info(f"  特征向量范围: [{output_data.min():.4f}, {output_data.max():.4f}]")
        
        return True
        
    except ImportError:
        logger.warning("⚠ tflite_runtime 不可用，尝试TensorFlow")
        return test_tensorflow_model()
    except Exception as e:
        logger.error(f"✗ TFLite模型测试失败: {e}")
        return False

def test_tensorflow_model():
    """测试TensorFlow模型"""
    logger.info("测试TensorFlow模型...")
    
    try:
        import tensorflow as tf
        logger.info("✓ TensorFlow 可用")
        
        model_path = Path("models/mobilenet-v3-tensorflow2-small-075-224-feature-vector-v1")
        if not model_path.exists():
            logger.error(f"✗ TensorFlow模型目录不存在: {model_path}")
            return False
        
        # 加载模型
        model = tf.saved_model.load(str(model_path))
        logger.info("✓ TensorFlow模型加载成功")
        
        # 创建测试图像
        test_image = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        
        # 预处理
        input_data = test_image.astype(np.float32) / 255.0
        input_data = np.expand_dims(input_data, axis=0)
        
        # 推理
        if hasattr(model, 'predict'):
            output_data = model.predict(input_data, verbose=0)
        else:
            output_data = model(input_data)
        
        logger.info(f"✓ 推理成功，输出特征维度: {output_data.shape}")
        
        # 转换为numpy数组
        if hasattr(output_data, 'numpy'):
            output_data = output_data.numpy()
        
        logger.info(f"  特征向量范围: [{output_data.min():.4f}, {output_data.max():.4f}]")
        
        return True
        
    except ImportError:
        logger.error("✗ TensorFlow 不可用")
        return False
    except Exception as e:
        logger.error(f"✗ TensorFlow模型测试失败: {e}")
        return False

def test_image_processing():
    """测试图像处理功能"""
    logger.info("测试图像处理功能...")
    
    try:
        # 检查是否有测试图像
        data_raw_dir = Path("data_raw")
        if not data_raw_dir.exists():
            logger.warning("⚠ data_raw目录不存在")
            return False
        
        # 查找图像文件
        image_files = list(data_raw_dir.glob("*.jpg")) + list(data_raw_dir.glob("*.png"))
        if not image_files:
            logger.warning("⚠ 没有找到测试图像文件")
            return False
        
        # 测试读取第一张图像
        test_image_path = image_files[0]
        logger.info(f"测试图像: {test_image_path}")
        
        # 读取图像
        image = cv2.imread(str(test_image_path))
        if image is None:
            logger.error(f"✗ 无法读取图像: {test_image_path}")
            return False
        
        # 调整大小
        resized = cv2.resize(image, (224, 224))
        logger.info(f"✓ 图像处理成功: {image.shape} -> {resized.shape}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ 图像处理测试失败: {e}")
        return False

def main():
    """主测试函数"""
    logger.info("=" * 50)
    logger.info("开始MobileNet模型测试")
    logger.info("=" * 50)
    
    tests = [
        ("图像处理", test_image_processing),
        ("TFLite模型", test_tflite_model),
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
        logger.info("🎉 所有测试通过！MobileNet模型可以正常使用。")
        return 0
    else:
        logger.warning("⚠ 部分测试失败，请检查上述问题。")
        return 1

if __name__ == "__main__":
    sys.exit(main())
