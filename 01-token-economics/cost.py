"""Scenario pricing for the measured input counts. Rates are supplied by the user."""
import argparse
import json
from pathlib import Path
from decimal import Decimal

p = argparse.ArgumentParser()
p.add_argument("--rate", required=True, type=Decimal, help="USD per million uncached input tokens")
p.add_argument("--runs", type=int, default=1000)
p.add_argument("--depth", type=int, choices=[4, 8, 16, 32, 64], default=64)
a = p.parse_args()
if not a.rate.is_finite() or a.rate < 0 or a.runs <= 0:
    p.error("Use a finite nonnegative rate and a positive run count.")
for n, policy, tokens, hits in json.loads(Path(__file__).with_name("summary.json").read_text()):
    if n == a.depth:
        cost = Decimal(str(tokens)) * a.rate * a.runs / 1000000
        print(f"{policy:8}  ${cost:,.4f} estimated input  |  evidence {hits}/64")
