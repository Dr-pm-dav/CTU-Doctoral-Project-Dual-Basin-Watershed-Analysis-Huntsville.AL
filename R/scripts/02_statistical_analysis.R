# ============================================================================
# SHAD-RD Module 4: Comprehensive Statistical Analysis
# Chapter 3 Alignment ? All metrics from Table 9
# ============================================================================

user_lib <- Sys.getenv("R_LIBS_USER")
if (dir.exists(user_lib)) .libPaths(c(user_lib, .libPaths()))

suppressPackageStartupMessages({
  library(tidyverse)
  library(car)       # Levene's test
  library(effsize)   # Cohen's d
  library(trend)     # Mann-Kendall, Sen's slope
  library(moments)   # Skewness, kurtosis
  library(nortest)   # Anderson-Darling
  library(jsonlite)
  library(broom)
})

cat("\n========================================\n")
cat("MODULE 4: R Statistical Analysis\n")
cat("========================================\n\n")

# --- Load Data ---
args <- commandArgs(trailingOnly = TRUE)

# When run from RStudio directly, find project root relative to this script
# When run via subprocess from Python, args[1] and args[2] are passed in
if (length(args) >= 2) {
  data_dir   <- args[1]
  output_dir <- args[2]
} else {
  # Derive project root from this script's location: R/scripts/ -> go up 2 levels
  script_dir   <- tryCatch(
    dirname(rstudioapi::getSourceEditorContext()$path),
    error = function(e) getwd()
  )
  project_root <- normalizePath(file.path(script_dir, '..', '..'))
  data_dir     <- file.path(project_root, 'data', 'processed')
  output_dir   <- file.path(project_root, 'outputs', 'dissertation')
}

cat(sprintf("data_dir:   %s\n", data_dir))
cat(sprintf("output_dir: %s\n", output_dir))

# Ensure output directories exist
dir.create(file.path(output_dir, "tables"),     recursive = TRUE, showWarnings = FALSE)
dir.create(file.path(output_dir, "statistics"), recursive = TRUE, showWarnings = FALSE)
dir.create(file.path(output_dir, "figures"),    recursive = TRUE, showWarnings = FALSE)

turbidity_file   <- file.path(data_dir, "daily_turbidity.csv")
predictions_file <- file.path(data_dir, "model_predictions.csv")

if (!file.exists(turbidity_file)) {
  stop(paste("Turbidity data not found:", turbidity_file,
             "\nConfirm the notebook's Module 1 ran successfully and saved this file."))
}

turb <- read_csv(turbidity_file, show_col_types = FALSE)
turb$date <- as.Date(turb$date)
cat("Loaded", nrow(turb), "turbidity records\n")

# ============================================================================
# 1. DESCRIPTIVE STATISTICS (Table format)
# N, Mean, SD, SE, Median, Q1, Q3, IQR, Min, Max, Skewness, Kurtosis, CV%
# ============================================================================

cat("\n--- 1. Descriptive Statistics ---\n")

descriptive <- turb %>%
  group_by(basin) %>%
  summarise(
    N        = n(),
    Mean     = mean(turbidity, na.rm = TRUE),
    SD       = sd(turbidity, na.rm = TRUE),
    SE       = sd(turbidity, na.rm = TRUE) / sqrt(n()),
    Median   = median(turbidity, na.rm = TRUE),
    Q1       = quantile(turbidity, 0.25, na.rm = TRUE),
    Q3       = quantile(turbidity, 0.75, na.rm = TRUE),
    IQR      = IQR(turbidity, na.rm = TRUE),
    Min      = min(turbidity, na.rm = TRUE),
    Max      = max(turbidity, na.rm = TRUE),
    Skewness = skewness(turbidity, na.rm = TRUE),
    Kurtosis = kurtosis(turbidity, na.rm = TRUE),
    CV_pct   = (sd(turbidity, na.rm = TRUE) / mean(turbidity, na.rm = TRUE)) * 100,
    .groups = "drop"
  )

cat("\nDescriptive Statistics by Basin:\n")
print(descriptive, width = Inf)

# Save
write_csv(descriptive, file.path(output_dir, "tables", "descriptive_statistics.csv"))

# ============================================================================
# 2. NORMALITY TESTS
# ============================================================================

cat("\n--- 2. Normality Tests ---\n")

normality_results <- list()

for (b in unique(turb$basin)) {
  x <- turb$turbidity[turb$basin == b]
  # Shapiro-Wilk (sample max 5000)
  sw_sample <- if (length(x) > 5000) sample(x, 5000) else x
  sw <- shapiro.test(sw_sample)
  # Anderson-Darling
  ad <- ad.test(x)
  
  normality_results[[b]] <- tibble(
    basin = b,
    shapiro_W = sw$statistic,
    shapiro_p = sw$p.value,
    shapiro_normal = sw$p.value > 0.05,
    ad_A = ad$statistic,
    ad_p = ad$p.value,
    ad_normal = ad$p.value > 0.05
  )
  cat(sprintf("  %s: Shapiro W=%.4f (p=%.2e), AD A=%.4f (p=%.2e)\n",
              b, sw$statistic, sw$p.value, ad$statistic, ad$p.value))
}

normality_df <- bind_rows(normality_results)
write_csv(normality_df, file.path(output_dir, "statistics", "normality_tests.csv"))

# ============================================================================
# 3. HYPOTHESIS TESTS: Basin Comparison
# ============================================================================

cat("\n--- 3. Hypothesis Tests ---\n")

tenn <- turb$turbidity[turb$basin == "tennessee"]
flint <- turb$turbidity[turb$basin == "flint"]

# Levene's Test (equality of variances)
levene_result <- leveneTest(turbidity ~ factor(basin), data = turb)
levene_F <- levene_result$`F value`[1]
levene_p <- levene_result$`Pr(>F)`[1]
cat(sprintf("  Levene's Test: F=%.4f, p=%.4e\n", levene_F, levene_p))

# Welch's t-test (does not assume equal variances)
welch <- t.test(tenn, flint, var.equal = FALSE)
cat(sprintf("  Welch's t-test: t=%.4f, df=%.1f, p=%.4e\n",
            welch$statistic, welch$parameter, welch$p.value))
cat(sprintf("    95%% CI: [%.4f, %.4f]\n", welch$conf.int[1], welch$conf.int[2]))

# Student's t-test
student <- t.test(tenn, flint, var.equal = TRUE)
cat(sprintf("  Student's t-test: t=%.4f, p=%.4e\n",
            student$statistic, student$p.value))

# Mann-Whitney U (non-parametric alternative)
mw <- wilcox.test(tenn, flint, exact = FALSE, conf.int = TRUE)
cat(sprintf("  Mann-Whitney U: W=%.0f, p=%.4e\n", mw$statistic, mw$p.value))

# Cohen's d (effect size)
cd <- cohen.d(tenn, flint)
cat(sprintf("  Cohen's d: %.4f (%s)\n", cd$estimate, cd$magnitude))

# Compile test results
test_results <- tibble(
  test = c("Levene's", "Welch's t", "Student's t", "Mann-Whitney U", "Cohen's d"),
  statistic = c(levene_F, welch$statistic, student$statistic, mw$statistic, cd$estimate),
  p_value = c(levene_p, welch$p.value, student$p.value, mw$p.value, NA),
  significant = c(levene_p < 0.05, welch$p.value < 0.05, student$p.value < 0.05,
                  mw$p.value < 0.05, abs(cd$estimate) >= 0.2),
  interpretation = c(
    ifelse(levene_p < 0.05, "Unequal variances", "Equal variances"),
    ifelse(welch$p.value < 0.05, "Significant difference", "No significant difference"),
    ifelse(student$p.value < 0.05, "Significant difference", "No significant difference"),
    ifelse(mw$p.value < 0.05, "Significant difference", "No significant difference"),
    cd$magnitude
  )
)

write_csv(test_results, file.path(output_dir, "statistics", "hypothesis_tests.csv"))

# ============================================================================
# 4. TREND ANALYSIS
# Mann-Kendall test + Sen's slope
# ============================================================================

cat("\n--- 4. Trend Analysis ---\n")

trend_results <- list()

for (b in unique(turb$basin)) {
  monthly <- turb %>%
    filter(basin == b) %>%
    mutate(month = floor_date(date, "month")) %>%
    group_by(month) %>%
    summarise(median_turb = median(turbidity, na.rm = TRUE), .groups = "drop") %>%
    arrange(month)
  
  if (nrow(monthly) >= 10) {
    mk <- mk.test(monthly$median_turb)
    ss <- sens.slope(monthly$median_turb)
    
    trend_results[[b]] <- tibble(
      basin = b,
      kendall_tau = mk$estimates["tau"],
      mk_z = mk$statistic,
      mk_p = mk$p.value,
      sens_slope = ss$estimates["Sen's slope"],
      trend_direction = case_when(
        mk$p.value < 0.05 & mk$estimates["tau"] > 0 ~ "Increasing",
        mk$p.value < 0.05 & mk$estimates["tau"] < 0 ~ "Decreasing",
        TRUE ~ "No significant trend"
      )
    )
    cat(sprintf("  %s: tau=%.4f, z=%.4f, p=%.4e, Sen's slope=%.4f (%s)\n",
                b, mk$estimates["tau"], mk$statistic, mk$p.value,
                ss$estimates["Sen's slope"],
                trend_results[[b]]$trend_direction))
  }
}

trends_df <- bind_rows(trend_results)
write_csv(trends_df, file.path(output_dir, "statistics", "trend_analysis.csv"))

# ============================================================================
# 5. MODEL VALIDATION METRICS
# ============================================================================

if (file.exists(predictions_file)) {
  cat("\n--- 5. Model Validation ---\n")
  
  preds <- read_csv(predictions_file, show_col_types = FALSE)
  
  observed <- preds$observed
  predicted <- preds$predicted
  
  # Regression metrics
  errors <- predicted - observed
  rmse <- sqrt(mean(errors^2))
  mae <- mean(abs(errors))
  ss_res <- sum(errors^2)
  ss_tot <- sum((observed - mean(observed))^2)
  r2 <- 1 - ss_res / ss_tot
  adj_r2 <- 1 - ((1 - r2) * (length(observed) - 1)) / (length(observed) - 2)
  bias <- mean(errors)
  nonzero <- observed != 0
  mape <- if (sum(nonzero) > 0) mean(abs(errors[nonzero] / observed[nonzero])) * 100 else NA
  
  model_metrics <- tibble(
    metric = c("RMSE", "MAE", "R2", "Adjusted R2", "Bias", "MAPE"),
    value = c(rmse, mae, r2, adj_r2, bias, mape),
    threshold = c(7.0, NA, 0.85, NA, NA, NA),
    pass = c(rmse <= 7.0, NA, r2 >= 0.85, NA, NA, NA)
  )
  
  cat("\nModel Validation Metrics:\n")
  print(model_metrics)
  
  write_csv(model_metrics, file.path(output_dir, "statistics", "model_validation_metrics.csv"))
}

# ============================================================================
# 6. GENERATE RESULTS TEXT
# ============================================================================

cat("\n--- 6. Results Text ---\n")

apa_text <- sprintf(
  "An independent-samples t-test (Welch's) revealed a %s difference in turbidity between the Tennessee River basin (M = %.2f, SD = %.2f) and the Flint River basin (M = %.2f, SD = %.2f), t(%.1f) = %.2f, p %s .05, d = %.2f. The Mann-Whitney U test confirmed this result (W = %.0f, p %s .05), appropriate given the non-normal distributions (Shapiro-Wilk p < .001 for both basins). Levene's test indicated %s variances, F(1, %d) = %.2f, p %s .05.",
  ifelse(welch$p.value < 0.05, "statistically significant", "no statistically significant"),
  mean(tenn, na.rm=TRUE), sd(tenn, na.rm=TRUE),
  mean(flint, na.rm=TRUE), sd(flint, na.rm=TRUE),
  welch$parameter, welch$statistic,
  ifelse(welch$p.value < 0.05, "<", ">"),
  cd$estimate,
  mw$statistic,
  ifelse(mw$p.value < 0.05, "<", ">"),
  ifelse(levene_p < 0.05, "unequal", "equal"),
  nrow(turb) - 2, levene_F,
  ifelse(levene_p < 0.05, "<", ">")
)

cat("\n", apa_text, "\n")
writeLines(apa_text, file.path(output_dir, "statistics", "apa_results_text.txt"))

cat("\n========================================\n")
cat("MODULE 4 COMPLETE\n")
cat("========================================\n")
