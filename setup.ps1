# SHAD-RD Platform — Windows fresh-install bootstrap
# Run from the repo root in PowerShell:
#     .\setup.ps1
#
# What this does (in order):
#   1. Creates .venv (Python 3.11/3.12)
#   2. Activates it
#   3. Upgrades pip/setuptools/wheel
#   4. Installs requirements.txt
#   5. Installs CUDA-12.4 PyTorch wheels IF a CUDA-capable GPU is present
#   6. Reminds you to run `earthengine authenticate` and to install R 4.4+
#
# If you already have a venv, skip the Python install and just do
# `pip install -r requirements.txt` from inside it.

$ErrorActionPreference = "Stop"

Write-Host "=== SHAD-RD Platform setup (Windows) ===" -ForegroundColor Cyan

# --- 1. Locate Python ---
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Error "Python not found on PATH. Install Python 3.11 or 3.12 from https://www.python.org/downloads/"
}
$pyver = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
Write-Host "Found Python $pyver"
if ($pyver -notin @("3.11","3.12")) {
    Write-Warning "Python $pyver is outside the tested range (3.11/3.12). Continuing anyway."
}

# --- 2. Create + activate venv ---
if (-not (Test-Path .venv)) {
    Write-Host "Creating .venv ..."
    & python -m venv .venv
}
& .\.venv\Scripts\Activate.ps1

# --- 3. Upgrade base tooling ---
Write-Host "Upgrading pip / setuptools / wheel ..."
& python -m pip install --upgrade pip setuptools wheel -q

# --- 4. Install requirements ---
Write-Host "Installing requirements.txt ..."
& python -m pip install -r requirements.txt

# --- 5. Optionally install CUDA torch ---
$hasNvidia = (Get-Command nvidia-smi -ErrorAction SilentlyContinue) -ne $null
if ($hasNvidia) {
    Write-Host "NVIDIA GPU detected. Installing CUDA-12.4 PyTorch wheels ..." -ForegroundColor Yellow
    & python -m pip uninstall -y torch torchvision
    & python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
    & python -c "import torch; print(f'PyTorch {torch.__version__} | CUDA available: {torch.cuda.is_available()}')"
} else {
    Write-Host "No NVIDIA GPU detected (nvidia-smi not found). Keeping CPU-only PyTorch." -ForegroundColor Yellow
}

# --- 6. Earth Engine + R reminder ---
Write-Host ""
Write-Host "=== Next steps (manual) ===" -ForegroundColor Green
Write-Host "  1. Authenticate Earth Engine (opens a browser):"
Write-Host "       earthengine authenticate"
Write-Host "  2. Set your Cloud project ID for this shell:"
Write-Host "       `$env:GEE_PROJECT = 'your-gee-project'   # replace with your Cloud project ID"
Write-Host "  3. Install R 4.4+ from https://cran.r-project.org/  (rpy2 needs it on PATH)"
Write-Host "  4. Run the R package installer:"
Write-Host "       Rscript R\setup_environment.R"
Write-Host "  5. Start Jupyter:"
Write-Host "       jupyter notebook SHAD_RD_Platform_v15.ipynb"
Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
