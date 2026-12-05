"""Synthetic city road network and the road congestion model."""

import random
from dataclasses import dataclass

# road type: (speed in km/h, capacity in vehicles per hour per direction)
ROAD_TYPES = {
    "main": (50.0, 1800),
    "secondary": (40.0, 900),
    "residential": (30.0, 350),
}
BLOCK_KM = 0.5


@dataclass(frozen=True)
class Road:
    id: int
    start: int
    end: int
    kind: str
    length_km: float
    capacity: int
    free_time: float  # minutes with an empty road

    def travel_time(self, volume):
        """BPR (Bureau of Public Roads) delay function, in minutes."""
        return self.free_time * (1.0 + 0.15 * (volume / self.capacity) ** 4)


class Network:
    def __init__(self, nodes, roads):
        self.nodes = nodes  # list of (x, y)
        self.roads = roads
        self.outgoing = [[] for _ in nodes]
        for road in roads:
            self.outgoing[road.start].append(road)

    def with_closure(self, a, b):
        """Return a copy of the network with the road between a and b closed."""
        kept = [r for r in self.roads if {r.start, r.end} != {a, b}]
        if len(kept) == len(self.roads):
            raise ValueError(f"no road between nodes {a} and {b}")
        renumbered = [
            Road(i, r.start, r.end, r.kind, r.length_km, r.capacity, r.free_time)
            for i, r in enumerate(kept)
        ]
        return Network(self.nodes, renumbered)


def grid_city(size=7, seed=1):
    """Build a size x size grid city.

    The middle row and column are main roads, every second other line is a
    secondary road and the rest are residential streets. A small random
    variation in length keeps routes from tying exactly.
    """
    if size < 3:
        raise ValueError("size must be at least 3")
    rng = random.Random(seed)
    middle = size // 2

    def kind_of(line):
        if line == middle:
            return "main"
        return "secondary" if (line - middle) % 2 == 0 else "residential"

    nodes = [(x, y) for y in range(size) for x in range(size)]
    roads = []

    def connect(a, b, kind):
        length = BLOCK_KM * rng.uniform(0.9, 1.15)
        speed, capacity = ROAD_TYPES[kind]
        minutes = length / speed * 60.0
        for start, end in ((a, b), (b, a)):
            roads.append(Road(len(roads), start, end, kind, length, capacity, minutes))

    for y in range(size):
        for x in range(size):
            node = y * size + x
            if x + 1 < size:
                connect(node, node + 1, kind_of(y))
            if y + 1 < size:
                connect(node, node + size, kind_of(x))
    return Network(nodes, roads)
