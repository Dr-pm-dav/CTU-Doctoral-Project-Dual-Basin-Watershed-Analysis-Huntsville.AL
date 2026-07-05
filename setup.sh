#!/usr/bin/env bash
# SHAD-RD Platform — Linux/macOS fresh-install bootstrap
# Run from the repo root:  ./setup.sh
set -euo pipefail

echo "=== SHAD-RD Platform setup (Linux/macOS) ==="

# 1. Locate Python
if ! command -v python3 >/dev/null 2>&1; then
    echo "Python3 not found. Install Python 3.11 or 3.12 (e.g. via pyenv or your package manager)." >&2
    exit 1
fi
PYVER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "Found Python $PYVER"
case "$PYVER" in
    3.11|3.12) ;;
    *) echo "WARN: Python $PYVER is outside the tested range (3.11/3.12). Continuing." ;;
esac

# 2. Create + activate venv
if [ ! -d .venv ]; then
    echo "Creating .venv ..."
    python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

# 3. Upgrade base tooling
echo "Upgrading pip / setuptools / wheel ..."
python -m pip install --upgrade pip setuptools wheel -q

# 4. Install requirements
echo "Installing requirements.txt ..."
python -m pip install -r requirements.txt

# 5. Optional: CUDA torch on Linux
if command -v nvidia-smi >/dev/null 2>&1; then
    echo "NVIDIA GPU detected. Installing CUDA-12.4 PyTorch wheels ..."
    python -m pip uninstall -y torch torchvision
    python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
    python -c "import torch; print(f'PyTorch {torch.__version__} | CUDA available: {torch.cuda.is_available()}')"
else
    echo "No NVIDIA GPU detected. Keeping CPU-only PyTorch."
fi

cat <<'NEXT'

=== Next steps (manual) ===
  1. Authenticate Earth Engine (opens a browser):
       earthengine authenticate
  2. Set your Cloud project ID for this shell:
       export GEE_PROJECT=your-gee-project   # replace with your Cloud project ID
  3. Install R 4.4+ from your package manager.  rpy2 needs Rscript on PATH.
       (Debian/Ubuntu: sudo apt install r-base)
       (macOS:         brew install r)
  4. Install R packages:
       Rscript R/setup_environment.R
  5. Start Jupyter:
       jupyter notebook SHAD_RD_Platform_v15.ipynb

Setup complete.
NEXT
