"""Inject audited CSV tables and 300-DPI figures into manuscript/manuscript.qmd.

Replaces only the block between <!-- BEGIN_AUDITED_RESULTS --> and
<!-- END_AUDITED_RESULTS --> so no empirical statistic is ever transcribed manually.

Usage:
    python3 scripts/populate_manuscript_tables.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
BEGIN_MARKER = "<!-- BEGIN_AUDITED_RESULTS -->"
END_MARKER = "<!-- END_AUDITED_RESULTS -->"


def df_to_markdown_table(df: pd.DataFrame, max_rows: int | None = None) -> str:
    """Render a DataFrame as a clean GitHub-flavored Markdown pipe table."""
    if df.empty:
        return "_No rows available in audited CSV._"
    sub = df.head(max_rows) if max_rows else df
    headers = [str(c) for c in sub.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in sub.iterrows():
        cells = ["" if pd.isna(v) else str(v) for v in row.tolist()]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def build_results_markdown(tables_dir: Path, figures_dir: Path) -> str:
    """Assemble the complete audited Results Markdown block."""
    sections: list[str] = []

    table_specs = [
        ("Table 1. PRISMA 2020 Flow and Dataset Coverage", "prisma_flow_counts.csv", None),
        ("Table 2. Descriptive Summary by Wave, Intervention Type, Domain, and Trial Context", "sample_descriptives.csv", None),
        ("Table 3. Three-Level REML (CR2) and Publication-Bias-Adjusted Estimates (RQ1)", "rq1_multilevel_bias_adjusted.csv", None),
        ("Table 4. Publication Bias Diagnostics (Egger, PET-PEESE, Vevea-Hedges, RoBMA)", "publication_bias_tests.csv", None),
        ("Table 5. Scale-Up Attenuation Meta-Regressions (RQ2)", "rq2_scale_up_attenuation.csv", None),
        ("Table 6. Cross-Level Household Energy and Macro Moderation (RQ3, Slopes Only)", "rq3_macro_energy_moderation.csv", None),
        ("Table 7. Study-Level Leave-One-Out Sensitivity (Top 15 Most Influential)", "leave_one_out_sensitivity.csv", 15),
    ]

    for title, fname, limit in table_specs:
        fpath = tables_dir / fname
        sections.append(f"## {title}\n")
        if fpath.exists():
            df = pd.read_csv(fpath)
            if fname == "rq3_macro_energy_moderation.csv" and "term" in df.columns:
                df = df[df["term"] != "intrcpt"].copy()
            sections.append(f"Source file: `audited_outputs/tables/{fname}`.\n")
            sections.append(df_to_markdown_table(df, max_rows=limit))
        else:
            sections.append(f"Source file pending execution: `audited_outputs/tables/{fname}`.")
        sections.append("")

    fig_specs = [
        ("Figure 1. Unadjusted three-level REML (CR2) estimates versus publication-bias-adjusted estimates.", "fig1_intervention_bias_forest.png"),
        ("Figure 2. Contour-enhanced funnel plot stratified by intervention category.", "fig2_contour_enhanced_funnel.png"),
        ("Figure 3. Scale-up attenuation of Hedges' g across log(N).", "fig3_scale_up_attenuation.png"),
        ("Figure 4. Environmental nudge effectiveness across fossil-fuel energy share.", "fig4_macro_energy_moderation.png"),
    ]
    sections.append("## Figures\n")
    for caption, fname in fig_specs:
        fpath = figures_dir / fname
        if fpath.exists():
            sections.append(f"![{caption}](../audited_outputs/figures/{fname})\n")
        else:
            sections.append(f"Figure pending execution: `audited_outputs/figures/{fname}`.\n")

    return "\n".join(sections).strip()


def inject_results(qmd_text: str, results_md: str) -> str:
    """Replace the content between audited-results HTML markers."""
    i_start = qmd_text.find(BEGIN_MARKER)
    i_end = qmd_text.find(END_MARKER)
    if i_start == -1 or i_end == -1 or i_end <= i_start:
        raise ValueError(f"Could not locate {BEGIN_MARKER} ... {END_MARKER} markers in manuscript.")
    prefix = qmd_text[: i_start + len(BEGIN_MARKER)]
    suffix = qmd_text[i_end:]
    return f"{prefix}\n\n{results_md}\n\n{suffix}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Populate manuscript.qmd with audited CSV tables and figures")
    parser.add_argument("--qmd", type=Path, default=REPO_ROOT / "manuscript" / "manuscript.qmd")
    parser.add_argument("--tables-dir", type=Path, default=REPO_ROOT / "audited_outputs" / "tables")
    parser.add_argument("--figures-dir", type=Path, default=REPO_ROOT / "audited_outputs" / "figures")
    args = parser.parse_args()

    results_md = build_results_markdown(args.tables_dir, args.figures_dir)
    updated = inject_results(args.qmd.read_text(encoding="utf-8"), results_md)
    args.qmd.write_text(updated, encoding="utf-8")
    print(f"[populate_manuscript_tables] Updated audited results block in {args.qmd}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
