# Starts Checked Answers at http://127.0.0.1:8000
# The first run also installs the Python and web packages inside this folder.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    py -3.12 -m venv .venv
    & $python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
    if ($LASTEXITCODE) { throw 'Installing PyTorch failed.' }
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE) { throw 'Installing the Python packages failed.' }
}
if (-not (Test-Path 'web\dist\index.html')) {
    Push-Location web
    npm ci --cache ..\.cache\npm
    if ($LASTEXITCODE) { throw 'Installing the web packages failed.' }
    npm run build
    if ($LASTEXITCODE) { throw 'Building the web page failed.' }
    Pop-Location
}
& $python -m checked_answers @args
