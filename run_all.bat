@echo off
chcp 65001 >nul
echo ========================================
echo 图像相似性索引和打包系统 (SIS)
echo ========================================
echo.

REM 检查Python是否可用
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请确保Python已安装并在PATH中
    pause
    exit /b 1
)

echo Python环境检查通过
echo.

REM 检查目录结构
if not exist "data_raw" (
    echo 警告: data_raw目录不存在，正在创建...
    mkdir data_raw
    echo 请将图像文件放入data_raw目录，然后重新运行此脚本
    pause
    exit /b 1
)

if not exist "conf\config.yaml" (
    echo 错误: 配置文件不存在
    pause
    exit /b 1
)

echo 目录结构检查通过
echo.

REM 创建必要的目录
if not exist "logs" mkdir logs
if not exist "data_store" mkdir data_store
if not exist "results" mkdir results

echo 开始执行处理流程...
echo.

REM 步骤1: 生成哈希索引
echo [步骤1/5] 生成哈希索引...
python scripts\10_hash_index.py --raw data_raw --out data_store\sis_index.json
if errorlevel 1 (
    echo 错误: 哈希索引生成失败
    pause
    exit /b 1
)
echo ✓ 哈希索引生成完成
echo.

REM 步骤2: 嵌入向量细筛
echo [步骤2/5] 嵌入向量细筛...
python scripts\20_embed_refine.py --cfg conf\config.yaml --index data_store\sis_index.json --out data_store\sis_index_final.json
if errorlevel 1 (
    echo 错误: 嵌入向量细筛失败
    pause
    exit /b 1
)
echo ✓ 嵌入向量细筛完成
echo.

REM 步骤3: 生成打包文件
echo [步骤3/5] 生成打包文件...
python scripts\30_build_pack.py --index data_store\sis_index_final.json --store data_store
if errorlevel 1 (
    echo 错误: 打包文件生成失败
    pause
    exit /b 1
)
echo ✓ 打包文件生成完成
echo.

REM 步骤4: 验证解包正确性
echo [步骤4/5] 验证解包正确性...
python scripts\40_unpack_check.py --store data_store --raw data_raw
if errorlevel 1 (
    echo 警告: 部分图像验证失败，但继续执行
    echo.
)

REM 步骤5: 性能评测
echo [步骤5/5] 性能评测...
python scripts\50_bench.py --raw data_raw --store data_store --output results
if errorlevel 1 (
    echo 警告: 性能评测失败
    echo.
)

echo.
echo ========================================
echo 所有步骤执行完成！
echo ========================================
echo.
echo 输出文件位置:
echo - 索引文件: data_store\sis_index*.json
echo - 打包文件: data_store\*.pack
echo - 反向映射: data_store\rev_map.json
echo - 评测结果: results\benchmark_results.*
echo - 日志文件: logs\*.log
echo.
echo 按任意键退出...
pause >nul
