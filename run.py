"""Command line entry point. Run `python run.py --help`."""

import argparse
import statistics
import time

from trafficopt.algorithms import ALGORITHMS, quantum_inspired_optimize
from trafficopt.experiment import build_problem, compare
from trafficopt import monitor
from trafficopt.server import serve

COLUMNS = [
    ("avg_travel_time_min", "avg min"),
    ("congested_roads", "congested"),
    ("residential_overloaded", "resid. over"),
    ("max_load_ratio", "max load"),
    ("load_balance_index", "balance"),
    ("extra_distance_pct", "extra km %"),
]


def print_table(rows):
    print(f"{'strategy':30}" + "".join(f"{title:>13}" for _, title in COLUMNS) + f"{'seconds':>10}")
    for name, metrics, seconds in rows:
        cells = "".join(f"{metrics[key]:13.2f}" for key, _ in COLUMNS)
        print(f"{name:30}{cells}{seconds:10.2f}")


def command_compare(args):
    problem = build_problem(
        vehicles=args.vehicles, compliance=args.compliance, seed=args.seed, closure=args.closure
    )
    results = compare(problem, seed=args.seed)
    print_table([(r["name"], r["metrics"], r["runtime_s"]) for r in results.values()])


def command_benchmark(args):
    """Average over several random scenarios, including an ablation."""
    collected = {}
    for seed in range(1, args.seeds + 1):
        problem = build_problem(vehicles=args.vehicles, compliance=args.compliance, seed=seed)
        results = compare(problem, seed=seed)
        for r in results.values():
            collected.setdefault(r["name"], []).append((r["metrics"], r["runtime_s"], r["cost"]))
        ablations = {
            "QIEA without local search": lambda: quantum_inspired_optimize(
                problem, seed=seed, use_local_search=False
            ),
        }
        for name, ablation in ablations.items():
            start = time.perf_counter()
            choice = ablation()
            seconds = time.perf_counter() - start
            collected.setdefault(name, []).append(
                (problem.metrics(choice), seconds, problem.cost(choice))
            )
        print(f"finished scenario {seed}/{args.seeds}", flush=True)
    rows = []
    for name, runs in collected.items():
        mean = {key: statistics.mean(m[key] for m, _, _ in runs) for key, _ in COLUMNS}
        rows.append((name, mean, statistics.mean(s for _, s, _ in runs)))
    print(f"\nMean of {args.seeds} scenarios")
    print_table(rows)
    reference = [c for _, _, c in collected[ALGORITHMS["quantum_inspired"][0]]]
    print("\nObjective cost relative to the proposed method (above 0% = worse):")
    for name, runs in collected.items():
        gap = statistics.mean(100 * (c / q - 1) for (_, _, c), q in zip(runs, reference))
        print(f"  {name:30}{gap:+9.2f}%")


def command_monitor(args):
    print(f"{'time':18}{'vehicles':>9}{'shortest avg min':>19}{'optimised avg min':>20}")
    for row in monitor.run(seed=args.seed):
        print(
            f"{row['time']:18}{row['vehicles']:9d}"
            f"{row['shortest']['avg_travel_time_min']:19.2f}"
            f"{row['optimised']['avg_travel_time_min']:20.2f}"
        )


def main():
    parser = argparse.ArgumentParser(description="Collective traffic distribution optimiser")
    commands = parser.add_subparsers(dest="command")

    web = commands.add_parser("serve", help="start the web dashboard (default)")
    web.add_argument("--port", type=int, default=8000)

    for name, text in (("compare", "compare strategies once"), ("benchmark", "average many scenarios")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("--vehicles", type=int, default=3500)
        sub.add_argument("--compliance", type=float, default=1.0)
        if name == "compare":
            sub.add_argument("--seed", type=int, default=1)
            sub.add_argument("--closure", action="store_true", help="close a central road")
        else:
            sub.add_argument("--seeds", type=int, default=10)

    live = commands.add_parser("monitor", help="re-optimise over a changing morning")
    live.add_argument("--seed", type=int, default=1)

    args = parser.parse_args()
    if args.command == "compare":
        command_compare(args)
    elif args.command == "benchmark":
        command_benchmark(args)
    elif args.command == "monitor":
        command_monitor(args)
    else:
        serve(getattr(args, "port", 8000))


if __name__ == "__main__":
    main()
