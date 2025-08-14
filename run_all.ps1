# 图像相似性索引和打包系统 (SIS) - PowerShell脚本
# 使用方法: 右键点击 -> "使用PowerShell运行"

param(
    [string]$RawDir = "data_raw",
    [string]$StoreDir = "data_store",
    [string]$ConfigFile = "conf/config.yaml",
    [switch]$SkipValidation,
    [switch]$SkipBenchmark,
    [switch]$Verbose
)

# 设置控制台编码
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "图像相似性索引和打包系统 (SIS)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查Python是否可用
try {
    $pythonVersion = python --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Python未找到"
    }
    Write-Host "✓ Python环境检查通过: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ 错误: 未找到Python，请确保Python已安装并在PATH中" -ForegroundColor Red
    Write-Host "请访问 https://www.python.org/downloads/ 下载并安装Python" -ForegroundColor Yellow
    Read-Host "按Enter键退出"
    exit 1
}

Write-Host ""

# 检查目录结构
$requiredDirs = @("conf", "scripts", "scripts/common")
$missingDirs = @()

foreach ($dir in $requiredDirs) {
    if (-not (Test-Path $dir)) {
        $missingDirs += $dir
    }
}

if ($missingDirs.Count -gt 0) {
    Write-Host "❌ 错误: 缺失必需目录: $($missingDirs -join ', ')" -ForegroundColor Red
    Read-Host "按Enter键退出"
    exit 1
}

# 检查配置文件
if (-not (Test-Path $ConfigFile)) {
    Write-Host "❌ 错误: 配置文件不存在: $ConfigFile" -ForegroundColor Red
    Read-Host "按Enter键退出"
    exit 1
}

# 检查输入目录
if (-not (Test-Path $RawDir)) {
    Write-Host "⚠ 警告: 输入目录不存在，正在创建: $RawDir" -ForegroundColor Yellow
    New-Item -ItemType Directory -Path $RawDir -Force | Out-Null
    Write-Host "请将图像文件放入 $RawDir 目录，然后重新运行此脚本" -ForegroundColor Yellow
    Read-Host "按Enter键退出"
    exit 1
}

# 创建必要的目录
$dirsToCreate = @("logs", $StoreDir, "results")
foreach ($dir in $dirsToCreate) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "✓ 创建目录: $dir" -ForegroundColor Green
    }
}

Write-Host "✓ 目录结构检查通过" -ForegroundColor Green
Write-Host ""

# 定义执行步骤
$steps = @(
    @{
        Name = "生成哈希索引"
        Script = "scripts/10_hash_index.py"
        Args = @("--raw", $RawDir, "--out", "$StoreDir/sis_index.json")
        LogFile = "logs/10_hash_index.log"
    },
    @{
        Name = "嵌入向量细筛"
        Script = "scripts/20_embed_refine.py"
        Args = @("--cfg", $ConfigFile, "--index", "$StoreDir/sis_index.json", "--out", "$StoreDir/sis_index_final.json")
        LogFile = "logs/20_embed_refine.log"
    },
    @{
        Name = "生成打包文件"
        Script = "scripts/30_build_pack.py"
        Args = @("--index", "$StoreDir/sis_index_final.json", "--store", $StoreDir)
        LogFile = "logs/30_build_pack.log"
    }
)

# 执行主要步骤
$currentStep = 1
foreach ($step in $steps) {
    Write-Host "[步骤 $currentStep/3] $($step.Name)..." -ForegroundColor Blue
    
    $args = $step.Args -join " "
    $command = "python $($step.Script) $args"
    
    if ($Verbose) {
        Write-Host "执行命令: $command" -ForegroundColor Gray
    }
    
    $startTime = Get-Date
    $result = Invoke-Expression $command 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        $duration = (Get-Date) - $startTime
        Write-Host "✓ $($step.Name) 完成 (耗时: $($duration.TotalSeconds.ToString('F1'))s)" -ForegroundColor Green
    } else {
        Write-Host "❌ $($step.Name) 失败" -ForegroundColor Red
        if ($Verbose) {
            Write-Host "错误输出: $result" -ForegroundColor Red
        }
        Read-Host "按Enter键退出"
        exit 1
    }
    
    Write-Host ""
    $currentStep++
}

# 验证步骤（可选）
if (-not $SkipValidation) {
    Write-Host "[步骤 4/4] 验证解包正确性..." -ForegroundColor Blue
    
    $command = "python scripts/40_unpack_check.py --store $StoreDir --raw $RawDir"
    $result = Invoke-Expression $command 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ 验证完成" -ForegroundColor Green
    } else {
        Write-Host "⚠ 验证失败，但继续执行" -ForegroundColor Yellow
        if ($Verbose) {
            Write-Host "错误输出: $result" -ForegroundColor Yellow
        }
    }
    
    Write-Host ""
}

# 性能评测步骤（可选）
if (-not $SkipBenchmark) {
    Write-Host "[步骤 5/5] 性能评测..." -ForegroundColor Blue
    
    $command = "python scripts/50_bench.py --raw $RawDir --store $StoreDir --output results"
    $result = Invoke-Expression $command 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ 性能评测完成" -ForegroundColor Green
    } else {
        Write-Host "⚠ 性能评测失败" -ForegroundColor Yellow
        if ($Verbose) {
            Write-Host "错误输出: $result" -ForegroundColor Yellow
        }
    }
    
    Write-Host ""
}

# 完成总结
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "所有步骤执行完成！" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "输出文件位置:" -ForegroundColor White
Write-Host "- 索引文件: $StoreDir\sis_index*.json" -ForegroundColor Gray
Write-Host "- 打包文件: $StoreDir\*.pack" -ForegroundColor Gray
Write-Host "- 反向映射: $StoreDir\rev_map.json" -ForegroundColor Gray
Write-Host "- 评测结果: results\benchmark_results.*" -ForegroundColor Gray
Write-Host "- 日志文件: logs\*.log" -ForegroundColor Gray

Write-Host ""
Write-Host "使用说明:" -ForegroundColor White
Write-Host "- 查看日志: Get-Content logs\*.log" -ForegroundColor Gray
Write-Host "- 查看结果: Get-Content results\benchmark_results.csv" -ForegroundColor Gray
Write-Host "- 重新运行: .\run_all.ps1 -Verbose" -ForegroundColor Gray

Write-Host ""
Read-Host "按Enter键退出"
