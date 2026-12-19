"""Print pass^k (and pass@k for contrast) per task and overall for a tau2 results file.

Uses the repo's own pass_hat_k from tau2.metrics.agent_metrics, so the numbers
match `tau2 view`. Runs offline.

  uv run python ../lab1-first-run/passk.py data/simulations/lab1-airline/results.json
  uv run python ../lab1-first-run/passk.py \
      data/tau2/results/final/gpt-4.1-2025-04-14_airline_default_gpt-4.1-2025-04-14_4trials.json
"""
import json
import math
import sys
from collections import defaultdict

from tau2.metrics.agent_metrics import pass_hat_k


def pass_at_k(n: int, c: int, k: int) -> float:
    """Chance that at least one of k sampled trials succeeds (Codex-style pass@k)."""
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def main(path: str) -> None:
    data = json.load(open(path))
    by_task = defaultdict(list)
    for sim in data["simulations"]:
        reward = (sim.get("reward_info") or {}).get("reward")
        if reward is None:  # infra error / unscored: not a zero
            continue
        by_task[sim["task_id"]].append(1 if reward >= 1.0 - 1e-6 else 0)
    n = min(len(v) for v in by_task.values())
    print(f"{len(by_task)} tasks, {n} scored trials each (min)\n")
    print(f"{'task':>10} {'trials':>8}  successes   (first 15 tasks)")
    for tid, r in sorted(by_task.items(), key=lambda x: str(x[0]))[:15]:
        print(f"{str(tid)[:10]:>10} {''.join(map(str, r)):>8}  {sum(r)}/{len(r)}")
    print()
    for k in range(1, n + 1):
        ph = sum(pass_hat_k(len(r), sum(r), k) for r in by_task.values()) / len(by_task)
        pa = sum(pass_at_k(len(r), sum(r), k) for r in by_task.values()) / len(by_task)
        print(f"k={k}:  pass^{k} = {ph:.3f}   pass@{k} = {pa:.3f}")


if __name__ == "__main__":
    main(sys.argv[1])
