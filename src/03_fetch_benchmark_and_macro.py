"""Step 03: Fetch OSF benchmark datasets, Eurostat nrg_d_hhq, and World Bank WDI v2.

Outputs:
    data/raw/osf_benchmark/*                  (gitignored raw OSF files)
    data/processed/macro_energy_panel.csv     (gitignored merged country-year panel)
    audited_outputs/tables/macro_panel_coverage.csv

Usage:
    python3 src/03_fetch_benchmark_and_macro.py --dry-run
    python3 src/03_fetch_benchmark_and_macro.py
    python3 src/03_fetch_benchmark_and_macro.py --local-benchmark-csv path/to/mhhb_nma_data_corrected.csv
"""

from __future__ import annotations

import argparse
import itertools
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.utils import (
    DEFAULT_CONFIG_PATH,
    EUROSTAT_AGGREGATE_CODES,
    get_polite_user_agent,
    ensure_dirs,
    load_config,
    normalize_country_to_iso3,
    set_seed,
)

OSF_API_BASE = "https://api.osf.io/v2"


def _walk_osf_files(url: str, session: requests.Session, max_depth: int = 0, depth: int = 0) -> list[dict[str, str]]:
    """Enumerate OSF storage files matching CSV/TSV/R/XLSX/RTF extensions up to max_depth."""
    if depth > max_depth:
        return []
    found: list[dict[str, str]] = []
    next_url: str | None = url
    headers = {"User-Agent": get_polite_user_agent()}
    while next_url:
        resp = session.get(next_url, headers=headers, timeout=40)
        resp.raise_for_status()
        payload = resp.json()
        for item in payload.get("data") or []:
            attr = item.get("attributes") or {}
            links = item.get("links") or {}
            kind = attr.get("kind")
            name = str(attr.get("name") or "")
            if kind == "folder" and links.get("move") and depth < max_depth:
                sub_url = links["move"]
                found.extend(_walk_osf_files(sub_url, session, max_depth=max_depth, depth=depth + 1))
            elif kind == "file" and name.lower().endswith((".csv", ".tsv", ".r", ".xlsx", ".rtf")):
                dl = links.get("download")
                if dl:
                    found.append({"name": name, "download_url": dl})
        next_url = (payload.get("links") or {}).get("next")
    return found


def fetch_osf_benchmarks(cfg: dict[str, Any], out_dir: Path, session: requests.Session) -> list[Path]:
    """Download benchmark data files from OSF file or node GUIDs defined in config."""
    out_dir.mkdir(parents=True, exist_ok=True)
    guids = cfg.get("benchmark_osf", {}).get("osf_api_nodes", ["ubt9a", "svz6e"])
    downloaded: list[Path] = []
    headers = {"User-Agent": get_polite_user_agent()}

    for guid in guids:
        guid_url = f"{OSF_API_BASE}/guids/{guid}/"
        try:
            g_resp = session.get(guid_url, headers=headers, timeout=40, allow_redirects=True)
            g_resp.raise_for_status()
            g_data = g_resp.json().get("data") or {}
            g_type = g_data.get("type", "")
            files: list[dict[str, str]] = []
            if g_type == "files":
                fname = str((g_data.get("attributes") or {}).get("name") or f"{guid}.csv")
                dl = (g_data.get("links") or {}).get("download")
                if dl:
                    files.append({"name": fname, "download_url": dl})
                print(f"[03_macro] OSF GUID {guid} resolved to file: {fname}")
            else:
                node_id = str(g_data.get("id") or guid)
                node_url = f"{OSF_API_BASE}/nodes/{node_id}/files/osfstorage/"
                files = _walk_osf_files(node_url, session=session, max_depth=0)
                print(f"[03_macro] OSF node {node_id}: discovered {len(files)} top-level file(s).")

            for fmeta in files:
                fname = Path(fmeta["name"]).name
                target = out_dir / fname
                if target.exists() and target.stat().st_size > 0:
                    downloaded.append(target)
                    continue
                r = session.get(fmeta["download_url"], headers=headers, timeout=60, allow_redirects=True)
                r.raise_for_status()
                target.write_bytes(r.content)
                downloaded.append(target)
                print(f"  saved {target.name} ({len(r.content):,} bytes)")
        except Exception as exc:
            print(f"[03_macro] WARN: Could not fully fetch OSF GUID {guid}: {exc}", file=sys.stderr)
    return downloaded


def parse_jsonstat_to_df(payload: dict[str, Any]) -> pd.DataFrame:
    """Decode Eurostat JSON-stat 2.0 response into a tidy DataFrame."""
    dim_ids: list[str] = list(payload.get("id") or [])
    sizes: list[int] = list(payload.get("size") or [])
    dimensions: dict[str, Any] = payload.get("dimension") or {}
    values = payload.get("value") or {}

    ordered_keys: list[list[str]] = []
    for d in dim_ids:
        idx_map = ((dimensions.get(d) or {}).get("category") or {}).get("index") or {}
        if isinstance(idx_map, dict):
            keys = [k for k, _ in sorted(idx_map.items(), key=lambda kv: kv[1])]
        else:
            keys = list(idx_map)
        ordered_keys.append(keys)

    if not values or not dim_ids:
        return pd.DataFrame()

    # Compute row-major strides for flat index decoding
    strides = [1] * len(sizes)
    for i in range(len(sizes) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]

    rows: list[dict[str, Any]] = []
    items = values.items() if isinstance(values, dict) else enumerate(values)
    for raw_idx, val in items:
        if val is None:
            continue
        rem = int(raw_idx)
        row: dict[str, Any] = {"value": float(val)}
        for i, dim in enumerate(dim_ids):
            pos = rem // strides[i]
            rem %= strides[i]
            row[dim] = ordered_keys[i][pos]
        rows.append(row)
    return pd.DataFrame(rows)


def fetch_eurostat_nrg_d_hhq(cfg: dict[str, Any], session: requests.Session) -> pd.DataFrame:
    """Query Eurostat nrg_d_hhq slices and construct household energy share features."""
    ecfg = cfg["macro_open_data"]["sources"]["eurostat_nrg_d_hhq"]
    endpoint = ecfg["api_endpoint"]
    unit = ecfg.get("unit", "TJ")
    since_year = int(ecfg.get("since_time_period", 2008))
    nrg_bal_codes = list(ecfg.get("nrg_bal_codes", ["FC_OTH_HH_E", "FC_OTH_HH_E_SH", "FC_OTH_HH_E_WH", "FC_OTH_HH_E_LE"]))
    siec_codes = list(ecfg.get("siec_codes", ["TOTAL", "SFF_P1000_S2000", "G3000", "O4000", "RA000", "E7000", "H8000"]))
    headers = {"User-Agent": get_polite_user_agent()}

    frames: list[pd.DataFrame] = []
    # Slice 1: End-use breakdown for TOTAL fuel
    for bal in nrg_bal_codes:
        params = [("unit", unit), ("sinceTimePeriod", str(since_year)), ("nrg_bal", bal), ("siec", "TOTAL")]
        resp = session.get(endpoint, params=params, headers=headers, timeout=60)
        resp.raise_for_status()
        df_s = parse_jsonstat_to_df(resp.json())
        if not df_s.empty:
            frames.append(df_s)

    # Slice 2: Fuel breakdown for overall household consumption FC_OTH_HH_E
    for siec in siec_codes:
        if siec == "TOTAL":
            continue
        params = [("unit", unit), ("sinceTimePeriod", str(since_year)), ("nrg_bal", "FC_OTH_HH_E"), ("siec", siec)]
        resp = session.get(endpoint, params=params, headers=headers, timeout=60)
        resp.raise_for_status()
        df_s = parse_jsonstat_to_df(resp.json())
        if not df_s.empty:
            frames.append(df_s)

    if not frames:
        return pd.DataFrame(columns=["iso3_country_code", "year"])

    raw = pd.concat(frames, ignore_index=True)
    raw = raw[~raw["geo"].isin(EUROSTAT_AGGREGATE_CODES)].copy()
    raw["iso3_country_code"] = raw["geo"].apply(normalize_country_to_iso3)
    raw = raw[raw["iso3_country_code"].str.len() == 3].copy()
    raw["year"] = pd.to_numeric(raw["time"], errors="coerce").astype("Int64")
    raw = raw.dropna(subset=["year"])
    raw["year"] = raw["year"].astype(int)

    # Pivot end-uses (TOTAL)
    eu = raw[raw["siec"] == "TOTAL"].pivot_table(
        index=["iso3_country_code", "year"], columns="nrg_bal", values="value", aggfunc="first"
    )
    # Pivot fuels (FC_OTH_HH_E)
    fl = raw[raw["nrg_bal"] == "FC_OTH_HH_E"].pivot_table(
        index=["iso3_country_code", "year"], columns="siec", values="value", aggfunc="first"
    )

    out = pd.DataFrame(index=eu.index.union(fl.index)).reset_index()
    out = out.merge(eu.reset_index(), on=["iso3_country_code", "year"], how="left")
    out = out.merge(fl.reset_index(), on=["iso3_country_code", "year"], how="left", suffixes=("", "_fuel"))

    tot = pd.to_numeric(out.get("FC_OTH_HH_E"), errors="coerce").replace(0, np.nan)
    panel = pd.DataFrame(
        {
            "iso3_country_code": out["iso3_country_code"],
            "year": out["year"],
            "eurostat_hh_total_tj": tot,
            "eurostat_space_heating_share": pd.to_numeric(out.get("FC_OTH_HH_E_SH"), errors="coerce") / tot,
            "eurostat_water_heating_share": pd.to_numeric(out.get("FC_OTH_HH_E_WH"), errors="coerce") / tot,
            "eurostat_appliances_lighting_share": pd.to_numeric(out.get("FC_OTH_HH_E_LE"), errors="coerce") / tot,
            "eurostat_fossil_share": (
                pd.to_numeric(out.get("SFF_P1000_S2000"), errors="coerce").fillna(0)
                + pd.to_numeric(out.get("G3000"), errors="coerce").fillna(0)
                + pd.to_numeric(out.get("O4000"), errors="coerce").fillna(0)
            )
            / tot,
            "eurostat_elec_share": pd.to_numeric(out.get("E7000"), errors="coerce") / tot,
            "eurostat_renewable_share": pd.to_numeric(out.get("RA000"), errors="coerce") / tot,
        }
    )
    # Remove spurious 0 fossil share when all component fuels were missing
    all_fossil_na = (
        out.get("SFF_P1000_S2000", pd.Series(np.nan, index=out.index)).isna()
        & out.get("G3000", pd.Series(np.nan, index=out.index)).isna()
        & out.get("O4000", pd.Series(np.nan, index=out.index)).isna()
    )
    panel.loc[all_fossil_na, "eurostat_fossil_share"] = np.nan
    return panel.sort_values(["iso3_country_code", "year"]).reset_index(drop=True)


def fetch_world_bank_wdi(cfg: dict[str, Any], session: requests.Session) -> pd.DataFrame:
    """Query World Bank WDI v2 API for configured energy and GDP indicators."""
    mcfg = cfg["macro_open_data"]
    wcfg = mcfg["sources"]["world_bank_wdi"]
    base = wcfg["api_base_url"].rstrip("/")
    yr_min = int(mcfg.get("year_min", 2008))
    yr_max = int(mcfg.get("year_max", 2025))
    indicators: dict[str, str] = dict(wcfg["indicators"])
    headers = {"User-Agent": get_polite_user_agent()}

    merged: pd.DataFrame | None = None
    for col_name, code in indicators.items():
        url = f"{base}/country/all/indicator/{code}"
        params = {"date": f"{yr_min}:{yr_max}", "format": "json", "per_page": "20000"}
        resp = session.get(url, params=params, headers=headers, timeout=60)
        resp.raise_for_status()
        payload = resp.json()
        if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
            print(f"[03_macro] WARN: No WDI rows returned for {code}", file=sys.stderr)
            continue
        rows = []
        for entry in payload[1]:
            iso3 = str(entry.get("countryiso3code") or "").strip().upper()
            yr = entry.get("date")
            val = entry.get("value")
            if len(iso3) == 3 and iso3.isalpha() and yr is not None and val is not None:
                rows.append({"iso3_country_code": iso3, "year": int(yr), col_name: float(val)})
        df_ind = pd.DataFrame(rows)
        if df_ind.empty:
            continue
        merged = df_ind if merged is None else merged.merge(df_ind, on=["iso3_country_code", "year"], how="outer")
        print(f"  WDI {code} ({col_name}): {len(df_ind):,} rows, {df_ind['iso3_country_code'].nunique()} countries")

    if merged is None:
        return pd.DataFrame(columns=["iso3_country_code", "year"])

    if "wdi_gdp_ppp_pc" in merged.columns:
        merged["wdi_gdp_ppp_pc_log"] = np.where(
            merged["wdi_gdp_ppp_pc"] > 0, np.log(merged["wdi_gdp_ppp_pc"]), np.nan
        )
    if "wdi_elec_kwh_pc" in merged.columns:
        merged["wdi_elec_kwh_pc_log"] = np.where(
            merged["wdi_elec_kwh_pc"] > 0, np.log(merged["wdi_elec_kwh_pc"]), np.nan
        )
    return merged.sort_values(["iso3_country_code", "year"]).reset_index(drop=True)


def write_coverage_table(panel: pd.DataFrame, out_path: Path) -> None:
    """Write audited coverage metadata CSV for macro energy panel."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows: list[dict[str, Any]] = []
    if panel.empty:
        rows.append(
            {
                "indicator": "panel_empty",
                "n_rows": 0,
                "n_non_missing": 0,
                "coverage_pct": 0.0,
                "n_countries": 0,
                "year_min": "",
                "year_max": "",
                "retrieved_at_utc": ts,
            }
        )
    else:
        for col in panel.columns:
            if col in ("iso3_country_code", "year"):
                continue
            valid = panel[col].notna()
            sub = panel.loc[valid]
            rows.append(
                {
                    "indicator": col,
                    "n_rows": int(len(panel)),
                    "n_non_missing": int(valid.sum()),
                    "coverage_pct": round(float(valid.mean() * 100.0), 2),
                    "n_countries": int(sub["iso3_country_code"].nunique()) if not sub.empty else 0,
                    "year_min": int(sub["year"].min()) if not sub.empty else "",
                    "year_max": int(sub["year"].max()) if not sub.empty else "",
                    "retrieved_at_utc": ts,
                }
            )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out_path, index=False)


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch OSF benchmark, Eurostat nrg_d_hhq, and World Bank WDI v2")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument("--skip-osf", action="store_true")
    parser.add_argument("--skip-eurostat", action="store_true")
    parser.add_argument("--skip-wdi", action="store_true")
    parser.add_argument("--local-benchmark-csv", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    cfg = load_config(args.config)
    set_seed(int(cfg.get("project", {}).get("random_seed", 20261223)))
    ensure_dirs(REPO_ROOT)

    if args.dry_run:
        print("[03_macro] DRY-RUN configuration check:")
        print(f"  OSF nodes: {cfg['benchmark_osf']['osf_api_nodes']}")
        print(f"  Eurostat API: {cfg['macro_open_data']['sources']['eurostat_nrg_d_hhq']['api_endpoint']}")
        print(f"  WDI indicators: {list(cfg['macro_open_data']['sources']['world_bank_wdi']['indicators'].values())}")
        return 0

    sess = requests.Session()
    osf_dir = REPO_ROOT / "data" / "raw" / "osf_benchmark"
    if args.local_benchmark_csv:
        if not args.local_benchmark_csv.exists():
            print(f"ERROR: local benchmark CSV not found: {args.local_benchmark_csv}", file=sys.stderr)
            return 1
        dest = osf_dir / args.local_benchmark_csv.name
        shutil.copy2(args.local_benchmark_csv, dest)
        print(f"[03_macro] Copied local benchmark CSV -> {dest}")
    elif not args.skip_osf:
        fetch_osf_benchmarks(cfg, out_dir=osf_dir, session=sess)

    df_eu = pd.DataFrame(columns=["iso3_country_code", "year"])
    if not args.skip_eurostat:
        print("[03_macro] Fetching Eurostat nrg_d_hhq ...")
        df_eu = fetch_eurostat_nrg_d_hhq(cfg, session=sess)
        print(f"  Eurostat panel: {len(df_eu):,} country-year rows, {df_eu['iso3_country_code'].nunique()} countries")

    df_wdi = pd.DataFrame(columns=["iso3_country_code", "year"])
    if not args.skip_wdi:
        print("[03_macro] Fetching World Bank WDI v2 ...")
        df_wdi = fetch_world_bank_wdi(cfg, session=sess)
        print(f"  WDI panel: {len(df_wdi):,} country-year rows, {df_wdi['iso3_country_code'].nunique()} countries")

    panel = df_eu.merge(df_wdi, on=["iso3_country_code", "year"], how="outer")
    panel = panel.sort_values(["iso3_country_code", "year"]).reset_index(drop=True)
    panel_path = REPO_ROOT / "data" / "processed" / "macro_energy_panel.csv"
    panel.to_csv(panel_path, index=False)

    cov_path = REPO_ROOT / "audited_outputs" / "tables" / "macro_panel_coverage.csv"
    write_coverage_table(panel, cov_path)
    print(f"[03_macro] DONE: saved {panel_path.relative_to(REPO_ROOT)} and {cov_path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
