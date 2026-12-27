# Usage: .\run.ps1 setup | data | backtest | report | dashboard | all   [-Cuda]
# -Cuda installs the GPU build of torch (about 2.5 GB). The CPU build is enough.
param(
    [ValidateSet("setup", "data", "backtest", "report", "dashboard", "all")][string]$Task = "all",
    [switch]$Cuda
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$py = ".\.venv\Scripts\python.exe"

function Invoke-Step([string[]]$StepArgs) {
    & $py @StepArgs
    if ($LASTEXITCODE -ne 0) { throw "Failed: python $StepArgs" }
}
function Install-Env {
    if (-not (Test-Path $py)) { py -m venv .venv }
    if ($Cuda) { $build = "cu126" } else { $build = "cpu" }
    Invoke-Step @("-m", "pip", "install", "torch==2.14.1", "--index-url", "https://download.pytorch.org/whl/$build")
    Invoke-Step @("-m", "pip", "install", "-r", "requirements.txt")
}

if ($Task -in "setup", "all") { Install-Env }
if ($Task -in "data", "all") { Invoke-Step @("-m", "src.data") }
if ($Task -in "backtest", "all") { Invoke-Step @("-m", "src.backtest") }
if ($Task -in "report", "all") { Invoke-Step @("-m", "src.report") }
if ($Task -in "dashboard", "all") { Invoke-Step @("-m", "src.dashboard") }
