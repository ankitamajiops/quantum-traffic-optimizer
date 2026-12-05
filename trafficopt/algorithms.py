"""Route assignment strategies: three baselines and the proposed optimiser."""

import math
import random


def shortest_path_assignment(problem, **_):
    """Everyone takes the shortest route on an empty road."""
    return [0] * len(problem.groups)


def navigation_app_assignment(problem, rounds=10, reroute_share=0.5, seed=1, **_):
    """Simplified model of uncoordinated rerouting.

    Each round, drivers see the same traffic snapshot and a share of them
    switch to whichever route looked fastest in it. Nobody accounts for the
    others who are switching at the same moment. This is an illustrative
    model, not the algorithm of any real navigation product.
    """
    rng = random.Random(seed)
    choice = [0] * len(problem.groups)
    for _round in range(rounds):
        volume = problem.volumes(choice)
        times = [r.travel_time(v) for r, v in zip(problem.network.roads, volume)]
        for i, routes in enumerate(problem.routes):
            if len(routes) > 1 and rng.random() < reroute_share:
                choice[i] = min(range(len(routes)), key=lambda j: sum(times[r] for r in routes[j]))
    return choice


def _move_delta(problem, volume, i, old, new):
    """Change in cost if group i moves from route `old` to route `new`."""
    count = problem.groups[i].vehicles
    old_roads, new_roads = set(problem.routes[i][old]), set(problem.routes[i][new])
    delta = 0.0
    for r in old_roads - new_roads:
        delta += problem.road_cost(r, volume[r] - count) - problem.road_cost(r, volume[r])
    for r in new_roads - old_roads:
        delta += problem.road_cost(r, volume[r] + count) - problem.road_cost(r, volume[r])
    return delta


def local_search(problem, assignment, max_passes=20):
    """Move one group at a time while that lowers the network cost."""
    choice = list(assignment)
    volume = problem.volumes(choice)
    for _ in range(max_passes):
        improved = False
        for i, routes in enumerate(problem.routes):
            for j in range(len(routes)):
                if j != choice[i] and _move_delta(problem, volume, i, choice[i], j) < -1e-7:
                    for r in routes[choice[i]]:
                        volume[r] -= problem.groups[i].vehicles
                    for r in routes[j]:
                        volume[r] += problem.groups[i].vehicles
                    choice[i] = j
                    improved = True
        if not improved:
            break
    return choice


def greedy_assignment(problem, **_):
    """Add groups one by one on the route with the lowest added network cost."""
    volume = [0] * len(problem.network.roads)
    choice = []
    for group, routes in zip(problem.groups, problem.routes):
        def added(j):
            return sum(
                problem.road_cost(r, volume[r] + group.vehicles) - problem.road_cost(r, volume[r])
                for r in routes[j]
            )

        best = min(range(len(routes)), key=added)
        choice.append(best)
        for r in routes[best]:
            volume[r] += group.vehicles
    return choice


def greedy_local_assignment(problem, **_):
    """Greedy assignment followed by local search: a strong classical baseline."""
    return local_search(problem, greedy_assignment(problem))


def quantum_inspired_optimize(
    problem,
    population=16,
    generations=150,
    rotation=0.04,
    floor=0.01,
    refine_every=10,
    use_local_search=True,
    initial=None,
    seed=1,
    history=None,
    **_,
):
    """Quantum-inspired evolutionary algorithm (QIEA) for route assignment.

    Every individual holds, for each group, a vector of amplitudes over its
    candidate routes. The squared amplitudes are selection probabilities.

    1. observe:  collapse each vector into one concrete route
    2. evaluate: compute the network cost of that assignment
    3. rotate:   turn the amplitudes towards the best known assignment
    4. floor:    keep every probability above a minimum (keeps exploring)
    5. migrate:  periodically refine the best solution with local search

    It runs on an ordinary computer; no quantum hardware is involved.
    `initial` warm-starts the search, e.g. after traffic conditions change.
    """
    rng = random.Random(seed)
    sizes = [len(routes) for routes in problem.routes]
    amplitudes = [[[1.0 / math.sqrt(n)] * n for n in sizes] for _ in range(population)]

    best = list(initial) if initial else shortest_path_assignment(problem)
    best = [c if c < n else 0 for c, n in zip(best, sizes)]
    best_cost = problem.cost(best)
    personal = [(best_cost, best)] * population

    for generation in range(generations):
        for p in range(population):
            qubits = amplitudes[p]
            observed = [
                0 if n == 1 else rng.choices(range(n), weights=[a * a for a in q])[0]
                for q, n in zip(qubits, sizes)
            ]
            cost = problem.cost(observed)
            if cost < personal[p][0]:
                personal[p] = (cost, observed)
            if cost < best_cost:
                best_cost, best = cost, observed

            # half the population follows its own best, half the global best
            guide = best if p % 2 == 0 else personal[p][1]
            for q, target, n in zip(qubits, guide, sizes):
                if n == 1:
                    continue
                # rotate the unit vector by `rotation` radians towards `target`
                angle = math.acos(min(1.0, q[target]))
                if angle > 1e-9:
                    new_angle = max(0.0, angle - rotation * math.pi)
                    scale = math.sin(new_angle) / math.sin(angle)
                    for j in range(n):
                        if j != target:
                            q[j] *= scale
                    q[target] = math.cos(new_angle)
                probs = [max(a * a, floor) for a in q]
                total = sum(probs)
                for j in range(n):
                    q[j] = math.sqrt(probs[j] / total)

        if use_local_search and (generation + 1) % refine_every == 0:
            refined = local_search(problem, best)
            cost = problem.cost(refined)
            if cost < best_cost:
                best_cost, best = cost, refined
        if history is not None:
            history.append(best_cost)

    if use_local_search:
        best = local_search(problem, best)
        if history is not None:
            history.append(problem.cost(best))
    return best


ALGORITHMS = {
    "shortest_path": ("Shortest path", shortest_path_assignment),
    "navigation_app": ("Uncoordinated rerouting", navigation_app_assignment),
    "greedy": ("Greedy coordinated", greedy_assignment),
    "greedy_local": ("Greedy + local search", greedy_local_assignment),
    "quantum_inspired": ("Quantum-inspired (proposed)", quantum_inspired_optimize),
}
