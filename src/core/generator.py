# generator.py
# Copyright 2025 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from abc import ABC, abstractmethod
import multiprocessing as mp

Grid = list[list[int]]
GeneratedPuzzle = tuple[Grid, Grid] | tuple[Grid, Grid, dict]


class CoreSudokuGenerator(ABC):
    """Abstract puzzle generator with optional multiprocessing."""

    # Seconds to wait for a puzzle before giving up. Variants whose puzzles are
    # more expensive to generate can raise this.
    timeout: int = 5

    def generate(
        self, difficulty: float, timeout: int | None = None
    ) -> tuple[Grid, Grid, dict]:
        """Run the variant's `_generate_impl` in a subprocess with timeout.

        Always returns ``(puzzle, solution, extras)``. `extras` holds any
        variant-specific, JSON-serialisable puzzle data (jigsaw regions,
        killer cages, ...) and is an empty dict for variants without any.
        """
        if timeout is None:
            timeout = self.timeout
        queue = mp.Queue()
        process = mp.Process(target=self._generate_worker, args=(queue, difficulty))
        process.start()
        process.join(timeout)
        if process.is_alive():
            process.terminate()
            process.join()
            raise TimeoutError("Puzzle generation timed out")

        if not queue.empty():
            error, result = queue.get()
            if error is not None:
                raise RuntimeError("Puzzle generation failed") from error
            puzzle, solution, *rest = result
            return puzzle, solution, (rest[0] if rest else {})

        raise RuntimeError("Failed to generate puzzle")

    def _generate_worker(self, queue: mp.Queue, difficulty: float) -> None:
        try:
            queue.put((None, self._generate_impl(difficulty)))
        except Exception as e:
            queue.put((e, None))

    @abstractmethod
    def _generate_impl(self, difficulty: float) -> GeneratedPuzzle:
        """Must be implemented by variants.

        Return ``(puzzle, solution)`` as 2D lists, optionally followed by a
        third element: a JSON-serialisable dict of variant-specific extras.
        """
        pass
