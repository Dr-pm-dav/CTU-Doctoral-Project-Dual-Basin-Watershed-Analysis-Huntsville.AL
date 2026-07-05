# SHAD-RD Platform

Socio-Hydrologic Adaptive Radiometric Decision Framework companion package.

This repository is prepared for GitHub upload without changing the source code
inside the notebook, R scripts, dashboard, launchers, or setup helpers. Runtime
data and generated outputs are intentionally excluded so the repository remains
small and reproducible.

## Included Source Files

The package was assembled from the latest SHAD-RD source files found in the
workspace:

| Package path | Source file |
| --- | --- |
| `SHAD_RD_Platform_v15.ipynb` | `Full drafts/SHAD_RD_Platform_v15.ipynb` |
| `R/setup_environment.R` | `v14/R/setup_environment.R` |
| `R/scripts/01_statistical_analysis.R` | `v14/R/scripts/01_statistical_analysis.R` |
| `R/scripts/02_statistical_analysis.R` | `v14/R/scripts/02_statistical_analysis.R` |
| `app/streamlit_dashboard.py` | `v14/streamlit_dashboard.py` |
| `models/lgbm_turbidity.pkl` | `v14/models/lgbm_turbidity.pkl` |

## Repository Layout

```text
shad-rd-platform/
  README.md
  LICENSE
  .gitignore
  requirements.txt
  environment.yml
  setup.ps1
  setup.sh
  SHAD_RD_Platform_v15.ipynb
  launch_dashboard.bat
  launch_dashboard.sh
  app/
    streamlit_dashboard.py
    requirements.txt
  R/
    setup_environment.R
    scripts/
      01_statistical_analysis.R
      02_statistical_analysis.R
  data/
    raw/.gitkeep
    processed/.gitkeep
  outputs/
    dissertation/.gitkeep
  logs/.gitkeep
  models/
    lgbm_turbidity.pkl
  docs/
    troubleshooting.md
```

## Quickstart

### Windows

```powershell
git clone <your-repo-url> shad-rd-platform
cd shad-rd-platform
.\setup.ps1
.\.venv\Scripts\Activate.ps1
earthengine authenticate
$env:GEE_PROJECT = "your-google-cloud-project"
Rscript R\setup_environment.R
jupyter notebook SHAD_RD_Platform_v15.ipynb
```

### Linux or macOS

```bash
git clone <your-repo-url> shad-rd-platform
cd shad-rd-platform
./setup.sh
source .venv/bin/activate
earthengine authenticate
export GEE_PROJECT=your-google-cloud-project
Rscript R/setup_environment.R
jupyter notebook SHAD_RD_Platform_v15.ipynb
```

## Dashboard

After the notebook has produced the required files in `data/` and
`outputs/dissertation/`, launch the dashboard:

```bash
./launch_dashboard.sh
```

On Windows:

```powershell
.\launch_dashboard.bat
```

## Notes For GitHub Upload

- Upload the folder contents as a GitHub repository, or upload the companion zip
  created next to this folder.
- The `.gitignore` keeps generated data, logs, caches, virtual environments, and
  credentials out of the repository.
- The notebook, R scripts, and dashboard were copied as-is; inspect
  `MANIFEST.md` for file hashes.
