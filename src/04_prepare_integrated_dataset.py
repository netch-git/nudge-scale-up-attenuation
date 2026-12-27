"""Step 04: Harmonize OSF benchmark and 2022-2026 coded RCTs, audit reliability, and merge macro panels.

Supports the exact Mertens et al. (2022) / Maier et al. (2022) OSF codebook schema
(mhhb_nma_data_corrected.csv, BOM-safe UTF-8):
  - publication_id -> paper-level cluster ID (BM_PUB_<id>)
  - n_comparison   -> comparison sample size (falling back to n_control + n_intervention, then n_study)
  - type_experiment -> preserved in setting_type; natural_field & N >= 1000 -> large_scale_government_or_utility
  - location == 1  -> USA; location == 0 -> resolved via cached title/OpenAlex institution lookup
                      (unanimous non-US country only; never guessed)

Outputs:
    data/processed/integrated_meta_panel.csv     (gitignored harmonized dataset)
    literature/benchmark_non_us_country_lookup.csv (optional cached lookup table)
    audited_outputs/tables/coding_reliability.csv
    audited_outputs/tables/prisma_flow_counts.csv
    audited_outputs/tables/sample_descriptives.csv

Usage:
    python3 src/04_prepare_integrated_dataset.py
    python3 src/04_prepare_integrated_dataset.py --resolve-countries
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.utils import (
    COUNTRY_NAME_TO_ISO3,
    DEFAULT_CONFIG_PATH,
    HTTP_TIMEOUT,
    ISO2_TO_ISO3,
    OPENALEX_WORKS_URL,
    alt_stat_to_hedges_g,
    apply_cluster_design_effect,
    clean_doi,
    cohens_d_to_hedges_g,
    get_openalex_api_key,
    get_polite_user_agent,
    load_config,
    means_sds_to_hedges_g,
    normalize_country_to_iso3,
    proportions_to_hedges_g,
    set_seed,
)

# Exact + resilient column-alias dictionary for Mertens et al. (2022) / Maier et al. (2022) OSF CSVs
BENCHMARK_ALIASES: dict[str, list[str]] = {
    "pub_id": ["publication_id", "pub_id"],
    "study_id": ["study_id", "study", "reference", "author_year", "citation"],
    "effect_id": ["es_id", "effect_id", "row_id", "observation_id"],
    "title": ["title"],
    "reference": ["reference"],
    "d": ["cohens_d", "cohen_d", "effect_size", "yi", "d"],
    "vi_d": ["variance_d", "vi_d", "var_d", "variance", "vi"],
    "se_d": ["se_d", "std_error", "standard_error", "sei", "se"],
    "sample_size_n": ["n_comparison", "sample_size", "n_total", "total_n", "sample_n", "n_participants"],
    "n_study": ["n_study"],
    "n_treatment": ["n_intervention", "n_treatment", "n_experimental", "n_exp"],
    "n_control": ["n_control", "n_ctrl"],
    "domain": ["domain", "behavioral_domain", "behavioural_domain", "category_domain"],
    "intervention_type": ["intervention_category", "intervention_type", "category", "nudge_category"],
    "nudge_mechanism": ["intervention_technique", "nudge_technique", "technique", "mechanism", "subcategory"],
    "type_experiment": ["type_experiment", "experiment_type", "field_lab", "study_setting"],
    "location_code": ["location"],
    "country_raw": ["country", "nation", "sample_country", "study_country", "geo"],
    "pub_year": ["year", "pub_year", "publication_year", "year_published"],
    "data_collection_year": ["data_collection_year", "collection_year", "year_data"],
    "doi": ["doi"],
}

REQUIRED_EXTENSION_COLUMNS = [
    "study_id", "doi", "first_author", "pub_year", "data_collection_year",
    "iso3_country_code", "domain", "intervention_type", "nudge_mechanism",
    "trial_context", "implementer_type", "outcome_description", "outcome_metric",
    "sample_size_n", "n_treatment", "n_control", "m_treatment", "sd_treatment",
    "m_control", "sd_control", "prop_treatment", "prop_control", "alt_stat_type",
    "alt_stat_value", "direction_positive_beneficial", "cluster_randomized",
    "design_effect_icc", "source_quote_and_locator", "retraction_status",
    "coding_pass", "notes",
]

DOMAIN_MAP = {
    "env": "Environment",
    "environment": "Environment",
    "environmental": "Environment",
    "energy": "Environment",
    "climate": "Environment",
    "food": "Food",
    "health": "Health",
    "finance": "Finance",
    "financial": "Finance",
    "prosocial": "Prosocial",
    "pro-social": "Prosocial",
    "other": "Other",
}

INTERVENTION_MAP = {
    "info": "Information",
    "information": "Information",
    "assist": "Assistance",
    "assistance": "Assistance",
    "struct": "Structure",
    "structure": "Structure",
    "default": "Structure",
}

DEFAULT_COUNTRY_CACHE = REPO_ROOT / "literature" / "benchmark_non_us_country_lookup.csv"

# Unambiguous title country regexes (avoid short tokens like 'us' or 'uk' substring false positives)
_TITLE_COUNTRY_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b" + re.escape(name) + r"\b", flags=re.IGNORECASE), iso3)
    for name, iso3 in sorted(COUNTRY_NAME_TO_ISO3.items(), key=lambda kv: -len(kv[0]))
    if len(name) >= 5 and iso3 not in ("USA", "MULTI")
]


def _find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    lower_map = {str(c).strip().lower(): str(c) for c in df.columns}
    for cand in candidates:
        if cand in lower_map:
            return lower_map[cand]
    for cand in candidates:
        if len(cand) < 4:
            continue
        for low_name, orig in lower_map.items():
            if cand in low_name:
                return orig
    return None


def _norm_domain(val: Any) -> str:
    if pd.isna(val):
        return "Other"
    s = str(val).strip().lower()
    for k, v in DOMAIN_MAP.items():
        if k in s:
            return v
    return str(val).strip().title()


def _norm_intervention(val: Any) -> str:
    if pd.isna(val):
        return "Unknown"
    s = str(val).strip().lower()
    for k, v in INTERVENTION_MAP.items():
        if k in s:
            return v
    return str(val).strip().title()


def _infer_trial_context(setting_type: str, n_total: float | None) -> str:
    s = setting_type.strip().lower()
    if any(k in s for k in ("government", "utility", "policy", "large_scale", "nudge unit", "municipal")):
        return "large_scale_government_or_utility"
    if s == "natural_field" and n_total is not None and math.isfinite(n_total) and n_total >= 1000:
        return "large_scale_government_or_utility"
    if n_total is not None and math.isfinite(n_total) and n_total >= 5000 and s not in ("conventional_lab", "artefactual_field"):
        return "large_scale_government_or_utility"
    return "academic_pilot"


def _to_float(val: Any) -> float | None:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    s = str(val).strip()
    if not s or s.upper() in ("NA", "NAN", "NULL", "NONE"):
        return None
    try:
        x = float(s.replace(",", ""))
        return x if math.isfinite(x) else None
    except ValueError:
        return None


def _detect_title_country(title: str) -> str:
    """Return ISO-3 if title names exactly one non-US country, MULTI if >=2, else ''."""
    if not title:
        return ""
    matched: set[str] = set()
    for pat, iso3 in _TITLE_COUNTRY_PATTERNS:
        if pat.search(title):
            matched.add(iso3)
    if len(matched) == 1:
        return next(iter(matched))
    if len(matched) > 1:
        return "MULTI"
    return ""


def _resolve_non_us_countries(
    raw: pd.DataFrame,
    mapped: dict[str, str],
    cache_path: Path,
    online: bool = False,
) -> dict[str, tuple[str, str]]:
    """Resolve non-US benchmark publications (location == 0) via cached title / OpenAlex lookup."""
    lookup: dict[str, tuple[str, str]] = {}
    if cache_path.exists():
        cdf = pd.read_csv(cache_path, dtype=str).fillna("")
        for _, cr in cdf.iterrows():
            lookup[str(cr["pub_id"]).strip()] = (
                str(cr.get("iso3_country_code") or "").strip(),
                str(cr.get("country_source") or "").strip(),
            )

    if not online or "location_code" not in mapped or "pub_id" not in mapped or "title" not in mapped:
        return lookup

    # Collect unique non-US publications needing resolution
    loc_col = mapped["location_code"]
    pid_col = mapped["pub_id"]
    title_col = mapped["title"]
    yr_col = mapped.get("pub_year")

    non_us = raw[raw[loc_col].astype(str).str.strip().isin(("0", "0.0"))].drop_duplicates(subset=[pid_col])
    api_key = get_openalex_api_key()
    headers = {"User-Agent": get_polite_user_agent()}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    sess = requests.Session()

    rows_out: list[dict[str, str]] = []
    if cache_path.exists():
        existing_df = pd.read_csv(cache_path, dtype=str).fillna("")
        rows_out = existing_df.to_dict(orient="records")
    existing_pids = {str(r["pub_id"]).strip() for r in rows_out}

    resolved_count = 0
    for _, r in non_us.iterrows():
        pid = str(r[pid_col]).strip()
        if pid in existing_pids:
            continue
        title = str(r[title_col] or "").strip()
        yr = _to_float(r[yr_col]) if yr_col else None
        iso3 = _detect_title_country(title)
        source = "title_explicit" if iso3 else "unresolved"

        if not iso3 and title:
            # Query OpenAlex by clean title substring (remove colons/commas for filter safety)
            clean_t = re.sub(r"[^A-Za-z0-9\s-]", " ", title)
            clean_t = re.sub(r"\s+", " ", clean_t).strip()[:120]
            flt = f"title.search:{clean_t}"
            if yr is not None:
                y_i = int(yr)
                flt += f",publication_year:{y_i - 1}-{y_i + 1}"
            try:
                resp = sess.get(
                    OPENALEX_WORKS_URL,
                    params={
                        "filter": flt,
                        "select": "id,doi,title,publication_year,authorships",
                        "per-page": "3",
                    },
                    headers=headers,
                    timeout=HTTP_TIMEOUT,
                )
                if resp.status_code == 200:
                    results = resp.json().get("results") or []
                    if results:
                        top = results[0]
                        t_top = str(top.get("title") or "").lower()
                        toks_q = {w for w in re.findall(r"[a-z]{4,}", title.lower())}
                        toks_t = {w for w in re.findall(r"[a-z]{4,}", t_top)}
                        overlap = len(toks_q & toks_t) / max(len(toks_q), 1)
                        if overlap >= 0.65:
                            cc_set: set[str] = set()
                            for au in top.get("authorships") or []:
                                for inst in au.get("institutions") or []:
                                    cc = str(inst.get("country_code") or "").strip().upper()
                                    if cc and cc in ISO2_TO_ISO3:
                                        cc_set.add(ISO2_TO_ISO3[cc])
                            non_us_ccs = {c for c in cc_set if c != "USA"}
                            if len(non_us_ccs) == 1 and len(cc_set) == 1:
                                iso3 = next(iter(non_us_ccs))
                                source = "openalex_institution_unanimous"
                            elif len(cc_set) > 1:
                                iso3 = "MULTI"
                                source = "openalex_institution_multi"
                time.sleep(0.08)
            except Exception:
                source = "openalex_error"

        if iso3 and iso3 != "MULTI":
            resolved_count += 1
        lookup[pid] = (iso3, source)
        rows_out.append(
            {
                "pub_id": pid,
                "title": title[:160],
                "pub_year": str(int(yr)) if yr is not None else "",
                "iso3_country_code": iso3,
                "country_source": source,
            }
        )
        existing_pids.add(pid)

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows_out).to_csv(cache_path, index=False)
    print(
        f"[04_prep] Country lookup cache updated ({cache_path.name}): "
        f"{len(rows_out)} non-US pubs, {resolved_count} newly resolved to single ISO-3."
    )
    return lookup


def find_benchmark_csv(osf_dir: Path, expected_name: str) -> Path | None:
    """Locate the primary benchmark CSV under data/raw/osf_benchmark/."""
    exact = osf_dir / expected_name
    if exact.exists():
        return exact
    if not osf_dir.exists():
        return None
    csvs = sorted(osf_dir.glob("*.csv"))
    for p in csvs:
        if "mhhb" in p.name.lower() or "corrected" in p.name.lower() or "nma" in p.name.lower():
            return p
    return csvs[0] if csvs else None


def load_benchmark_df(
    csv_path: Path,
    resolve_countries: bool = False,
    country_cache: Path = DEFAULT_COUNTRY_CACHE,
) -> tuple[pd.DataFrame, dict[str, str]]:
    """Load and harmonize OSF benchmark dataset into the common schema."""
    raw = pd.read_csv(csv_path, encoding="utf-8-sig", low_memory=False)
    mapped: dict[str, str] = {}
    for key, cands in BENCHMARK_ALIASES.items():
        col = _find_col(raw, cands)
        if col:
            mapped[key] = col
    print(f"[04_prep] Benchmark CSV: {csv_path.name} ({len(raw)} rows); mapped columns: {mapped}")

    if "d" not in mapped:
        raise ValueError(f"Benchmark CSV {csv_path} is missing an effect-size column (found: {list(raw.columns)})")

    # Detect binary US indicator (Mertens codebook: 1 = US, 0 = non-US)
    has_binary_us_loc = False
    if "location_code" in mapped:
        vals = set(raw[mapped["location_code"]].dropna().astype(str).str.strip().unique())
        if vals and vals.issubset({"0", "1", "0.0", "1.0"}):
            has_binary_us_loc = True

    non_us_lookup: dict[str, tuple[str, str]] = {}
    if has_binary_us_loc:
        non_us_lookup = _resolve_non_us_countries(raw, mapped, country_cache, online=resolve_countries)

    rows: list[dict[str, Any]] = []
    for idx, r in raw.iterrows():
        d_val = _to_float(r[mapped["d"]])
        if d_val is None:
            continue
        vi_d = _to_float(r[mapped["vi_d"]]) if "vi_d" in mapped else None
        if vi_d is None and "se_d" in mapped:
            se = _to_float(r[mapped["se_d"]])
            vi_d = se * se if se is not None and se > 0 else None
        n_tot = _to_float(r[mapped["sample_size_n"]]) if "sample_size_n" in mapped else None
        n_t = _to_float(r[mapped["n_treatment"]]) if "n_treatment" in mapped else None
        n_c = _to_float(r[mapped["n_control"]]) if "n_control" in mapped else None
        if (n_tot is None or n_tot <= 0) and n_t is not None and n_c is not None:
            n_tot = n_t + n_c
        if (n_tot is None or n_tot <= 0) and "n_study" in mapped:
            n_tot = _to_float(r[mapped["n_study"]])
        if vi_d is None and n_tot is None:
            continue

        try:
            g, vi_g = cohens_d_to_hedges_g(d=d_val, vi_d=vi_d, n_total=n_tot, n_t=n_t, n_c=n_c)
        except ValueError:
            continue
        if vi_g <= 0 or not math.isfinite(g):
            continue

        if n_tot is None or n_tot <= 0:
            n_tot = max(4.0, 4.0 / vi_g)

        pub_yr = _to_float(r[mapped["pub_year"]]) if "pub_year" in mapped else None
        coll_yr = _to_float(r[mapped["data_collection_year"]]) if "data_collection_year" in mapped else None
        year_imputed = 0
        if coll_yr is None and pub_yr is not None:
            coll_yr = pub_yr - 1.0
            year_imputed = 1

        # Cluster at publication_id (matches Maier et al., 2022 get_precise() grouping)
        pid_raw = r[mapped["pub_id"]] if "pub_id" in mapped else (r[mapped["study_id"]] if "study_id" in mapped else f"bench_{idx}")
        sub_study_raw = r[mapped["study_id"]] if "study_id" in mapped else pid_raw
        eff_raw = r[mapped["effect_id"]] if "effect_id" in mapped else f"{idx}"

        country_source = ""
        iso3 = ""
        if "country_raw" in mapped and not pd.isna(r[mapped["country_raw"]]):
            iso3 = normalize_country_to_iso3(str(r[mapped["country_raw"]]))
            country_source = "raw_country"
        elif has_binary_us_loc:
            loc_str = str(r[mapped["location_code"]]).strip()
            if loc_str in ("1", "1.0"):
                iso3 = "USA"
                country_source = "codebook_us"
            else:
                iso3, country_source = non_us_lookup.get(str(pid_raw).strip(), ("", "unresolved"))

        domain = _norm_domain(r[mapped["domain"]]) if "domain" in mapped else "Other"
        itype = _norm_intervention(r[mapped["intervention_type"]]) if "intervention_type" in mapped else "Unknown"
        mech = "" if "nudge_mechanism" not in mapped or pd.isna(r[mapped["nudge_mechanism"]]) else str(r[mapped["nudge_mechanism"]]).strip()
        setting_type = (
            "" if "type_experiment" not in mapped or pd.isna(r[mapped["type_experiment"]])
            else str(r[mapped["type_experiment"]]).strip().lower()
        )
        trial_ctx = _infer_trial_context(setting_type, n_tot)
        doi = clean_doi(r[mapped["doi"]]) if "doi" in mapped and not pd.isna(r[mapped["doi"]]) else ""

        rows.append(
            {
                "study_id": f"BM_PUB_{re.sub(r'[^A-Za-z0-9_]+', '_', str(pid_raw).strip())[:40]}",
                "raw_study_id": str(sub_study_raw).strip(),
                "contrast_id": f"BM_ES_{eff_raw}",
                "effect_id": f"BM_ES_{eff_raw}_{idx}",
                "doi": doi,
                "dataset_wave": "benchmark_pre2022",
                "pub_year": int(pub_yr) if pub_yr is not None else np.nan,
                "data_collection_year": int(coll_yr) if coll_yr is not None else np.nan,
                "year_imputed": year_imputed,
                "iso3_country_code": iso3,
                "country_source": country_source,
                "domain": domain,
                "intervention_type": itype,
                "nudge_mechanism": mech,
                "setting_type": setting_type or "unspecified",
                "trial_context": trial_ctx,
                "sample_size_n": float(n_tot),
                "log_n": math.log(max(float(n_tot), 1.0)),
                "hedges_g": float(g),
                "vi_g": float(vi_g),
                "se_g": math.sqrt(float(vi_g)),
                "retraction_status": "clean",
            }
        )
    return pd.DataFrame(rows), mapped


def compute_cohens_kappa(y1: list[str], y2: list[str]) -> float | None:
    """Compute unweighted Cohen's kappa for paired categorical coding labels."""
    if len(y1) < 2 or len(y1) != len(y2):
        return None
    n = len(y1)
    cats = sorted(set(y1) | set(y2))
    po = sum(1 for a, b in zip(y1, y2) if a == b) / n
    pe = sum((y1.count(c) / n) * (y2.count(c) / n) for c in cats)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if abs(po - 1.0) < 1e-12 else 0.0
    return (po - pe) / (1.0 - pe)


def compute_extension_effect(row: pd.Series) -> tuple[float, float] | None:
    """Convert one extension coded row to (Hedges' g, vi_g) with direction alignment."""
    n_tot = _to_float(row.get("sample_size_n"))
    n_t = _to_float(row.get("n_treatment"))
    n_c = _to_float(row.get("n_control"))
    if n_t is None and n_c is None and n_tot is not None and n_tot > 4:
        n_t = n_tot / 2.0
        n_c = n_tot / 2.0

    m_t = _to_float(row.get("m_treatment"))
    sd_t = _to_float(row.get("sd_treatment"))
    m_c = _to_float(row.get("m_control"))
    sd_c = _to_float(row.get("sd_control"))
    p_t = _to_float(row.get("prop_treatment"))
    p_c = _to_float(row.get("prop_control"))
    alt_type = row.get("alt_stat_type")
    alt_val = _to_float(row.get("alt_stat_value"))

    res: tuple[float, float] | None = None
    if None not in (m_t, sd_t, m_c, sd_c, n_t, n_c):
        res = means_sds_to_hedges_g(m_t, sd_t, n_t, m_c, sd_c, n_c)  # type: ignore[arg-type]
    elif None not in (p_t, p_c, n_t, n_c):
        res = proportions_to_hedges_g(p_t, p_c, n_t, n_c)  # type: ignore[arg-type]
    elif alt_type is not None and not pd.isna(alt_type) and str(alt_type).strip().upper() != "NA" and alt_val is not None:
        res = alt_stat_to_hedges_g(str(alt_type), alt_val, n_t=n_t, n_c=n_c, n_total=n_tot)

    if res is None:
        return None
    g, vi_g = res
    direction = _to_float(row.get("direction_positive_beneficial"))
    if direction == -1:
        g = -g
    if _to_float(row.get("cluster_randomized")) == 1:
        icc = _to_float(row.get("design_effect_icc"))
        vi_g = apply_cluster_design_effect(vi_g, icc=icc)
    if vi_g <= 0 or not math.isfinite(g):
        return None
    return float(g), float(vi_g)


def _paper_cluster_id(doi: str, contrast_id: str) -> str:
    """Group multiple contrasts from the same extension paper under one cluster ID."""
    if doi and doi.upper() not in ("NA", "NO_DOI"):
        safe = re.sub(r"[^A-Za-z0-9]+", "_", doi.lower()).strip("_")[:48]
        return f"EXT_DOI_{safe}"
    base = re.sub(r"_[a-z0-9]$", "", contrast_id.lower())
    return f"EXT_PUB_{re.sub(r'[^A-Za-z0-9_]+', '_', base)[:40]}"


def load_extension_and_reliability(csv_path: Path, reliability_out: Path) -> tuple[pd.DataFrame, dict[str, int]]:
    """Validate extension CSV, calculate pass1 vs pass2_recheck reliability, and return pass1 rows."""
    stats = {
        "ext_raw_rows": 0,
        "ext_pass1_rows": 0,
        "ext_excluded_retracted": 0,
        "ext_included_effects": 0,
        "ext_pass2_pairs": 0,
    }
    if not csv_path.exists():
        pd.DataFrame([{"metric": "status", "n_pairs": 0, "value": np.nan, "note": "extension_csv_missing"}]).to_csv(
            reliability_out, index=False
        )
        return pd.DataFrame(), stats

    raw = pd.read_csv(csv_path, encoding="utf-8-sig", low_memory=False)
    missing_cols = [c for c in REQUIRED_EXTENSION_COLUMNS if c not in raw.columns]
    if missing_cols:
        raise ValueError(f"Extension CSV missing required columns: {missing_cols}")

    stats["ext_raw_rows"] = int(len(raw))
    if raw.empty:
        pd.DataFrame([{"metric": "status", "n_pairs": 0, "value": np.nan, "note": "pass1_and_pass2_pending"}]).to_csv(
            reliability_out, index=False
        )
        return pd.DataFrame(), stats

    raw["coding_pass_norm"] = raw["coding_pass"].fillna("pass1").astype(str).str.strip().str.lower()
    p1 = raw[raw["coding_pass_norm"] == "pass1"].copy()
    p2 = raw[raw["coding_pass_norm"] == "pass2_recheck"].copy()
    stats["ext_pass1_rows"] = int(len(p1))

    # Reliability audit pairing contrast study_id across pass1 and pass2_recheck
    rel_rows: list[dict[str, Any]] = []
    if not p2.empty:
        merged = p1.merge(p2, on="study_id", suffixes=("_1", "_2"))
        stats["ext_pass2_pairs"] = int(len(merged))
        for field in ("intervention_type", "trial_context", "domain"):
            pairs = merged[[f"{field}_1", f"{field}_2"]].dropna()
            kappa = compute_cohens_kappa(
                pairs[f"{field}_1"].astype(str).str.strip().tolist(),
                pairs[f"{field}_2"].astype(str).str.strip().tolist(),
            )
            agree = (
                float((pairs[f"{field}_1"].astype(str).str.strip() == pairs[f"{field}_2"].astype(str).str.strip()).mean())
                if not pairs.empty
                else np.nan
            )
            rel_rows.append(
                {
                    "metric": f"cohens_kappa_{field}",
                    "n_pairs": int(len(pairs)),
                    "value": round(kappa, 4) if kappa is not None else np.nan,
                    "note": f"percent_agreement={agree:.3f}" if not math.isnan(agree) else "",
                }
            )
        # Pearson correlation of sample_size_n
        n_pairs = merged[["sample_size_n_1", "sample_size_n_2"]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(n_pairs) >= 2 and n_pairs["sample_size_n_1"].std() > 0 and n_pairs["sample_size_n_2"].std() > 0:
            r_n = float(n_pairs["sample_size_n_1"].corr(n_pairs["sample_size_n_2"]))
            rel_rows.append({"metric": "pearson_r_sample_size_n", "n_pairs": int(len(n_pairs)), "value": round(r_n, 4), "note": ""})
        # Pearson correlation of computed Hedges' g across pass1 vs pass2_recheck
        g1_vals, g2_vals = [], []
        for _, mr in merged.iterrows():
            r1 = pd.Series({c: mr[f"{c}_1"] for c in REQUIRED_EXTENSION_COLUMNS if f"{c}_1" in mr})
            r2 = pd.Series({c: mr[f"{c}_2"] for c in REQUIRED_EXTENSION_COLUMNS if f"{c}_2" in mr})
            r1["study_id"] = mr["study_id"]
            r2["study_id"] = mr["study_id"]
            e1 = compute_extension_effect(r1)
            e2 = compute_extension_effect(r2)
            if e1 is not None and e2 is not None:
                g1_vals.append(e1[0])
                g2_vals.append(e2[0])
        if len(g1_vals) >= 2 and np.std(g1_vals) > 0 and np.std(g2_vals) > 0:
            r_g = float(np.corrcoef(g1_vals, g2_vals)[0, 1])
            rel_rows.append({"metric": "pearson_r_hedges_g", "n_pairs": int(len(g1_vals)), "value": round(r_g, 4), "note": ""})
    else:
        rel_rows.append({"metric": "status", "n_pairs": 0, "value": np.nan, "note": "pass2_recheck_pending"})

    pd.DataFrame(rel_rows).to_csv(reliability_out, index=False)

    # Harmonize pass1 rows
    out_rows: list[dict[str, Any]] = []
    for idx, r in p1.iterrows():
        status = str(r.get("retraction_status") or "clean").strip().lower()
        if status == "retracted":
            stats["ext_excluded_retracted"] += 1
            continue
        es = compute_extension_effect(r)
        n_tot = _to_float(r.get("sample_size_n"))
        if es is None or n_tot is None or n_tot <= 0:
            continue
        g, vi_g = es
        pub_yr = _to_float(r.get("pub_year"))
        coll_yr = _to_float(r.get("data_collection_year"))
        year_imputed = 0
        if coll_yr is None and pub_yr is not None:
            coll_yr = pub_yr - 1.0
            year_imputed = 1
        cid = str(r.get("study_id") or f"ext_{idx}").strip()
        doi = clean_doi(r.get("doi"))
        cluster_id = _paper_cluster_id(doi, cid)
        mech = "" if pd.isna(r.get("nudge_mechanism")) else str(r.get("nudge_mechanism")).strip()
        setting_type = "framed_field" if "framed" in mech.lower() else "natural_field"
        out_rows.append(
            {
                "study_id": cluster_id,
                "raw_study_id": cid,
                "contrast_id": cid,
                "effect_id": f"EXT_E_{cid}_{idx}",
                "doi": doi,
                "dataset_wave": "extension_2022_2026",
                "pub_year": int(pub_yr) if pub_yr is not None else np.nan,
                "data_collection_year": int(coll_yr) if coll_yr is not None else np.nan,
                "year_imputed": year_imputed,
                "iso3_country_code": normalize_country_to_iso3(r.get("iso3_country_code")),
                "country_source": "coded_full_text",
                "domain": _norm_domain(r.get("domain")),
                "intervention_type": _norm_intervention(r.get("intervention_type")),
                "nudge_mechanism": mech,
                "setting_type": setting_type,
                "trial_context": str(r.get("trial_context") or "academic_pilot").strip(),
                "sample_size_n": float(n_tot),
                "log_n": math.log(max(float(n_tot), 1.0)),
                "hedges_g": float(g),
                "vi_g": float(vi_g),
                "se_g": math.sqrt(float(vi_g)),
                "retraction_status": status,
            }
        )
    stats["ext_included_effects"] = len(out_rows)
    return pd.DataFrame(out_rows), stats


def merge_macro_panel(meta_df: pd.DataFrame, macro_df: pd.DataFrame, max_lag: int = 2) -> pd.DataFrame:
    """Merge country-year macro energy indicators with fallback lag [0, -1, -2]."""
    if meta_df.empty:
        return meta_df
    out = meta_df.copy()
    macro_cols = [c for c in macro_df.columns if c not in ("iso3_country_code", "year")] if not macro_df.empty else []
    for c in macro_cols:
        out[c] = np.nan
    out["macro_lag_years"] = np.nan
    out["post_2022_energy_crisis"] = np.where(
        pd.to_numeric(out["data_collection_year"], errors="coerce") >= 2022, 1, 0
    )

    if macro_df.empty or not macro_cols:
        return out

    macro_lookup: dict[tuple[str, int], dict[str, Any]] = {}
    for _, mr in macro_df.iterrows():
        iso3 = str(mr["iso3_country_code"]).strip().upper()
        yr = int(mr["year"])
        macro_lookup[(iso3, yr)] = {c: mr[c] for c in macro_cols}

    for i, r in out.iterrows():
        iso3 = str(r.get("iso3_country_code") or "").strip().upper()
        yr_val = _to_float(r.get("data_collection_year"))
        if len(iso3) != 3 or iso3 == "MULTI" or yr_val is None:
            continue
        yr = int(yr_val)
        matched_lag: int | None = None
        for lag in range(0, max_lag + 1):
            rec = macro_lookup.get((iso3, yr - lag))
            if rec is None:
                continue
            has_any = False
            for c in macro_cols:
                if pd.isna(out.at[i, c]) and pd.notna(rec[c]):
                    out.at[i, c] = rec[c]
                    has_any = True
            if has_any and matched_lag is None:
                matched_lag = lag
        if matched_lag is not None:
            out.at[i, "macro_lag_years"] = matched_lag
    return out


def write_descriptives(df: pd.DataFrame, out_path: Path) -> None:
    """Write audited descriptive statistics table grouped by wave, intervention_type, domain, and context."""
    rows: list[dict[str, Any]] = []
    if not df.empty:
        slices: list[tuple[str, pd.DataFrame]] = [("All Combined", df)]
        for wave in sorted(df["dataset_wave"].unique()):
            slices.append((f"Wave: {wave}", df[df["dataset_wave"] == wave]))
        for itype in ("Information", "Assistance", "Structure"):
            sub = df[df["intervention_type"] == itype]
            if not sub.empty:
                slices.append((f"Intervention: {itype}", sub))
        env = df[df["domain"] == "Environment"]
        if not env.empty:
            slices.append(("Domain: Environment", env))
        for ctx in ("academic_pilot", "large_scale_government_or_utility"):
            sub = df[df["trial_context"] == ctx]
            if not sub.empty:
                slices.append((f"Context: {ctx}", sub))
        for st in ("conventional_lab", "artefactual_field", "framed_field", "natural_field"):
            sub = df[df["setting_type"] == st]
            if not sub.empty:
                slices.append((f"Setting: {st}", sub))

        for label, sub in slices:
            rows.append(
                {
                    "group": label,
                    "n_studies": int(sub["study_id"].nunique()),
                    "n_effects": int(len(sub)),
                    "median_n": round(float(sub["sample_size_n"].median()), 1),
                    "mean_g": round(float(sub["hedges_g"].mean()), 4),
                    "sd_g": round(float(sub["hedges_g"].std()), 4) if len(sub) > 1 else 0.0,
                    "pct_with_macro": round(float(sub["macro_lag_years"].notna().mean() * 100.0), 1),
                }
            )
    pd.DataFrame(rows).to_csv(out_path, index=False)


def build_prisma_counts(
    bm_df: pd.DataFrame,
    ext_df: pd.DataFrame,
    integrated: pd.DataFrame,
    ext_stats: dict[str, int],
    candidates_path: Path,
    openalex_summary_path: Path,
) -> list[dict[str, Any]]:
    """Build transparent PRISMA 2020 flow counts combining OpenAlex, Europe PMC, and OSF benchmark."""
    oa_total = 0
    if openalex_summary_path.exists():
        oa_total = int(json.loads(openalex_summary_path.read_text(encoding="utf-8")).get("records_retrieved") or 0)

    cand_total = 0
    epmc_added = 0
    screened = 0
    excluded_total = 0
    if candidates_path.exists():
        cdf = pd.read_csv(candidates_path, low_memory=False)
        cand_total = int(len(cdf))
        if "source_db" in cdf.columns:
            epmc_added = int((cdf["source_db"].astype(str).str.lower() == "europepmc_oa").sum())
        if "screen_decision" in cdf.columns:
            dec = cdf["screen_decision"].astype("string").fillna("").str.strip().str.lower()
            screened = int((dec != "").sum())
            excluded_total = int((dec == "excluded").sum())

    rows = [
        {"stage": "OpenAlex 2022-2026 records retrieved", "count": oa_total},
        {"stage": "Europe PMC OA supplemental unique records added", "count": epmc_added},
        {"stage": "Total deduplicated 2022-2026 candidates", "count": cand_total if cand_total else oa_total},
        {"stage": "Candidates screened (title/abstract or full text)", "count": screened},
        {"stage": "Candidates excluded after screening", "count": excluded_total},
        {"stage": "Extension coded pass1 rows submitted", "count": ext_stats["ext_pass1_rows"]},
        {"stage": "Extension retracted rows excluded", "count": ext_stats["ext_excluded_retracted"]},
        {"stage": "Extension included effect sizes (k_ext)", "count": int(len(ext_df))},
        {"stage": "Extension unique publications", "count": int(ext_df["study_id"].nunique()) if not ext_df.empty else 0},
        {"stage": "Benchmark (Mertens/Maier 2022) included effects (k_bm)", "count": int(len(bm_df))},
        {"stage": "Benchmark unique publications", "count": int(bm_df["study_id"].nunique()) if not bm_df.empty else 0},
        {"stage": "Integrated total effect sizes (k)", "count": int(len(integrated))},
        {"stage": "Integrated unique publications (clusters)", "count": int(integrated["study_id"].nunique())},
        {"stage": "Effects linked to macro energy panel", "count": int(integrated["macro_lag_years"].notna().sum())},
        {
            "stage": "Effects linked to Eurostat nrg_d_hhq",
            "count": int(integrated["eurostat_fossil_share"].notna().sum()) if "eurostat_fossil_share" in integrated.columns else 0,
        },
        {
            "stage": "Effects linked to World Bank WDI fossil share",
            "count": int(integrated["wdi_fossil_share_pct"].notna().sum()) if "wdi_fossil_share_pct" in integrated.columns else 0,
        },
    ]
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare integrated meta-analysis panel dataset")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument("--benchmark-csv", type=Path, default=None)
    parser.add_argument("--extension-csv", type=Path, default=REPO_ROOT / "literature" / "extension_coded_studies.csv")
    parser.add_argument("--macro-csv", type=Path, default=REPO_ROOT / "data" / "processed" / "macro_energy_panel.csv")
    parser.add_argument("--out-csv", type=Path, default=REPO_ROOT / "data" / "processed" / "integrated_meta_panel.csv")
    parser.add_argument("--tables-dir", type=Path, default=REPO_ROOT / "audited_outputs" / "tables")
    parser.add_argument("--resolve-countries", action="store_true", help="Resolve non-US benchmark countries via title/OpenAlex")
    parser.add_argument("--country-cache", type=Path, default=DEFAULT_COUNTRY_CACHE)
    args = parser.parse_args()

    cfg = load_config(args.config)
    set_seed(int(cfg.get("project", {}).get("random_seed", 20261223)))
    args.tables_dir.mkdir(parents=True, exist_ok=True)
    args.out_csv.parent.mkdir(parents=True, exist_ok=True)

    # 1. Benchmark CSV
    bm_path = args.benchmark_csv
    if bm_path is None:
        bm_path = find_benchmark_csv(
            REPO_ROOT / "data" / "raw" / "osf_benchmark",
            str(cfg.get("benchmark_osf", {}).get("expected_primary_csv", "mhhb_nma_data_corrected.csv")),
        )
    bm_df = pd.DataFrame()
    if bm_path and bm_path.exists():
        bm_df, _ = load_benchmark_df(
            bm_path,
            resolve_countries=args.resolve_countries,
            country_cache=args.country_cache,
        )
    else:
        print("[04_prep] WARN: No OSF benchmark CSV found yet; run src/03_fetch_benchmark_and_macro.py first.", file=sys.stderr)

    # 2. Extension CSV + Intra-rater reliability
    ext_df, ext_stats = load_extension_and_reliability(args.extension_csv, args.tables_dir / "coding_reliability.csv")

    if bm_df.empty and ext_df.empty:
        print("[04_prep] ERROR: Both benchmark and extension datasets are empty.", file=sys.stderr)
        return 1

    integrated = pd.concat([df for df in (bm_df, ext_df) if not df.empty], ignore_index=True)

    # 3. Merge macro energy panel
    max_lag = int(cfg.get("macro_open_data", {}).get("fallback_year_lag", 2))
    macro_df = pd.read_csv(args.macro_csv) if args.macro_csv.exists() else pd.DataFrame()
    integrated = merge_macro_panel(integrated, macro_df, max_lag=max_lag)
    integrated.to_csv(args.out_csv, index=False)

    # 4. PRISMA flow counts
    prisma_rows = build_prisma_counts(
        bm_df=bm_df,
        ext_df=ext_df,
        integrated=integrated,
        ext_stats=ext_stats,
        candidates_path=REPO_ROOT / "literature" / "prisma_screening_candidates.csv",
        openalex_summary_path=REPO_ROOT / "literature" / "openalex_search_summary.json",
    )
    pd.DataFrame(prisma_rows).to_csv(args.tables_dir / "prisma_flow_counts.csv", index=False)

    # 5. Descriptives
    write_descriptives(integrated, args.tables_dir / "sample_descriptives.csv")

    print(
        f"[04_prep] DONE: {len(integrated)} effect sizes across {integrated['study_id'].nunique()} publications "
        f"(macro matched: {int(integrated['macro_lag_years'].notna().sum())}) -> {args.out_csv}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
