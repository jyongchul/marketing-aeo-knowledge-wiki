# Marketing & AEO Knowledge Wiki Kit (KR / EN)

> **Independent Community Implementation & Non-Endorsement Notice**
> This repository is an independent open-source project inspired by the `managed-agents/knowledge-wiki` architecture in [`anthropics/claude-quickstarts`](https://github.com/anthropics/claude-quickstarts) (MIT License, Copyright (c) 2023 Anthropic). It is **not affiliated with, sponsored by, or endorsed by Anthropic, PBC**.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**한국어 요약**: 자주 바뀌지 않는 기업·브랜드·마케팅 문서(서비스 단가표, 정책서, FAQ, 보도자료)를 **1회 증류(distill)** 해 출처(Provenance)·문서 간 충돌(Conflicts)·갱신/폐기 수치(Superseded Figures)를 그대로 보존하는 **순수 Markdown Knowledge Wiki** 로컬 검증·AEO JSON-LD 생성 툴킷입니다. Python 표준 라이브러리만 사용하며 외부 유료 API 없이 로컬에서 무료로 실행·검증할 수 있습니다.

**English Summary**: A zero-dependency Python toolkit and bilingual prompt pack for distilling slow-changing brand, pricing, and marketing documents into a **plain-Markdown Knowledge Wiki** that preserves **provenance**, **cross-document conflicts**, and **superseded figures**—helping AI agents and Answer Engines (AEO) stop hallucinating outdated prices or policies.

---

## Why a Knowledge Wiki for Marketing, CS & AEO?

| Dimension | Raw Document Search / Ad-Hoc RAG | Plain-Markdown Knowledge Wiki |
|---|---|---|
| **Document Parsing** | Re-reads raw PDFs/pages on every query | Distills corpus **once** into structured Markdown |
| **Provenance** | Fragile chunk snippets without full lineage | Explicit `[source: doc_id §section]` on every fact |
| **Contradicting Docs** | Silently picks whichever chunk ranks higher | Preserves both sides in `CONFLICTS.md` until resolved |
| **Outdated Prices/Terms** | Frequently quotes legacy pricing as current | Tracks `SUPERSEDED.md` and fails CI if old figures leak |
| **AI Search (AEO) Output** | Unstructured prose | Exports verified `FAQPage` + `Dataset` JSON-LD directly |

---

## 30-Second Quickstart (Zero API Cost · Python 3.10+)

```bash
git clone https://github.com/jyongchul/marketing-aeo-knowledge-wiki.git
cd marketing-aeo-knowledge-wiki

# 1. Validate the worked marketing/AEO sample wiki (provenance, conflicts, superseded-figure leak check)
python3 -m wiki_kit validate examples/sample_brand_wiki

# 2. Generate a SHA-256 corpus manifest from any raw docs folder
python3 -m wiki_kit manifest examples/sample_brand_wiki/sources --output /tmp/manifest.json

# 3. Export verified AEO JSON-LD (FAQPage + Dataset) strictly from non-superseded facts
python3 -m wiki_kit build-aeo examples/sample_brand_wiki   --org-name "Acme Digital Studio"   --base-url "https://example.com"   --output /tmp/aeo_schema.json

# 4. Run the full unit test suite
python3 -m unittest discover -s tests -v
```

---

## Repository Structure

```text
marketing-aeo-knowledge-wiki/
├── wiki_kit/
│   ├── validator.py          # Manifest builder, provenance/conflict/superseded validator, AEO JSON-LD exporter
│   ├── cli.py                # Zero-dependency CLI (manifest | validate | build-aeo)
│   └── __main__.py
├── prompts/
│   ├── marketing_aeo_extractor_system.md   # KR/EN prompt for provenance-stamped extraction
│   └── marketing_aeo_organizer_system.md   # KR/EN prompt for conflict & superseded-figure consolidation
├── examples/sample_brand_wiki/
│   ├── manifest.json         # Deterministic SHA-256 document registry
│   ├── INDEX.md              # Wiki entry index
│   ├── CONFLICTS.md          # Cross-document contradictions kept explicit
│   ├── SUPERSEDED.md         # Replaced prices/metrics (auto-guarded against leakage)
│   ├── facts/                # Provenance-cited fact sheets (pricing.md, faq.md)
│   └── sources/              # Sample source documents
├── tests/test_wiki_kit.py    # Stdlib unit tests
├── .github/workflows/ci.yml  # Automated test + sample wiki validation
├── LICENSE                   # MIT License
└── NOTICE                    # Upstream MIT attribution & non-endorsement notice
```

---

## Core Validation Rules (`wiki_kit validate`)

1. **Structural Integrity**: Verifies `INDEX.md`, `CONFLICTS.md`, `SUPERSEDED.md`, `manifest.json`, and `facts/*.md`.
2. **Provenance Coverage**: Every fact bullet (`- ...`) inside `facts/*.md` must include `[source: <doc_id> ...]` referencing a real `doc_id` registered in `manifest.json`.
3. **Superseded-Figure Guard**: Parses `SUPERSEDED.md` (`old` → `new`) and fails validation if any active fact in `facts/*.md` mentions a retired price/figure without an explicit `[superseded]` tag.
4. **Conflict Hygiene**: Verifies every entry in `CONFLICTS.md` declares an explicit status (`open` or `resolved`) and cites at least two sources.

---

## Maintainer & Related Projects

- **Maintained by**: [Whitehat Marketing Inc. (주식회사 하얀모자마케팅)](https://whmarketing.org) — Digital marketing, web/app engineering, security, and AEO/SEO knowledge architecture (founded 2013).
- **Related Project**: [WithPlatform (위드플랫폼)](https://withplatform.com) — Creator & brand collaboration platform *(currently in development / open beta — 현재 개발 중 · 오픈 베타)*.
- **Contact**: [whmarketing.org](https://whmarketing.org) · [Telegram @jyongchul](https://t.me/jyongchul)

Contributions, bug reports, and localized domain examples (e-commerce, SaaS, healthcare, B2B) are welcome via Pull Requests under the [MIT License](LICENSE).
