# SIS (Similar Image Storage) 图像相似性存储系统

## 🎯 项目简介

SIS是一个基于深度学习的智能图像压缩存储系统，通过识别相似图像并应用增量编码技术，实现高效的图像存储和压缩。

## ✨ 核心特性

### 🔍 **智能图像识别**
- 使用**MobileNetV3**深度学习模型进行图像特征提取
- 支持多种图像格式：JPG、PNG、BMP、TIFF等
- 基于余弦相似度的智能图像分组

### 🗜️ **高效压缩算法**
- **增量编码压缩**：使用bsdiff4算法计算图像差异
- **智能文件过滤**：自动跳过小于500KB的小文件，避免负压缩率
- **多层压缩**：Base64编码 + JSON序列化 + zlib压缩

### 📊 **完整性能分析**
- 实时压缩率统计
- 解包性能基准测试
- 详细的存储节省率分析

## 🚀 版本信息

### **v1.0.0 - 完整功能版本** (2025-08-14)

#### 🎉 **新增功能**
- ✅ 完整的SIS图像压缩流水线
- ✅ MobileNetV3深度学习模型集成
- ✅ 智能增量编码压缩系统
- ✅ 完整的解包验证功能
- ✅ 性能基准测试套件

#### 🔧 **技术特性**
- **压缩算法**：bsdiff4增量编码 + zlib最终压缩
- **图像处理**：PNG格式标准化，保证无损质量
- **智能优化**：500KB阈值过滤，避免小文件负压缩
- **完整验证**：100%解包成功率，像素级图像验证

#### 📈 **性能指标**
- **空间节省率**：98.99%
- **压缩效果**：63.56% (仅被压缩图像)
- **解包成功率**：100%
- **平均解包时间**：35-38ms

## 🏗️ 系统架构

```
data_raw/          # 原始图像目录
├── *.jpg/png      # 输入图像文件
scripts/            # 核心处理脚本
├── 10_hash_index.py      # 图像哈希索引
├── 20_embed_refine.py    # 特征提取和相似性检测
├── 30_build_pack.py      # 增量编码压缩
├── 40_unpack_check.py    # 解包验证
├── 50_bench.py           # 性能基准测试
└── common/               # 公共模块
    ├── embeddings.py     # 深度学习特征提取
    ├── delta_codec.py    # 增量编码器
    ├── packfile.py       # 打包文件处理
    ├── image_io.py       # 图像I/O操作
    └── hashing.py        # 图像哈希算法
data_store/         # 压缩存储目录
├── *.pack          # 压缩包文件
├── sis_index.json  # 相似图像索引
└── rev_map.json    # 反向映射表
```

## 🛠️ 安装和使用

### **环境要求**
- Python 3.8+
- TensorFlow 2.x
- OpenCV
- Pillow
- NumPy

### **快速开始**

1. **克隆仓库**
```bash
git clone <your-repository-url>
cd sis_root
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **运行完整系统**
```bash
# 使用批处理文件（Windows）
run_all.bat

# 或使用PowerShell脚本
run_all.ps1

# 或手动运行各个步骤
python scripts/10_hash_index.py
python scripts/20_embed_refine.py
python scripts/30_build_pack.py
python scripts/50_bench.py
```

4. **测试解包功能**
```bash
python test_unpack.py
```

5. **分析压缩效果**
```bash
python test_compression.py
```

## 📊 性能测试结果

### **压缩效果**
- **原始图像**：442.63 MB (222个)
- **压缩后**：4.47 MB
- **空间节省率**：98.99%
- **压缩率**：63.56% (SIS压缩)

### **解包性能**
- **冷启动**：平均37.77ms
- **热启动**：平均35.61ms
- **成功率**：100%

## 🔬 技术细节

### **图像处理流程**
1. **图像加载**：解码原始压缩格式 → RGB像素数组
2. **特征提取**：MobileNetV3 → 1024维特征向量
3. **相似性检测**：余弦相似度 + 阈值过滤
4. **增量编码**：bsdiff4算法计算图像差异
5. **最终压缩**：zlib压缩打包文件

### **压缩策略**
- **大文件** (>500KB)：进行增量编码压缩
- **小文件** (<500KB)：跳过增量编码，避免负压缩率
- **格式标准化**：统一转换为PNG格式，保证质量

### **增量编码原理**
```
原始图像A → 基准图像
原始图像B → 增量数据(ΔB = B - A)
原始图像C → 增量数据(ΔC = C - A)

存储：A + ΔB + ΔC (通常比A+B+C小很多)
```

## 📝 文件说明

### **核心脚本**
- `10_hash_index.py`：生成图像哈希索引，粗粒度相似性分组
- `20_embed_refine.py`：深度学习特征提取，精粒度相似性检测
- `30_build_pack.py`：创建增量编码压缩包
- `40_unpack_check.py`：验证压缩包完整性
- `50_bench.py`：系统性能基准测试

### **测试脚本**
- `test_model.py`：MobileNet模型功能测试
- `test_compression.py`：压缩效果分析
- `test_unpack.py`：解包功能完整测试

### **配置文件**
- `conf/config.yaml`：系统配置参数
- `requirements.txt`：Python依赖包列表

## 🎯 应用场景

- **个人照片库压缩**：识别相似照片，大幅节省存储空间
- **企业图像存储**：批量图像去重和压缩
- **云存储优化**：减少云存储成本
- **图像备份系统**：智能增量备份

## 🔮 未来规划

- [ ] 支持更多图像格式（WebP、AVIF等）
- [ ] 实现分布式压缩处理
- [ ] 添加图像质量评估
- [ ] 支持视频帧压缩
- [ ] 开发Web管理界面

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

## 📞 联系方式

如有问题或建议，请通过以下方式联系：
- 提交GitHub Issue
- 发送邮件至：[your-email@example.com]

---

**⭐ 如果这个项目对你有帮助，请给个Star支持一下！**
