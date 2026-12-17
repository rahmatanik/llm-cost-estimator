# llm-cost-estimator

[![CI](https://github.com/rahmatanik/llm-cost-estimator/actions/workflows/ci.yml/badge.svg)](https://github.com/rahmatanik/llm-cost-estimator/actions/workflows/ci.yml) ![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white) ![Stdlib only](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen) ![License](https://img.shields.io/badge/license-MIT-blue)

"How much did that agent run actually cost?" Point this at a usage log and your own price table and
get spend by model and by day. No SDKs, no network calls, and **no baked-in prices** — provider
pricing changes, so the numbers always come from a file you control.

```bash
pip install .
llm-cost examples/usage.csv --pricing pricing.example.json
```
```
model                              input      output    cost (USD)
example-large                      4,000       1,200        0.0300
example-small                     62,000      12,000        0.0165
mystery-model                      1,000         100        0.0000
TOTAL                             67,000      13,300        0.0465

No price for: mystery-model (1 rows)
```

Models without a price are listed (and the exit code is `1`) instead of being silently guessed.

## Input

CSV or JSONL with `model`, `input_tokens`, `output_tokens` (also accepts `prompt_tokens` /
`completion_tokens`) and an optional `date`/`timestamp`.

## Price table

`pricing.example.json` — USD per 1M tokens. The bundled values are **examples only**; copy the file
and fill in your provider's current prices.

```python
from llm_cost import estimate, load_pricing, read_usage
report = estimate(read_usage("usage.jsonl"), load_pricing("pricing.json"))
report.total_cost, report.by_model, report.by_day
```

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
```

## License

MIT © Rahmat Ullah
