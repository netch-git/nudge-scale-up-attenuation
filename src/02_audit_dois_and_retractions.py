"""Step 02: Audit DOI existence, corrections, and retraction status via Crossref and OpenAlex.

Reads DOIs from manuscript/references.bib and (when populated) literature/extension_coded_studies.csv,
writing audited_outputs/tables/doi_retraction_audit.csv.

Usage:
    python3 src/02_audit_dois_and_retractions.py
    python3 src/02_audit_dois_and_retractions.py --fail-on-unverified
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.utils import (
    clean_doi,
    ensure_dirs,
    get_openalex_api_key,
    verify_doi_crossref,
    verify_doi_datacite,
    verify_doi_openalex,
)

DEFAULT_BIB = REPO_ROOT / "manuscript" / "references.bib"
DEFAULT_CODED = REPO_ROOT / "literature" / "extension_coded_studies.csv"
DEFAULT_OUT = REPO_ROOT / "audited_outputs" / "tables" / "doi_retraction_audit.csv"


def extract_dois_from_bib(bib_path: Path) -> list[tuple[str, str]]:
    """Return list of (source_label, normalized_doi) from a BibTeX file."""
    if not bib_path.exists():
        return []
    text = bib_path.read_text(encoding="utf-8")
    out: list[tuple[str, str]] = []
    for chunk in re.split(r"(?=@\w+\s*\{)", text):
        chunk = chunk.strip()
        if not chunk.startswith("@"):
            continue
        hm = re.match(r"@\w+\s*\{\s*([^,\s]+)\s*,", chunk)
        key = hm.group(1) if hm else "unknown"
        dm = re.search(r"\bdoi\s*=\s*\{([^}]+)\}", chunk, flags=re.IGNORECASE)
        if not dm:
            dm = re.search(r'\bdoi\s*=\s*"([^"]+)"', chunk, flags=re.IGNORECASE)
        if dm:
            norm = clean_doi(dm.group(1))
            if norm:
                out.append((f"bib:{key}", norm))
    return out


def extract_dois_from_coded_csv(csv_path: Path) -> list[tuple[str, str]]:
    """Return list of (source_label, normalized_doi) from extension_coded_studies.csv."""
    if not csv_path.exists():
        return []
    out: list[tuple[str, str]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            doi = clean_doi(row.get("doi"))
            sid = (row.get("study_id") or "row").strip()
            if doi and doi.upper() not in ("NA", "NO_DOI"):
                out.append((f"coded:{sid}", doi))
    return out


def audit_doi(source: str, doi: str, api_key: str, session: requests.Session) -> dict[str, Any]:
    """Check one DOI across Crossref, OpenAlex, and DataCite (fallback)."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rec: dict[str, Any] = {
        "source": source,
        "doi": doi,
        "crossref_found": False,
        "crossref_title": "",
        "crossref_year": "",
        "crossref_update_types": "",
        "openalex_found": False,
        "openalex_is_retracted": "",
        "retraction_flag": "unverified",
        "checked_at_utc": ts,
        "error": "",
    }
    errors: list[str] = []

    try:
        cr = verify_doi_crossref(doi, session=session)
        if cr:
            rec["crossref_found"] = True
            rec["crossref_title"] = cr.get("title", "")
            rec["crossref_year"] = cr.get("year") or ""
            rec["crossref_update_types"] = ";".join(cr.get("update_types") or [])
    except Exception as exc:
        errors.append(f"crossref:{type(exc).__name__}")

    try:
        oa = verify_doi_openalex(doi, api_key=api_key, session=session)
        if oa:
            rec["openalex_found"] = True
            rec["openalex_is_retracted"] = bool(oa.get("is_retracted", False))
    except Exception as exc:
        errors.append(f"openalex:{type(exc).__name__}")

    datacite_found = False
    if not rec["crossref_found"] and not rec["openalex_found"]:
        try:
            dc = verify_doi_datacite(doi, session=session)
            if dc:
                datacite_found = True
                rec["crossref_title"] = dc.get("title", "")
                rec["crossref_year"] = dc.get("year") or ""
                rec["crossref_update_types"] = "datacite_dataset"
        except Exception as exc:
            errors.append(f"datacite:{type(exc).__name__}")

    updates = rec["crossref_update_types"]
    if rec["openalex_is_retracted"] is True or "retraction" in updates:
        rec["retraction_flag"] = "retracted"
    elif any(tag in updates for tag in ("correction", "erratum", "corrigendum")):
        rec["retraction_flag"] = "corrected"
    elif rec["crossref_found"] or rec["openalex_found"] or datacite_found:
        rec["retraction_flag"] = "clean"
    else:
        rec["retraction_flag"] = "unverified"

    rec["error"] = " | ".join(errors)
    return rec


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit DOIs and retraction status via Crossref/OpenAlex")
    parser.add_argument("--bib", type=Path, default=DEFAULT_BIB)
    parser.add_argument("--coded", type=Path, default=DEFAULT_CODED)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--fail-on-unverified", action="store_true")
    args = parser.parse_args()

    ensure_dirs(REPO_ROOT)
    pairs = extract_dois_from_bib(args.bib) + extract_dois_from_coded_csv(args.coded)
    # Deduplicate by lowercase DOI while keeping first source label
    seen: set[str] = set()
    unique_pairs: list[tuple[str, str]] = []
    for src, doi in pairs:
        k = doi.lower()
        if k not in seen:
            seen.add(k)
            unique_pairs.append((src, doi))

    api_key = get_openalex_api_key()
    sess = requests.Session()
    results = [audit_doi(src, doi, api_key=api_key, session=sess) for src, doi in unique_pairs]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "source",
        "doi",
        "crossref_found",
        "crossref_title",
        "crossref_year",
        "crossref_update_types",
        "openalex_found",
        "openalex_is_retracted",
        "retraction_flag",
        "checked_at_utc",
        "error",
    ]
    with args.out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    counts = {
        flag: sum(1 for r in results if r["retraction_flag"] == flag)
        for flag in ("clean", "corrected", "retracted", "unverified")
    }
    print(
        f"[02_audit_dois] Audited {len(results)} unique DOIs -> {args.out.relative_to(REPO_ROOT)} | {counts}"
    )
    if args.fail_on_unverified and (counts["unverified"] > 0 or counts["retracted"] > 0):
        print(
            f"[02_audit_dois] FAIL: unverified={counts['unverified']}, retracted={counts['retracted']}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
