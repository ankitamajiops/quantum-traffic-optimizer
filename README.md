# Collective Traffic Distribution Optimization Using Quantum-Inspired Metaheuristic Algorithms

Navigation apps can send many drivers to the same alternative road and congest it.
This prototype assigns routes to groups of vehicles **together**, minimising the
cost to the whole road network.

> Prototype on a **synthetic** city with synthetic demand. It does not use live
> traffic data and says nothing about how Google Maps, Waze or Mappls actually route.

## Run it

Needs Python 3.9 or newer. No packages to install.

```bash
python run.py                      # dashboard at http://127.0.0.1:8000
python run.py serve --port 8080    # use another port
python run.py compare --closure    # one comparison, with a central road closed
python run.py benchmark            # average of 10 scenarios (about 20 s)
python run.py monitor              # re-optimise over a changing morning
python -m unittest -v              # tests
```

On macOS or Linux, use `python3` if `python` is not found. On Windows, `py` also works.

## How it works

| Step | Implementation | File |
|---|---|---|
| 1. Data collection | Synthetic 7x7 road grid and commuter demand | `trafficopt/network.py`, `problem.py` |
| 2. Traffic analysis | BPR delay function; up to 5 alternative routes (Yen), at most 1.6x the shortest free-flow time | `routing.py`, `problem.py` |
| 3. Optimisation | Quantum-inspired evolutionary algorithm with local search | `algorithms.py` |
| 4. Route distribution | One route per vehicle group; some drivers may ignore advice | `problem.py` |
| 5. Monitoring | Warm-started re-optimisation as demand and closures change | `monitor.py` |

**Road delay:** `t = t0 * (1 + 0.15 * (volume / capacity)^4)`

**Objective:** total vehicle-minutes, plus a penalty (weight 10) for traffic above
60% of capacity on residential streets.

**Quantum-inspired search:** each vehicle group has a vector of amplitudes over its
routes; squared amplitudes are probabilities. Each generation samples assignments,
scores them, rotates the amplitudes towards good solutions and keeps a minimum
probability on every route. The best solution is periodically refined by local
search. It runs on a normal computer; no quantum hardware is used.

**Strategies compared**

- *Shortest path*: everyone takes the empty-road shortest route.
- *Uncoordinated rerouting*: drivers react to the same traffic snapshot (a simplified model).
- *Greedy coordinated*: groups are added one at a time at the lowest added cost.
- *Greedy + local search*: greedy, then single-group moves until none helps.
- *Quantum-inspired*: the proposed method.

## Results

`python run.py benchmark` (3,500 vehicles/hour, full compliance). Timings vary by machine.

```
Mean of 10 scenarios
strategy                            avg min    congested  resid. over     max load      balance   extra km %   seconds
Shortest path                         14.48         9.90         4.00         2.96         0.18         0.00      0.00
Uncoordinated rerouting                7.23         9.90         4.90         2.08         0.28        -1.15      0.00
Greedy coordinated                     6.00        10.30         6.20         1.41         0.35         1.14      0.00
Greedy + local search                  5.90         8.60         4.60         1.35         0.38         3.10      0.01
Quantum-inspired (proposed)            5.99         8.60         4.60         1.36         0.39         4.46      1.00
QIEA without local search              6.20         9.30         5.30         1.38         0.37         5.70      0.98

Objective cost relative to the proposed method (above 0% = worse):
  Shortest path                   +634.61%
  Uncoordinated rerouting         +107.22%
  Greedy coordinated                +7.03%
  Greedy + local search             -0.76%
  Quantum-inspired (proposed)       +0.00%
  QIEA without local search         +3.78%
```

### What this shows

- Coordinated methods gave lower average travel time than shortest path and the
  uncoordinated model in this benchmark.
- **Greedy + local search did slightly better than the quantum-inspired method and
  ran much faster.** On this problem the quantum-inspired search has not shown an
  advantage; most of its gain comes from local search.
- Spreading traffic costs extra distance, and a lower total cost does not guarantee
  fewer overloaded residential streets. Compare that column with shortest path.
- Results depend on the synthetic network and on the chosen penalty weight.

## Limitations and next steps

- [ ] Import a real road network from OpenStreetMap
- [ ] Use real traffic datasets and calibrate road capacities
- [ ] Add machine-learning congestion prediction (not implemented)
- [ ] Model traffic over time (the current model is static, one hour at a time)
- [ ] Test larger networks, where metaheuristics may or may not pay off
- [ ] Compare against a classical genetic algorithm and a user-equilibrium solver
- [ ] Emergency vehicle priority and signal integration

## Project layout

```
run.py              command line entry point
trafficopt/         simulator, routing, optimisers, web server
web/index.html      dashboard
tests/              unit tests
```
