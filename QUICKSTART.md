# 快速开始指南

## 🚀 5分钟快速上手

### 1. 环境准备
确保您的系统已安装Python 3.10+，然后运行：
```bash
# 双击运行安装脚本
install.bat
```

### 2. 准备模型文件
```bash
# 自动下载AI模型（推荐）
download_model.bat

# 或手动运行
python download_model.py
```

### 3. 准备图像数据
将需要处理的图像文件放入 `data_raw/` 目录：
```
data_raw/
├── photo1.jpg
├── photo2.png
├── vacation/
│   ├── beach1.jpg
│   └── beach2.jpg
└── family/
    ├── group1.jpg
    └── group2.jpg
```

### 4. 一键运行
双击运行 `run_all.bat` 或 `run_all.ps1`，系统将自动：
- 扫描图像并生成哈希索引
- 使用AI模型进行精确聚类
- 生成压缩打包文件
- 验证解包正确性
- 输出性能评测结果

### 5. 查看结果
处理完成后，查看以下文件：
- **索引文件**: `data_store/sis_index*.json`
- **打包文件**: `data_store/*.pack`
- **评测结果**: `results/benchmark_results.csv`
- **详细日志**: `logs/*.log`

## 📁 目录结构说明

```
sis_root/
├── 📁 data_raw/          # 输入图像目录
├── 📁 data_store/        # 输出存储目录
├── 📁 models/            # AI模型目录
├── 📁 scripts/           # 处理脚本
├── 📁 conf/              # 配置文件
├── 📁 logs/              # 日志文件
├── 📁 results/           # 评测结果
├── 📄 install.bat        # 依赖安装脚本
├── 📄 run_all.bat        # 一键运行脚本
├── 📄 run_all.ps1        # PowerShell脚本
└── 📄 test_system.py     # 系统测试脚本
```

## 🔧 手动执行步骤

如果自动脚本出现问题，可以手动执行：

```bash
# 1. 生成哈希索引
python scripts/10_hash_index.py --raw data_raw --out data_store/sis_index.json

# 2. 嵌入向量细筛
python scripts/20_embed_refine.py --cfg conf/config.yaml --index data_store/sis_index.json --out data_store/sis_index_final.json

# 3. 生成打包文件
python scripts/30_build_pack.py --index data_store/sis_index_final.json --store data_store

# 4. 验证解包正确性
python scripts/40_unpack_check.py --store data_store --raw data_raw

# 5. 性能评测
python scripts/50_bench.py --raw data_raw --store data_store
```

## ⚙️ 配置调整

编辑 `conf/config.yaml` 调整参数：

```yaml
hash:
  hamming_threshold: 6    # 哈希相似度阈值（0-64）

embed:
  cosine_threshold: 0.95  # 特征相似度阈值（0-1）
  batch_size: 64          # 批处理大小

sis:
  min_set_size: 2         # 最小相似组大小
```

## 🐛 常见问题

### Q: 安装依赖失败？
**A**: 尝试使用国内镜像源：
```bash
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple/ numpy Pillow opencv-python
```

### Q: 模型文件缺失？
**A**: 系统会自动回退到TensorFlow或ONNX Runtime，无需担心

### Q: 处理速度太慢？
**A**: 调整配置文件中的批处理大小，或安装faiss-cpu加速

### Q: 内存不足？
**A**: 减少批处理大小，或分批处理图像

## 📊 性能指标

典型性能表现（基于测试数据）：
- **空间节省率**: 30-70%（取决于图像相似度）
- **处理速度**: 100-1000张/分钟（取决于硬件配置）
- **准确率**: >95%（基于dHash+AI双重验证）

## 🔍 高级用法

### 自定义模型
将您的模型文件放入 `models/` 目录，系统会自动检测

### 批量处理
```bash
# 处理多个目录
python scripts/10_hash_index.py --raw photos_2023 --out data_store/sis_index_2023.json
python scripts/10_hash_index.py --raw photos_2024 --out data_store/sis_index_2024.json
```

### 性能优化
```bash
# 使用更多CPU核心
set OMP_NUM_THREADS=8
python scripts/20_embed_refine.py --cfg conf/config.yaml --index data_store/sis_index.json --out data_store/sis_index_final.json
```

## 📞 技术支持

如遇问题：
1. 查看 `logs/` 目录下的日志文件
2. 运行 `python test_system.py` 进行系统诊断
3. 检查依赖包是否正确安装
4. 确认输入数据格式是否正确

## 🎯 下一步

- 阅读完整 [README.md](README.md) 了解系统架构
- 查看 [models/README.md](models/README.md) 了解模型配置
- 运行 `python test_system.py` 验证系统状态
- 尝试处理您自己的图像数据

---

**祝您使用愉快！** 🎉
