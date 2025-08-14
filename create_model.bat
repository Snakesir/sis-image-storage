@echo off
chcp 65001 >nul
echo ========================================
echo MobileNetV3模型创建工具
echo ========================================
echo.

echo 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误：未找到Python，请先安装Python 3.10+
    pause
    exit /b 1
)

echo 运行模型创建程序...
python create_test_model.py

if errorlevel 1 (
    echo.
    echo 模型创建失败，请检查错误信息
    pause
    exit /b 1
)

echo.
echo 模型创建完成！
echo 检查 models/ 目录中的文件
pause
