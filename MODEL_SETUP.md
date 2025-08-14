# 模型文件准备指南

## 概述

本系统使用MobileNetV3模型进行图像特征提取，用于精确的图像相似性检测。在运行系统之前，需要准备相应的模型文件。

## 模型要求

- **模型类型**: MobileNetV3 Small (特征向量版本)
- **输入尺寸**: 224x224x3 (RGB)
- **输出**: 1280维特征向量
- **格式**: TFLite (.tflite)
- **文件路径**: `models/mobilenet_v3_small_featurevec.tflite`

## 准备方法

### 方法1：创建测试模型（推荐）

**Windows用户**：
```bash
# 双击运行
create_model.bat

# 或在PowerShell中运行
.\create_model.bat
```

**手动运行**：
```bash
python create_test_model.py
```

### 方法2：自动下载

**Windows用户**：
```bash
# 双击运行
download_model.bat

# 或在PowerShell中运行
.\download_model.bat
```

**手动运行**：
```bash
python download_model.py
```

### 方法2：手动下载

1. 访问TensorFlow Hub：https://tfhub.dev/google/imagenet/mobilenet_v3_small_100_224/feature_vector/4
2. 下载模型文件
3. 转换为TFLite格式
4. 保存为 `models/mobilenet_v3_small_featurevec.tflite`

### 方法3：使用完整安装脚本

```bash
# 安装所有依赖并准备模型
install.bat
```

## 模型文件结构

```
models/
├── mobilenet_v3_small_featurevec.tflite  # 主要模型文件
└── README.md                             # 模型说明文档
```

## 验证模型

运行以下命令验证模型是否正确加载：

```bash
python test_system.py
```

如果看到"模型加载成功"的消息，说明模型准备完成。

## 故障排除

### 问题1：下载失败
**解决方案**：
- 检查网络连接
- 尝试使用VPN
- 手动下载模型文件

### 问题2：模型格式错误
**解决方案**：
- 确保文件是TFLite格式
- 检查文件大小（应该>1MB）
- 重新下载或转换

### 问题3：内存不足
**解决方案**：
- 关闭其他程序
- 增加虚拟内存
- 使用更小的模型

## 性能优化

- **TFLite Runtime**: 最快的推理速度
- **TensorFlow CPU**: 兼容性最好
- **ONNX Runtime**: 中等性能，良好兼容性

## 技术支持

如果遇到问题，请：
1. 查看 `logs/` 目录中的日志文件
2. 运行 `test_system.py` 进行诊断
3. 检查Python环境和依赖版本
