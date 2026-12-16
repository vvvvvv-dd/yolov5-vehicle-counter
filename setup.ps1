param([ValidateSet('cpu','cu128')][string]$TorchBuild = 'cpu')
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path '.venv/Scripts/python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'venv creation failed' }
}
$ProjectPython = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path 'vendor/yolov5/detect.py')) {
    git clone --depth 1 --branch v7.0 https://github.com/ultralytics/yolov5.git vendor/yolov5
    if ($LASTEXITCODE -ne 0) { throw 'YOLOv5 clone failed' }
}
& $ProjectPython -m pip install torch==2.7.1 torchvision==0.22.1 --index-url "https://download.pytorch.org/whl/$TorchBuild"
if ($LASTEXITCODE -ne 0) { throw 'PyTorch installation failed' }
& $ProjectPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
& $ProjectPython scripts/patch_upstream.py
if ($LASTEXITCODE -ne 0) { throw 'Compatibility patch failed' }
& $ProjectPython scripts/download_assets.py
if ($LASTEXITCODE -ne 0) { throw 'Asset download failed' }
& $ProjectPython -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Logic tests failed' }
Write-Host 'Ready. Run: .\.venv\Scripts\python.exe app.py'
