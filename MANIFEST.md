# SHAD-RD Platform repository manifest (public release)

Generated locally for GitHub upload.

## Redactions applied vs. private staged copy

- Local Windows paths (`C:\Users\stefa\AppData\Roaming\JupyterLab\...`)
  in cached notebook stdout outputs have been rewritten to `~/JupyterLab/...`
  and `~/.local/lib/python3.10/site-packages` where applicable.
- The Earth Engine project ID default `ctu-cs-bda` has been replaced with the
  placeholder `your-gee-project` in the notebook, `docs/troubleshooting.md`,
  `setup.ps1`, and `setup.sh`.
- Notebook cell inputs, cell execution counts, R scripts, the Streamlit
  dashboard, `models/lgbm_turbidity.pkl`, and all requirements files were
  otherwise untouched.

| path | bytes | sha256 |
| --- | ---: | --- |
| `.gitignore` | 936 | `3526046f683b442aaaf983ca9eabc3794d301f6092ede4ad77e94ea11f599ebd` |
| `LICENSE` | 1075 | `4cb766db25fb4cfeedf7062f1af5dd1de537ca929a32a7a1d43bdbe5b16f26ba` |
| `R/scripts/01_statistical_analysis.R` | 10086 | `29a7509d779daaa5f220168ca5d56bf7ee94af09013bdea002a648d9c116bf8c` |
| `R/scripts/02_statistical_analysis.R` | 11191 | `ac887cea565bc60ffe81b2d2f1617965d409a31985387d463d7cf039ea813d39` |
| `R/setup_environment.R` | 775 | `bc1e29ee848334d35d3d66461122a1034633d96962e3086d58dabca6013b3f5a` |
| `README.md` | 2656 | `80f7385af8f27511e5b2b8d75fa7a13d748393f5a46b18c2c816070c947aa070` |
| `SHAD_RD_Platform_v15.ipynb` | 618552 | `417703abac630c645ca47459548d77c48beb27e58fa02832b8ec7092583d68cf` |
| `app/requirements.txt` | 292 | `ac3b1e071e95fc729267e7370a0f82682fd10e290399976eee30e0da30ef2805` |
| `app/streamlit_dashboard.py` | 52488 | `4871780760136ffc3b781c0586327282010e86576035da7c2b58bf538e42be46` |
| `data/processed/.gitkeep` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `data/raw/.gitkeep` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `docs/troubleshooting.md` | 6218 | `62e40b00e3e36171e4b7ccda14c076ee71c8242116249e09f1b23816f4ee7ca4` |
| `environment.yml` | 1464 | `cf10f0465572cb9479e18fa33e916ba53e8109dc1538001f88f50c4b37205077` |
| `launch_dashboard.bat` | 540 | `8b8ab94d00e53bf698c2bbaab43a9e20a963c6c0cb42a3bbf4144cdab9aaf8c5` |
| `launch_dashboard.sh` | 562 | `143a2188bd112b6c698aef76ec3fa846ca193f00c0ae29731b3d858693f51945` |
| `logs/.gitkeep` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `models/lgbm_turbidity.pkl` | 3079737 | `6cf0b187e6a12bbc7d97f8738c38fad467796fd0b3ed105835e531477db2a559` |
| `outputs/dissertation/.gitkeep` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `requirements.txt` | 2538 | `ef118d589bbb0f8e935211614c04f69325593c29249d3a3aaa1a593fda07964c` |
| `setup.ps1` | 2933 | `511cffc64f0810eba155fe2b9970b712ce9c571a0d5581d9ad01f9c87be99b70` |
| `setup.sh` | 2080 | `4da0d1f9246669df88c44ff9b68015a486176dcb51e106b715ed4fa4557c310a` |

Total files: 21
Total bytes: 3794123
