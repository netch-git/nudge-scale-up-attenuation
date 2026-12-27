"""End-to-end unit tests for pipeline scripts, converters, Colab notebook, and submission gates."""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.apply_metadata import apply_metadata_to_qmd
from scripts.audit_manuscript import audit_text
from scripts.build_submission import check_highlights
from src.utils import (
    alt_stat_to_hedges_g,
    cohens_d_to_hedges_g,
    hedges_j,
    means_sds_to_hedges_g,
    normalize_country_to_iso3,
    proportions_to_hedges_g,
)


class TestConfigAndNotebook(unittest.TestCase):
    def test_search_config_keys(self) -> None:
        cfg = yaml.safe_load((REPO_ROOT / "config" / "search_config.yaml").read_text(encoding="utf-8"))
        self.assertEqual(cfg["project"]["random_seed"], 20261223)
        self.assertIn("openalex_filter_clause", cfg["literature_search"])
        self.assertIn("eurostat_nrg_d_hhq", cfg["macro_open_data"]["sources"])
        self.assertIn("world_bank_wdi", cfg["macro_open_data"]["sources"])
        self.assertEqual(cfg["target_journal"]["abstract_max_words"], 250)

    def test_author_metadata_config(self) -> None:
        acfg = yaml.safe_load((REPO_ROOT / "config" / "author_metadata.yaml").read_text(encoding="utf-8"))
        for key in ("preprint", "blind", "sensitive_tokens"):
            self.assertIn(key, acfg)
        self.assertIn("Koichi Yamane", acfg["sensitive_tokens"])

    def test_colab_notebook_valid_and_secret_free(self) -> None:
        nb_path = REPO_ROOT / "notebooks" / "colab_full_pipeline.ipynb"
        self.assertTrue(nb_path.is_file())
        raw = nb_path.read_text(encoding="utf-8")
        nb = json.loads(raw)
        self.assertEqual(nb.get("nbformat"), 4)
        self.assertGreaterEqual(len(nb.get("cells", [])), 9)
        for forbidden in ("ghp_", "github_pat_", "sk-", "OPENALEX_API_KEY="):
            self.assertNotIn(forbidden, raw)

    def test_highlights_constraints(self) -> None:
        check_highlights(REPO_ROOT / "manuscript" / "highlights.md")


class TestConvertersAndDryRun(unittest.TestCase):
    def test_iso3_normalization(self) -> None:
        self.assertEqual(normalize_country_to_iso3("EL"), "GRC")
        self.assertEqual(normalize_country_to_iso3("UK"), "GBR")
        self.assertEqual(normalize_country_to_iso3("Germany"), "DEU")
        self.assertEqual(normalize_country_to_iso3("United States"), "USA")
        self.assertEqual(normalize_country_to_iso3("EU27_2020"), "")
        self.assertEqual(normalize_country_to_iso3("Germany and France"), "MULTI")

    def test_hedges_g_converters(self) -> None:
        g1, v1 = means_sds_to_hedges_g(12.0, 2.0, 50, 10.0, 2.0, 50)
        expected_j = hedges_j(98.0)
        self.assertAlmostEqual(g1, 1.0 * expected_j, places=5)
        self.assertGreater(v1, 0.0)

        g2, v2 = cohens_d_to_hedges_g(0.5, n_total=200)
        self.assertAlmostEqual(g2, 0.5 * hedges_j(198.0), places=5)
        self.assertGreater(v2, 0.0)

        g3, v3 = proportions_to_hedges_g(0.60, 0.40, 100, 100)
        self.assertGreater(g3, 0.35)
        self.assertGreater(v3, 0.0)

        g4, _ = alt_stat_to_hedges_g("t", 2.0, n_t=50, n_c=50)
        self.assertAlmostEqual(g4, 0.4 * hedges_j(98.0), places=5)

    def test_openalex_dry_run_structured_filter(self) -> None:
        proc = subprocess.run(
            [sys.executable, "src/01_fetch_openalex.py", "--mode", "pilot", "--dry-run"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        out = proc.stdout
        self.assertIn("filter = publication_year:2022-2026", out)
        self.assertIn("select = id,doi,ids,title", out)
        self.assertNotIn("&search=", out)
        self.assertNotIn("?search=", out)


class TestSyntheticEndToEndPipeline(unittest.TestCase):
    def test_04_05_populate_and_audit_synthetic(self) -> None:
        rng = np.random.default_rng(20261223)
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            tables_dir = tdir / "tables"
            figs_dir = tdir / "figures"

            # Synthetic benchmark CSV resembling Mertens/Maier schema
            bm_rows = []
            for i in range(45):
                itype = ["Information", "Assistance", "Structure"][i % 3]
                domain = "Environment" if i % 2 == 0 else "Food"
                country = ["Germany", "United Kingdom", "United States", "Netherlands"][i % 4]
                n = int(rng.choice([80, 150, 400, 2000, 12000]))
                base_d = {"Information": 0.18, "Assistance": 0.25, "Structure": 0.48}[itype]
                d = float(base_d - 0.04 * math.log(n / 100.0) + rng.normal(0, 0.12))
                bm_rows.append(
                    {
                        "publication_id": f"P{i // 2}",
                        "effect_id": i,
                        "cohens_d": d,
                        "variance_d": 4.0 / n + (d * d) / (2.0 * n),
                        "sample_size": n,
                        "domain": domain,
                        "intervention_category": itype,
                        "country": country,
                        "year": 2016 + (i % 6),
                    }
                )
            bm_csv = tdir / "bench.csv"
            pd.DataFrame(bm_rows).to_csv(bm_csv, index=False)

            # Synthetic extension CSV with pass1 + pass2_recheck pair
            ext_header = (REPO_ROOT / "data" / "templates" / "extension_coding_template.csv").read_text(encoding="utf-8").strip().split(",")
            ext_rows = [
                {
                    "study_id": "test_2024_a", "doi": "10.1000/test1", "first_author": "Test",
                    "pub_year": 2024, "data_collection_year": 2023, "iso3_country_code": "DEU",
                    "domain": "Environment", "intervention_type": "Structure", "nudge_mechanism": "default_opt_out",
                    "trial_context": "large_scale_government_or_utility", "implementer_type": "utility_or_firm",
                    "outcome_description": "green tariff uptake", "outcome_metric": "binary_choice",
                    "sample_size_n": 10000, "n_treatment": 5000, "n_control": 5000,
                    "m_treatment": "NA", "sd_treatment": "NA", "m_control": "NA", "sd_control": "NA",
                    "prop_treatment": 0.42, "prop_control": 0.25, "alt_stat_type": "NA", "alt_stat_value": "NA",
                    "direction_positive_beneficial": 1, "cluster_randomized": 0, "design_effect_icc": "NA",
                    "source_quote_and_locator": "Table 1, p. 5", "retraction_status": "clean",
                    "coding_pass": "pass1", "notes": "",
                },
                {
                    "study_id": "test_2024_a", "doi": "10.1000/test1", "first_author": "Test",
                    "pub_year": 2024, "data_collection_year": 2023, "iso3_country_code": "DEU",
                    "domain": "Environment", "intervention_type": "Structure", "nudge_mechanism": "default_opt_out",
                    "trial_context": "large_scale_government_or_utility", "implementer_type": "utility_or_firm",
                    "outcome_description": "green tariff uptake", "outcome_metric": "binary_choice",
                    "sample_size_n": 10000, "n_treatment": 5000, "n_control": 5000,
                    "m_treatment": "NA", "sd_treatment": "NA", "m_control": "NA", "sd_control": "NA",
                    "prop_treatment": 0.42, "prop_control": 0.25, "alt_stat_type": "NA", "alt_stat_value": "NA",
                    "direction_positive_beneficial": 1, "cluster_randomized": 0, "design_effect_icc": "NA",
                    "source_quote_and_locator": "Table 1, p. 5", "retraction_status": "clean",
                    "coding_pass": "pass2_recheck", "notes": "",
                },
                {
                    "study_id": "test_2023_b", "doi": "10.1000/test2", "first_author": "Test2",
                    "pub_year": 2023, "data_collection_year": 2022, "iso3_country_code": "GBR",
                    "domain": "Environment", "intervention_type": "Information", "nudge_mechanism": "social_norm",
                    "trial_context": "academic_pilot", "implementer_type": "university_researchers",
                    "outcome_description": "kWh", "outcome_metric": "continuous_kwh",
                    "sample_size_n": 400, "n_treatment": 200, "n_control": 200,
                    "m_treatment": 10.0, "sd_treatment": 2.0, "m_control": 10.4, "sd_control": 2.0,
                    "prop_treatment": "NA", "prop_control": "NA", "alt_stat_type": "NA", "alt_stat_value": "NA",
                    "direction_positive_beneficial": -1, "cluster_randomized": 0, "design_effect_icc": "NA",
                    "source_quote_and_locator": "Table 2, p. 8", "retraction_status": "clean",
                    "coding_pass": "pass1", "notes": "",
                },
                {
                    "study_id": "test_2023_b", "doi": "10.1000/test2", "first_author": "Test2",
                    "pub_year": 2023, "data_collection_year": 2022, "iso3_country_code": "GBR",
                    "domain": "Environment", "intervention_type": "Information", "nudge_mechanism": "social_norm",
                    "trial_context": "academic_pilot", "implementer_type": "university_researchers",
                    "outcome_description": "kWh", "outcome_metric": "continuous_kwh",
                    "sample_size_n": 400, "n_treatment": 200, "n_control": 200,
                    "m_treatment": 10.0, "sd_treatment": 2.0, "m_control": 10.4, "sd_control": 2.0,
                    "prop_treatment": "NA", "prop_control": "NA", "alt_stat_type": "NA", "alt_stat_value": "NA",
                    "direction_positive_beneficial": -1, "cluster_randomized": 0, "design_effect_icc": "NA",
                    "source_quote_and_locator": "Table 2, p. 8", "retraction_status": "clean",
                    "coding_pass": "pass2_recheck", "notes": "",
                },
            ]
            ext_csv = tdir / "ext.csv"
            pd.DataFrame(ext_rows, columns=ext_header).to_csv(ext_csv, index=False)

            macro_rows = [
                {"iso3_country_code": iso, "year": yr, "eurostat_fossil_share": 0.45 + 0.05 * j, "wdi_fossil_share_pct": 60.0 + 4 * j}
                for j, iso in enumerate(("DEU", "GBR", "USA", "NLD"))
                for yr in range(2014, 2025)
            ]
            macro_csv = tdir / "macro.csv"
            pd.DataFrame(macro_rows).to_csv(macro_csv, index=False)

            out_panel = tdir / "integrated.csv"
            subprocess.run(
                [
                    sys.executable, "src/04_prepare_integrated_dataset.py",
                    "--benchmark-csv", str(bm_csv),
                    "--extension-csv", str(ext_csv),
                    "--macro-csv", str(macro_csv),
                    "--out-csv", str(out_panel),
                    "--tables-dir", str(tables_dir),
                ],
                cwd=REPO_ROOT,
                check=True,
            )

            subprocess.run(
                [
                    sys.executable, "src/05_run_multilevel_meta.py",
                    "--input", str(out_panel),
                    "--tables-dir", str(tables_dir),
                    "--figures-dir", str(figs_dir),
                ],
                cwd=REPO_ROOT,
                check=True,
            )

            # Assert all expected tables and 4 PNG figures exist
            for tbl in (
                "coding_reliability.csv",
                "prisma_flow_counts.csv",
                "sample_descriptives.csv",
                "rq1_multilevel_bias_adjusted.csv",
                "publication_bias_tests.csv",
                "rq2_scale_up_attenuation.csv",
                "rq3_macro_energy_moderation.csv",
                "leave_one_out_sensitivity.csv",
            ):
                self.assertTrue((tables_dir / tbl).is_file(), f"Missing table: {tbl}")

            for fig in (
                "fig1_intervention_bias_forest.png",
                "fig2_contour_enhanced_funnel.png",
                "fig3_scale_up_attenuation.png",
                "fig4_macro_energy_moderation.png",
            ):
                fp = figs_dir / fig
                self.assertTrue(fp.is_file() and fp.stat().st_size > 10000, f"Missing/tiny figure: {fig}")

            rel_df = pd.read_csv(tables_dir / "coding_reliability.csv")
            k_row = rel_df[rel_df["metric"] == "cohens_kappa_intervention_type"]
            self.assertEqual(float(k_row["value"].iloc[0]), 1.0)

            # Populate temp copy of manuscript and run strict audit
            tmp_qmd = tdir / "manuscript.qmd"
            tmp_qmd.write_text((REPO_ROOT / "manuscript" / "manuscript.qmd").read_text(encoding="utf-8"), encoding="utf-8")
            subprocess.run(
                [
                    sys.executable, "scripts/populate_manuscript_tables.py",
                    "--qmd", str(tmp_qmd),
                    "--tables-dir", str(tables_dir),
                    "--figures-dir", str(figs_dir),
                ],
                cwd=REPO_ROOT,
                check=True,
            )
            self.assertIn("Table 3. Three-Level REML", tmp_qmd.read_text(encoding="utf-8"))

    def test_metadata_toggle_and_blind_audit(self) -> None:
        qmd = (REPO_ROOT / "manuscript" / "manuscript.qmd").read_text(encoding="utf-8")
        acfg = yaml.safe_load((REPO_ROOT / "config" / "author_metadata.yaml").read_text(encoding="utf-8"))
        sensitive = list(acfg["sensitive_tokens"])

        # Preprint toggle inserts author name
        preprint_txt = apply_metadata_to_qmd(qmd, acfg["preprint"])
        self.assertIn("Koichi Yamane", preprint_txt)

        # Blind toggle removes identity leaks and passes audit (--pre-colab)
        blind_txt = apply_metadata_to_qmd(preprint_txt, acfg["blind"])
        errs = audit_text(blind_txt, blind=True, pre_colab=True, sensitive_tokens=sensitive)
        self.assertEqual(errs, [], f"Blind audit errors: {errs}")


class TestAuditedOutputsAndStrictGate(unittest.TestCase):
    def test_audited_tables_and_figures_present(self) -> None:
        tables_dir = REPO_ROOT / "audited_outputs" / "tables"
        figs_dir = REPO_ROOT / "audited_outputs" / "figures"
        expected_tables = (
            "doi_retraction_audit.csv",
            "macro_panel_coverage.csv",
            "prisma_flow_counts.csv",
            "coding_reliability.csv",
            "sample_descriptives.csv",
            "rq1_multilevel_bias_adjusted.csv",
            "publication_bias_tests.csv",
            "rq2_scale_up_attenuation.csv",
            "rq3_macro_energy_moderation.csv",
            "leave_one_out_sensitivity.csv",
        )
        for tbl in expected_tables:
            tp = tables_dir / tbl
            self.assertTrue(tp.is_file(), f"Missing audited table: {tbl}")
            df = pd.read_csv(tp)
            self.assertGreater(len(df), 0, f"Audited table is empty: {tbl}")

        for fig in (
            "fig1_intervention_bias_forest.png",
            "fig2_contour_enhanced_funnel.png",
            "fig3_scale_up_attenuation.png",
            "fig4_macro_energy_moderation.png",
        ):
            fp = figs_dir / fig
            self.assertTrue(fp.is_file() and fp.stat().st_size > 20000, f"Missing or tiny PNG figure: {fig}")

    def test_strict_blind_manuscript_audit(self) -> None:
        qmd = (REPO_ROOT / "manuscript" / "manuscript.qmd").read_text(encoding="utf-8")
        acfg = yaml.safe_load((REPO_ROOT / "config" / "author_metadata.yaml").read_text(encoding="utf-8"))
        sensitive = list(acfg["sensitive_tokens"])
        errs = audit_text(qmd, blind=True, pre_colab=False, sensitive_tokens=sensitive, repo_root=REPO_ROOT)
        self.assertEqual(errs, [], f"Strict blind audit failed: {errs}")


if __name__ == "__main__":
    unittest.main()

