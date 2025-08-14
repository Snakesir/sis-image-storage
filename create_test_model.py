#!/usr/bin/env python3
"""
创建MobileNetV3测试模型
"""

import os
import sys
from pathlib import Path
import numpy as np

def create_simple_model():
    """创建一个简单的测试模型"""
    try:
        print("正在创建测试模型...")
        
        # 创建models目录
        models_dir = Path("models")
        models_dir.mkdir(exist_ok=True)
        
        # 模型文件路径
        model_path = models_dir / "mobilenet_v3_small_featurevec.tflite"
        
        # 如果模型已存在，询问是否覆盖
        if model_path.exists():
            response = input(f"模型文件已存在，是否覆盖？(y/N): ").strip().lower()
            if response != 'y':
                print("保留现有模型文件")
                return True
        
        # 尝试导入TensorFlow
        try:
            import tensorflow as tf
            print(f"使用TensorFlow版本: {tf.__version__}")
        except ImportError:
            print("错误：未安装TensorFlow")
            print("请运行: pip install tensorflow")
            return False
        
        print("创建MobileNetV3模型...")
        
        # 创建基础模型
        base_model = tf.keras.applications.MobileNetV3Small(
            input_shape=(224, 224, 3),
            include_top=False,
            weights='imagenet'
        )
        
        # 添加特征向量输出层
        x = tf.keras.layers.GlobalAveragePooling2D()(base_model.output)
        x = tf.keras.layers.Dense(1280, activation=None, name='feature_vector')(x)
        
        # 创建特征提取模型
        feature_model = tf.keras.Model(inputs=base_model.input, outputs=x)
        
        print("转换为TFLite格式...")
        
        # 转换为TFLite
        converter = tf.lite.TFLiteConverter.from_keras_model(feature_model)
        
        # 设置优化选项
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
        converter.target_spec.supported_types = [tf.float32]
        
        # 转换
        tflite_model = converter.convert()
        
        # 保存模型
        with open(model_path, 'wb') as f:
            f.write(tflite_model)
        
        # 验证模型
        file_size = model_path.stat().st_size
        print(f"模型创建成功！")
        print(f"文件路径: {model_path}")
        print(f"文件大小: {file_size / 1024 / 1024:.1f} MB")
        
        # 测试模型加载
        print("测试模型加载...")
        try:
            interpreter = tf.lite.Interpreter(model_content=tflite_model)
            interpreter.allocate_tensors()
            
            # 获取输入输出信息
            input_details = interpreter.get_input_details()
            output_details = interpreter.get_output_details()
            
            print(f"输入形状: {input_details[0]['shape']}")
            print(f"输出形状: {output_details[0]['shape']}")
            print("模型加载测试通过！")
            
        except Exception as e:
            print(f"模型加载测试失败: {e}")
            return False
        
        return True
        
    except Exception as e:
        print(f"创建模型失败: {e}")
        return False

def create_dummy_model():
    """创建一个虚拟模型文件（仅用于测试）"""
    try:
        print("创建虚拟模型文件...")
        
        models_dir = Path("models")
        models_dir.mkdir(exist_ok=True)
        
        model_path = models_dir / "mobilenet_v3_small_featurevec.tflite"
        
        # 创建一个假的TFLite文件（仅用于测试）
        dummy_content = b'TFLITE_MODEL_DUMMY' + b'\x00' * 1000000
        
        with open(model_path, 'wb') as f:
            f.write(dummy_content)
        
        print(f"虚拟模型已创建: {model_path}")
        print("注意：这是一个测试文件，不能用于实际的特征提取")
        return True
        
    except Exception as e:
        print(f"创建虚拟模型失败: {e}")
        return False

def main():
    """主函数"""
    print("=" * 50)
    print("MobileNetV3模型准备工具")
    print("=" * 50)
    
    print("\n选择模型创建方式：")
    print("1. 创建完整的MobileNetV3模型（需要TensorFlow）")
    print("2. 创建虚拟测试模型（仅用于系统测试）")
    print("3. 退出")
    
    while True:
        choice = input("\n请选择 (1-3): ").strip()
        
        if choice == '1':
            if create_simple_model():
                print("\n✅ 模型创建成功！")
            else:
                print("\n❌ 模型创建失败！")
            break
            
        elif choice == '2':
            if create_dummy_model():
                print("\n✅ 虚拟模型创建成功！")
            else:
                print("\n❌ 虚拟模型创建失败！")
            break
            
        elif choice == '3':
            print("退出程序")
            break
            
        else:
            print("无效选择，请重新输入")
    
    print("\n下一步：")
    print("1. 运行 test_system.py 测试系统")
    print("2. 将图像文件放入 data_raw/ 目录")
    print("3. 运行 run_all.bat 开始处理")

if __name__ == "__main__":
    main()
