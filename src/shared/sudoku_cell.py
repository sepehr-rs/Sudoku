# src/shared/sudoku_cell.py
# Copyright 2026 sepehr-rs
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from gi.repository import Gtk  # pyright: ignore[reportAttributeAccessIssue]


class SudokuCellNotesManagement:
    """Handles SudokuCell pencil notes and their UI."""

    def __init__(self, cell: SudokuCell):
        self.cell = cell
        self.notes_grid = self._create_notes_grid()
        self.note_labels: dict[str, Gtk.Label] = {}

    def _create_notes_grid(self) -> Gtk.Grid:
        """Create and return a homogeneous GTK grid for pencil notes."""
        return Gtk.Grid(
            row_spacing=0,
            column_spacing=0,
            column_homogeneous=True,
            row_homogeneous=True,
            halign=Gtk.Align.FILL,
            valign=Gtk.Align.FILL,
        )

    def _create_note_label(self, number: str) -> Gtk.Label:
        compact = self.cell.ui.compact_mode
        size = 8 if compact else 12
        label = Gtk.Label(label=number)
        label.get_style_context().add_class("note-cell-label")
        label.set_size_request(size, size)
        label.set_halign(Gtk.Align.FILL)
        label.set_valign(Gtk.Align.FILL)
        return label

    def update_notes(self, notes: set[str]):
        """Update the notes display."""
        for child in list(self.notes_grid):
            self.notes_grid.remove(child)
        self.note_labels.clear()

        main_text = (
            self.cell.ui.main_label.get_text() if self.cell.ui.main_label else ""
        )
        if not notes or main_text:
            return

        for n in sorted(notes, key=int):
            note_label = self._create_note_label(n)
            self.note_labels[n] = note_label
            index = int(n) - 1
            row = index // self.cell.block_size
            col = index % self.cell.block_size
            self.notes_grid.attach(note_label, col, row, 1, 1)

        self.notes_grid.show()


class SudokuCellUIManagement:
    """Handles SudokuCell UI behavior, layout, and feedback."""

    def __init__(self, cell: SudokuCell):
        self.cell = cell
        self.compact_mode = False
        self.main_label: Gtk.Label | None = None
        self.overlay: Gtk.Overlay | None = None
        self.corner_label: Gtk.Label | None = None
        self.notes_manager = SudokuCellNotesManagement(cell)

    def _create_main_label(self) -> Gtk.Label:
        """Create and return a centered, expanding GTK label for the cell value."""
        return Gtk.Label(
            xalign=0.5,
            yalign=0.5,
            halign=Gtk.Align.CENTER,
            valign=Gtk.Align.CENTER,
            hexpand=True,
            vexpand=True,
        )

    def _create_overlay(
        self, main_label: Gtk.Label, notes_grid: Gtk.Grid
    ) -> Gtk.Overlay:
        """Stack notes_grid on top of main_label inside a fill-aligned overlay."""
        overlay = Gtk.Overlay()
        overlay.set_child(main_label)
        overlay.add_overlay(notes_grid)
        overlay.set_halign(Gtk.Align.FILL)
        overlay.set_valign(Gtk.Align.FILL)
        return overlay

    def setup_ui_and_state(self):
        """Initialize the cell's label, notes grid, overlay, and GTK widget state."""
        self.main_label = self._create_main_label()
        overlay = self._create_overlay(self.main_label, self.notes_manager.notes_grid)
        self.overlay = overlay

        self.cell.set_child(overlay)
        self.cell.set_focusable(True)
        self.cell.get_style_context().add_class("sudoku-cell-button")

        if self.cell.value is not None:
            self.cell.get_style_context().add_class("clue-cell")
        else:
            self.cell.get_style_context().add_class("entry-cell")

    def update_display(self):
        """Update the display based on the current main value.

        Shows the main label and hides the notes grid when a value is present,
        and shows the notes grid when no value is set.
        """
        has_value = self.cell.value is not None
        self.notes_manager.notes_grid.set_visible(not has_value)

    def set_value(self, value: int | None):
        """Set the main value label and refresh display."""
        self.main_label.set_text(str(value) if value is not None else "")
        self.update_display()

    def set_corner_label(self, text: str | None):
        """Show small text in the top-left corner of the cell, or hide it."""
        if not text:
            if self.corner_label is not None:
                self.corner_label.set_visible(False)
            self._update_notes_offset()
            return

        if self.corner_label is None:
            self.corner_label = Gtk.Label(
                halign=Gtk.Align.START,
                valign=Gtk.Align.START,
                xalign=0,
                yalign=0,
            )
            self.corner_label.add_css_class("corner-label")
            self.corner_label.add_css_class("cage-sum")
            # Clicks should reach the cell underneath.
            self.corner_label.set_can_target(False)
            self.overlay.add_overlay(self.corner_label)
        self.corner_label.set_label(text)
        self.corner_label.set_visible(True)
        self._update_notes_offset()

    def _update_notes_offset(self):
        """Keep pencil notes from being drawn underneath the corner label."""
        has_label = self.corner_label is not None and self.corner_label.get_visible()
        offset = (8 if self.compact_mode else 12) if has_label else 0
        self.notes_manager.notes_grid.set_margin_top(offset)

    def set_compact(self, compact: bool):
        """Switch compact mode, avoiding redundant redraws."""
        if self.compact_mode == compact:
            return
        self.compact_mode = compact
        size = 10 if compact else 40
        self.cell.set_size_request(size, size)
        self._update_notes_offset()
        current_notes = set(self.notes_manager.note_labels.keys())
        self.notes_manager.update_notes(current_notes)

    def highlight(self, class_name: str):
        """Add a CSS highlight class to the cell widget."""
        self.cell.get_style_context().add_class(class_name)

    def remove_highlight(self, class_name: str):
        """Remove a CSS highlight class from the cell widget."""
        self.cell.get_style_context().remove_class(class_name)


class SudokuCell(Gtk.Button):
    """
    Represents a single cell in a Sudoku grid.
    Handles value, pencil notes, editability, and widget behavior.
    """

    def __init__(
        self,
        value: int | None,
        correct_value: int | None,
        editable: bool,
        block_size: int = 3,
    ):
        super().__init__()
        self.connect("clicked", self._on_clicked)
        self._editable = editable
        self.value = value
        self.correct_value = correct_value
        self.block_size = block_size
        self._feedback_source_id = None
        self.ui = SudokuCellUIManagement(self)
        self.ui.setup_ui_and_state()
        self.set_value(value)

    def set_editable(self, editable: bool):
        self._editable = editable

    def is_editable(self) -> bool:
        return self._editable

    def _on_clicked(self, *args):
        if not self._editable:
            self.stop_emission_by_name("clicked")

    def set_value(self, value: int | None):
        self.value = value
        self.ui.set_value(value)

    def get_value(self) -> int | None:
        return self.value

    def update_notes(self, notes: set[str]):
        self.ui.notes_manager.update_notes(notes)

    def set_compact(self, compact: bool):
        self.ui.set_compact(compact)

    def set_corner_label(self, text: str | None):
        self.ui.set_corner_label(text)

    def highlight(self, class_name: str):
        self.ui.highlight(class_name)

    def remove_highlight(self, class_name: str):
        self.ui.remove_highlight(class_name)

    def clear(self):
        self.set_value(None)
        self.ui.notes_manager.update_notes(set())
        self.remove_highlight("wrong")

    def start_feedback_timeout(self, callback, delay: int = 4000):
        from gi.repository import GLib

        self.clear_feedback_timeout()

        def _wrapper():
            self._feedback_source_id = None
            return callback()

        self._feedback_source_id = GLib.timeout_add(delay, _wrapper)

    def clear_feedback_timeout(self):
        if self._feedback_source_id is not None:
            from gi.repository import GLib

            try:
                GLib.source_remove(self._feedback_source_id)
            except Exception:
                pass
            self._feedback_source_id = None
