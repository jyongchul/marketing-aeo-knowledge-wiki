"""CLI entrypoint for Marketing & AEO Knowledge Wiki Kit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .validator import build_aeo_jsonld, build_manifest, validate_wiki


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="wiki_kit",
        description="Zero-dependency validator & AEO exporter for plain-Markdown Knowledge Wikis.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_man = sub.add_parser("manifest", help="Build a deterministic SHA-256 document manifest.")
    p_man.add_argument("sources_dir", type=Path)
    p_man.add_argument("--output", "-o", type=Path, default=None)

    p_val = sub.add_parser("validate", help="Validate provenance, conflicts, and superseded-figure guards.")
    p_val.add_argument("wiki_dir", type=Path)

    p_aeo = sub.add_parser("build-aeo", help="Export verified FAQPage + Dataset JSON-LD.")
    p_aeo.add_argument("wiki_dir", type=Path)
    p_aeo.add_argument("--org-name", required=True)
    p_aeo.add_argument("--base-url", required=True)
    p_aeo.add_argument("--output", "-o", type=Path, default=None)

    args = parser.parse_args(argv)

    if args.cmd == "manifest":
        data = build_manifest(args.sources_dir)
        rendered = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
        return 0

    if args.cmd == "validate":
        report = validate_wiki(args.wiki_dir)
        sys.stdout.write(json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n")
        return 0 if report.ok else 1

    if args.cmd == "build-aeo":
        data = build_aeo_jsonld(args.wiki_dir, org_name=args.org_name, base_url=args.base_url)
        rendered = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
