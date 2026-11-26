# hyper_sudoku/preferences.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from ..classic_sudoku.preferences import ClassicSudokuPreferences


class HyperSudokuPreferences(ClassicSudokuPreferences):
    def __init__(self):
        super().__init__()
        self.variant_defaults.update(
            {
                "highlight_hyper_regions": True,
            }
        )
        self.name = "Hyper Sudoku"
        self.variant_key = "hyper"
