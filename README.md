# Applied AI Lab

Experiments in how AI systems use context, tools and compute. Each study includes runnable code, raw observations and a way to challenge the result.

## 01 / What an agent forgets when you cut its context

A parcel was delayed yesterday. Today it’s moving again. Can a support agent still cite the scan that proves the delay?

I replayed a synthetic carrier lookup workflow with four ways of managing the tool history. At 64 steps, keeping the four most recent scans cut input volume by 86.3%. It also erased the evidence needed to answer in **60 of 64 cases**.

Keeping a small record of exceptions alongside each parcel’s current state used **91.8% fewer input tokens** than replaying everything. Both required records were available in every final prompt.

| Context sent at each step | Mean total input tokens per 64-step run | Final prompts with both records |
|---|---:|---:|
| Full scan history | 92,501 | 64/64 |
| Last four scans | 12,642 | 4/64 |
| Latest scan per parcel | 12,642 | 4/64 |
| Latest scans + delay ledger, selected fields | 7,611 | 64/64 |

**Scope.** These are local tokenizer measurements on synthetic traces. No model was invoked. Evidence availability measures whether an answer could be supported. It says nothing about whether a model would answer correctly.

### Why the gap grows

The first scan appears in all 64 full-history prompts. The last scan appears once. That adds up to 2,080 scan appearances across 64 calls. Charging for the final prompt alone misses almost all of that repetition.

| Steps | Full history | Last four | Delay ledger | Last four evidence coverage |
|---:|---:|---:|---:|---:|
| 4 | 541 | 541 | 321 | 100% |
| 8 | 1,779 | 1,347 | 793 | 50% |
| 16 | 6,357 | 2,962 | 1,761 | 25% |
| 32 | 23,891 | 6,188 | 3,709 | 12.5% |
| 64 | 92,501 | 12,642 | 7,611 | 6.25% |

### Reproduce the experiment

Use Python 3.11+ from the repository root. The first run downloads the tokenizer vocabulary. No API key or cloud account is required.

```sh
cd 01-token-economics
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python replay.py
python cost.py --rate 1 --runs 1000 --depth 64
git diff -- runs.csv summary.json
```

An empty diff reproduces the published files. The calculator works with the checked-in summary even without installing dependencies. At an **illustrative** $1 per million uncached input tokens, 1,000 runs cost $92.50 for full history and $7.61 for the ledger in input alone. Substitute your rate. Actual bills depend on caching, model-specific tokenization, message framing, outputs, retries and tool charges.

### Inspect the trade-off

The [replay code](01-token-economics/replay.py) generates four parcels scanned in rotation. Each case has one delayed scan. Its position is balanced across 64 cases at each depth. The target parcel changes with that position. After every scan, the program serializes the task and retained JSON and counts them with [tiktoken](https://github.com/openai/tiktoken) using o200k_base. Each policy sees the same events.

For the last prompt, an independent check looks for the target parcel’s delay and latest scan, matching parcel, event ID and status. One scan can satisfy both conditions. Across five depths and four policies this yields 1,280 deterministic replays. These are controlled cases, not independent observations of real customer traffic.

**Where this breaks.** Ask which hub handled the delay. The ledger drops the hub field. Even with perfect evidence coverage on the original question, it cannot support the new one. The ledger also changes both field selection and retention, so the experiment cannot attribute all savings to either change alone. Last-four and latest-per-parcel tie because scans rotate evenly. The [tests](01-token-economics/test_replay.py) include an ordering that breaks that assumption.

**Design decision.** Keep the original events accessible outside the prompt. Define which facts a compressed record must preserve, and give the agent a way to fetch the original by ID when the question changes.

[Raw runs](01-token-economics/runs.csv) · [Exact means and hit counts](01-token-economics/summary.json) · [Cost calculator](01-token-economics/cost.py)

Summary rows contain step count, policy, mean cumulative input tokens and evidence hits out of 64, in that order.
