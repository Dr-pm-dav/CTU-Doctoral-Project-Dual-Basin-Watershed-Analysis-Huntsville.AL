# Troubleshooting — SHAD-RD Platform

This document collects the failure modes that surfaced when the v15 pipeline
was run on a fresh install. Most have been mitigated in the repository layout
(installs moved out of the kernel, `shap` pinned in `requirements.txt`,
GEE project read from an env var). The remainder require manual action.

---

## 1. The Jupyter kernel dies during Phase 0 / early imports

**Symptom**: `Kernel Restarting — The kernel for SHAD_RD_Platform_v15.ipynb appears to have died.`

### 1.1 Cause: in-kernel `pip install` (historical, fixed in v15)

The original Phase 0A cell ran `pip uninstall torch` followed by
`pip install torch ... --index-url https://download.pytorch.org/whl/cu124`
inside the live kernel. On Windows this is a known kernel-killer:

- the uninstall removes a DLL the running interpreter may still hold,
- the reinstall pulls a wheel built against a CUDA runtime the host driver
  may not match, and
- the very next `import torch` segfaults the process.

A second occurrence was the mid-notebook `!pip install shap` cell — pip can
silently downgrade `numpy` to satisfy a wheel constraint, leaving the
already-imported `numpy`/`scipy`/`sklearn` objects pointing at an
ABI-incompatible binary. The next array operation crashes the kernel.

**Fix (already applied in this repo):**

- Phase 0A is now a markdown cell that points to `setup.ps1` / `setup.sh`.
- `shap` is in `requirements.txt`; the `!pip install shap` cell is gone.
- **Never** add `pip install` lines back into the notebook. Install everything
  before starting Jupyter.

### 1.2 Cause: torch loaded the wrong CUDA build for the host

If you have an NVIDIA GPU but the CUDA driver is too old for the cu124 wheels:

```powershell
nvidia-smi              # check "CUDA Version:" in the top-right
```

- CUDA 12.4 wheels need driver ≥ 550 on Linux, ≥ 551 on Windows.
- If your driver is older, install the cu121 wheels instead:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip uninstall -y torch torchvision
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

- If you have no GPU at all, just keep the default CPU wheels (`pip install torch torchvision`).

### 1.3 Cause: Prithvi-300M OOM-killed the kernel

`Prithvi-EO-2.0-300M-TL` is ~1.2 GB on disk and ~4 GB resident once loaded.
On a 8–16 GB RAM machine without a GPU, loading it can trigger the OS OOM
killer, which looks like a kernel death from inside Jupyter.

**Fix:**
- Ensure ≥ 16 GB free RAM before running Module 2A.
- Set `device='cpu'` explicitly if your GPU has < 8 GB VRAM — half-precision
  on a small GPU can also OOM mid-forward-pass.
- If you need to skip Prithvi entirely for a quick smoke test, the notebook
  already supports this: when `prithvi_model` is `None`, training falls back
  to hand-crafted features only (see the dependency-resolution cell).

### 1.4 Cause: `rpy2` cannot find R

On Windows, `import rpy2.robjects` fails with a `DLL load failed` error if
R is not installed or `Rscript` is not on PATH. Symptom in the notebook:
`rpy2 not available -- R stats will use subprocess fallback`. The kernel
itself stays alive but R-dependent cells (Module 4) won't run.

**Fix:**
- Install R 4.4 or 4.5 from <https://cran.r-project.org/>.
- During install, leave the "Add to PATH" option enabled, OR ensure
  `C:\Program Files\R\R-4.5.2\bin\` is in your `PATH`.
- Reopen PowerShell, confirm with `Rscript --version`.
- Restart the Jupyter kernel.

---

## 2. Earth Engine errors

### 2.1 `EEException: Please call ee.Initialize() before using the Earth Engine API`

You haven't run `earthengine authenticate` yet, or the auth token expired.

```powershell
earthengine authenticate          # opens a browser, prompts for Google login
```

The token lives in `~/.config/earthengine/credentials` (Linux/macOS) or
`%USERPROFILE%\.config\earthengine\credentials` (Windows). It is `.gitignore`d.

### 2.2 `Permission denied: Caller does not have permission` / `Project not found`

The GEE project ID in `GEE_PROJECT` is wrong or you aren't a member of it.

- List your registered projects: <https://console.cloud.google.com/earth-engine>
- Set the env var **for the same shell that launches Jupyter**:

```powershell
$env:GEE_PROJECT = "your-project-id"
jupyter notebook SHAD_RD_Platform_v15.ipynb
```

```bash
export GEE_PROJECT=your-project-id
jupyter notebook SHAD_RD_Platform_v15.ipynb
```

The notebook reads `os.environ.get('GEE_PROJECT', 'your-gee-project')` in the EE
init cell — there is no other place to change it.

---

## 3. GDAL / rasterio import errors

Symptom: `ImportError: DLL load failed while importing _io: The specified module could not be found.`

This happens when `rasterio` (pip wheel) and `GDAL` (system) drift out of sync.

**Recommended fix on Windows: use the conda environment.**

```bash
conda env create -f environment.yml
conda activate shad-rd
```

Conda-forge ships matched GDAL/PROJ/rasterio binaries. Pure-pip GDAL on
Windows is fragile.

---

## 4. HuggingFace download failures

Symptom: `ConnectionError: HTTPSConnectionPool ... huggingface.co`.

- If you're behind a corporate proxy, set `HTTPS_PROXY` before launching
  Jupyter.
- The Prithvi model is gated; a HuggingFace account + accepted licence is
  required. Authenticate once with `huggingface-cli login` (token from
  <https://huggingface.co/settings/tokens>).

---

## 5. Streamlit dashboard shows synthetic data only

The dashboard falls back to a synthetic dataset when it cannot find pipeline
outputs. To see real numbers:

1. Run the notebook end-to-end (or at least Modules 1A–1D + 2D).
2. Confirm `data/processed/featured_df.parquet` and
   `outputs/dissertation/tables/*.csv` exist.
3. Restart Streamlit (`Ctrl+C` then re-run `launch_dashboard.bat`/`.sh`).

---

## 6. "I just want to confirm imports work without running the pipeline"

```powershell
.\.venv\Scripts\Activate.ps1
python -c "import numpy, pandas, scipy, sklearn, matplotlib, seaborn, lightgbm, xgboost, shap, torch, transformers, timm, ee, geopandas, rasterio, dataretrieval, rpy2.robjects; print('all imports OK')"
```

If any line fails, fix that one package before restarting Jupyter.
