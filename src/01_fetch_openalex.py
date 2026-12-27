"""Step 01: Structured OpenAlex literature retrieval for the 2022-2026 RCT extension.

Uses filter= and minimal select= only (never broad top-level search=).
Reads OPENALEX_API_KEY from environment without hardcoding or logging secrets.

Usage:
    python3 src/01_fetch_openalex.py --mode pilot --dry-run
    python3 src/01_fetch_openalex.py --mode pilot
    python3 src/01_fetch_openalex.py --mode full
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.utils import (
    DEFAULT_CONFIG_PATH,
    HTTP_TIMEOUT,
    OPENALEX_WORKS_URL,
    clean_doi,
    ensure_dirs,
    get_openalex_api_key,
    get_polite_user_agent,
    load_config,
    set_seed,
)


def build_openalex_filter(config: dict[str, Any]) -> str:
    """Build structured OpenAlex filter string from YAML config."""
    lit = config["literature_search"]
    yr_min = int(lit.get("extension_year_min", 2022))
    yr_max = int(lit.get("publication_year_max", 2026))
    parts = [
        f"publication_year:{yr_min}-{yr_max}",
        "type:article|preprint",
        "is_retracted:false",
    ]
    clause = str(lit.get("openalex_filter_clause", "")).strip()
    if clause:
        parts.append(f"title_and_abstract.search:{clause}")
    return ",".join(parts)


def build_request_params(config: dict[str, Any], mode: str, cursor: str = "*", per_page: int | None = None) -> dict[str, Any]:
    """Construct OpenAlex API query parameters using filter= and select= only."""
    lit = config["literature_search"]
    select_fields = str(
        lit.get(
            "openalex_select_fields",
            "id,doi,title,publication_year,authorships,primary_location,cited_by_count,open_access,type,is_retracted",
        )
    )
    max_records = int(config["execution_limits"][mode]["openalex_max_records"])
    page_size = min(200, max_records) if per_page is None else per_page
    return {
        "filter": build_openalex_filter(config),
        "select": select_fields,
        "per-page": page_size,
        "cursor": cursor,
    }


def fetch_openalex_works(
    config: dict[str, Any],
    mode: str,
    api_key: str | None = None,
    session: requests.Session | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Fetch OpenAlex works via cursor pagination."""
    sess = session or requests.Session()
    max_records = int(config["execution_limits"][mode]["openalex_max_records"])
    filter_str = build_openalex_filter(config)
    select_fields = str(config["literature_search"]["openalex_select_fields"])

    headers: dict[str, str] = {"User-Agent": get_polite_user_agent()}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    raw_items: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    cursor = "*"
    total_available: int | None = None
    pages_fetched = 0
    last_status: int | None = None

    while len(rows) < max_records and cursor:
        remaining = max_records - len(rows)
        per_page = min(200, remaining)
        params = build_request_params(config, mode=mode, cursor=cursor, per_page=per_page)
        resp = sess.get(OPENALEX_WORKS_URL, params=params, headers=headers, timeout=HTTP_TIMEOUT)
        last_status = resp.status_code
        if resp.status_code != 200:
            raise RuntimeError(f"OpenAlex API HTTP {resp.status_code}: {resp.text[:300]}")
        payload = resp.json()
        meta = payload.get("meta") or {}
        if total_available is None:
            total_available = meta.get("count")
        results = payload.get("results") or []
        if not results:
            break
        for w in results:
            oid = str(w.get("id") or "")
            doi = clean_doi(w.get("doi"))
            dedup_key = doi.lower() if doi else oid
            if not dedup_key or dedup_key in seen_ids:
                continue
            seen_ids.add(dedup_key)
            raw_items.append(w)

            loc = w.get("primary_location") or {}
            src = loc.get("source") or {}
            oa = w.get("open_access") or {}
            ids = w.get("ids") or {}
            pmcid_raw = str(ids.get("pmcid") or "")
            pmcid = ""
            if pmcid_raw:
                pmcid_digits = "".join(ch for ch in pmcid_raw.split("/")[-1] if ch.isdigit())
                if pmcid_digits:
                    pmcid = f"PMC{pmcid_digits}"
            pmid_raw = str(ids.get("pmid") or "")
            pmid = pmid_raw.split("/")[-1] if pmid_raw else ""
            authors = [
                a.get("author", {}).get("display_name", "")
                for a in (w.get("authorships") or [])
                if (a.get("author") or {}).get("display_name")
            ]
            rows.append(
                {
                    "openalex_id": oid,
                    "doi": doi,
                    "pmcid": pmcid,
                    "pmid": pmid,
                    "source_db": "openalex",
                    "title": (w.get("title") or "").strip(),
                    "publication_year": w.get("publication_year"),
                    "type": w.get("type", ""),
                    "authors": "; ".join(authors[:10]),
                    "first_author": authors[0] if authors else "",
                    "venue": (src.get("display_name") or "").strip(),
                    "cited_by_count": int(w.get("cited_by_count") or 0),
                    "is_oa": bool(oa.get("is_oa", False)),
                    "oa_url": oa.get("oa_url") or "",
                    "is_retracted": bool(w.get("is_retracted", False)),
                    "screen_decision": "",
                    "exclusion_reason": "",
                }
            )
        pages_fetched += 1
        cursor = meta.get("next_cursor")
        if len(results) < per_page:
            break

    summary = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": mode,
        "http_status": last_status,
        "endpoint": OPENALEX_WORKS_URL,
        "filter": filter_str,
        "select": select_fields,
        "total_available_openalex": total_available,
        "records_retrieved": len(rows),
        "pages_fetched": pages_fetched,
        "api_key_configured": bool(api_key),
    }
    return raw_items, rows, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch 2022-2026 field RCT candidates from OpenAlex")
    parser.add_argument("--mode", choices=["pilot", "full"], default="pilot")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument("--dry-run", action="store_true", help="Print structured query URL and exit")
    args = parser.parse_args()

    cfg = load_config(args.config)
    set_seed(int(cfg.get("project", {}).get("random_seed", 20261223)))
    ensure_dirs(REPO_ROOT)

    params = build_request_params(cfg, mode=args.mode)
    if args.dry_run:
        url = f"{OPENALEX_WORKS_URL}?{urlencode(params)}"
        print(f"[01_fetch_openalex] DRY-RUN ({args.mode}):")
        print(f"  filter = {params['filter']}")
        print(f"  select = {params['select']}")
        print(f"  per-page = {params['per-page']}")
        print(f"  url = {url}")
        return 0

    api_key = get_openalex_api_key()
    raw_items, rows, summary = fetch_openalex_works(cfg, mode=args.mode, api_key=api_key or None)

    raw_path = REPO_ROOT / "data" / "raw" / f"openalex_works_{args.mode}.jsonl"
    with raw_path.open("w", encoding="utf-8") as f:
        for item in raw_items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    candidates_path = REPO_ROOT / "literature" / "prisma_screening_candidates.csv"
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(["publication_year", "cited_by_count"], ascending=[False, False])
    df.to_csv(candidates_path, index=False)

    summary_path = REPO_ROOT / "literature" / "openalex_search_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"[01_fetch_openalex] DONE ({args.mode}): retrieved {summary['records_retrieved']} / "
        f"{summary['total_available_openalex']} works -> {candidates_path.relative_to(REPO_ROOT)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
