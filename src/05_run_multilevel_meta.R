#!/usr/bin/env Rscript
# Step 05 (Primary R Engine for Colab):
# Three-level REML meta-analysis (metafor + clubSandwich CR2 RVE),
# Vevea-Hedges selection model, RoBMA (representative most-precise estimate per study),
# scale-up attenuation meta-regression (RQ2), macro household energy moderation (RQ3),
# leave-one-out sensitivity, and 4 publication-grade 300 DPI PNG figures.
#
# Usage:
#   Rscript src/05_run_multilevel_meta.R
#   Rscript src/05_run_multilevel_meta.R --skip-robma

suppressPackageStartupMessages({
  library(metafor)
  library(clubSandwich)
})

set.seed(20261223)

args <- commandArgs(trailingOnly = TRUE)
skip_robma <- "--skip-robma" %in% args

get_arg_val <- function(flag, default) {
  idx <- which(args == flag)
  if (length(idx) == 1 && idx < length(args)) return(args[idx + 1])
  default
}

input_csv   <- get_arg_val("--input", "data/processed/integrated_meta_panel.csv")
tables_dir  <- get_arg_val("--tables-dir", "audited_outputs/tables")
figures_dir <- get_arg_val("--figures-dir", "audited_outputs/figures")

dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
dir.create(figures_dir, recursive = TRUE, showWarnings = FALSE)

dat <- read.csv(input_csv, stringsAsFactors = FALSE)
dat <- dat[is.finite(dat$hedges_g) & is.finite(dat$vi_g) & dat$vi_g > 0, ]
dat$se_g <- sqrt(dat$vi_g)
dat$study_id <- as.factor(dat$study_id)
dat$effect_id <- as.factor(seq_len(nrow(dat)))

has_robma <- (!skip_robma) && requireNamespace("RoBMA", quietly = TRUE)
if (has_robma) {
  suppressPackageStartupMessages(library(RoBMA))
  message("[05_R] RoBMA loaded successfully.")
} else {
  message("[05_R] Skipping RoBMA (either --skip-robma set or package unavailable).")
}

# Helper: compute Cheung (2014) multilevel I2
compute_ml_i2 <- function(fit, vi) {
  W <- diag(1 / vi)
  X <- model.matrix(fit)
  P <- W - W %*% X %*% solve(t(X) %*% W %*% X) %*% t(X) %*% W
  s2_m <- (length(vi) - ncol(X)) / sum(diag(P))
  sig2 <- fit$sigma2
  tot <- sum(sig2) + s2_m
  list(
    tau2_level3 = if (length(sig2) >= 1) sig2[1] else 0,
    tau2_level2 = if (length(sig2) >= 2) sig2[2] else 0,
    i2_level3 = if (length(sig2) >= 1) 100 * sig2[1] / tot else 0,
    i2_level2 = if (length(sig2) >= 2) 100 * sig2[2] / tot else 0
  )
}

# Helper: most precise estimate per study (Maier et al., 2022)
select_most_precise <- function(df) {
  df_ord <- df[order(df$study_id, df$vi_g), ]
  df_ord[!duplicated(df_ord$study_id), ]
}

# Helper: fit 3-level REML + CR2 + Vevea-Hedges + optional RoBMA
fit_subgroup <- function(label, sub) {
  sub <- sub[is.finite(sub$hedges_g) & is.finite(sub$vi_g) & sub$vi_g > 0, ]
  k <- nrow(sub)
  n_st <- length(unique(sub$study_id))
  if (k < 5 || n_st < 3) return(NULL)
  sub$study_id <- droplevels(as.factor(sub$study_id))
  sub$effect_id <- as.factor(seq_len(k))

  fit <- tryCatch(
    rma.mv(hedges_g, vi_g, random = ~ 1 | study_id / effect_id, data = sub, method = "REML"),
    error = function(e) NULL
  )
  if (is.null(fit)) return(NULL)

  ct <- coef_test(fit, vcov = "CR2", cluster = sub$study_id)
  est <- as.numeric(ct$beta[1])
  se  <- as.numeric(ct$SE[1])
  df_s <- as.numeric(ct$df_Satt[1])
  tcrit <- qt(0.975, df = max(df_s, 1))
  ci_lb <- est - tcrit * se
  ci_ub <- est + tcrit * se
  p_cr2 <- as.numeric(ct$p_Satt[1])
  het <- compute_ml_i2(fit, sub$vi_g)
  pi_sd <- sqrt(het$tau2_level3 + het$tau2_level2 + se^2)
  pi_lb <- est - tcrit * pi_sd
  pi_ub <- est + tcrit * pi_sd

  # Vevea-Hedges selection model on most-precise per study
  sub_p <- select_most_precise(sub)
  vh_est <- NA_real_; vh_ci_lb <- NA_real_; vh_ci_ub <- NA_real_
  fit_uni <- tryCatch(rma(yi = hedges_g, vi = vi_g, data = sub_p, method = "REML"), error = function(e) NULL)
  if (!is.null(fit_uni) && nrow(sub_p) >= 10) {
    sm <- tryCatch(
      selmodel(fit_uni, type = "stepfun", steps = c(0.025, 0.05, 0.50, 1.0)),
      error = function(e) NULL
    )
    if (!is.null(sm)) {
      vh_est <- as.numeric(sm$beta[1])
      vh_ci_lb <- as.numeric(sm$ci.lb[1])
      vh_ci_ub <- as.numeric(sm$ci.ub[1])
    }
  }

  # RoBMA on most-precise estimate per study (optional)
  rb_est <- NA_real_; rb_lb <- NA_real_; rb_ub <- NA_real_; rb_bf10 <- NA_real_; rb_bfpb <- NA_real_
  if (has_robma && nrow(sub_p) >= 8) {
    rb <- tryCatch(
      RoBMA(d = sub_p$hedges_g, se = sqrt(sub_p$vi_g), seed = 20261223, parallel = FALSE, silent = TRUE),
      error = function(e) NULL
    )
    if (!is.null(rb)) {
      s <- summary(rb)
      if (!is.null(s$estimates) && "mu" %in% rownames(s$estimates)) {
        rb_est <- as.numeric(s$estimates["mu", "Mean"])
        rb_lb  <- as.numeric(s$estimates["mu", "0.025"])
        rb_ub  <- as.numeric(s$estimates["mu", "0.975"])
      }
      if (!is.null(s$components)) {
        if ("Effect" %in% rownames(s$components)) rb_bf10 <- as.numeric(s$components["Effect", "inclusion_BF"])
        if ("Bias" %in% rownames(s$components)) rb_bfpb <- as.numeric(s$components["Bias", "inclusion_BF"])
      }
    }
  }

  # PET-PEESE CR2 estimate
  fit_pet <- tryCatch(
    rma.mv(hedges_g, vi_g, mods = ~ se_g, random = ~ 1 | study_id / effect_id, data = sub, method = "REML"),
    error = function(e) NULL
  )
  pet_est <- NA_real_; egger_slope <- NA_real_; egger_p <- NA_real_; peese_est <- NA_real_
  if (!is.null(fit_pet)) {
    ct_pet <- coef_test(fit_pet, vcov = "CR2", cluster = sub$study_id)
    pet_est <- as.numeric(ct_pet$beta[1])
    egger_slope <- as.numeric(ct_pet$beta[2])
    egger_p <- as.numeric(ct_pet$p_Satt[2])
  }
  fit_peese <- tryCatch(
    rma.mv(hedges_g, vi_g, mods = ~ vi_g, random = ~ 1 | study_id / effect_id, data = sub, method = "REML"),
    error = function(e) NULL
  )
  if (!is.null(fit_peese)) {
    ct_peese <- coef_test(fit_peese, vcov = "CR2", cluster = sub$study_id)
    peese_est <- as.numeric(ct_peese$beta[1])
  }

  data.frame(
    subgroup = label,
    n_studies = n_st,
    n_effects = k,
    reml_g = round(est, 4),
    cr2_se = round(se, 4),
    ci_lb = round(ci_lb, 4),
    ci_ub = round(ci_ub, 4),
    p_cr2 = signif(p_cr2, 4),
    q_stat = round(as.numeric(fit$QE), 2),
    q_p = signif(as.numeric(fit$QEp), 4),
    tau2_level3 = round(het$tau2_level3, 4),
    tau2_level2 = round(het$tau2_level2, 4),
    i2_level3_pct = round(het$i2_level3, 1),
    i2_level2_pct = round(het$i2_level2, 1),
    pi_lb = round(pi_lb, 4),
    pi_ub = round(pi_ub, 4),
    pet_g = round(pet_est, 4),
    peese_g = round(peese_est, 4),
    egger_slope = round(egger_slope, 4),
    egger_p = signif(egger_p, 4),
    vevea_hedges_g = round(vh_est, 4),
    vh_ci_lb = round(vh_ci_lb, 4),
    vh_ci_ub = round(vh_ci_ub, 4),
    robma_g = round(rb_est, 4),
    robma_ci_lb = round(rb_lb, 4),
    robma_ci_ub = round(rb_ub, 4),
    robma_bf10 = signif(rb_bf10, 4),
    robma_bf_pb = signif(rb_bfpb, 4),
    stringsAsFactors = FALSE
  )
}

# --- 1. RQ1 Multilevel & Publication Bias Models ---
groups <- list(
  "Combined" = dat,
  "Information" = dat[dat$intervention_type == "Information", ],
  "Assistance" = dat[dat$intervention_type == "Assistance", ],
  "Structure" = dat[dat$intervention_type == "Structure", ],
  "Environment (All)" = dat[dat$domain == "Environment", ],
  "Environment: Information" = dat[dat$domain == "Environment" & dat$intervention_type == "Information", ],
  "Environment: Assistance" = dat[dat$domain == "Environment" & dat$intervention_type == "Assistance", ],
  "Environment: Structure" = dat[dat$domain == "Environment" & dat$intervention_type == "Structure", ]
)

rq1_list <- lapply(names(groups), function(nm) fit_subgroup(nm, groups[[nm]]))
rq1_df <- do.call(rbind, rq1_list[!vapply(rq1_list, is.null, logical(1))])
write.csv(rq1_df, file.path(tables_dir, "rq1_multilevel_bias_adjusted.csv"), row.names = FALSE)

bias_cols <- c("subgroup", "n_studies", "n_effects", "reml_g", "egger_slope", "egger_p",
               "pet_g", "peese_g", "vevea_hedges_g", "vh_ci_lb", "vh_ci_ub",
               "robma_g", "robma_ci_lb", "robma_ci_ub", "robma_bf10", "robma_bf_pb")
write.csv(rq1_df[, bias_cols], file.path(tables_dir, "publication_bias_tests.csv"), row.names = FALSE)

# --- 2. RQ2 Scale-Up Attenuation Meta-Regressions ---
fit_mr <- function(model_name, formula_obj, df) {
  df <- df[is.finite(df$hedges_g) & is.finite(df$vi_g) & df$vi_g > 0, ]
  vars_needed <- all.vars(formula_obj)
  df <- df[complete.cases(df[, vars_needed, drop = FALSE]), ]
  if (nrow(df) < 10 || length(unique(df$study_id)) < 5) return(NULL)
  df$study_id <- droplevels(as.factor(df$study_id))
  df$effect_id <- as.factor(seq_len(nrow(df)))
  fit <- tryCatch(
    rma.mv(hedges_g, vi_g, mods = formula_obj, random = ~ 1 | study_id / effect_id, data = df, method = "REML"),
    error = function(e) NULL
  )
  if (is.null(fit)) return(NULL)
  ct <- coef_test(fit, vcov = "CR2", cluster = df$study_id)
  data.frame(
    model = model_name,
    term = rownames(ct),
    n_studies = length(unique(df$study_id)),
    n_effects = nrow(df),
    beta = round(as.numeric(ct$beta), 4),
    cr2_se = round(as.numeric(ct$SE), 4),
    t_stat = round(as.numeric(ct$tstat), 3),
    df_satt = round(as.numeric(ct$df_Satt), 1),
    p_cr2 = signif(as.numeric(ct$p_Satt), 4),
    stringsAsFactors = FALSE
  )
}

dat$is_large_scale <- as.integer(dat$trial_context == "large_scale_government_or_utility")
dat$is_structure   <- as.integer(dat$intervention_type == "Structure")
dat$is_assistance  <- as.integer(dat$intervention_type == "Assistance")

rq2_list <- list(
  fit_mr("M1_All_logN", ~ log_n, dat),
  fit_mr("M2_All_logN_context", ~ log_n + is_large_scale, dat),
  fit_mr("M3_All_type_x_logN", ~ log_n + is_structure + is_assistance + is_structure:log_n, dat),
  fit_mr("M4_Env_logN", ~ log_n, dat[dat$domain == "Environment", ]),
  fit_mr("M5_Env_logN_context", ~ log_n + is_large_scale, dat[dat$domain == "Environment", ]),
  fit_mr("M6_All_trimmed_g3", ~ log_n + is_large_scale, dat[abs(dat$hedges_g) <= 3, ])
)
rq2_df <- do.call(rbind, rq2_list[!vapply(rq2_list, is.null, logical(1))])
if (is.null(rq2_df)) rq2_df <- data.frame()
write.csv(rq2_df, file.path(tables_dir, "rq2_scale_up_attenuation.csv"), row.names = FALSE)

# --- 3. RQ3 Macro Household Energy Context Moderation ---
macro_mods <- c(
  "eurostat_fossil_share",
  "eurostat_space_heating_share",
  "eurostat_elec_share",
  "eurostat_renewable_share",
  "wdi_fossil_share_pct",
  "wdi_elec_kwh_pc_log",
  "wdi_gdp_ppp_pc_log",
  "wdi_energy_intensity",
  "post_2022_energy_crisis"
)
rq3_list <- list()
for (mv in macro_mods) {
  if (mv %in% names(dat)) {
    sub_all <- dat[is.finite(dat[[mv]]), ]
    res_all <- fit_mr(paste0("All_", mv), as.formula(paste("~", mv, "+ log_n")), sub_all)
    if (!is.null(res_all)) rq3_list[[length(rq3_list) + 1]] <- res_all

    sub_env <- sub_all[sub_all$domain == "Environment", ]
    res_env <- fit_mr(paste0("Env_", mv), as.formula(paste("~", mv, "+ log_n")), sub_env)
    if (!is.null(res_env)) rq3_list[[length(rq3_list) + 1]] <- res_env
  }
}
rq3_df <- if (length(rq3_list) > 0) do.call(rbind, rq3_list) else data.frame(
  model = "macro_pending", term = NA, n_studies = 0, n_effects = 0,
  beta = NA, cr2_se = NA, t_stat = NA, df_satt = NA, p_cr2 = NA
)
write.csv(rq3_df, file.path(tables_dir, "rq3_macro_energy_moderation.csv"), row.names = FALSE)

# --- 4. Study-Level Leave-One-Out Sensitivity ---
all_studies <- unique(as.character(dat$study_id))
loo_rows <- list()
for (st in all_studies) {
  sub <- dat[as.character(dat$study_id) != st, ]
  if (length(unique(sub$study_id)) < 3) next
  fit_l <- tryCatch(
    rma.mv(hedges_g, vi_g, random = ~ 1 | study_id / effect_id, data = sub, method = "REML"),
    error = function(e) NULL
  )
  if (is.null(fit_l)) next
  loo_rows[[length(loo_rows) + 1]] <- data.frame(
    omitted_study = st,
    n_studies = length(unique(sub$study_id)),
    n_effects = nrow(sub),
    reml_g = round(as.numeric(fit_l$beta[1]), 4),
    ci_lb = round(as.numeric(fit_l$ci.lb[1]), 4),
    ci_ub = round(as.numeric(fit_l$ci.ub[1]), 4),
    stringsAsFactors = FALSE
  )
}
loo_df <- if (length(loo_rows) > 0) do.call(rbind, loo_rows) else data.frame()
if (nrow(loo_df) > 0) {
  # Keep concise audited summary (top 15 most influential + min/max)
  full_g <- rq1_df$reml_g[rq1_df$subgroup == "Combined"][1]
  loo_df$abs_delta <- abs(loo_df$reml_g - full_g)
  loo_df <- loo_df[order(-loo_df$abs_delta), ]
}
write.csv(loo_df, file.path(tables_dir, "leave_one_out_sensitivity.csv"), row.names = FALSE)

# --- 5. Four Publication-Ready 300 DPI Figures ---
# Fig 1: Forest comparison (Unadjusted 3-level CR2 vs PET-PEESE vs Vevea-Hedges vs RoBMA)
png(file.path(figures_dir, "fig1_intervention_bias_forest.png"), width = 2700, height = 1650, res = 300)
par(mar = c(5, 11, 3, 2))
y_idx <- rev(seq_len(nrow(rq1_df)))
plot(rq1_df$reml_g, y_idx + 0.16, xlim = c(-0.25, max(0.85, max(rq1_df$ci_ub, na.rm = TRUE) + 0.05)),
     ylim = c(0.4, nrow(rq1_df) + 0.6), pch = 16, col = "#1f4e79", yaxt = "n",
     xlab = "Standardized Effect Size (Hedges' g)", ylab = "",
     main = "Unadjusted vs. Publication-Bias-Adjusted Effect Estimates")
abline(v = 0, lty = 2, col = "grey45")
segments(rq1_df$ci_lb, y_idx + 0.16, rq1_df$ci_ub, y_idx + 0.16, col = "#1f4e79", lwd = 2)
points(rq1_df$peese_g, y_idx, pch = 15, col = "#c55a11")
points(rq1_df$vevea_hedges_g, y_idx - 0.14, pch = 17, col = "#2e75b6")
if (any(is.finite(rq1_df$robma_g))) {
  points(rq1_df$robma_g, y_idx - 0.28, pch = 18, col = "#7f0000", cex = 1.2)
}
axis(2, at = y_idx, labels = rq1_df$subgroup, las = 1, cex.axis = 0.85)
legend("topright",
       legend = c("3-Level REML (CR2 95% CI)", "PEESE (CR2)", "Vevea-Hedges Selection", "RoBMA (Most Precise)"),
       pch = c(16, 15, 17, 18), col = c("#1f4e79", "#c55a11", "#2e75b6", "#7f0000"), bty = "n", cex = 0.8)
dev.off()

# Fig 2: Contour-enhanced funnel plot
png(file.path(figures_dir, "fig2_contour_enhanced_funnel.png"), width = 2400, height = 1650, res = 300)
fit_all_uni <- rma(yi = hedges_g, vi = vi_g, data = dat, method = "REML")
col_map <- c(Information = "#2b5c8f", Assistance = "#d9822b", Structure = "#2a7f62")
pt_cols <- ifelse(dat$intervention_type %in% names(col_map), col_map[dat$intervention_type], "#666666")
funnel(fit_all_uni, level = c(90, 95, 99), shade = c("white", "grey85", "grey70"),
       refline = 0, pch = 19, col = adjustcolor(pt_cols, alpha.f = 0.65), cex = 0.65,
       xlab = "Hedges' g", ylab = "Standard Error",
       main = "Contour-Enhanced Funnel Plot by Intervention Type")
legend("topright", legend = c("Information", "Assistance", "Structure"),
       pch = 19, col = c("#2b5c8f", "#d9822b", "#2a7f62"), bty = "n", cex = 0.85)
dev.off()

# Fig 3: Scale-up attenuation (log N vs Hedges' g)
png(file.path(figures_dir, "fig3_scale_up_attenuation.png"), width = 2400, height = 1650, res = 300)
par(mar = c(5, 5, 3, 2))
clip_g <- pmax(pmin(dat$hedges_g, 2.5), -1.0)
pt_cols3 <- ifelse(dat$intervention_type %in% names(col_map), col_map[dat$intervention_type], "#777777")
cex_w <- pmax(0.45, pmin(2.0, 0.3 / pmax(dat$se_g, 0.08)))
plot(dat$log_n, clip_g, pch = 16, col = adjustcolor(pt_cols3, alpha.f = 0.45), cex = cex_w,
     xlab = "log(Sample Size N)", ylab = "Hedges' g (winsorized for display [-1.0, 2.5])",
     main = "Scale-Up Attenuation Across Sample Size (Bubble ~ Precision)")
abline(h = 0, lty = 2, col = "grey45")
for (it in c("Information", "Structure")) {
  sub <- dat[dat$intervention_type == it & is.finite(dat$log_n), ]
  if (nrow(sub) >= 10) {
    lm_f <- lm(hedges_g ~ log_n, data = sub, weights = 1 / sub$vi_g)
    xs <- seq(min(sub$log_n), max(sub$log_n), length.out = 50)
    lines(xs, predict(lm_f, newdata = data.frame(log_n = xs)), col = col_map[it], lwd = 2.5)
  }
}
legend("topright", legend = c("Information (WLS trend)", "Structure (WLS trend)", "Assistance (points)"),
       col = c("#2b5c8f", "#2a7f62", "#d9822b"), lwd = c(2.5, 2.5, NA), pch = c(16, 16, 16), bty = "n", cex = 0.85)
dev.off()

# Fig 4: Macro household energy moderation (Eurostat / WDI fossil share)
png(file.path(figures_dir, "fig4_macro_energy_moderation.png"), width = 2400, height = 1650, res = 300)
par(mar = c(5, 5, 3, 2))
env_d <- dat[dat$domain == "Environment", ]
xcol <- if ("eurostat_fossil_share" %in% names(env_d) && sum(is.finite(env_d$eurostat_fossil_share)) >= 8) {
  "eurostat_fossil_share"
} else if ("wdi_fossil_share_pct" %in% names(env_d) && sum(is.finite(env_d$wdi_fossil_share_pct)) >= 8) {
  "wdi_fossil_share_pct"
} else {
  NA_character_
}
if (!is.na(xcol)) {
  sub_m <- env_d[is.finite(env_d[[xcol]]) & is.finite(env_d$hedges_g), ]
  xlab_txt <- ifelse(xcol == "eurostat_fossil_share",
                     "Household Fossil-Fuel Share (Eurostat nrg_d_hhq)",
                     "National Fossil-Fuel Energy Share % (World Bank WDI)")
  plot(sub_m[[xcol]], pmax(pmin(sub_m$hedges_g, 2.5), -1.0),
       pch = 16, col = adjustcolor("#1f4e79", alpha.f = 0.6), cex = 1.1,
       xlab = xlab_txt, ylab = "Hedges' g (Environment Domain)",
       main = "Environmental Nudge Effectiveness vs. Fossil-Fuel Energy Context")
  abline(h = 0, lty = 2, col = "grey45")
  lm_m <- lm(sub_m$hedges_g ~ sub_m[[xcol]], weights = 1 / sub_m$vi_g)
  xs <- seq(min(sub_m[[xcol]]), max(sub_m[[xcol]]), length.out = 50)
  lines(xs, coef(lm_m)[1] + coef(lm_m)[2] * xs, col = "#c55a11", lwd = 2.5)
} else {
  plot.new()
  text(0.5, 0.5, "Insufficient country-year matched Environment effects for fossil-share plot.\nRun src/03_fetch_benchmark_and_macro.py and verify ISO-3 codes.", cex = 1.0)
}
dev.off()

message(sprintf("[05_R] DONE: wrote 5 audited CSV tables to %s and 4 300-DPI figures to %s.", tables_dir, figures_dir))
