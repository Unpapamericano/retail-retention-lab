$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$env:UV_CACHE_DIR = Join-Path $PWD.Path '.uv-cache'
$env:UV_PROJECT_ENVIRONMENT = Join-Path $PWD.Path '.venv'
$uv = (Get-Command uv.exe -ErrorAction SilentlyContinue).Source
if (!$uv) { $uv = (Get-Item "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\astral-sh.uv_*\uv.exe" | Select-Object -First 1).FullName }
if (!$uv) { throw 'uv not found' }
if (!(Test-Path uv.lock)) {
    & $uv lock --python 3.12.14 --no-python-downloads --no-build
    if ($LASTEXITCODE) { throw 'Resolution failed' }
}
& $uv sync --locked --python 3.12.14 --no-python-downloads --no-build
if ($LASTEXITCODE) { throw 'Sync failed' }
