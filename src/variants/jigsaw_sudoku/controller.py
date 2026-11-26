# jigsaw_sudoku/controller.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from ...core.controller import CoreSudokuController
from .board import JigsawSudokuBoard
from .generator import JigsawSudokuGenerator


class JigsawSudokuController(CoreSudokuController):
    block_highlight_pref = "highlight_region"

    def __init__(self, window):
        super().__init__(
            window,
            board_cls=JigsawSudokuBoard,
            generator=JigsawSudokuGenerator(),
            board_size=9,
            block_size=3,
        )
