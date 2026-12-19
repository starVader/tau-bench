"""Estimate LLM calls and API cost for a tau2 text run, before you run it.

It reads token usage from trajectories that ship with the repo
(data/tau2/results/final/*.json, 1.x runs with gpt-4.1 as user simulator)
and scales them to your plan. No API calls are made.

Usage (from the tau2-bench checkout):
  uv run python ../lab1-first-run/estimate_cost.py --domain airline \
      --num-tasks 5 --num-trials 4 --agent-price 0.40 1.60 --user-price 2.00 8.00

Prices are USD per 1M tokens (input, output), uncached. OpenAI caches long
repeated prefixes automatically, so the real bill is usually lower: treat the
result as an upper bound.
"""
import argparse
import json
import statistics as st
from pathlib import Path

PROFILES = {  # shipped run used as the token profile for each domain
    "airline": "gpt-4.1-2025-04-14_airline_default_gpt-4.1-2025-04-14_4trials.json",
    "retail": "gpt-4.1-2025-04-14_retail_default_gpt-4.1-2025-04-14_4trials.json",
    "telecom": "gpt-4.1-2025-04-14_telecom_default_gpt-4.1-2025-04-14_4trials.json",
}


def per_sim_usage(path: Path) -> list[dict]:
    data = json.loads(path.read_text())
    rows = []
    for sim in data["simulations"]:
        r = dict(agent_calls=0, user_calls=0, a_in=0, a_out=0, u_in=0, u_out=0)
        for m in sim["messages"]:
            u = m.get("usage") or {}
            if not u:
                continue
            side = "a" if m["role"] == "assistant" else "u" if m["role"] == "user" else None
            if side is None:
                continue
            r["agent_calls" if side == "a" else "user_calls"] += 1
            r[f"{side}_in"] += u.get("prompt_tokens", 0)
            r[f"{side}_out"] += u.get("completion_tokens", 0)
        rows.append(r)
    return rows


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--domain", choices=PROFILES, required=True)
    p.add_argument("--num-tasks", type=int, required=True)
    p.add_argument("--num-trials", type=int, default=1)
    p.add_argument("--agent-price", type=float, nargs=2, metavar=("IN", "OUT"), required=True)
    p.add_argument("--user-price", type=float, nargs=2, metavar=("IN", "OUT"), required=True)
    p.add_argument("--results-dir", default="data/tau2/results/final")
    a = p.parse_args()

    rows = per_sim_usage(Path(a.results_dir) / PROFILES[a.domain])
    sims = a.num_tasks * a.num_trials

    def cost(r):
        return (r["a_in"] * a.agent_price[0] + r["a_out"] * a.agent_price[1]
                + r["u_in"] * a.user_price[0] + r["u_out"] * a.user_price[1]) / 1e6

    costs = sorted(cost(r) for r in rows)
    calls = sorted(r["agent_calls"] + r["user_calls"] for r in rows)
    p90 = lambda xs: xs[int(0.9 * (len(xs) - 1))]
    print(f"domain={a.domain} simulations={sims} (profile: {len(rows)} shipped sims)")
    print(f"LLM calls per sim: mean {st.mean(calls):.1f}, p90 {p90(calls)}")
    print(f"LLM calls total:   ~{st.mean(calls) * sims:.0f} (p90 bound {p90(calls) * sims})")
    print(f"Cost per sim:      mean ${st.mean(costs):.4f}, p90 ${p90(costs):.4f}")
    print(f"Cost total:        ~${st.mean(costs) * sims:.2f} (p90 bound ${p90(costs) * sims:.2f}), uncached, excl. judges")


if __name__ == "__main__":
    main()
