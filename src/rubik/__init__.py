"""rubik — an educational Rubik's Cube toolkit.

The package is organised as a learning path; read the modules roughly in this order:

1. ``rubik.geometry`` / ``rubik.cube`` — how a physical cube becomes data (state modeling).
2. ``rubik.notation``                  — Singmaster notation, algorithms as data.
3. ``rubik.render``                    — looking at a state (terminal + HTML visualization).
4. ``rubik.cubie``                     — a second, more compact model; group-theory invariants.
5. ``rubik.search``                    — generic search engines: BFS, IDDFS, IDA*.
6. ``rubik.kociemba``                  — coordinates, move tables, pruning tables, two-phase solver.
7. ``rubik.cfop``                      — the human method: Cross, F2L, OLL, PLL, with explanations.
"""

__version__ = "0.1.0"
