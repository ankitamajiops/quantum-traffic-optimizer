"""Shortest paths (Dijkstra) and alternative routes (Yen's algorithm)."""

import heapq


def shortest_path(network, origin, destination, cost, banned_roads=(), banned_nodes=()):
    """Return the cheapest route as a tuple of road ids, or None."""
    queue = [(0.0, origin, ())]
    best = {origin: 0.0}
    while queue:
        total, node, path = heapq.heappop(queue)
        if node == destination:
            return path
        if total > best[node]:
            continue
        for road in network.outgoing[node]:
            if road.id in banned_roads or road.end in banned_nodes:
                continue
            candidate = total + cost[road.id]
            if candidate < best.get(road.end, float("inf")):
                best[road.end] = candidate
                heapq.heappush(queue, (candidate, road.end, path + (road.id,)))
    return None


def k_shortest_paths(network, origin, destination, cost, k):
    """Yen's algorithm: up to k loop-free routes, cheapest first."""
    first = shortest_path(network, origin, destination, cost)
    if first is None:
        return []
    found = [first]
    candidates = []
    seen = {first}
    while len(found) < k:
        previous = found[-1]
        for i in range(len(previous)):
            root = previous[:i]
            spur = network.roads[previous[i]].start
            banned_roads = {p[i] for p in found if p[:i] == root}
            banned_nodes = {network.roads[r].start for r in root}
            tail = shortest_path(network, spur, destination, cost, banned_roads, banned_nodes)
            if tail is None:
                continue
            path = root + tail
            if path not in seen:
                seen.add(path)
                heapq.heappush(candidates, (sum(cost[r] for r in path), path))
        if not candidates:
            break
        found.append(heapq.heappop(candidates)[1])
    return found
