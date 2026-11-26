# jigsaw_sudoku/generator.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from ...core.generator import CoreSudokuGenerator
from ...core.solver import SudokuSolver, remove_clues
from .regions import generate_jigsaw_layout

SIZE = 9


class JigsawSudokuGenerator(CoreSudokuGenerator):
    timeout = 20

    def _generate_impl(self, difficulty: float):
        solution, regions = generate_jigsaw_layout(size=SIZE, box=3)

        units = [[(r, c) for c in range(SIZE)] for r in range(SIZE)]
        units += [[(r, c) for r in range(SIZE)] for c in range(SIZE)]
        units += [sorted(region) for region in regions]

        puzzle = remove_clues(solution, SudokuSolver(SIZE, units), difficulty)

        extras = {
            "regions": [[list(cell) for cell in sorted(region)] for region in regions]
        }
        return puzzle, solution, extras
