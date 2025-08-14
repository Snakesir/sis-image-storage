@echo off
chcp 65001 >nul
echo 正在下载MobileNetV3模型...
echo.

python download_model.py

if errorlevel 1 (
    echo.
    echo 下载失败，请检查错误信息
    pause
) else (
    echo.
    echo 模型准备完成！
    echo 检查 models/ 目录
)

pause
