#!/usr/bin/env python3
"""
快速下载MobileNetV3 TFLite模型
"""

import os
import sys
from pathlib import Path
import urllib.request
import hashlib

def main():
    print("正在下载MobileNetV3模型...")
    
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
            return
    
    # 尝试从多个源下载
    urls = [
        "https://storage.googleapis.com/download.tensorflow.org/models/mobilenet_v3_small_100_224_feature_vector_4.tflite",
        "https://github.com/tensorflow/models/raw/master/research/slim/nets/mobilenet/mobilenet_v3_small_100_224_feature_vector_4.tflite",
        "https://tfhub.dev/google/imagenet/mobilenet_v3_small_100_224/feature_vector/4?tf-hub-format=compressed"
    ]
    
    for i, url in enumerate(urls, 1):
        try:
            print(f"尝试从源 {i} 下载...")
            
            # 下载文件
            urllib.request.urlretrieve(url, model_path)
            
            # 检查文件大小
            if model_path.exists() and model_path.stat().st_size > 1000000:  # 至少1MB
                print(f"下载成功！文件大小: {model_path.stat().st_size / 1024 / 1024:.1f} MB")
                print(f"模型保存在: {model_path}")
                return
            else:
                print("下载失败：文件太小")
                model_path.unlink(missing_ok=True)
                
        except Exception as e:
            print(f"从源 {i} 下载失败: {e}")
            model_path.unlink(missing_ok=True)
    
    # 如果下载失败，尝试创建简单模型
    print("\n下载失败，尝试创建简单模型...")
    
    try:
        import tensorflow as tf
        print("使用TensorFlow创建模型...")
        
        # 创建简单的MobileNetV3模型
        model = tf.keras.applications.MobileNetV3Small(
            input_shape=(224, 224, 3),
            include_top=False,
            weights='imagenet'
        )
        
        # 添加特征向量输出
        x = tf.keras.layers.GlobalAveragePooling2D()(model.output)
        x = tf.keras.layers.Dense(1280, activation=None)(x)
        
        feature_model = tf.keras.Model(inputs=model.input, outputs=x)
        
        # 转换为TFLite
        converter = tf.lite.TFLiteConverter.from_keras_model(feature_model)
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
        
        tflite_model = converter.convert()
        
        # 保存
        with open(model_path, 'wb') as f:
            f.write(tflite_model)
        
        print(f"模型创建成功！保存在: {model_path}")
        
    except ImportError:
        print("错误：未安装TensorFlow")
        print("请运行以下命令安装依赖：")
        print("pip install tensorflow")
        print("\n或者手动下载模型文件：")
        print("1. 访问: https://tfhub.dev/google/imagenet/mobilenet_v3_small_100_224/feature_vector/4")
        print("2. 下载并转换为TFLite格式")
        print("3. 保存为: models/mobilenet_v3_small_featurevec.tflite")
        return
    except Exception as e:
        print(f"创建模型失败: {e}")
        return

if __name__ == "__main__":
    main()
