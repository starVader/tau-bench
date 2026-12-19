# Lab 1: First τ²-bench run (plan, cost, run, read pass^k)

**Objectives.** Install τ-bench from a pinned commit, see a run's plan before paying for it,
estimate calls and cost from real trajectories, run one small paid experiment, and read
pass^k against pass@k.

**Time.** About 75 minutes: setup 15, free exploration 20, paid run 15 (wall clock), analysis 25.

**Where to run it.** On the GPU machine (RTX 5080), not the Mac. Everything below runs there.

**Status.** v2, 2026-12-19. Steps 2 and 3 were run and checked on Linux. Steps 4 to 7 (paid or local)
have not been run yet. Lines marked **[guess]** are not verified.

---

## 0. What you are running

- Repo: `sierra-research/tau2-bench`, commit `9daa383b` (2026-12-18), package version `2.0.0`.
  The repo is now "τ-bench 2.0": it adds τ-i18n (six languages, text and voice), an `intake`
  domain, and judges. The core τ² ideas (dual control, DB-state grading, pass^k) are unchanged.
- `tau2 run --domain X` with no `--benchmark` is a **custom single-domain text run**. This is what
  we use. `--benchmark text` is the released 900-call matrix: don't run it here.
- Custom-run defaults (`src/tau2/config.py`): agent and user simulator `gpt-4.1-2025-04-14` at
  temperature 0, seed 300, max 200 steps, concurrency 3, 1 trial.
- Grading calls an LLM judge only when a task needs it: `communicate_info` facts use the
  semantic judge (`gpt-5.5`, one call per fact) and `nl_assertions` use `gpt-5.4-mini`.
  Telecom tasks are graded by environment assertions only, so they make **no judge calls**.

> **Model retirement.** OpenAI retires `gpt-4.1` and `gpt-4.1-mini` on **2027-01-14**
> (third-party trackers; confirm on OpenAI's deprecations page). The default user simulator
> will stop working then. For the workshop, pass `--user-llm` explicitly (see step 8).

## 1. API keys: what costs money and why

A τ-bench conversation has up to three model roles. Each role that points at a hosted model
needs that provider's key and is billed per token. A role on your own GPU costs nothing.

| Role | Default model | Can it run locally? |
|---|---|---|
| Agent (the model under test) | `gpt-4.1` | Yes, via Ollama (step 6) |
| User simulator | `gpt-4.1` | Yes, but scores then stop being comparable to published ones |
| Judge (only some tasks) | `gpt-5.5` (airline communicate facts), `gpt-5.4-mini` (retail NL assertions) | Airline: `--communicate-scorer substring`. Telecom: needs no judge |

So there are three ways to run the lab:

| Option | Key needed | Cost for 5 airline tasks x 4 trials |
|---|---|---|
| A. All hosted (step 4) | `OPENAI_API_KEY` | about $0.70, at most $1.10 |
| B. Local agent, hosted user simulator (step 6) | `OPENAI_API_KEY` | about $0.25 |
| C. Fully local: agent and user on the GPU, substring judge or telecom | none | $0, electricity only |

Option B is the recommended workshop setup: the thing you test is local, and the simulated
customer stays fixed and strong, so runs are comparable. Option C is fine for practice, but a
weak local user simulator makes the benchmark easier or noisier in ways you cannot see
**[expected, not measured]**.

Get a key at platform.openai.com, put it in `.env` as `OPENAI_API_KEY=...`, and set a monthly
usage limit in the OpenAI dashboard before the first run.

## 2. Setup on the GPU machine

Linux, or Windows with WSL2 (Ubuntu). Native Windows is untested **[guess: should work with uv]**.

```bash
mkdir -p ~/tau-bench && cd ~/tau-bench
git clone https://github.com/sierra-research/tau2-bench && cd tau2-bench && git checkout 9daa383b
# copy lab1-first-run/ from the Mac folder next to tau2-bench/ (i.e. ~/tau-bench/lab1-first-run)

curl -LsSf https://astral.sh/uv/install.sh | sh   # or: brew install uv
uv sync                                          # text only; Python 3.12 is fetched by uv
uv run tau2 check-data
cp .env.example .env                             # options A/B: set OPENAI_API_KEY, delete the other lines
```

## 3. Free exploration (no API calls)

```bash
uv run tau2 intro
uv run tau2 domain airline                       # policy, tools, task schema
uv run tau2 play                                 # you are the agent: feel the policy

# Preview the exact run config. Prints the plan, calls nothing.
uv run tau2 run --domain airline --agent-llm gpt-4.1-mini --num-tasks 5 --num-trials 4 \
  --save-to lab1-airline-gpt41mini --dry-run

# Estimate calls and cost from shipped trajectories (prices: USD per 1M tokens, in/out).
uv run python ../lab1-first-run/estimate_cost.py --domain airline --num-tasks 5 --num-trials 4 \
  --agent-price 0.40 1.60 --user-price 2.00 8.00

# pass^k vs pass@k on a shipped run (gpt-4.1 agent, 50 airline tasks x 4 trials)
uv run python ../lab1-first-run/passk.py \
  data/tau2/results/final/gpt-4.1-2025-04-14_airline_default_gpt-4.1-2025-04-14_4trials.json
uv run tau2 view                                 # browse the same file interactively
```

Checked output of the last script: pass^1 0.56, pass^2 0.46, pass^3 0.42, pass^4 0.40,
while pass@4 climbs to 0.78. Same model, same tasks, opposite stories.

**Predict first:** before running step 4, write down your guess for pass^1 and pass^4.

## 4. The first paid run (option A)

| | |
|---|---|
| Domain, tasks | airline, first 5 tasks of the `base` split (ids 0 to 4) |
| Trials | 4, so pass^1 to pass^4 can be computed, and it matches the shipped runs |
| Agent | `gpt-4.1-mini` ($0.40 / $1.60 per 1M) |
| User simulator | default `gpt-4.1` ($2.00 / $8.00 per 1M) |
| Simulations | 20 |
| LLM calls | about 325 (p90 bound 440), plus 4 to 8 judge calls |
| Cost | **about $0.70, bound $1.10**, uncached. Prompt caching usually lowers it. |
| Wall clock | about 5 to 10 min at concurrency 3 **[guess]** |

```bash
uv run tau2 run --domain airline --agent-llm gpt-4.1-mini --num-tasks 5 --num-trials 4 \
  --save-to lab1-airline-gpt41mini
uv run python ../lab1-first-run/passk.py data/simulations/lab1-airline-gpt41mini/results.json
uv run tau2 view --file data/simulations/lab1-airline-gpt41mini
```

Compare with the shipped `gpt-4.1-mini-2025-04-14_airline_base_...json` on the same task ids.
That file is a 1.x run; 2.0 changed prompts and the communication judge, so expect close,
not identical, numbers.

## 5. Optional: dual control (telecom)

Same command with `--domain telecom`. The user simulator now acts on its own phone, so it makes
far more calls. Estimate for 5 tasks x 4 trials: about 800 calls, **about $4.50, bound $7**.
The first 5 `base` tasks are multi-fault "Hard" persona tasks, so expect low pass rates.
Note: a mini agent used 29 calls per sim on telecom vs 17 for gpt-4.1 in the shipped runs,
so the estimate (profiled on gpt-4.1) may be low for small agents.

## 6. Local agent model (option B) (RTX 5080, 16 GB) **[not run yet]**

The agent runs locally; keep the user simulator on the API so results stay comparable.
tau2 passes `--agent-llm-args` straight to LiteLLM, so `api_base` works.

Context need, measured from shipped runs: the largest agent prompt is about 10k tokens at p95
(airline, retail, telecom) and 20k at max. Set the context to 32k. Ollama truncates silently
when the prompt exceeds `num_ctx`, which looks like a policy-following failure.

```bash
# same machine, second terminal (install: https://ollama.com/download)
OLLAMA_CONTEXT_LENGTH=32768 ollama serve
ollama pull qwen3:14b

# first terminal, in tau2-bench/
uv run tau2 run --domain airline \
  --agent-llm ollama_chat/qwen3:14b \
  --agent-llm-args '{"api_base":"http://localhost:11434","temperature":0}' \
  --num-tasks 5 --num-trials 4 --max-concurrency 1 --save-to lab1-airline-qwen3-14b
```

API cost is the user simulator only: about $0.25 for this run.

Candidates that fit 16 GB at Q4 with 32k context **[guess: tags and fit to confirm]**:

| Model | Weights (Q4) | Why |
|---|---|---|
| `qwen3:14b` | ~9 GB | Strong open tool calling; best default |
| `qwen3.5:9b` | ~5.7 GB | Fast; room for long context |
| Apriel-1.6-15B-Thinker (GGUF) | ~8.2 GB | Vendor reports τ-bench telecom 69 (self-reported) |
| `gpt-oss:20b` | ~13 GB | Native tool format; tight on 16 GB at 32k |

## 7. Fully local, no API key (option C) **[not run yet]**

Pull a second model for the user simulator, or reuse the same one. Airline needs the substring
communication check, because its default judge is `gpt-5.5`. Telecom needs no judge.

```bash
uv run tau2 run --domain airline \
  --agent-llm ollama_chat/qwen3:14b --agent-llm-args '{"api_base":"http://localhost:11434","temperature":0}' \
  --user-llm  ollama_chat/qwen3:14b --user-llm-args  '{"api_base":"http://localhost:11434","temperature":0}' \
  --communicate-scorer substring \
  --num-tasks 5 --num-trials 4 --max-concurrency 1 --save-to lab1-airline-local
```

Check after the run that no call went to OpenAI: with no key in `.env`, a hosted call fails
loudly instead of billing you.

## 8. For the workshop

- Pin the commit and pass every model explicitly: `--agent-llm`, `--user-llm`, `--user-llm-args`.
- After 2027-01-14 use `--user-llm gpt-5.5 --user-llm-args '{"reasoning_effort":"low"}'`, which is
  the simulator of the released 2.0 benchmark. It costs more per token; airline user side is
  about $0.04 per sim **[estimate from token counts]**.
- A different user simulator is a different benchmark. Never compare scores across simulators.

## Files

- `estimate_cost.py`: calls and cost from shipped token usage, before running.
- `passk.py`: pass^k and pass@k per task and overall, using `tau2.metrics.agent_metrics.pass_hat_k`.
