"""Continuous monitoring: re-optimise as demand changes and a road closes."""

from .algorithms import quantum_inspired_optimize, shortest_path_assignment
from .network import grid_city
from .problem import Problem, generate_demand

# (label, vehicles per hour, central road closed)
TIMELINE = [
    ("07:00 early", 2000, False),
    ("08:00 rush", 3500, False),
    ("08:30 accident", 3500, True),
    ("09:30 cleared", 2500, False),
]


def run(size=7, seed=1, generations=60):
    """Return one result per time step.

    Each step warm-starts from the route chosen for the same origin and
    destination in the previous step.
    """
    rows = []
    memory = {}  # (origin, destination) -> list of previously chosen routes
    for label, vehicles, closed in TIMELINE:
        network = grid_city(size, seed)
        if closed:
            centre = (size // 2) * size + size // 2
            network = network.with_closure(centre - 1, centre)
        problem = Problem(network, generate_demand(size, vehicles, seed=seed))

        def signature(route):
            return tuple((network.roads[r].start, network.roads[r].end) for r in route)

        used = {}
        initial = []
        for group, routes in zip(problem.groups, problem.routes):
            key = (group.origin, group.destination)
            previous = memory.get(key, [])
            n = used.get(key, 0)
            used[key] = n + 1
            options = [signature(r) for r in routes]
            wanted = previous[n % len(previous)] if previous else None
            initial.append(options.index(wanted) if wanted in options else 0)

        best = quantum_inspired_optimize(
            problem, initial=initial, generations=generations, seed=seed
        )
        memory = {}
        for group, routes, choice in zip(problem.groups, problem.routes, best):
            memory.setdefault((group.origin, group.destination), []).append(signature(routes[choice]))

        rows.append({
            "time": label,
            "vehicles": vehicles,
            "closed": closed,
            "shortest": problem.metrics(shortest_path_assignment(problem)),
            "optimised": problem.metrics(best),
        })
    return rows
