import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from llm_cost import Pricing, UsageRow, estimate, load_pricing, read_usage
from llm_cost.cli import main

PRICING = Pricing({"small": (1.0, 2.0), "large": (10.0, 20.0)})


class CostTests(unittest.TestCase):
    def test_cost_math_per_million_tokens(self):
        self.assertAlmostEqual(PRICING.cost("small", 1_000_000, 500_000), 2.0)
        self.assertIsNone(PRICING.cost("nope", 1, 1))

    def test_estimate_groups_by_model_and_day(self):
        rows = [UsageRow("small", 1_000_000, 0, "2026-01-01"), UsageRow("large", 0, 1_000_000, "2026-01-01"),
                UsageRow("small", 0, 1_000_000, "2026-01-02")]
        rep = estimate(rows, PRICING)
        self.assertAlmostEqual(rep.total_cost, 1 + 20 + 2)
        self.assertAlmostEqual(rep.by_day["2026-01-01"], 21)
        self.assertEqual(rep.by_model["small"]["input_tokens"], 1_000_000)

    def test_unpriced_models_are_reported_not_guessed(self):
        rep = estimate([UsageRow("mystery", 100, 100)], PRICING)
        self.assertEqual(rep.total_cost, 0.0)
        self.assertEqual(rep.unpriced, {"mystery": 1})

    def test_reads_csv_and_jsonl_with_alternate_field_names(self):
        with tempfile.TemporaryDirectory() as d:
            c = Path(d, "u.csv"); c.write_text("Date,Model,Prompt_Tokens,Completion_Tokens\n2026-02-03T10:00:00Z,small,\"1,000\",20\n")
            j = Path(d, "u.jsonl"); j.write_text(json.dumps({"model": "large", "input_tokens": 5, "output_tokens": 6, "timestamp": "2026-02-04"}) + "\n\n")
            self.assertEqual(read_usage(c), [UsageRow("small", 1000, 20, "2026-02-03")])
            self.assertEqual(read_usage(j), [UsageRow("large", 5, 6, "2026-02-04")])

    def test_cli_runs_on_the_bundled_example(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(load_pricing(root / "pricing.example.json").models["example-small"], (0.15, 0.60))
        # mystery-model has no price in the example file -> exit code 1
        self.assertEqual(main([str(root / "examples/usage.csv"), "--pricing", str(root / "pricing.example.json"), "--json"]), 1)


if __name__ == "__main__":
    unittest.main()
