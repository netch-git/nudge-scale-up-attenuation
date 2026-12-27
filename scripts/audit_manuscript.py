"""Audit manuscript/manuscript.qmd for placeholders, AI-writing markers (Yamane, 2026),
copula density floor, abstract word limit, broken audited_outputs references, and optional
double-anonymous identity leaks.

Usage:
    python3 scripts/audit_manuscript.py --blind --pre-colab
    python3 scripts/audit_manuscript.py --blind
    python3 scripts/audit_manuscript.py
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

PLACEHOLDER_PATTERNS = [
    r"\bTODO\b",
    r"\bTBD\b",
    r"\bXXX\b",
    r"Replace this paragraph",
]

GEN1_MARKER_RE = re.compile(
    r"\b(delv|underscor|meticul|intricat|pivotal|tapestr|realm|testament|showcas|commendabl|crucial|boast)[a-z]*\b",
    flags=re.IGNORECASE,
)

GEN2_TERMS = [
    "foster",
    "nuanced",
    "multifaceted",
    "illuminating",
    "imperative",
    "landscape",
    "interplay",
    "additionally",
    "significant",
    "effectively",
    "comprehensive",
    "robust",
]

BOILERPLATE_TERMS = [
    "theoretical and practical implications",
    "managerial implications",
    "practical implications",
    "bridges the gap",
    "sheds new light",
    "shed light on",
    "valuable insights",
    "actionable insights",
    "pave the way",
    "together, these findings",
    "address these gaps",
    "persistent paradox",
    "striking paradox",
    "striking",
    "groundbreaking",
    "paradigm shift",
    "unprecedented",
    "game-changer",
    "game changer",
    "seamlessly",
    "multifaceted",
    "underscore the importance",
]

HIDDEN_TELL_TERMS = [
    "moreover",
    "furthermore",
    "additionally",
    "tapestry",
    "nuanced",
    "multifaceted",
    "foster",
    "landscape",
    "interplay",
    "imperative",
    "illuminating",
    "yet little is known",
    "at the same time",
    "meanwhile",
    "in this sense",
    "practical lesson is straightforward",
]

TWO_PART_TITLE_RE = re.compile(r"[:\u2014\u2013]|\s-\s")
WE_OUR_RE = re.compile(r"\b(?:we|our|ours)\b", flags=re.IGNORECASE)

COPULA_FLOOR_PER_100W = 1.40


def split_frontmatter(text: str) -> tuple[dict, str]:
    """Parse YAML frontmatter and body from a Quarto Markdown file."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    meta = yaml.safe_load(text[4:end]) or {}
    return meta, text[end + 5 :]


def count_words(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def compute_style_metrics(text: str) -> dict[str, float | int | list[str]]:
    """Compute lexical and syntactic style metrics calibrated to Yamane (2026)."""
    toks = re.findall(r"[A-Za-z']+", text.lower())
    n = len(toks)
    if n == 0:
        return {
            "words": 0,
            "is_are_per_100w": 0.0,
            "long_word_pct": 0.0,
            "entropy_bits": 0.0,
            "gen1_matches": [],
            "gen2_matches": [],
            "bold_bullets": 0,
            "em_dashes": 0,
        }
    copula = sum(1 for t in toks if t in ("is", "are")) * 100.0 / n
    long_pct = sum(1 for t in toks if len(t) >= 9) * 100.0 / n
    cnt = Counter(toks)
    ent = -sum((c / n) * math.log2(c / n) for c in cnt.values())
    gen1_matches = sorted(set(m.group(0).lower() for m in GEN1_MARKER_RE.finditer(text)))
    low = text.lower()
    gen2_matches = [t for t in GEN2_TERMS if re.search(r"\b" + re.escape(t) + r"\b", low)]
    bold_bullets = len(re.findall(r"^\s*[-*]\s+\*\*", text, flags=re.MULTILINE))
    em_dashes = text.count("—")
    return {
        "words": n,
        "is_are_per_100w": copula,
        "long_word_pct": long_pct,
        "entropy_bits": ent,
        "gen1_matches": gen1_matches,
        "gen2_matches": gen2_matches,
        "bold_bullets": bold_bullets,
        "em_dashes": em_dashes,
    }


def audit_text(
    qmd_text: str,
    abstract_max_words: int = 250,
    blind: bool = False,
    pre_colab: bool = False,
    sensitive_tokens: list[str] | None = None,
    repo_root: Path = REPO_ROOT,
) -> list[str]:
    """Return list of audit errors (empty list means PASS)."""
    errors: list[str] = []
    meta, body = split_frontmatter(qmd_text)
    title = str(meta.get("title") or "").strip()
    abstract = str(meta.get("abstract") or "").strip()
    # Strip auto-injected audited results tables when scanning prose-only tells and pronouns
    body_prose = re.sub(
        r"<!-- BEGIN_AUDITED_RESULTS -->.*?<!-- END_AUDITED_RESULTS -->",
        " ",
        body,
        flags=re.DOTALL,
    )
    combined = abstract + "\n" + body
    prose_combined = abstract + "\n" + body_prose
    low_text = combined.lower()
    low_prose = prose_combined.lower()

    if title and TWO_PART_TITLE_RE.search(title):
        errors.append(f"Two-part title (colon/dash) detected in YAML title: '{title}'")

    for pat in PLACEHOLDER_PATTERNS:
        matches = re.findall(pat, qmd_text)
        if matches:
            errors.append(f"Unresolved placeholder matching /{pat}/ ({len(matches)}x)")

    for hit in sorted(set(m.group(0).lower() for m in GEN1_MARKER_RE.finditer(combined))):
        errors.append(f"Gen-1 AI marker detected: '{hit}'")

    for term in BOILERPLATE_TERMS:
        if re.search(r"\b" + re.escape(term) + r"\b", low_text):
            errors.append(f"Boilerplate / AI cliche term detected: '{term}'")

    for term in HIDDEN_TELL_TERMS:
        if re.search(r"\b" + re.escape(term) + r"\b", low_prose):
            errors.append(f"Hidden AI syntactic tell detected: '{term}'")

    we_hits = WE_OUR_RE.findall(prose_combined)
    if we_hits:
        errors.append(f"First-person plural pronoun(s) in single-author prose ({len(we_hits)}x): {sorted(set(w.lower() for w in we_hits))}")

    abs_wc = count_words(abstract)
    if abs_wc > abstract_max_words:
        errors.append(f"Abstract exceeds word limit: {abs_wc} > {abstract_max_words}")

    abs_m = compute_style_metrics(abstract)
    body_m = compute_style_metrics(body)
    if int(abs_m["words"]) >= 80 and float(abs_m["is_are_per_100w"]) < COPULA_FLOOR_PER_100W:
        errors.append(
            f"Abstract simple copula density (is/are) below human floor: "
            f"{float(abs_m['is_are_per_100w']):.2f} < {COPULA_FLOOR_PER_100W:.2f} per 100w"
        )
    if int(body_m["words"]) >= 200 and float(body_m["is_are_per_100w"]) < COPULA_FLOOR_PER_100W:
        errors.append(
            f"Body simple copula density (is/are) below human floor: "
            f"{float(body_m['is_are_per_100w']):.2f} < {COPULA_FLOOR_PER_100W:.2f} per 100w"
        )

    if not pre_colab:
        refs = set(re.findall(r"audited_outputs/(?:tables|figures)/[A-Za-z0-9_.\-]+", qmd_text))
        for rel in sorted(refs):
            if not (repo_root / rel).exists():
                errors.append(f"Referenced audited output does not exist: {rel}")

    if blind and sensitive_tokens:
        for tok in sensitive_tokens:
            if tok and tok.lower() in qmd_text.lower():
                errors.append(f"Double-blind leak detected: '{tok}'")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Quarto manuscript before submission")
    parser.add_argument("--qmd", type=Path, default=REPO_ROOT / "manuscript" / "manuscript.qmd")
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "config" / "search_config.yaml")
    parser.add_argument("--author-config", type=Path, default=REPO_ROOT / "config" / "author_metadata.yaml")
    parser.add_argument("--blind", action="store_true", help="Enforce double-anonymous leak checks")
    parser.add_argument(
        "--pre-colab",
        action="store_true",
        help="Skip existence check for generated audited_outputs files prior to Colab execution",
    )
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    max_words = int(cfg.get("target_journal", {}).get("abstract_max_words", 250))

    sensitive: list[str] = []
    if args.author_config.exists():
        acfg = yaml.safe_load(args.author_config.read_text(encoding="utf-8")) or {}
        sensitive = list(acfg.get("sensitive_tokens", []))

    qmd_text = args.qmd.read_text(encoding="utf-8")
    meta, body = split_frontmatter(qmd_text)
    abstract = str(meta.get("abstract") or "").strip()
    abs_m = compute_style_metrics(abstract)
    body_m = compute_style_metrics(body)

    errors = audit_text(
        qmd_text,
        abstract_max_words=max_words,
        blind=args.blind,
        pre_colab=args.pre_colab,
        sensitive_tokens=sensitive,
        repo_root=REPO_ROOT,
    )
    if errors:
        print(f"[audit_manuscript] FAIL ({len(errors)} issue(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    all_gen2 = sorted(set(abs_m["gen2_matches"]) | set(body_m["gen2_matches"]))
    print(
        f"[audit_manuscript] PASS (abstract={count_words(abstract)}/{max_words} words, "
        f"blind={args.blind}, pre_colab={args.pre_colab}) | "
        f"abs_is_are={float(abs_m['is_are_per_100w']):.2f}/100w, "
        f"body_is_are={float(body_m['is_are_per_100w']):.2f}/100w, "
        f"abs_entropy={float(abs_m['entropy_bits']):.2f}, "
        f"gen1=0, gen2={len(all_gen2)} ({all_gen2}), "
        f"bold_bullets={int(body_m['bold_bullets'])}, em_dashes={int(body_m['em_dashes'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
