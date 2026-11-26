# killer_sudoku/generator.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from sudoku import CageGenerator, ClassicSudoku
from sudoku.base_sudoku import Solver

from ...core.generator import CoreSudokuGenerator
from ...core.solver import SudokuSolver, remove_clues

SIZE = 9
BOX = 3
# A one-cell cage simply reveals its digit, so don't let a layout have many.
MAX_SINGLE_CELL_CAGES = 2
# Fraction of cells blanked at the very lowest difficulty (see _generate_impl).
KILLER_MIN_BLANKED = 0.4


class KillerSudokuGenerator(CoreSudokuGenerator):
    timeout = 30

    def _generate_impl(self, difficulty: float):
        solution = Solver(ClassicSudoku(size=SIZE)).solve_one()
        cages = self._generate_cages(solution)

        units = [[(r, c) for c in range(SIZE)] for r in range(SIZE)]
        units += [[(r, c) for r in range(SIZE)] for c in range(SIZE)]
        units += [
            [(br + r, bc + c) for r in range(BOX) for c in range(BOX)]
            for br in range(0, SIZE, BOX)
            for bc in range(0, SIZE, BOX)
        ]
        solver = SudokuSolver(SIZE, units, [(cage.cells, cage.target) for cage in cages])

        # Cage sums are strong clues: with ~30 small cages almost every digit can
        # be removed and the solution stays unique. The app's difficulty scale is
        # "fraction of cells blanked", which would make Easy hand over ~65 digits,
        # so shift it up. Easy leaves ~40 givens, Extreme ~5.
        blanked = KILLER_MIN_BLANKED + (1 - KILLER_MIN_BLANKED) * difficulty
        puzzle = remove_clues(solution, solver, blanked)

        extras = {
            "cages": [
                {
                    "cells": [list(cell) for cell in sorted(cage.cells)],
                    "target": cage.target,
                }
                for cage in sorted(cages, key=lambda cage: min(cage.cells))
            ]
        }
        return puzzle, solution, extras

    @staticmethod
    def _generate_cages(solution):
        generator = CageGenerator(size=SIZE, min_cage_size=2, max_cage_size=4)
        cages = generator.generate(solution)
        for _ in range(50):
            singles = sum(1 for cage in cages if len(cage.cells) == 1)
            if singles <= MAX_SINGLE_CELL_CAGES:
                break
            cages = generator.generate(solution)
        return cages
