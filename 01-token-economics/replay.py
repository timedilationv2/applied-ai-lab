"""Replay synthetic shipment investigations without sending prompts to an API."""
import csv
import json
from pathlib import Path
import tiktoken

ROOT = Path(__file__).resolve().parent
ENC = tiktoken.get_encoding("o200k_base")
POLICIES = ("full", "last4", "latest", "ledger")
DEPTHS = (4, 8, 16, 32, 64)


def events(case, depth):
    # Four parcels, each revisited in turn. Vary the target and delay position.
    target = case % 4
    delay = (case // 4) % (depth // 4)
    for i in range(depth):
        parcel, cycle = i % 4, i // 4
        yield dict(parcel=f"P{case:02}-{parcel}", event=f"scan-{i:03}",
                   minute=i * 7, hub=("SEA", "PDX", "BOI")[cycle % 3],
                   status="delayed" if (parcel, cycle) == (target, delay) else "moving",
                   source="carrier.scan_history", service="ground",
                   request=f"lookup-{case:02}-{i:03}")


def retain(history, policy):
    if policy == "full":
        return history
    if policy == "last4":
        return history[-4:]
    latest = {e["parcel"]: e for e in history}
    if policy == "latest":
        return list(latest.values())
    if policy != "ledger":
        raise ValueError(policy)
    # Keep exceptions alongside the current state, without duplicating a scan.
    return [{k: e[k] for k in ("parcel", "event", "minute", "status")}
            for e in history if e["status"] == "delayed" or latest[e["parcel"]] == e]


def replay(case, depth, policy):
    target = f"P{case:02}-{case % 4}"
    task = f"For {target}, cite the delay scan and current status with its scan ID. If absent, say unknown."
    history = list(events(case, depth))
    total = 0
    for turn in range(1, depth + 1):
        context = retain(history[:turn], policy)
        prompt = task + "\n" + json.dumps(context, separators=(",", ":"))
        size = len(ENC.encode_ordinary(prompt))
        total += size
    # Independent oracle over the original trace. No model judgment.
    scans = [e for e in history if e["parcel"] == target]
    required = [next(e for e in scans if e["status"] == "delayed"), scans[-1]]
    present = all(any(all(e[k] == r[k] for k in ("parcel", "event", "status"))
                      for e in context) for r in required)
    return dict(depth=depth, case=case, policy=policy, input_tokens=total,
                final_tokens=size, evidence=int(present))


def run():
    rows = [replay(c, n, p) for n in DEPTHS for p in POLICIES for c in range(64)]
    with (ROOT / "runs.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary = []
    for n in DEPTHS:
        for p in POLICIES:
            group = [r for r in rows if (r["depth"], r["policy"]) == (n, p)]
            tokens = sum(r["input_tokens"] for r in group) / len(group)
            hits = sum(r["evidence"] for r in group)
            summary.append([n, p, tokens, hits])
            print(n, p, tokens, hits)
    (ROOT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    run()
