"""Offline smoke tests for MarketLens' data and workspace integrity."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

import exports
import loaders
from pipeline import compute_stats, normalize, profile


class CorePipelineTests(unittest.TestCase):
    def setUp(self):
        csv = (
            b"Order Date,Category,Revenue\n"
            b"2025-01-01,A,100\n"
            b"2025-01-02,B,200\n"
            b"2025-01-02,B,200\n"
        )
        self.df, self.notes = loaders.load_any(loaders.MemFile("smoke.csv", csv))

    def test_csv_loader_reads_rows_and_columns(self):
        self.assertEqual(self.df.shape, (3, 3))
        self.assertEqual(self.notes, [])

    def test_normalization_and_statistics_remain_code_computed(self):
        # Keep the test independent of a configured LLM provider.
        with patch("pipeline.llm_json", side_effect=RuntimeError("offline test")):
            clean, log = normalize(self.df.copy(), "general", profile(self.df), [])
        stats, charts = compute_stats(clean, [])
        self.assertEqual(len(clean), 2)
        self.assertEqual(stats["rows"], 2)
        self.assertTrue(any("duplicate" in item.lower() for item in log))
        self.assertIsInstance(charts, dict)

    def test_report_html_export_contains_report_content(self):
        look = {
            "font": "Inter, sans-serif", "bg": "#0B1020", "text": "#F8FAFC",
            "card": "#171F35", "accent": "#7857FF", "border": "#293650", "muted": "#A8B2C5",
        }
        rendered = exports.report_html("# Report\n\n## Summary\n- Evidence retained.", "Test", look, "MarketLens AI")
        self.assertIn("<!doctype html>", rendered.lower())
        self.assertIn("Evidence retained", rendered)

    def test_workspace_round_trip_keeps_quality_and_upload_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            original_workspace_dir = exports.WORKSPACES
            exports.WORKSPACES = Path(tmp)
            try:
                df = pd.DataFrame({"segment": ["A", "B"], "revenue": [10, 20]})
                spec = {"charts": [], "kpis": [], "look": {}, "meta": {}}
                report = "## Summary\n- Test"
                res = {
                    "df": df, "stats": {"rows": 2}, "facts": [], "unfetched": [],
                    "report": report, "trace": [], "clean_log": [], "mode": "data",
                    "btype": "retail", "ctx": {}, "research": None,
                    "quality": {"original_rows": 3, "processed_rows": 2, "duplicate_rows_removed": 1},
                    "upload": {"name": "sales.csv", "size": 120, "format": "CSV"},
                }
                state = {"res": res, "spec": spec, "mine": spec, "report": report, "extras": {}, "det_info": None}
                exports.save_workspace("Smoke workspace", state)
                saved = exports.list_workspaces()[0]
                loaded, _ = exports.load_workspace(saved["path"])
                self.assertEqual(loaded["quality"]["original_rows"], 3)
                self.assertEqual(loaded["upload"]["name"], "sales.csv")
                self.assertEqual(len(loaded["df"]), 2)
            finally:
                exports.WORKSPACES = original_workspace_dir


if __name__ == "__main__":
    unittest.main()
