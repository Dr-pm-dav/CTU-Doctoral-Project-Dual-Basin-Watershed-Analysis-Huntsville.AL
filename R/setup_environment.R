
# ============================================================================
# SHAD-RD R Setup — Install & Verify All Packages
# ============================================================================
options(repos = c(CRAN = "https://cloud.r-project.org"))

required_pkgs <- c(
  "stats", "car", "effsize", "trend", "Kendall", "nortest",
  "sf", "spdep", "caret", "Metrics",
  "tidyverse", "lubridate", "jsonlite",
  "knitr", "kableExtra", "xtable", "broom", "moments",
  "ggplot2", "patchwork", "scales"
)

missing <- required_pkgs[!required_pkgs %in% installed.packages()[,"Package"]]
if (length(missing) > 0) {
  cat("Installing:", paste(missing, collapse=", "), "\n")
  install.packages(missing, quiet = TRUE)
}
cat("All R packages ready\n")
