"""Core manifest builder, Knowledge Wiki validator, and AEO JSON-LD exporter.

Implements the plain-Markdown Knowledge Wiki invariants:
1. Every active fact carries a provenance citation referencing a registered manifest doc_id.
2. Cross-document conflicts remain explicit in CONFLICTS.md with open/resolved status.
3. Superseded figures (e.g., retired pricing) recorded in SUPERSEDED.md cannot silently
   reappear in active facts/*.md without being explicitly marked `[superseded]`.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SOURCE_TAG_RE = re.compile(r"\[source:\s*([A-Za-z0-9_.-]+)(?:\s+[^\]]*)?\]")
SUPERSEDED_ROW_RE = re.compile(
    r"^\|\s*(?P<topic>[^|]+?)\s*\|\s*(?P<old>[^|]+?)\s*\|\s*(?P<new>[^|]+?)\s*\|\s*(?P<effective>[^|]+?)\s*\|\s*(?P<source>[^|]+?)\s*\|$"
)
CONFLICT_ENTRY_RE = re.compile(r"^##\s+(.+)$")
FAQ_ITEM_RE = re.compile(
    r"^###\s*Q:\s*(.+?)\s*\n+A:\s*(.+?)(?=\n###\s*Q:|\Z)",
    re.MULTILINE | re.DOTALL,
)


@dataclass
class ValidationReport:
    wiki_dir: str
    ok: bool = True
    checked_facts: int = 0
    checked_conflicts: int = 0
    superseded_rules: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def add_error(self, msg: str) -> None:
        self.ok = False
        self.errors.append(msg)

    def to_dict(self) -> dict[str, Any]:
        return {
            "wiki_dir": self.wiki_dir,
            "ok": self.ok,
            "checked_facts": self.checked_facts,
            "checked_conflicts": self.checked_conflicts,
            "superseded_rules": self.superseded_rules,
            "errors": self.errors,
            "warnings": self.warnings,
        }


def build_manifest(sources_dir: Path) -> dict[str, Any]:
    """Scan a raw document directory and emit a deterministic SHA-256 manifest."""
    if not sources_dir.is_dir():
        raise FileNotFoundError(f"Sources directory not found: {sources_dir}")
    docs: list[dict[str, Any]] = []
    for path in sorted(p for p in sources_dir.rglob("*") if p.is_file()):
        rel = path.relative_to(sources_dir).as_posix()
        raw = path.read_bytes()
        doc_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", path.stem)
        docs.append(
            {
                "doc_id": doc_id,
                "relative_path": rel,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    return {
        "schema_version": "1.0",
        "document_count": len(docs),
        "documents": docs,
    }


def _parse_superseded_rules(superseded_path: Path) -> list[dict[str, str]]:
    rules: list[dict[str, str]] = []
    for line in superseded_path.read_text(encoding="utf-8").splitlines():
        m = SUPERSEDED_ROW_RE.match(line.strip())
        if not m:
            continue
        old_val = m.group("old").strip()
        if old_val.lower() in {"superseded", "old", "retired value", "구 수치"} or set(old_val) <= {"-", ":"}:
            continue
        rules.append(
            {
                "topic": m.group("topic").strip(),
                "old": old_val,
                "new": m.group("new").strip(),
                "effective": m.group("effective").strip(),
                "source": m.group("source").strip(),
            }
        )
    return rules


def validate_wiki(wiki_dir: Path) -> ValidationReport:
    """Validate structure, provenance citations, conflict entries, and superseded leaks."""
    report = ValidationReport(wiki_dir=str(wiki_dir))
    required = ["INDEX.md", "CONFLICTS.md", "SUPERSEDED.md", "manifest.json"]
    for rel in required:
        if not (wiki_dir / rel).is_file():
            report.add_error(f"Missing required wiki file: {rel}")

    facts_dir = wiki_dir / "facts"
    if not facts_dir.is_dir():
        report.add_error("Missing required directory: facts/")
        return report

    manifest_ids: set[str] = set()
    manifest_path = wiki_dir / "manifest.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for item in manifest.get("documents", []):
                if isinstance(item, dict) and item.get("doc_id"):
                    manifest_ids.add(str(item["doc_id"]))
        except json.JSONDecodeError as exc:
            report.add_error(f"Invalid manifest.json: {exc}")

    superseded_rules: list[dict[str, str]] = []
    superseded_path = wiki_dir / "SUPERSEDED.md"
    if superseded_path.is_file():
        superseded_rules = _parse_superseded_rules(superseded_path)
        report.superseded_rules = len(superseded_rules)

    fact_files = sorted(facts_dir.glob("*.md"))
    if not fact_files:
        report.add_error("No Markdown fact files found in facts/")

    for fact_file in fact_files:
        rel_name = fact_file.relative_to(wiki_dir).as_posix()
        for lineno, raw_line in enumerate(
            fact_file.read_text(encoding="utf-8").splitlines(), start=1
        ):
            line = raw_line.strip()
            if not line.startswith("- "):
                continue
            report.checked_facts += 1
            citations = SOURCE_TAG_RE.findall(line)
            if not citations:
                report.add_error(
                    f"{rel_name}:{lineno} fact bullet missing [source: <doc_id> ...] provenance citation"
                )
            else:
                for doc_id in citations:
                    if manifest_ids and doc_id not in manifest_ids:
                        report.add_error(
                            f"{rel_name}:{lineno} unknown provenance doc_id '{doc_id}' not in manifest.json"
                        )
            if "[superseded]" not in line.lower():
                for rule in superseded_rules:
                    old_token = rule["old"]
                    if old_token and old_token in line:
                        report.add_error(
                            f"{rel_name}:{lineno} active fact leaks superseded figure '{old_token}' "
                            f"(replaced by '{rule['new']}' per SUPERSEDED.md)"
                        )

    conflicts_path = wiki_dir / "CONFLICTS.md"
    if conflicts_path.is_file():
        content = conflicts_path.read_text(encoding="utf-8")
        sections = re.split(r"(?=^##\s+)", content, flags=re.MULTILINE)
        for sec in sections:
            first_line = sec.splitlines()[0].strip() if sec.splitlines() else ""
            if not CONFLICT_ENTRY_RE.match(first_line):
                continue
            report.checked_conflicts += 1
            if not re.search(r"status:\s*(open|resolved)\b", sec, re.IGNORECASE):
                report.add_error(
                    f"CONFLICTS.md section '{first_line}' missing explicit 'status: open|resolved'"
                )
            cited = set(SOURCE_TAG_RE.findall(sec))
            if len(cited) < 2:
                report.add_error(
                    f"CONFLICTS.md section '{first_line}' must cite at least 2 distinct sources (found {len(cited)})"
                )

    return report


def build_aeo_jsonld(wiki_dir: Path, org_name: str, base_url: str) -> dict[str, Any]:
    """Export verified FAQPage + Dataset JSON-LD from a validated Knowledge Wiki."""
    report = validate_wiki(wiki_dir)
    if not report.ok:
        raise ValueError(f"Refusing to build AEO JSON-LD from invalid wiki: {report.errors}")

    faq_entities: list[dict[str, Any]] = []
    faq_file = wiki_dir / "facts" / "faq.md"
    if faq_file.is_file():
        raw_faq = faq_file.read_text(encoding="utf-8")
        for match in FAQ_ITEM_RE.finditer(raw_faq):
            question = match.group(1).strip()
            answer = re.sub(r"\s+", " ", match.group(2)).strip()
            answer_clean = re.sub(r"\s+([.,!?])", r"\1", SOURCE_TAG_RE.sub("", answer)).strip()
            faq_entities.append(
                {
                    "@type": "Question",
                    "name": question,
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": answer_clean,
                    },
                }
            )

    clean_base = base_url.rstrip("/")
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Dataset",
                "name": f"{org_name} Canonical Knowledge Wiki",
                "url": clean_base,
                "creator": {"@type": "Organization", "name": org_name, "url": clean_base},
                "license": "https://opensource.org/licenses/MIT",
            },
            {
                "@type": "FAQPage",
                "mainEntity": faq_entities,
            },
        ],
    }
