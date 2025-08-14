@echo off
chcp 65001 >nul
echo ========================================
echo 图像相似性索引和打包系统 (SIS)
echo 依赖包自动安装脚本
echo ========================================
echo.

REM 检查Python是否可用
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请确保Python已安装并在PATH中
    echo 请访问 https://www.python.org/downloads/ 下载并安装Python
    pause
    exit /b 1
)

echo Python环境检查通过
echo.

REM 检查pip是否可用
pip --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到pip，请确保pip已正确安装
    pause
    exit /b 1
)

echo pip环境检查通过
echo.

REM 升级pip
echo 正在升级pip...
python -m pip install --upgrade pip
if errorlevel 1 (
    echo 警告: pip升级失败，继续安装依赖包
    echo.
)

REM 安装基础依赖
echo 正在安装基础依赖包...
pip install numpy Pillow opencv-python PyYAML tqdm
if errorlevel 1 (
    echo 错误: 基础依赖包安装失败
    pause
    exit /b 1
)

echo ✓ 基础依赖包安装完成
echo.

REM 尝试安装TFLite Runtime
echo 正在尝试安装TFLite Runtime...
pip install tflite-runtime
if errorlevel 1 (
    echo 警告: TFLite Runtime安装失败，将使用TensorFlow作为替代
    echo.
    
    echo 正在安装TensorFlow CPU版本...
    pip install tensorflow-cpu
    if errorlevel 1 (
        echo 警告: TensorFlow安装失败，将使用ONNX Runtime作为替代
        echo.
        
        echo 正在安装ONNX Runtime...
        pip install onnxruntime
        if errorlevel 1 (
            echo 警告: 所有机器学习后端安装失败
            echo 系统可能无法进行特征提取
            echo.
        ) else (
            echo ✓ ONNX Runtime安装完成
        )
    ) else (
        echo ✓ TensorFlow CPU安装完成
    )
) else (
    echo ✓ TFLite Runtime安装完成
)

echo.

REM 尝试安装增量编码支持
echo 正在安装增量编码支持...
pip install bsdiff4
if errorlevel 1 (
    echo 警告: bsdiff4安装失败，增量编码功能可能受限
    echo 建议下载xdelta3.exe到项目根目录
    echo.
) else (
    echo ✓ bsdiff4安装完成
)

echo.

REM 尝试安装性能加速包
echo 正在安装性能加速包...
pip install faiss-cpu
if errorlevel 1 (
    echo 警告: faiss-cpu安装失败，将使用基础算法
    echo.
) else (
    echo ✓ faiss-cpu安装完成
)

echo.

REM 安装开发工具（可选）
echo 正在安装开发工具...
pip install pytest black flake8
if errorlevel 1 (
    echo 警告: 开发工具安装失败，不影响基本功能
    echo.
) else (
    echo ✓ 开发工具安装完成
)

echo.
echo ========================================
echo 依赖包安装完成！
echo ========================================
echo.

REM 运行系统测试
echo 正在运行系统测试...
python test_system.py
if errorlevel 1 (
    echo.
    echo 警告: 系统测试失败，请检查上述问题
    echo.
) else (
    echo.
    echo ✓ 系统测试通过！系统可以正常使用
    echo.
)

echo 安装完成！现在可以：
echo 1. 将图像文件放入data_raw目录
echo 2. 运行 run_all.bat 或 run_all.ps1 开始处理
echo.
echo 按任意键退出...
pause >nul
