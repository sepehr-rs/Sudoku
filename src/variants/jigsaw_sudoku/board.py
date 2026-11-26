# jigsaw_sudoku/board.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from ..classic_sudoku.board import ClassicSudokuBoard

# Number of tint classes defined in the stylesheet (jigsaw-region-0 ... N-1).
REGION_COLORS = 6


class JigsawSudokuBoard(ClassicSudokuBoard):
    """Rows, columns and nine irregular regions instead of the 3x3 boxes."""

    uses_block_layout = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            raw_regions = self.extras["regions"]
        except KeyError:
            raise ValueError("Jigsaw puzzle is missing its regions") from None
        self.regions = [
            frozenset((int(r), int(c)) for r, c in region) for region in raw_regions
        ]
        self._region_of = {
            cell: idx for idx, region in enumerate(self.regions) for cell in region
        }
        self._region_colors = self._color_regions()

    def _color_regions(self) -> list[int]:
        """Give touching regions different tints (greedy graph colouring)."""
        touching: list[set[int]] = [set() for _ in self.regions]
        for (r, c), idx in self._region_of.items():
            for neighbour in ((r + 1, c), (r, c + 1)):
                other = self._region_of.get(neighbour)
                if other is not None and other != idx:
                    touching[idx].add(other)
                    touching[other].add(idx)

        colors: dict[int, int] = {}
        for idx in sorted(range(len(self.regions)), key=lambda i: -len(touching[i])):
            taken = {colors[o] for o in touching[idx] if o in colors}
            colors[idx] = next(
                (c for c in range(REGION_COLORS) if c not in taken),
                idx % REGION_COLORS,
            )
        return [colors[i] for i in range(len(self.regions))]

    def get_block_cells(self, row: int, col: int) -> list[tuple[int, int]]:
        return sorted(self.regions[self._region_of[(row, col)]])

    def related_cells(self, row: int, col: int) -> set[tuple[int, int]]:
        related = {(row, i) for i in range(self.size)}
        related.update((i, col) for i in range(self.size))
        related.update(self.regions[self._region_of[(row, col)]])
        related.discard((row, col))
        return related

    def has_conflict(self, row: int, col: int, value: int) -> list[tuple[int, int]]:
        return [
            (r, c)
            for r, c in sorted(self.related_cells(row, col))
            if self.current_value(r, c) == value
        ]

    def cell_css_classes(self, row: int, col: int) -> list[str]:
        region = self._region_of[(row, col)]
        classes = ["jigsaw-cell", f"jigsaw-region-{self._region_colors[region]}"]
        # Thick borders wherever the neighbouring cell belongs to another region
        # (or there is no neighbour because we're at the edge of the board).
        for name, (dr, dc) in (
            ("top", (-1, 0)),
            ("bottom", (1, 0)),
            ("start", (0, -1)),
            ("end", (0, 1)),
        ):
            if self._region_of.get((row + dr, col + dc)) != region:
                classes.append(f"jigsaw-edge-{name}")
        return classes
