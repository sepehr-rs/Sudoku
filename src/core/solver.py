# core/solver.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

"""A small constraint solver used to guarantee unique puzzles.

The generic backtracking solver shipped with ``sudoku-engine`` only checks
Killer cage sums on a *complete* board and has no propagation, which makes
it far too slow for Jigsaw and Killer puzzles with many empty cells.  This
solver uses bitmask candidates with naked/hidden-single propagation and, for
Killer, prunes candidates using the cage sums as soon as a cage changes.

Cells are addressed as ``(row, col)`` in the public API.
"""

from __future__ import annotations

import random
import time
from collections import deque
from functools import lru_cache
from itertools import combinations
from typing import Iterable, Sequence

Cell = tuple[int, int]
Grid = Sequence[Sequence[int | None]]


class BudgetExceeded(Exception):
    """Raised when a search runs past its node budget."""


@lru_cache(maxsize=None)
def _cage_combos(size: int, count: int, total: int) -> tuple[int, ...]:
    """Bitmasks of every set of `count` distinct digits 1..size summing to `total`.

    Digit ``d`` is stored as bit ``d - 1``.
    """
    masks = []
    for combo in combinations(range(1, size + 1), count):
        if sum(combo) == total:
            mask = 0
            for d in combo:
                mask |= 1 << (d - 1)
            masks.append(mask)
    return tuple(masks)


class _Search:
    __slots__ = ("limit", "max_nodes", "nodes", "found", "first")

    def __init__(self, limit: int, max_nodes: int | None):
        self.limit = limit
        self.max_nodes = max_nodes
        self.nodes = 0
        self.found = 0
        self.first: list[int] | None = None


class SudokuSolver:
    """Solver for Sudoku-like puzzles built from groups of distinct digits.

    Args:
        size: Board dimension N (digits are 1..N).
        units: Groups of exactly N cells that must each contain every digit
            exactly once (rows, columns, boxes, jigsaw regions, ...).
        cages: Optional ``(cells, target)`` pairs. Cells in a cage must be
            distinct and sum to ``target`` (Killer Sudoku).
    """

    def __init__(
        self,
        size: int,
        units: Iterable[Iterable[Cell]],
        cages: Iterable[tuple[Iterable[Cell], int]] = (),
    ):
        self.n = size
        self.total_cells = size * size
        self.full = (1 << size) - 1

        self.units = [tuple(r * size + c for r, c in unit) for unit in units]
        self.cages = [
            (tuple(r * size + c for r, c in cells), target) for cells, target in cages
        ]

        peers: list[set[int]] = [set() for _ in range(self.total_cells)]
        self.units_of: list[list[int]] = [[] for _ in range(self.total_cells)]
        self.cage_of = [-1] * self.total_cells

        for u, unit in enumerate(self.units):
            for i in unit:
                self.units_of[i].append(u)
                peers[i].update(unit)
        for k, (cells, _target) in enumerate(self.cages):
            for i in cells:
                self.cage_of[i] = k
                peers[i].update(cells)
        for i, group in enumerate(peers):
            group.discard(i)
        self.peers = [tuple(p) for p in peers]

    #  Public API

    def count_solutions(
        self, grid: Grid, limit: int = 2, max_nodes: int | None = None
    ) -> int:
        """Count solutions, stopping at `limit`. May raise BudgetExceeded."""
        return self._run(grid, limit, max_nodes).found

    def is_unique(self, grid: Grid, max_nodes: int | None = None) -> bool:
        """True only when the grid is *proven* to have exactly one solution.

        If the search budget runs out this returns False, so callers that
        use it to decide whether a clue can be removed stay on the safe side.
        """
        try:
            return self.count_solutions(grid, 2, max_nodes) == 1
        except BudgetExceeded:
            return False

    def solve(self, grid: Grid, max_nodes: int | None = None) -> list[list[int]] | None:
        search = self._run(grid, 1, max_nodes)
        if search.first is None:
            return None
        n = self.n
        return [
            [search.first[r * n + c].bit_length() for c in range(n)] for r in range(n)
        ]

    #  Internals

    def _run(self, grid: Grid, limit: int, max_nodes: int | None) -> _Search:
        n = self.n
        search = _Search(limit, max_nodes)
        cand = []
        for r in range(n):
            for c in range(n):
                v = grid[r][c]
                cand.append((1 << (v - 1)) if v else self.full)
        if self._propagate(cand, deque(range(self.total_cells))):
            self._search(cand, search)
        return search

    def _search(self, cand: list[int], state: _Search) -> None:
        state.nodes += 1
        if state.max_nodes is not None and state.nodes > state.max_nodes:
            raise BudgetExceeded

        best = -1
        best_count = self.n + 1
        for i, c in enumerate(cand):
            if c & (c - 1):
                count = c.bit_count()
                if count < best_count:
                    best, best_count = i, count
                    if count == 2:
                        break

        if best < 0:
            state.found += 1
            if state.first is None:
                state.first = cand[:]
            return

        remaining = cand[best]
        while remaining:
            bit = remaining & -remaining
            remaining ^= bit
            trial = cand[:]
            trial[best] = bit
            if self._propagate(trial, deque((best,))):
                self._search(trial, state)
                if state.found >= state.limit:
                    return

    def _propagate(self, cand: list[int], queue: deque[int]) -> bool:
        peers = self.peers
        units = self.units
        units_of = self.units_of
        cage_of = self.cage_of
        full = self.full

        while queue:
            i = queue.popleft()
            c = cand[i]
            if not c:
                return False

            # Naked single: the digit is taken, remove it from every peer.
            if not c & (c - 1):
                for p in peers[i]:
                    pc = cand[p]
                    if pc & c:
                        pc &= ~c
                        if not pc:
                            return False
                        cand[p] = pc
                        queue.append(p)

            # Hidden singles: a digit with only one home left in a unit.
            for u in units_of[i]:
                members = units[u]
                once = twice = 0
                for p in members:
                    pc = cand[p]
                    twice |= once & pc
                    once |= pc
                if once != full:
                    return False  # some digit has nowhere to go
                singles = once & ~twice
                if singles:
                    for p in members:
                        pc = cand[p]
                        hit = pc & singles
                        if hit and pc != hit:
                            if hit & (hit - 1):
                                return False  # two forced digits in one cell
                            cand[p] = hit
                            queue.append(p)

            k = cage_of[i]
            if k >= 0 and not self._prune_cage(cand, k, queue):
                return False

        return True

    def _prune_cage(self, cand: list[int], k: int, queue: deque[int]) -> bool:
        cells, target = self.cages[k]
        used = 0
        assigned_sum = 0
        union = 0
        free = []
        for p in cells:
            c = cand[p]
            if c & (c - 1):
                free.append(p)
                union |= c
            else:
                used |= c
                assigned_sum += c.bit_length()

        remaining = target - assigned_sum
        if not free:
            return remaining == 0

        allowed = 0
        for mask in _cage_combos(self.n, len(free), remaining):
            if not mask & used and not mask & ~union:
                allowed |= mask
        if not allowed:
            return False

        for p in free:
            c = cand[p]
            narrowed = c & allowed
            if narrowed != c:
                if not narrowed:
                    return False
                cand[p] = narrowed
                queue.append(p)
        return True


def remove_clues(
    solution: Sequence[Sequence[int]],
    solver: SudokuSolver,
    difficulty: float,
    *,
    max_nodes: int = 20_000,
    time_budget: float = 8.0,
) -> list[list[int | None]]:
    """Blank out cells of a solved grid while keeping the solution unique.

    Cells are removed in random order until `difficulty` (the fraction of
    cells to blank) is reached. A cell is only removed when `solver` proves
    the puzzle still has exactly one solution, so a hard target may leave
    more clues than requested, as may running out of `time_budget` seconds.
    """
    size = len(solution)
    puzzle: list[list[int | None]] = [list(row) for row in solution]
    target = int(difficulty * size * size)

    order = [(r, c) for r in range(size) for c in range(size)]
    random.shuffle(order)

    removed = 0
    deadline = time.monotonic() + time_budget
    for r, c in order:
        if removed >= target or time.monotonic() > deadline:
            break
        clue = puzzle[r][c]
        puzzle[r][c] = None
        if solver.is_unique(puzzle, max_nodes):
            removed += 1
        else:
            puzzle[r][c] = clue
    return puzzle
