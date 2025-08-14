# 模型文件说明

本目录用于存放图像特征提取模型文件。

## 推荐模型

### MobileNetV3 Small (推荐)
- **文件名**: `mobilenet_v3_small_featurevec.tflite`
- **描述**: 轻量级特征提取模型，适合移动设备和资源受限环境
- **输入尺寸**: 224x224x3
- **特征维度**: 1280
- **模型大小**: ~2.5MB

## 获取模型的方法

### 方法1: 从TensorFlow Hub下载
```bash
# 安装tensorflow-hub
pip install tensorflow-hub

# 下载并转换模型
python -c "
import tensorflow as tf
import tensorflow_hub as hub

# 下载模型
model = hub.load('https://tfhub.dev/google/imagenet/mobilenet_v3_small_100_224/feature_vector/4')

# 转换为TFLite
converter = tf.lite.TFLiteConverter.from_saved_model(model)
tflite_model = converter.convert()

# 保存模型
with open('mobilenet_v3_small_featurevec.tflite', 'wb') as f:
    f.write(tflite_model)
"
```

### 方法2: 使用预训练模型
可以从以下地址下载预训练的TFLite模型：
- [TensorFlow Lite Model Hub](https://www.tensorflow.org/lite/models)
- [Google AI Hub](https://aihub.google.com/)

### 方法3: 使用其他模型格式
如果无法获取TFLite模型，系统会自动回退到：
1. TensorFlow SavedModel (.pb)
2. TensorFlow H5 (.h5)
3. ONNX (.onnx)

## 模型要求

### TFLite模型
- 必须是特征提取模型（输出为特征向量）
- 输入应该是图像数据
- 输出应该是归一化的特征向量

### TensorFlow模型
- 支持SavedModel或H5格式
- 应该包含预处理逻辑
- 输出应该是特征向量

### ONNX模型
- 支持图像输入
- 输出应该是特征向量
- 建议使用NCHW格式

## 自定义模型

如果需要使用自定义模型，请确保：

1. 模型能够处理图像输入
2. 输出是固定维度的特征向量
3. 特征向量已经过L2归一化
4. 模型文件放在此目录下

## 故障排除

### 模型加载失败
1. 检查模型文件是否存在
2. 确认模型格式是否正确
3. 查看日志文件了解详细错误
4. 尝试使用其他格式的模型

### 特征提取失败
1. 检查输入图像尺寸是否匹配
2. 确认模型预处理要求
3. 验证模型输出格式

### 性能问题
1. 使用更轻量级的模型
2. 调整批处理大小
3. 考虑使用GPU加速（如果可用）

## 支持的模型类型

- **图像分类模型**: 提取倒数第二层作为特征
- **特征提取模型**: 直接输出特征向量
- **多任务模型**: 使用特征分支的输出

## 注意事项

1. 模型文件可能较大，建议使用Git LFS管理
2. 不同模型的预处理方式可能不同
3. 特征维度会影响存储和计算开销
4. 建议在相同数据集上测试模型效果
