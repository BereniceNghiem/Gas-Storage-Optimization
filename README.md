# Gas Storage Optimization

A Python implementation of natural gas storage valuation and schedule optimization.

The project models several types of storage facilities and determines an optimal daily injection and withdrawal schedule from a forward price curve.

## Features

- Salt cavern storage with constant injection and withdrawal rates
- Depleted gas fields with inventory-dependent ratchets
- LNG storage with continuous inventory and daily boil-off
- Schedule legality and cash-flow calculations
- Backward reachability analysis
- Naive and memory-efficient dynamic programming
- Sliding-window dynamic programming
- Linear programming for salt caverns and LNG tanks
- Mixed-integer linear programming for ratcheted storage facilities

## Optimization methods

The project implements several approaches:

- Dynamic programming for discrete storage facilities
- An optimized DP using monotonic sliding windows
- Linear programming with HiGHS
- Mixed-integer programming for inventory-dependent rate limits

Each solver returns the optimal intrinsic value and a legal schedule of daily storage movements.

## Technologies

- Python
- PuLP
- HiGHS
- Pytest

## Project structure

```text
gas_storage/
├── curve.py
├── facility.py
├── schedule.py
└── solvers.py
