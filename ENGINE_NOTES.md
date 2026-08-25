# Engine implementation notes

## Decision: pure Python (C++/pybind11 deferred)

The spec asks for C++ engines exposed to Python via pybind11, with a documented fallback if that path is too costly for the deployment environment.

On the development machine used for this project:

- Python 3.13 is available
- **No C++ compiler** (`cl`, `g++`) is on PATH
- **CMake is not installed**

Building a pybind11 extension locally (and later on Render/Railway free tier) would require installing a compiler toolchain, CMake, and matching Python development headers. That is disproportionate to the goal of snapshot-correct, unit-tested algorithm engines.

**Chosen path:** the same snapshot contracts and algorithms are implemented as **pure Python functions** in `src/algo_observatory/engines/`. FastAPI will import them as a normal package and never see a language boundary.

## Tradeoffs

- **Lost:** a C++ skill showcase and possible speedups on huge graphs (irrelevant for textbook-sized demos).
- **Gained:** one-command tests (`pytest`), no native build in CI, identical logic on Windows/Linux, trivial Render deploy.

## Revisit

If a compiler is added later, the Python functions are the reference. A pybind11 module should match these snapshot schemas byte-for-byte (same event order, same tie-break rules) and be swapped behind the same import surface.

## Tie-break / policy notes (engines)

- Round Robin: FIFO ready queue; arrivals at time `t` enqueue *before* a process whose quantum expires at `t` is requeued; same-time arrivals sorted by `pid`.
- Priority: **higher integer = higher priority**; ties by earlier arrival, then `pid`.
- MLFQ: new jobs enter queue 0 (highest); full quantum without completion demotes one level; optional aging boost.
- Dijkstra: non-negative weights; `None` in snapshots means ∞.
- Distance Vector: **synchronous** Bellman-Ford neighbor exchange (all nodes use the previous round’s tables).
