# killer_sudoku/preferences.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from ..classic_sudoku.preferences import ClassicSudokuPreferences


class KillerSudokuPreferences(ClassicSudokuPreferences):
    def __init__(self):
        super().__init__()
        self.variant_defaults.update(
            {
                "highlight_cage": True,
            }
        )
        self.name = "Killer Sudoku"
        self.variant_key = "killer"
