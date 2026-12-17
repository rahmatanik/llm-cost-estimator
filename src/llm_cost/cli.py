from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from .core import estimate, load_pricing, read_usage


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="llm-cost", description="Estimate LLM spend from a usage log.")
    ap.add_argument("usage", help="CSV or JSONL with model, input_tokens, output_tokens (and optionally date)")
    ap.add_argument("--pricing", required=True, help="JSON price table (USD per 1M tokens)")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    args = ap.parse_args(argv)

    rep = estimate(read_usage(args.usage), load_pricing(args.pricing))
    if args.json:
        print(json.dumps(asdict(rep), indent=2))
    else:
        print(f"{'model':<28}{'input':>12}{'output':>12}{'cost (USD)':>14}")
        for name, m in sorted(rep.by_model.items(), key=lambda kv: -kv[1]["cost"]):
            print(f"{name:<28}{int(m['input_tokens']):>12,}{int(m['output_tokens']):>12,}{m['cost']:>14.4f}")
        print(f"{'TOTAL':<28}{rep.total_input:>12,}{rep.total_output:>12,}{rep.total_cost:>14.4f}")
        if rep.by_day:
            print("\nBy day:")
            for day, c in sorted(rep.by_day.items()):
                print(f"  {day}  {c:.4f}")
        if rep.unpriced:
            print("\nNo price for: " + ", ".join(f"{k} ({v} rows)" for k, v in rep.unpriced.items()), file=sys.stderr)
    return 1 if rep.unpriced else 0


if __name__ == "__main__":
    raise SystemExit(main())
