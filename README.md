# τ-bench: learn it, run it, teach it

A self-study and workshop kit for **τ-bench / τ²-bench**, the benchmark that tests whether an AI
support agent can solve a customer's problem with a company's tools, follow the company's
rules, and do it reliably every time.

It is for engineers and tech leads who build agentic products and are new to rigorous agent
evaluation. It is built in three parts that feed each other:

1. **Understand the internals** (`notes/`): the interaction loop, the simulated user, domain
   policies, database-state grading, pass^k, and what τ² adds with dual control.
2. **Run it hands-on** (`lab1-first-run/`, more labs to come): a small, costed first run and
   how to read its results.
3. **Teach it** (coming): a workshop deck built from what parts 1 and 2 produce.

## What's here

| Path | What it is | Time |
|---|---|---|
| [`notes/01-tau-bench-internals.md`](notes/01-tau-bench-internals.md) | Reading path through τ-bench, from first principles to code, following one airline task end to end | ~2 h |
| [`notes/01-interaction-loop.png`](notes/01-interaction-loop.png) | Diagram of the agent, user and tool loop | |
| [`lab1-first-run/Lab1_First_tau2_Run.md`](lab1-first-run/Lab1_First_tau2_Run.md) | Lab 1: install, preview for free, estimate cost, run airline 5 tasks × 4 trials, read pass^k | ~75 min |
| `lab1-first-run/estimate_cost.py` | Estimates model calls and USD before a run, from real trajectories shipped in the repo | |
| `lab1-first-run/passk.py` | Prints pass^k next to pass@k per task and overall | |
| `code/` | Code material for the workshop | |
| `tau2-bench/` | Git submodule: [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench), pinned at `9daa383b` (v2.0.0, 2026-12-18) | |

## Quick start

Run this on Linux or WSL2. The lab uses hosted OpenAI models, so you don't need a GPU.

```bash
git clone --recurse-submodules git@github-starvader:starVader/tau-bench.git ~/tau-bench
cd ~/tau-bench/tau2-bench
curl -LsSf https://astral.sh/uv/install.sh | sh      # if uv is missing
uv sync && uv run tau2 check-data
printf 'OPENAI_API_KEY=sk-...\n' > .env              # your key; never commit it
```

Then follow [Lab 1](lab1-first-run/Lab1_First_tau2_Run.md) from section 3. The free steps come
first. The one paid run costs **about $0.70, at most $1.10**.

If you cloned without `--recurse-submodules`, run `git submodule update --init`.

## Ground rules

- **Pinned version.** All notes and labs refer to τ²-bench at `9daa383b`. Don't bump the submodule
  without re-checking the labs.
- **Cost before running.** Every paid step states the number of calls and the cost, and offers
  `--dry-run` first.
- **Model retirement.** OpenAI retires `gpt-4.1` and `gpt-4.1-mini` on 2027-01-14. They are τ²-bench's
  default user simulator. After that date, pass `--user-llm` explicitly (see Lab 1, section 8).
- **Not tracked in git:** `.env`, `.venv/` and run outputs under `tau2-bench/data/simulations/`.
