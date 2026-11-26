# killer_sudoku/board.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from ..classic_sudoku.board import ClassicSudokuBoard


class KillerSudokuBoard(ClassicSudokuBoard):
    """Classic rules plus cages: groups of cells with distinct digits and a sum."""

    # Cells inside a box touch; cage lines are drawn as cell borders. Cages are
    # told apart by those lines alone (no per-cage fill), so they never depend
    # on colour.
    cell_spacing = 0

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            raw_cages = self.extras["cages"]
        except KeyError:
            raise ValueError("Killer puzzle is missing its cages") from None
        self.cages = [
            (frozenset((int(r), int(c)) for r, c in cage["cells"]), int(cage["target"]))
            for cage in raw_cages
        ]
        self._cage_of = {
            cell: idx for idx, (cells, _) in enumerate(self.cages) for cell in cells
        }

    def get_cage_cells(self, row: int, col: int) -> frozenset[tuple[int, int]]:
        """Cells of the cage containing (row, col), including itself."""
        return self.cages[self._cage_of[(row, col)]][0]

    def related_cells(self, row: int, col: int) -> set[tuple[int, int]]:
        related = super().related_cells(row, col)
        related.update(self.get_cage_cells(row, col))
        related.discard((row, col))
        return related

    def has_conflict(self, row: int, col: int, value: int) -> list[tuple[int, int]]:
        conflicts = super().has_conflict(row, col, value)
        existing = set(conflicts)

        cells, target = self.cages[self._cage_of[(row, col)]]
        others = [cell for cell in cells if cell != (row, col)]
        values = {cell: self.current_value(*cell) for cell in others}

        # The same digit twice in a cage.
        for cell in others:
            if values[cell] == value and cell not in existing:
                conflicts.append(cell)
                existing.add(cell)

        # A cage sum that has been overshot, or is complete but wrong. Every
        # cell in the cage is blamed, since any of them could be the culprit.
        total = value + sum(v for v in values.values() if v is not None)
        complete = all(v is not None for v in values.values())
        if total > target or (complete and total != target):
            for cell in sorted(cells):
                if cell not in existing:
                    conflicts.append(cell)
                    existing.add(cell)

        return conflicts

    def cell_css_classes(self, row: int, col: int) -> list[str]:
        cage = self._cage_of[(row, col)]
        classes = ["cage-cell"]
        # A line on every side facing a different cage (or the board edge).
        for name, (dr, dc) in (
            ("top", (-1, 0)),
            ("bottom", (1, 0)),
            ("start", (0, -1)),
            ("end", (0, 1)),
        ):
            if self._cage_of.get((row + dr, col + dc)) != cage:
                classes.append(f"cage-edge-{name}")
        return classes

    def cell_corner_label(self, row: int, col: int) -> str | None:
        """The cage sum, shown in the cage's top-left-most cell."""
        cells, target = self.cages[self._cage_of[(row, col)]]
        return str(target) if (row, col) == min(cells) else None