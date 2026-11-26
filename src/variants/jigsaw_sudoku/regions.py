# jigsaw_sudoku/regions.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

"""Random jigsaw region layouts that are guaranteed to be solvable.

sudoku-engine's JigsawRegionGenerator tries to carve the board into regions
at random and, for 9x9, practically never succeeds. It also cannot promise
that the layout it finds admits any solution at all.

Instead we start from a solved classic grid with the ordinary 3x3 boxes as
regions and then repeatedly trade cells between neighbouring regions. Two
cells are only traded when they hold the *same digit*, so every region keeps
exactly one of each digit and the starting grid stays a valid solution of
whatever layout we end up with. Trades that would split a region in two are
rejected, so regions always stay connected.
"""

import random

from sudoku import ClassicSudoku
from sudoku.base_sudoku import Solver

Cell = tuple[int, int]

_DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _is_connected(cells: set[Cell]) -> bool:
    start = next(iter(cells))
    seen = {start}
    stack = [start]
    while stack:
        r, c = stack.pop()
        for dr, dc in _DIRECTIONS:
            neighbour = (r + dr, c + dc)
            if neighbour in cells and neighbour not in seen:
                seen.add(neighbour)
                stack.append(neighbour)
    return len(seen) == len(cells)


def _scrambled_layout(
    solution: list[list[int]], size: int, box: int, attempts: int
) -> tuple[list[set[Cell]], int]:
    """Trade same-digit cells between regions. Returns (regions, cells moved)."""
    region_of = {
        (r, c): (r // box) * box + c // box for r in range(size) for c in range(size)
    }
    original = dict(region_of)
    members: dict[int, set[Cell]] = {i: set() for i in range(size)}
    for cell, idx in region_of.items():
        members[idx].add(cell)

    cells = list(region_of)

    def touches(cell: Cell, region: int) -> bool:
        r, c = cell
        return any(region_of.get((r + dr, c + dc)) == region for dr, dc in _DIRECTIONS)

    for _ in range(attempts):
        cell = random.choice(cells)
        here = region_of[cell]
        r, c = cell
        neighbouring = {
            region_of[(r + dr, c + dc)]
            for dr, dc in _DIRECTIONS
            if (r + dr, c + dc) in region_of
        } - {here}
        if not neighbouring:
            continue
        there = random.choice(sorted(neighbouring))

        digit = solution[r][c]
        partners = [
            other
            for other in members[there]
            if solution[other[0]][other[1]] == digit and touches(other, here)
        ]
        if not partners:
            continue
        other = random.choice(partners)

        new_here = (members[here] - {cell}) | {other}
        new_there = (members[there] - {other}) | {cell}
        if _is_connected(new_here) and _is_connected(new_there):
            members[here], members[there] = new_here, new_there
            region_of[cell], region_of[other] = there, here

    moved = sum(1 for cell in cells if region_of[cell] != original[cell])
    return [members[i] for i in range(size)], moved


def generate_jigsaw_layout(
    size: int = 9, box: int = 3, candidates: int = 25, attempts: int = 4000
) -> tuple[list[list[int]], list[set[Cell]]]:
    """Return ``(solved_grid, regions)``.

    `solved_grid` is a complete, valid solution of the returned `regions`
    (plus rows and columns). Several candidate layouts are tried and the most
    irregular one wins, so the board doesn't look like plain 3x3 boxes.
    """
    best: tuple[list[list[int]], list[set[Cell]]] | None = None
    best_moved = -1
    for _ in range(candidates):
        solution = Solver(ClassicSudoku(size=size)).solve_one()
        regions, moved = _scrambled_layout(solution, size, box, attempts)
        if moved > best_moved:
            best, best_moved = (solution, regions), moved
    return best
