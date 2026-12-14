import shutil
import tempfile
import unittest
from pathlib import Path

from wiki_kit.cli import main
from wiki_kit.validator import build_aeo_jsonld, build_manifest, validate_wiki

SAMPLE_WIKI = Path(__file__).resolve().parent.parent / "examples" / "sample_brand_wiki"


class WikiKitTest(unittest.TestCase):
    def test_sample_wiki_validates_cleanly(self) -> None:
        report = validate_wiki(SAMPLE_WIKI)
        self.assertTrue(report.ok, report.errors)
        self.assertGreaterEqual(report.checked_facts, 2)
        self.assertEqual(report.checked_conflicts, 1)
        self.assertEqual(report.superseded_rules, 1)

    def test_missing_provenance_fails_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "wiki"
            shutil.copytree(SAMPLE_WIKI, dst)
            p = dst / "facts" / "pricing.md"
            p.write_text(
                p.read_text(encoding="utf-8") + "\n- Uncited promotional claim.\n",
                encoding="utf-8",
            )
            report = validate_wiki(dst)
            self.assertFalse(report.ok)
            self.assertTrue(any("missing [source:" in e for e in report.errors))

    def test_unknown_doc_id_fails_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "wiki"
            shutil.copytree(SAMPLE_WIKI, dst)
            p = dst / "facts" / "pricing.md"
            p.write_text(
                p.read_text(encoding="utf-8") + "\n- Phantom ref [source: nonexistent_doc §1].\n",
                encoding="utf-8",
            )
            report = validate_wiki(dst)
            self.assertFalse(report.ok)
            self.assertTrue(any("unknown provenance doc_id" in e for e in report.errors))

    def test_superseded_price_leak_fails_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "wiki"
            shutil.copytree(SAMPLE_WIKI, dst)
            p = dst / "facts" / "pricing.md"
            p.write_text(
                p.read_text(encoding="utf-8")
                + "\n- Legacy package is KRW 600,000 per month [source: pricing_2025_legacy §1].\n",
                encoding="utf-8",
            )
            report = validate_wiki(dst)
            self.assertFalse(report.ok)
            self.assertTrue(any("leaks superseded figure 'KRW 600,000'" in e for e in report.errors))

    def test_build_manifest_is_deterministic(self) -> None:
        m = build_manifest(SAMPLE_WIKI / "sources")
        self.assertEqual(m["document_count"], 3)
        self.assertEqual(len(m["documents"][0]["sha256"]), 64)

    def test_build_aeo_jsonld_strips_internal_source_tags(self) -> None:
        ld = build_aeo_jsonld(SAMPLE_WIKI, org_name="Acme Digital Studio", base_url="https://example.com")
        faq = ld["@graph"][1]
        self.assertEqual(faq["@type"], "FAQPage")
        self.assertEqual(len(faq["mainEntity"]), 2)
        ans = faq["mainEntity"][0]["acceptedAnswer"]["text"]
        self.assertNotIn("[source:", ans)
        self.assertIn("KRW 500,000", ans)

    def test_cli_validate_returns_zero(self) -> None:
        rc = main(["validate", str(SAMPLE_WIKI)])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
