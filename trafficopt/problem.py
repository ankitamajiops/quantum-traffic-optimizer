"""Travel demand, candidate routes and the network-wide objective."""

import random
from dataclasses import dataclass

from .routing import k_shortest_paths


@dataclass(frozen=True)
class Group:
    """A batch of vehicles that share an origin, destination and route."""

    origin: int
    destination: int
    vehicles: int
    compliant: bool  # False: ignores advice and takes the usual shortest route


def generate_demand(size, vehicles=3500, group_size=25, compliance=1.0, seed=1):
    """Commuter-style demand: mostly from the west side to the east side."""
    if vehicles <= 0 or group_size <= 0:
        raise ValueError("vehicles and group_size must be positive")
    if not 0.0 <= compliance <= 1.0:
        raise ValueError("compliance must be between 0 and 1")
    rng = random.Random(seed)
    middle = size // 2

    def node(x, y):
        return y * size + x

    corridors = [
        (node(0, y1), node(size - 1, y2))
        for y1 in (middle - 1, middle, middle + 1)
        for y2 in (middle - 1, middle, middle + 1)
    ]
    trips = []
    remaining = vehicles
    while remaining > 0:
        count = min(group_size, remaining)
        remaining -= count
        if rng.random() < 0.75:
            origin, destination = rng.choice(corridors)
        else:
            origin, destination = rng.sample(range(size * size), 2)
        trips.append((origin, destination, count))
    order = list(range(len(trips)))
    rng.shuffle(order)
    followers = set(order[: round(compliance * len(trips))])
    return [Group(o, d, c, i in followers) for i, (o, d, c) in enumerate(trips)]


class Problem:
    """Choose one candidate route per group to minimise the network cost.

    cost = total vehicle-minutes
           + residential_penalty * vehicle-minutes spent above 60% of the
             capacity of residential streets
    """

    def __init__(self, network, groups, k=5, max_detour=1.6, residential_penalty=10.0):
        self.network = network
        self.groups = groups
        self.residential_penalty = residential_penalty
        free = [road.free_time for road in network.roads]
        cache = {}
        self.routes = []
        for group in groups:
            key = (group.origin, group.destination)
            if key not in cache:
                paths = k_shortest_paths(network, *key, free, k)
                if not paths:
                    raise ValueError(f"no route from {key[0]} to {key[1]}")
                limit = max_detour * sum(free[r] for r in paths[0])
                cache[key] = [p for p in paths if sum(free[r] for r in p) <= limit]
            # non-compliant drivers only have their shortest route
            self.routes.append(cache[key] if group.compliant else cache[key][:1])

    def volumes(self, assignment):
        volume = [0] * len(self.network.roads)
        for group, routes, choice in zip(self.groups, self.routes, assignment):
            for road in routes[choice]:
                volume[road] += group.vehicles
        return volume

    def road_cost(self, road_id, volume):
        if volume == 0:
            return 0.0
        road = self.network.roads[road_id]
        cost = volume * road.travel_time(volume)
        if road.kind == "residential":
            excess = volume - 0.6 * road.capacity
            if excess > 0:
                cost += self.residential_penalty * excess * road.travel_time(volume)
        return cost

    def cost(self, assignment):
        return sum(self.road_cost(i, v) for i, v in enumerate(self.volumes(assignment)))

    def metrics(self, assignment):
        volume = self.volumes(assignment)
        roads = self.network.roads
        times = [r.travel_time(v) for r, v in zip(roads, volume)]
        total = sum(v * t for v, t in zip(volume, times))
        vehicles = sum(g.vehicles for g in self.groups)
        ratios = [v / r.capacity for r, v in zip(roads, volume)]
        used = [x for x in ratios if x > 0]
        # Jain's index: 1.0 means all used roads are equally loaded
        balance = sum(used) ** 2 / (len(used) * sum(x * x for x in used)) if used else 1.0
        free_best = sum(
            g.vehicles * sum(roads[r].free_time for r in routes[0])
            for g, routes in zip(self.groups, self.routes)
        )
        distance = sum(v * r.length_km for r, v in zip(roads, volume))
        shortest_distance = sum(
            g.vehicles * sum(roads[r].length_km for r in routes[0])
            for g, routes in zip(self.groups, self.routes)
        )
        return {
            "avg_travel_time_min": total / vehicles,
            "total_vehicle_hours": total / 60.0,
            "congested_roads": sum(x > 1.0 for x in ratios),
            "max_load_ratio": max(ratios),
            "residential_overloaded": sum(
                r.kind == "residential" and x > 1.0 for r, x in zip(roads, ratios)
            ),
            "load_balance_index": balance,
            "delay_vs_empty_road": total / free_best,
            "extra_distance_pct": 100.0 * (distance / shortest_distance - 1.0),
        }
