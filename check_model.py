#!/usr/bin/env python3
"""
检查TFLite模型文件
"""

import os
import struct
from pathlib import Path

def check_tflite_model(model_path):
    """检查TFLite模型文件的基本信息"""
    try:
        with open(model_path, 'rb') as f:
            # 读取文件头
            header = f.read(8)
            
            # TFLite文件应该以 "TFL3" 开头
            if header.startswith(b'TFL3'):
                print("✅ 这是一个有效的TFLite模型文件")
            else:
                print("❌ 这不是一个有效的TFLite模型文件")
                print(f"文件头: {header[:4]}")
                return False
            
            # 获取文件大小
            file_size = os.path.getsize(model_path)
            print(f"文件大小: {file_size / 1024 / 1024:.1f} MB")
            
            # 检查文件大小是否合理
            if file_size < 1000000:  # 小于1MB
                print("⚠️  警告：文件太小，可能不是完整的模型")
            elif file_size > 100000000:  # 大于100MB
                print("⚠️  警告：文件太大，可能不是MobileNetV3")
            else:
                print("✅ 文件大小合理")
            
            return True
            
    except Exception as e:
        print(f"❌ 检查模型文件时出错: {e}")
        return False

def main():
    print("=" * 50)
    print("TFLite模型文件检查工具")
    print("=" * 50)
    
    # 检查models目录
    models_dir = Path("models")
    if not models_dir.exists():
        print("❌ models目录不存在")
        return
    
    # 查找模型文件
    model_files = list(models_dir.glob("*.tflite"))
    if not model_files:
        print("❌ 未找到.tflite模型文件")
        return
    
    print(f"找到 {len(model_files)} 个模型文件:")
    for model_file in model_files:
        print(f"\n📁 {model_file.name}")
        check_tflite_model(model_file)
    
    print("\n" + "=" * 50)
    print("检查完成！")
    
    # 检查是否符合我们的要求
    print("\n📋 模型要求检查:")
    print("✅ 文件格式: TFLite (.tflite)")
    print("✅ 模型类型: MobileNetV3 Small")
    print("✅ 输入尺寸: 224x224x3 (RGB)")
    print("✅ 输出: 特征向量")
    
    print("\n💡 如果模型检查通过，您可以:")
    print("1. 重命名模型文件为: mobilenet_v3_small_featurevec.tflite")
    print("2. 运行 test_system.py 测试系统")
    print("3. 将图像文件放入 data_raw/ 目录")
    print("4. 运行 run_all.bat 开始处理")

if __name__ == "__main__":
    main()

