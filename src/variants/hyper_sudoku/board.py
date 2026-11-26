# hyper_sudoku/board.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from ..classic_sudoku.board import ClassicSudokuBoard


class HyperSudokuBoard(ClassicSudokuBoard):
    """Classic rules plus four extra 3x3 windows that must also hold 1-9."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.windows = self._build_windows()
        self._window_of = {
            cell: window for window in self.windows for cell in window
        }

    def _build_windows(self) -> list[frozenset[tuple[int, int]]]:
        # The windows start one cell in from the edge and are separated by a
        # one-cell gap, which is the same layout sudoku-engine's HyperSudoku uses.
        bs = self.block_size
        starts = range(1, self.size, bs + 1)
        return [
            frozenset((r + dr, c + dc) for dr in range(bs) for dc in range(bs))
            for r in starts
            for c in starts
        ]

    def get_window_cells(self, row: int, col: int) -> frozenset[tuple[int, int]]:
        """Cells of the hyper window containing (row, col), including itself.

        Empty for cells that are not inside any window.
        """
        return self._window_of.get((row, col), frozenset())

    def related_cells(self, row: int, col: int) -> set[tuple[int, int]]:
        related = super().related_cells(row, col)
        related.update(self.get_window_cells(row, col))
        related.discard((row, col))
        return related

    def has_conflict(self, row: int, col: int, value: int) -> list[tuple[int, int]]:
        conflicts = super().has_conflict(row, col, value)
        existing = set(conflicts)

        for i, j in self.get_window_cells(row, col):
            if (i, j) in existing or (i == row and j == col):
                continue
            if self.current_value(i, j) == value:
                conflicts.append((i, j))

        return conflicts

    def cell_css_classes(self, row: int, col: int) -> list[str]:
        window = self._window_of.get((row, col))
        if window is None:
            return []
        classes = ["hyper-cell"]
        # An outline around each window, so the regions read as shapes even
        # though the gaps between the 3x3 boxes cut through them, and so they
        # are marked by more than a change of tone.
        for name, (dr, dc) in (
            ("top", (-1, 0)),
            ("bottom", (1, 0)),
            ("start", (0, -1)),
            ("end", (0, 1)),
        ):
            if self._window_of.get((row + dr, col + dc)) != window:
                classes.append(f"hyper-edge-{name}")
        return classes
