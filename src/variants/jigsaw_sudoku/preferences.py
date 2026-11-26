# jigsaw_sudoku/preferences.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from ...core.preferences import CoreSudokuPreferences


class JigsawSudokuPreferences(CoreSudokuPreferences):
    variant_defaults = {
        "highlight_region": True,
        "highlight_related_cells": True,
    }

    def __init__(self):
        super().__init__()
        self.name = "Jigsaw Sudoku"
        self.variant_key = "jigsaw"
