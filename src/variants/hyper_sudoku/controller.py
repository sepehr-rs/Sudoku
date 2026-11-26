# hyper_sudoku/controller.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from ...core.controller import CoreSudokuController
from .board import HyperSudokuBoard
from .generator import HyperSudokuGenerator


class HyperSudokuController(CoreSudokuController):
    def __init__(self, window):
        super().__init__(
            window,
            board_cls=HyperSudokuBoard,
            generator=HyperSudokuGenerator(),
            board_size=9,
            block_size=3,
        )

    def _highlight_neighborhood(self, cells, row, col, prefs):
        super()._highlight_neighborhood(cells, row, col, prefs)
        if prefs.variant("highlight_hyper_regions"):
            for r, c in self.board.get_window_cells(row, col):
                cells[r][c].highlight("highlight")
