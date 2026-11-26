# killer_sudoku/controller.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from ...core.controller import CoreSudokuController
from .board import KillerSudokuBoard
from .generator import KillerSudokuGenerator


class KillerSudokuController(CoreSudokuController):
    def __init__(self, window):
        super().__init__(
            window,
            board_cls=KillerSudokuBoard,
            generator=KillerSudokuGenerator(),
            board_size=9,
            block_size=3,
        )

    def _highlight_neighborhood(self, cells, row, col, prefs):
        super()._highlight_neighborhood(cells, row, col, prefs)
        if prefs.variant("highlight_cage"):
            for r, c in self.board.get_cage_cells(row, col):
                cells[r][c].highlight("highlight")
