import unittest

from trafficopt.algorithms import ALGORITHMS, local_search, quantum_inspired_optimize, shortest_path_assignment
from trafficopt.experiment import build_problem
from trafficopt.network import grid_city
from trafficopt.routing import k_shortest_paths
from trafficopt.server import simulate


class NetworkTests(unittest.TestCase):
    def test_grid_size(self):
        network = grid_city(5)
        self.assertEqual(len(network.nodes), 25)
        self.assertEqual(len(network.roads), 80)

    def test_delay_grows_with_volume(self):
        road = grid_city(5).roads[0]
        self.assertAlmostEqual(road.travel_time(0), road.free_time)
        self.assertGreater(road.travel_time(road.capacity * 2), road.travel_time(road.capacity))

    def test_closure_removes_both_directions(self):
        network = grid_city(5)
        self.assertEqual(len(network.with_closure(0, 1).roads), len(network.roads) - 2)
        with self.assertRaises(ValueError):
            network.with_closure(0, 24)


class RoutingTests(unittest.TestCase):
    def test_routes_are_connected_distinct_and_ordered(self):
        network = grid_city(5)
        cost = [r.free_time for r in network.roads]
        paths = k_shortest_paths(network, 0, 24, cost, 5)
        self.assertEqual(len(set(paths)), 5)
        totals = [sum(cost[r] for r in p) for p in paths]
        self.assertEqual(totals, sorted(totals))
        for path in paths:
            nodes = [0] + [network.roads[r].end for r in path]
            self.assertEqual([network.roads[r].start for r in path], nodes[:-1])
            self.assertEqual(nodes[-1], 24)
            self.assertEqual(len(nodes), len(set(nodes)))


class OptimiserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.problem = build_problem(vehicles=2000, seed=3)

    def test_every_strategy_returns_valid_assignment(self):
        for _, algorithm in ALGORITHMS.values():
            choice = algorithm(self.problem, generations=5, seed=1)
            self.assertEqual(len(choice), len(self.problem.groups))
            for c, routes in zip(choice, self.problem.routes):
                self.assertTrue(0 <= c < len(routes))

    def test_vehicle_total(self):
        self.assertEqual(sum(g.vehicles for g in self.problem.groups), 2000)

    def test_optimiser_beats_shortest_path(self):
        best = quantum_inspired_optimize(self.problem, generations=20)
        self.assertLess(self.problem.cost(best), self.problem.cost(shortest_path_assignment(self.problem)))

    def test_same_seed_same_answer(self):
        a = quantum_inspired_optimize(self.problem, generations=10, seed=7)
        b = quantum_inspired_optimize(self.problem, generations=10, seed=7)
        self.assertEqual(a, b)

    def test_local_search_never_worse(self):
        start = shortest_path_assignment(self.problem)
        self.assertLessEqual(self.problem.cost(local_search(self.problem, start)), self.problem.cost(start))

    def test_zero_compliance_changes_nothing(self):
        problem = build_problem(vehicles=1000, compliance=0.0)
        best = quantum_inspired_optimize(problem, generations=5)
        self.assertEqual(best, shortest_path_assignment(problem))


class ServerTests(unittest.TestCase):
    def test_rejects_bad_input(self):
        for query in ({"vehicles": ["1"]}, {"compliance": ["2"]}, {"seed": ["abc"]}, {"compliance": ["nan"]}):
            with self.assertRaises(ValueError):
                simulate(query)


if __name__ == "__main__":
    unittest.main()
