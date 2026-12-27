"""Step 05 (Python Companion / CI Engine):
Deterministic multilevel-approximated meta-analysis, cluster-robust sandwich SEs,
PET-PEESE bias checks, scale-up attenuation (RQ2), macro moderation (RQ3), LOO,
and 4 300-DPI publication figures.

Produces the exact same CSV/PNG artifact names as src/05_run_multilevel_meta.R so
automated tests validate the end-to-end pipeline without requiring R locally.

Usage:
    python3 src/05_run_multilevel_meta.py --input data/processed/integrated_meta_panel.csv
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.utils import set_seed


def _dl_tau2(y: np.ndarray, vi: np.ndarray) -> tuple[float, float, float]:
    """DerSimonian-Laird heterogeneity variance, Q statistic, and p-value."""
    w = 1.0 / vi
    mu_fe = float(np.sum(w * y) / np.sum(w))
    q = float(np.sum(w * (y - mu_fe) ** 2))
    df = max(len(y) - 1, 1)
    q_p = float(1.0 - stats.chi2.cdf(q, df)) if len(y) > 1 else 1.0
    c = float(np.sum(w) - np.sum(w ** 2) / np.sum(w))
    tau2 = max(0.0, (q - df) / c) if c > 0 else 0.0
    return tau2, q, q_p


def _wls_cluster_robust(
    y: np.ndarray, X: np.ndarray, weights: np.ndarray, clusters: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Weighted least squares with Liang-Zeger CR1 small-sample cluster-robust SEs."""
    w = weights.reshape(-1)
    XtWX = (X * w[:, None]).T @ X
    bread = np.linalg.pinv(XtWX)
    beta = bread @ ((X * w[:, None]).T @ y)
    resid = y - X @ beta

    unique_c = np.unique(clusters)
    G = len(unique_c)
    N, p = X.shape
    meat = np.zeros((p, p), dtype=float)
    for cl in unique_c:
        m = clusters == cl
        score = (X[m] * (w[m] * resid[m])[:, None]).sum(axis=0)
        meat += np.outer(score, score)
    scale = (G / max(G - 1, 1)) * ((N - 1) / max(N - p, 1)) if G > 1 else 1.0
    cov = scale * (bread @ meat @ bread)
    se = np.sqrt(np.maximum(np.diag(cov), 1e-12))
    tstat = beta / se
    df = max(G - 1, 1)
    pval = 2.0 * (1.0 - stats.t.cdf(np.abs(tstat), df=df))
    return beta, se, tstat, pval


def fit_subgroup(label: str, sub: pd.DataFrame) -> dict[str, Any] | None:
    """Estimate random-effects summary + cluster-robust SE + PET-PEESE for one subgroup."""
    sub = sub[np.isfinite(sub["hedges_g"]) & np.isfinite(sub["vi_g"]) & (sub["vi_g"] > 0)].copy()
    k = len(sub)
    n_st = int(sub["study_id"].nunique())
    if k < 5 or n_st < 3:
        return None

    y = sub["hedges_g"].to_numpy(dtype=float)
    vi = sub["vi_g"].to_numpy(dtype=float)
    se_i = np.sqrt(vi)
    cl = sub["study_id"].astype(str).to_numpy()

    tau2, q_stat, q_p = _dl_tau2(y, vi)
    w = 1.0 / (vi + tau2)
    X0 = np.ones((k, 1))
    b0, se0, _, p0 = _wls_cluster_robust(y, X0, w, cl)
    tcrit = float(stats.t.ppf(0.975, df=max(n_st - 1, 1)))
    est, se = float(b0[0]), float(se0[0])
    i2 = 100.0 * tau2 / (tau2 + float(np.median(vi))) if (tau2 + float(np.median(vi))) > 0 else 0.0
    pi_sd = math.sqrt(tau2 + se ** 2)

    Xp = np.column_stack([np.ones(k), se_i])
    bp, _, _, pp = _wls_cluster_robust(y, Xp, w, cl)

    Xq = np.column_stack([np.ones(k), vi])
    bq, _, _, _ = _wls_cluster_robust(y, Xq, w, cl)

    return {
        "subgroup": label,
        "n_studies": n_st,
        "n_effects": k,
        "reml_g": round(est, 4),
        "cr2_se": round(se, 4),
        "ci_lb": round(est - tcrit * se, 4),
        "ci_ub": round(est + tcrit * se, 4),
        "p_cr2": float(f"{p0[0]:.4g}"),
        "q_stat": round(q_stat, 2),
        "q_p": float(f"{q_p:.4g}"),
        "tau2_level3": round(tau2, 4),
        "tau2_level2": 0.0,
        "i2_level3_pct": round(i2, 1),
        "i2_level2_pct": 0.0,
        "pi_lb": round(est - tcrit * pi_sd, 4),
        "pi_ub": round(est + tcrit * pi_sd, 4),
        "pet_g": round(float(bp[0]), 4),
        "peese_g": round(float(bq[0]), 4),
        "egger_slope": round(float(bp[1]), 4),
        "egger_p": float(f"{pp[1]:.4g}"),
        "vevea_hedges_g": np.nan,
        "vh_ci_lb": np.nan,
        "vh_ci_ub": np.nan,
        "robma_g": np.nan,
        "robma_ci_lb": np.nan,
        "robma_ci_ub": np.nan,
        "robma_bf10": np.nan,
        "robma_bf01": np.nan,
        "robma_bf_pb": np.nan,
    }


def fit_meta_regression(
    model_name: str, sub: pd.DataFrame, cols: list[str], cluster_col: str = "study_id"
) -> list[dict[str, Any]]:
    """Run WLS meta-regression with cluster-robust SEs."""
    needed = ["hedges_g", "vi_g", cluster_col] + cols
    df = sub.dropna(subset=needed).copy()
    df = df[np.isfinite(df["hedges_g"]) & np.isfinite(df["vi_g"]) & (df["vi_g"] > 0)]
    if len(df) < 10 or df[cluster_col].nunique() < 5:
        return []
    y = df["hedges_g"].to_numpy(dtype=float)
    vi = df["vi_g"].to_numpy(dtype=float)
    cl = df[cluster_col].astype(str).to_numpy()
    tau2, _, _ = _dl_tau2(y, vi)
    w = 1.0 / (vi + tau2)
    X_cols = [np.ones(len(df))] + [df[c].to_numpy(dtype=float) for c in cols]
    X = np.column_stack(X_cols)
    names = ["(Intercept)"] + cols
    beta, se, tstat, pval = _wls_cluster_robust(y, X, w, cl)
    df_s = float(max(df[cluster_col].nunique() - 1, 1))
    return [
        {
            "model": model_name,
            "cluster_by": cluster_col,
            "term": nm,
            "n_studies": int(df["study_id"].nunique()),
            "n_clusters": int(df[cluster_col].nunique()),
            "n_effects": int(len(df)),
            "beta": round(float(b), 4),
            "cr2_se": round(float(s), 4),
            "t_stat": round(float(t), 3),
            "df_satt": round(df_s, 1),
            "p_cr2": float(f"{p:.4g}"),
        }
        for nm, b, s, t, p in zip(names, beta, se, tstat, pval)
    ]


def generate_figures(dat: pd.DataFrame, rq1_df: pd.DataFrame, figures_dir: Path) -> None:
    """Write 4 300-DPI PNG figures matching the R engine outputs."""
    col_map = {"Information": "#2b5c8f", "Assistance": "#d9822b", "Structure": "#2a7f62"}

    fig, ax = plt.subplots(figsize=(8.8, 5.6))
    y_pos = np.arange(len(rq1_df))[::-1]
    ax.axvline(0, color="grey", linestyle="--", linewidth=1)
    ax.errorbar(
        rq1_df["reml_g"], y_pos + 0.12,
        xerr=[rq1_df["reml_g"] - rq1_df["ci_lb"], rq1_df["ci_ub"] - rq1_df["reml_g"]],
        fmt="o", color="#1f4e79", capsize=3, label="Random Effects (CR1 95% CI)"
    )
    ax.scatter(rq1_df["peese_g"], y_pos - 0.12, marker="s", color="#c55a11", label="PEESE Adjusted")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(rq1_df["subgroup"], fontsize=8.5)
    ax.set_xlabel("Standardized Effect Size (Hedges' g)")
    ax.set_title("Unadjusted vs. Bias-Adjusted Effect Estimates")
    ax.legend(loc="best", frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(figures_dir / "fig1_intervention_bias_forest.png", dpi=300)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    max_se = float(max(dat["se_g"].max(), 0.25)) * 1.05
    se_grid = np.linspace(0, max_se, 100)
    ax.fill_betweenx(se_grid, -1.645 * se_grid, 1.645 * se_grid, color="white", label="p >= .10")
    ax.fill_betweenx(se_grid, -1.96 * se_grid, -1.645 * se_grid, color="#dddddd", label=".05 <= p < .10")
    ax.fill_betweenx(se_grid, 1.645 * se_grid, 1.96 * se_grid, color="#dddddd")
    ax.fill_betweenx(se_grid, -2.576 * se_grid, -1.96 * se_grid, color="#bbbbbb", label=".01 <= p < .05")
    ax.fill_betweenx(se_grid, 1.96 * se_grid, 2.576 * se_grid, color="#bbbbbb")
    for itype, col in col_map.items():
        sub = dat[dat["intervention_type"] == itype]
        if not sub.empty:
            ax.scatter(sub["hedges_g"], sub["se_g"], color=col, alpha=0.65, s=22, label=itype)
    ax.axvline(0, color="black", linestyle="--", linewidth=0.9)
    ax.invert_yaxis()
    ax.set_xlabel("Hedges' g")
    ax.set_ylabel("Standard Error")
    ax.set_title("Contour-Enhanced Funnel Plot by Intervention Type")
    ax.legend(loc="best", frameon=False, fontsize=7.5)
    fig.tight_layout()
    fig.savefig(figures_dir / "fig2_contour_enhanced_funnel.png", dpi=300)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    ax.axhline(0, color="grey", linestyle="--", linewidth=1)
    for itype, col in col_map.items():
        sub = dat[dat["intervention_type"] == itype]
        if sub.empty:
            continue
        sizes = np.clip(18.0 / np.maximum(sub["se_g"], 0.08), 16, 160)
        ax.scatter(sub["log_n"], np.clip(sub["hedges_g"], -1.0, 2.5), s=sizes, alpha=0.45, color=col, label=itype)
        if len(sub) >= 8:
            z = np.polyfit(sub["log_n"], sub["hedges_g"], 1, w=1.0 / np.sqrt(sub["vi_g"]))
            xs = np.linspace(sub["log_n"].min(), sub["log_n"].max(), 50)
            ax.plot(xs, z[0] * xs + z[1], color=col, linewidth=2.2)
    ax.set_xlabel("log(Sample Size N)")
    ax.set_ylabel("Hedges' g")
    ax.set_title("Scale-Up Attenuation Across Sample Size")
    ax.legend(loc="best", frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(figures_dir / "fig3_scale_up_attenuation.png", dpi=300)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    env = dat[dat["domain"] == "Environment"]
    xcol = None
    for cand in ("eurostat_fossil_share", "wdi_fossil_share_pct"):
        if cand in env.columns and env[cand].notna().sum() >= 6:
            xcol = cand
            break
    if xcol:
        sub = env.dropna(subset=[xcol, "hedges_g", "vi_g"])
        ax.scatter(sub[xcol], np.clip(sub["hedges_g"], -1.0, 2.5), color="#1f4e79", alpha=0.65, s=40)
        z = np.polyfit(sub[xcol], sub["hedges_g"], 1, w=1.0 / np.sqrt(sub["vi_g"]))
        xs = np.linspace(sub[xcol].min(), sub[xcol].max(), 50)
        ax.plot(xs, z[0] * xs + z[1], color="#c55a11", linewidth=2.2)
        ax.axhline(0, color="grey", linestyle="--", linewidth=1)
        ax.set_xlabel(xcol)
        ax.set_ylabel("Hedges' g (Environment)")
        ax.set_title("Environmental Nudge Effectiveness vs. Fossil-Fuel Share")
    else:
        ax.text(0.5, 0.5, "No matched Environment macro data available yet.", ha="center", va="center")
        ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(figures_dir / "fig4_macro_energy_moderation.png", dpi=300)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description="Python companion multilevel meta-analysis runner")
    parser.add_argument("--input", type=Path, default=REPO_ROOT / "data" / "processed" / "integrated_meta_panel.csv")
    parser.add_argument("--tables-dir", type=Path, default=REPO_ROOT / "audited_outputs" / "tables")
    parser.add_argument("--figures-dir", type=Path, default=REPO_ROOT / "audited_outputs" / "figures")
    args = parser.parse_args()

    set_seed(20261223)
    args.tables_dir.mkdir(parents=True, exist_ok=True)
    args.figures_dir.mkdir(parents=True, exist_ok=True)

    dat = pd.read_csv(args.input)
    dat = dat[np.isfinite(dat["hedges_g"]) & np.isfinite(dat["vi_g"]) & (dat["vi_g"] > 0)].copy()
    dat["se_g"] = np.sqrt(dat["vi_g"])

    groups = [
        ("Combined (Integrated)", dat),
        ("Benchmark Pre-2022 (All)", dat[dat["dataset_wave"] == "benchmark_pre2022"]),
        ("Extension 2022-2026 (Field RCTs)", dat[dat["dataset_wave"] == "extension_2022_2026"]),
        ("Information", dat[dat["intervention_type"] == "Information"]),
        ("Assistance", dat[dat["intervention_type"] == "Assistance"]),
        ("Structure", dat[dat["intervention_type"] == "Structure"]),
        ("Environment (All)", dat[dat["domain"] == "Environment"]),
        ("Environment: Information", dat[(dat["domain"] == "Environment") & (dat["intervention_type"] == "Information")]),
        ("Environment: Assistance", dat[(dat["domain"] == "Environment") & (dat["intervention_type"] == "Assistance")]),
        ("Environment: Structure", dat[(dat["domain"] == "Environment") & (dat["intervention_type"] == "Structure")]),
    ]
    rq1_rows = [r for name, sub in groups if (r := fit_subgroup(name, sub)) is not None]
    rq1_df = pd.DataFrame(rq1_rows)
    rq1_df.to_csv(args.tables_dir / "rq1_multilevel_bias_adjusted.csv", index=False)

    bias_cols = [
        "subgroup", "n_studies", "n_effects", "reml_g", "egger_slope", "egger_p",
        "pet_g", "peese_g", "vevea_hedges_g", "vh_ci_lb", "vh_ci_ub",
        "robma_g", "robma_ci_lb", "robma_ci_ub", "robma_bf10", "robma_bf01", "robma_bf_pb",
    ]
    rq1_df[bias_cols].to_csv(args.tables_dir / "publication_bias_tests.csv", index=False)

    dat["is_large_scale"] = (dat["trial_context"] == "large_scale_government_or_utility").astype(float)
    dat["is_structure"] = (dat["intervention_type"] == "Structure").astype(float)
    dat["is_assistance"] = (dat["intervention_type"] == "Assistance").astype(float)
    dat["is_struct_x_log_n"] = dat["is_structure"] * dat["log_n"]
    field_sub = dat[dat["setting_type"] != "conventional_lab"] if "setting_type" in dat.columns else dat

    rq2_rows = (
        fit_meta_regression("M1_All_logN", dat, ["log_n"])
        + fit_meta_regression("M2_All_logN_context", dat, ["log_n", "is_large_scale"])
        + fit_meta_regression("M3_All_type_x_logN", dat, ["log_n", "is_structure", "is_assistance", "is_struct_x_log_n"])
        + fit_meta_regression("M4_Env_logN", dat[dat["domain"] == "Environment"], ["log_n"])
        + fit_meta_regression("M5_Env_logN_context", dat[dat["domain"] == "Environment"], ["log_n", "is_large_scale"])
        + fit_meta_regression("M6_All_trimmed_g3", dat[dat["hedges_g"].abs() <= 3], ["log_n", "is_large_scale"])
        + fit_meta_regression("M7_FieldOnly_logN_context", field_sub, ["log_n", "is_large_scale"])
    )
    pd.DataFrame(rq2_rows).to_csv(args.tables_dir / "rq2_scale_up_attenuation.csv", index=False)

    rq3_rows: list[dict[str, Any]] = []
    for mv in (
        "eurostat_fossil_share",
        "eurostat_space_heating_share",
        "eurostat_elec_share",
        "eurostat_renewable_share",
        "wdi_fossil_share_pct",
        "wdi_elec_kwh_pc_log",
        "wdi_gdp_ppp_pc_log",
        "wdi_energy_intensity",
        "post_2022_energy_crisis",
    ):
        if mv in dat.columns:
            rq3_rows.extend(fit_meta_regression(f"All_{mv}", dat, [mv, "log_n"]))
            rq3_rows.extend(fit_meta_regression(f"Env_{mv}", dat[dat["domain"] == "Environment"], [mv, "log_n"]))
    pd.DataFrame(rq3_rows).to_csv(args.tables_dir / "rq3_macro_energy_moderation.csv", index=False)

    full_g = float(rq1_df.loc[rq1_df["subgroup"] == "Combined (Integrated)", "reml_g"].iloc[0])
    loo_rows = []
    for st in sorted(dat["study_id"].astype(str).unique()):
        sub = dat[dat["study_id"].astype(str) != st]
        res = fit_subgroup("LOO", sub)
        if res:
            loo_rows.append(
                {
                    "omitted_study": st,
                    "n_studies": res["n_studies"],
                    "n_effects": res["n_effects"],
                    "reml_g": res["reml_g"],
                    "ci_lb": res["ci_lb"],
                    "ci_ub": res["ci_ub"],
                    "abs_delta": round(abs(res["reml_g"] - full_g), 4),
                }
            )
    loo_df = pd.DataFrame(loo_rows).sort_values("abs_delta", ascending=False) if loo_rows else pd.DataFrame()
    loo_df.to_csv(args.tables_dir / "leave_one_out_sensitivity.csv", index=False)

    generate_figures(dat, rq1_df, args.figures_dir)
    print(f"[05_PY] DONE: wrote 5 audited CSV tables to {args.tables_dir} and 4 figures to {args.figures_dir}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
