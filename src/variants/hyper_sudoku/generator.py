# hyper_sudoku/generator.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from sudoku import HyperSudoku
from sudoku.base_sudoku import Solver

from ...core.generator import CoreSudokuGenerator
from ...core.solver import SudokuSolver, remove_clues

SIZE = 9


class HyperSudokuGenerator(CoreSudokuGenerator):
    timeout = 15

    def _generate_impl(self, difficulty: float):
        # sudoku-engine's own make_puzzle(ensure_unique=True) proves uniqueness
        # with a solver that gets very slow on sparse Hyper boards (tens of
        # seconds at the highest difficulty), so only use it for the full grid.
        rules = HyperSudoku(size=SIZE)
        solution = Solver(rules).solve_one()

        units = [sorted(region) for region in rules.regions()]
        puzzle = remove_clues(solution, SudokuSolver(SIZE, units), difficulty)
        return puzzle, solution
