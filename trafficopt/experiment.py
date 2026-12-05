"""Run a scenario and compare every strategy on it."""

import time

from .algorithms import ALGORITHMS
from .network import grid_city
from .problem import Problem, generate_demand


def build_problem(size=7, vehicles=3500, compliance=1.0, seed=1, closure=False):
    network = grid_city(size, seed)
    if closure:
        # close the central main-road segment (simulated accident)
        centre = (size // 2) * size + size // 2
        network = network.with_closure(centre - 1, centre)
    groups = generate_demand(size, vehicles, compliance=compliance, seed=seed)
    return Problem(network, groups)


def compare(problem, seed=1, generations=150):
    results = {}
    for key, (name, algorithm) in ALGORITHMS.items():
        history = []
        start = time.perf_counter()
        assignment = algorithm(problem, seed=seed, generations=generations, history=history)
        seconds = time.perf_counter() - start
        results[key] = {
            "name": name,
            "assignment": assignment,
            "cost": problem.cost(assignment),
            "metrics": problem.metrics(assignment),
            "volumes": problem.volumes(assignment),
            "runtime_s": seconds,
            "history": history,
        }
    return results
