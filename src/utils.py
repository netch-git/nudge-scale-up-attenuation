"""Shared utilities for the nudge-scale-up-attenuation reproducible pipeline.

Provides deterministic seeding, YAML configuration loading, OpenAlex/Crossref DOI
verification, ISO-3 country normalization, and exact effect-size conversion helpers
to Hedges' g and its sampling variance.
"""

from __future__ import annotations

import math
import os
import random
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

import numpy as np
import requests
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "config" / "search_config.yaml"
OPENALEX_WORKS_URL = "https://api.openalex.org/works"
CROSSREF_WORKS_URL = "https://api.crossref.org/works"
HTTP_TIMEOUT = 25

# Complete ISO-2 / Eurostat geo exceptions -> ISO 3166-1 alpha-3 mapping
ISO2_TO_ISO3: dict[str, str] = {
    "AT": "AUT", "BE": "BEL", "BG": "BGR", "HR": "HRV", "CY": "CYP",
    "CZ": "CZE", "DK": "DNK", "EE": "EST", "FI": "FIN", "FR": "FRA",
    "DE": "DEU", "EL": "GRC", "GR": "GRC", "HU": "HUN", "IE": "IRL",
    "IT": "ITA", "LV": "LVA", "LT": "LTU", "LU": "LUX", "MT": "MLT",
    "NL": "NLD", "PL": "POL", "PT": "PRT", "RO": "ROU", "SK": "SVK",
    "SI": "SVN", "ES": "ESP", "SE": "SWE", "UK": "GBR", "GB": "GBR",
    "NO": "NOR", "IS": "ISL", "CH": "CHE", "LI": "LIE", "TR": "TUR",
    "RS": "SRB", "ME": "MNE", "MK": "MKD", "AL": "ALB", "BA": "BIH",
    "XK": "XKX", "MD": "MDA", "UA": "UKR", "GE": "GEO", "AM": "ARM",
    "AZ": "AZE", "US": "USA", "CA": "CAN", "MX": "MEX", "BR": "BRA",
    "AR": "ARG", "CL": "CHL", "CO": "COL", "PE": "PER", "UY": "URY",
    "AU": "AUS", "NZ": "NZL", "JP": "JPN", "KR": "KOR", "CN": "CHN",
    "TW": "TWN", "HK": "HKG", "SG": "SGP", "IN": "IND", "ID": "IDN",
    "MY": "MYS", "TH": "THA", "VN": "VNM", "PH": "PHL", "PK": "PAK",
    "BD": "BGD", "IL": "ISR", "AE": "ARE", "SA": "SAU", "ZA": "ZAF",
    "KE": "KEN", "NG": "NGA", "EG": "EGY", "MA": "MAR", "GH": "GHA",
    "ET": "ETH", "TZ": "TZA", "UG": "UGA", "RU": "RUS", "BY": "BLR",
    "KZ": "KAZ", "CR": "CRI", "EC": "ECU", "BO": "BOL", "PY": "PRY",
}

COUNTRY_NAME_TO_ISO3: dict[str, str] = {
    "united states": "USA", "usa": "USA", "u.s.": "USA", "u.s.a.": "USA",
    "united states of america": "USA", "us": "USA",
    "united kingdom": "GBR", "uk": "GBR", "great britain": "GBR", "england": "GBR",
    "scotland": "GBR", "wales": "GBR", "northern ireland": "GBR", "britain": "GBR",
    "germany": "DEU", "deutschland": "DEU",
    "france": "FRA",
    "netherlands": "NLD", "the netherlands": "NLD", "holland": "NLD",
    "switzerland": "CHE",
    "sweden": "SWE",
    "norway": "NOR",
    "denmark": "DNK",
    "finland": "FIN",
    "iceland": "ISL",
    "ireland": "IRL",
    "belgium": "BEL",
    "austria": "AUT",
    "luxembourg": "LUX",
    "italy": "ITA",
    "spain": "ESP",
    "portugal": "PRT",
    "greece": "GRC",
    "poland": "POL",
    "czech republic": "CZE", "czechia": "CZE",
    "slovakia": "SVK", "slovak republic": "SVK",
    "hungary": "HUN",
    "romania": "ROU",
    "bulgaria": "BGR",
    "croatia": "HRV",
    "slovenia": "SVN",
    "estonia": "EST",
    "latvia": "LVA",
    "lithuania": "LTU",
    "cyprus": "CYP",
    "malta": "MLT",
    "turkey": "TUR", "turkiye": "TUR", "türkiye": "TUR",
    "serbia": "SRB",
    "ukraine": "UKR",
    "russia": "RUS", "russian federation": "RUS",
    "canada": "CAN",
    "mexico": "MEX",
    "brazil": "BRA",
    "argentina": "ARG",
    "chile": "CHL",
    "colombia": "COL",
    "peru": "PER",
    "costa rica": "CRI",
    "australia": "AUS",
    "new zealand": "NZL",
    "japan": "JPN",
    "south korea": "KOR", "korea": "KOR", "republic of korea": "KOR",
    "china": "CHN", "people's republic of china": "CHN",
    "taiwan": "TWN",
    "hong kong": "HKG",
    "singapore": "SGP",
    "india": "IND",
    "indonesia": "IDN",
    "malaysia": "MYS",
    "thailand": "THA",
    "vietnam": "VNM", "viet nam": "VNM",
    "philippines": "PHL",
    "pakistan": "PAK",
    "bangladesh": "BGD",
    "israel": "ISR",
    "united arab emirates": "ARE",
    "saudi arabia": "SAU",
    "south africa": "ZAF",
    "kenya": "KEN",
    "nigeria": "NGA",
    "egypt": "EGY",
    "morocco": "MAR",
    "ghana": "GHA",
    "ethiopia": "ETH",
    "tanzania": "TZA",
    "uganda": "UGA",
    "multi": "MULTI", "multiple": "MULTI", "international": "MULTI", "global": "MULTI",
    "europe": "MULTI", "online": "MULTI",
}

EUROSTAT_AGGREGATE_CODES = {
    "EU27_2020", "EU28", "EA19", "EA20", "EA", "EU", "EFTA",
}


def set_seed(seed: int = 20261223) -> None:
    """Fix Python and NumPy RNG seeds for deterministic execution."""
    random.seed(seed)
    np.random.seed(seed)


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Load YAML pipeline configuration."""
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def ensure_dirs(repo_root: Path = REPO_ROOT) -> None:
    """Ensure all standard pipeline directories exist."""
    for rel in (
        "data/raw",
        "data/raw/osf_benchmark",
        "data/processed",
        "literature",
        "audited_outputs/tables",
        "audited_outputs/figures",
    ):
        (repo_root / rel).mkdir(parents=True, exist_ok=True)


def get_openalex_api_key() -> str:
    """Return OPENALEX_API_KEY from environment without logging or hardcoding."""
    return os.environ.get("OPENALEX_API_KEY", "").strip()


def get_polite_user_agent(label: str = "nudge-scale-up-attenuation/1.0") -> str:
    """Build polite User-Agent header optionally including CROSSREF_MAILTO."""
    mailto = os.environ.get("CROSSREF_MAILTO", "").strip()
    if mailto:
        return f"{label} (mailto:{mailto})"
    return label


def clean_doi(raw: str | None) -> str:
    """Normalize a DOI string by removing URL prefixes and whitespace."""
    if not raw:
        return ""
    doi = str(raw).strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "doi:", "DOI:"):
        if doi.lower().startswith(prefix.lower()):
            doi = doi[len(prefix) :].strip()
    return doi


def normalize_country_to_iso3(raw: str | None) -> str:
    """Map country name, ISO-2 code, Eurostat geo code, or ISO-3 code to ISO-3."""
    if raw is None:
        return ""
    s = str(raw).strip()
    if not s or s.lower() in ("na", "nan", "none", "null", "unknown", "n/a", "nr"):
        return ""
    up = s.upper()
    if up in EUROSTAT_AGGREGATE_CODES:
        return ""
    if up == "MULTI":
        return "MULTI"
    if len(up) == 2 and up in ISO2_TO_ISO3:
        return ISO2_TO_ISO3[up]
    if len(up) == 3 and up.isalpha():
        return up
    low = re.sub(r"\s+", " ", s.lower()).strip()
    if low in COUNTRY_NAME_TO_ISO3:
        return COUNTRY_NAME_TO_ISO3[low]
    # Handle comma/semicolon-separated multiple countries
    if any(sep in s for sep in (";", "/", "&", " and ")):
        tokens = [t.strip() for t in re.split(r"[;/&]|\band\b", s) if t.strip()]
        mapped = {normalize_country_to_iso3(t) for t in tokens}
        mapped.discard("")
        if len(mapped) == 1:
            return next(iter(mapped))
        if len(mapped) > 1:
            return "MULTI"
    # Substring fallback for unambiguous country names
    for name, iso3 in COUNTRY_NAME_TO_ISO3.items():
        if len(name) >= 5 and name in low:
            return iso3
    return ""


def verify_doi_crossref(doi: str, session: requests.Session | None = None, timeout: int = HTTP_TIMEOUT) -> dict[str, Any] | None:
    """Verify a DOI against Crossref API and inspect update-to retraction/correction flags."""
    norm = clean_doi(doi)
    if not norm:
        return None
    sess = session or requests.Session()
    url = f"{CROSSREF_WORKS_URL}/{quote(norm, safe='')}"
    headers = {"User-Agent": get_polite_user_agent()}
    resp = sess.get(url, headers=headers, timeout=timeout)
    if resp.status_code != 200:
        return None
    msg = resp.json().get("message", {})
    titles = msg.get("title") or []
    updates = msg.get("update-to") or []
    update_types = sorted({str(u.get("type", "")).lower() for u in updates if u.get("type")})
    date_parts = (
        (msg.get("published-print") or {}).get("date-parts")
        or (msg.get("published-online") or {}).get("date-parts")
        or (msg.get("issued") or {}).get("date-parts")
        or [[]]
    )
    year = date_parts[0][0] if date_parts and date_parts[0] else None
    return {
        "source": "crossref",
        "doi": norm,
        "title": titles[0] if titles else "",
        "year": year,
        "update_types": update_types,
    }


def verify_doi_openalex(
    doi: str,
    api_key: str | None = None,
    session: requests.Session | None = None,
    timeout: int = HTTP_TIMEOUT,
) -> dict[str, Any] | None:
    """Verify a DOI against OpenAlex API with minimal select= fields."""
    norm = clean_doi(doi)
    if not norm:
        return None
    sess = session or requests.Session()
    key = api_key if api_key is not None else get_openalex_api_key()
    url = f"{OPENALEX_WORKS_URL}/https://doi.org/{quote(norm, safe='')}"
    params: dict[str, str] = {"select": "id,doi,title,publication_year,is_retracted"}
    headers = {"User-Agent": get_polite_user_agent()}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    resp = sess.get(url, params=params, headers=headers, timeout=timeout)
    if resp.status_code != 200:
        return None
    data = resp.json()
    return {
        "source": "openalex",
        "doi": norm,
        "title": data.get("title", ""),
        "year": data.get("publication_year"),
        "is_retracted": bool(data.get("is_retracted", False)),
    }


def verify_doi_datacite(
    doi: str,
    session: requests.Session | None = None,
    timeout: int = HTTP_TIMEOUT,
) -> dict[str, Any] | None:
    """Verify dataset DOIs (e.g., Eurostat 10.2908/nrg_d_hhq) via DataCite API."""
    norm = clean_doi(doi)
    if not norm:
        return None
    sess = session or requests.Session()
    url = f"https://api.datacite.org/dois/{quote(norm, safe='')}"
    resp = sess.get(url, headers={"User-Agent": get_polite_user_agent()}, timeout=timeout)
    if resp.status_code != 200:
        return None
    attr = ((resp.json().get("data") or {}).get("attributes")) or {}
    titles = attr.get("titles") or []
    title_en = ""
    for t in titles:
        if str(t.get("lang") or "").upper() == "EN":
            title_en = str(t.get("title") or "")
            break
    if not title_en and titles:
        title_en = str(titles[0].get("title") or "")
    return {
        "source": "datacite",
        "doi": norm,
        "title": title_en,
        "year": attr.get("publicationYear"),
    }


def hedges_j(df: float) -> float:
    """Exact-approximation small-sample correction factor J(df) for Hedges' g."""
    if df is None or not math.isfinite(df) or df <= 2.0:
        return 1.0
    return 1.0 - 3.0 / (4.0 * df - 1.0)


def cohens_d_to_hedges_g(
    d: float,
    vi_d: float | None = None,
    n_total: float | None = None,
    n_t: float | None = None,
    n_c: float | None = None,
) -> tuple[float, float]:
    """Convert Cohen's d (and optional variance / group sizes) to (Hedges' g, vi_g)."""
    if n_t is not None and n_c is not None and n_t > 1 and n_c > 1:
        df = float(n_t + n_c - 2.0)
        if vi_d is None or not math.isfinite(vi_d) or vi_d <= 0:
            vi_d = (n_t + n_c) / (n_t * n_c) + (d * d) / (2.0 * (n_t + n_c))
    elif n_total is not None and n_total > 4:
        df = float(n_total - 2.0)
        if vi_d is None or not math.isfinite(vi_d) or vi_d <= 0:
            vi_d = 4.0 / n_total + (d * d) / (2.0 * n_total)
    else:
        df = float("nan")
        if vi_d is None or not math.isfinite(vi_d) or vi_d <= 0:
            raise ValueError("Cannot compute Hedges' g variance without vi_d or sample size N.")
    j = hedges_j(df) if math.isfinite(df) else 1.0
    g = float(d) * j
    vi_g = float(vi_d) * (j * j)
    return g, vi_g


def means_sds_to_hedges_g(
    m_t: float, sd_t: float, n_t: float, m_c: float, sd_c: float, n_c: float
) -> tuple[float, float]:
    """Compute Hedges' g and sampling variance from two-group M, SD, and n."""
    if n_t <= 1 or n_c <= 1:
        raise ValueError("Group sample sizes must exceed 1.")
    df = float(n_t + n_c - 2.0)
    sp2 = ((n_t - 1.0) * (sd_t ** 2) + (n_c - 1.0) * (sd_c ** 2)) / df
    if sp2 <= 0:
        raise ValueError("Pooled variance must be positive.")
    d = (m_t - m_c) / math.sqrt(sp2)
    j = hedges_j(df)
    g = d * j
    vi_d = (n_t + n_c) / (n_t * n_c) + (d * d) / (2.0 * (n_t + n_c))
    vi_g = vi_d * (j * j)
    return float(g), float(vi_g)


def proportions_to_hedges_g(
    p_t: float, p_c: float, n_t: float, n_c: float
) -> tuple[float, float]:
    """Convert two binary proportions to Hedges' g via Chinn (2000) log-odds scaling."""
    if n_t <= 1 or n_c <= 1:
        raise ValueError("Group sample sizes must exceed 1.")
    # Apply 0.5 continuity correction if any cell is empty
    a = p_t * n_t
    b = n_t - a
    c = p_c * n_c
    d_cell = n_c - c
    if min(a, b, c, d_cell) <= 0.0:
        a += 0.5
        b += 0.5
        c += 0.5
        d_cell += 0.5
    log_or = math.log((a * d_cell) / (b * c))
    v_log_or = 1.0 / a + 1.0 / b + 1.0 / c + 1.0 / d_cell
    scale = math.sqrt(3.0) / math.pi
    d = log_or * scale
    vi_d = v_log_or * (scale ** 2)
    return cohens_d_to_hedges_g(d=d, vi_d=vi_d, n_t=n_t, n_c=n_c)


def alt_stat_to_hedges_g(
    stat_type: str,
    stat_value: float,
    n_t: float | None = None,
    n_c: float | None = None,
    n_total: float | None = None,
) -> tuple[float, float]:
    """Convert reported alternative test statistic (t, F, d, g, log_or, odds_ratio, r) to Hedges' g."""
    st = str(stat_type).strip().lower()
    val = float(stat_value)
    if n_t is None or n_c is None:
        if n_total is not None and n_total > 4:
            n_t = float(n_total) / 2.0
            n_c = float(n_total) / 2.0
        else:
            raise ValueError("Sample size required for alt_stat conversion.")
    n_t_f, n_c_f = float(n_t), float(n_c)
    inv_term = math.sqrt(1.0 / n_t_f + 1.0 / n_c_f)

    if st == "g":
        df = n_t_f + n_c_f - 2.0
        j = hedges_j(df)
        d = val / j
        vi_d = (n_t_f + n_c_f) / (n_t_f * n_c_f) + (d * d) / (2.0 * (n_t_f + n_c_f))
        return val, vi_d * (j * j)
    if st == "d":
        return cohens_d_to_hedges_g(d=val, n_t=n_t_f, n_c=n_c_f)
    if st == "t":
        d = val * inv_term
        return cohens_d_to_hedges_g(d=d, n_t=n_t_f, n_c=n_c_f)
    if st == "f":
        if val < 0:
            raise ValueError("F statistic must be non-negative.")
        d = math.sqrt(val) * inv_term
        return cohens_d_to_hedges_g(d=d, n_t=n_t_f, n_c=n_c_f)
    if st in ("log_or", "ln_or"):
        scale = math.sqrt(3.0) / math.pi
        return cohens_d_to_hedges_g(d=val * scale, n_t=n_t_f, n_c=n_c_f)
    if st in ("odds_ratio", "or"):
        if val <= 0:
            raise ValueError("Odds ratio must be positive.")
        scale = math.sqrt(3.0) / math.pi
        return cohens_d_to_hedges_g(d=math.log(val) * scale, n_t=n_t_f, n_c=n_c_f)
    if st == "r":
        if abs(val) >= 1.0:
            raise ValueError("Correlation r must lie in (-1, 1).")
        d = 2.0 * val / math.sqrt(1.0 - val * val)
        return cohens_d_to_hedges_g(d=d, n_t=n_t_f, n_c=n_c_f)
    raise ValueError(f"Unsupported alt_stat_type: '{stat_type}'")


def apply_cluster_design_effect(vi_g: float, icc: float | None, avg_cluster_size: float = 25.0) -> float:
    """Inflate sampling variance if ICC is explicitly reported for a cluster RCT."""
    if icc is None or not math.isfinite(icc) or icc <= 0:
        return vi_g
    deff = 1.0 + (max(avg_cluster_size, 1.0) - 1.0) * float(icc)
    return float(vi_g) * deff
