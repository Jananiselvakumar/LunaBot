"""
grid.py - Lunar Surface Grid
Creates the moon-like terrain with rocks and craters as obstacles.
"""

import random


# ── Grid configuration ──────────────────────────────────────────────────────
GRID_COLS   = 40      # number of columns
GRID_ROWS   = 30      # number of rows
CELL_SIZE   = 24      # pixels per cell

# Obstacle density (0.0 – 1.0).  0.18 gives a challenging but solvable map.
OBSTACLE_CHANCE = 0.18


class Cell:
    """Represents one tile on the lunar surface."""

    # Cell types
    EMPTY   = 0
    ROCK    = 1   # hard obstacle (impassable)
    CRATER  = 2   # soft obstacle (impassable)

    def __init__(self, row: int, col: int):
        self.row  = row
        self.col  = col
        self.kind = Cell.EMPTY   # default – open ground

    # ── Obstacle helpers ────────────────────────────────────────────────────
    @property
    def walkable(self) -> bool:
        """Returns True if the rover can enter this cell."""
        return self.kind == Cell.EMPTY

    def set_rock(self):
        self.kind = Cell.ROCK

    def set_crater(self):
        self.kind = Cell.CRATER

    def reset(self):
        self.kind = Cell.EMPTY


class Grid:
    """
    Stores the full 2-D grid of Cell objects and generates random terrain.
    Also keeps track of which cells were 'visited' during A* search so we
    can draw them differently for the visualisation.
    """

    def __init__(self, rows: int = GRID_ROWS, cols: int = GRID_COLS):
        self.rows    = rows
        self.cols    = cols
        self.cells   = [[Cell(r, c) for c in range(cols)] for r in range(rows)]
        self.visited: set[tuple[int, int]] = set()   # A*-visited nodes

    # ── Terrain generation ──────────────────────────────────────────────────
    def generate(self, start: tuple[int, int], goal: tuple[int, int]):
        """
        Randomly scatter rocks and craters across the grid.
        The start and goal cells are always kept clear.
        """
        # Reset everything first
        for row in self.cells:
            for cell in row:
                cell.reset()
        self.visited.clear()

        protected = {start, goal}

        for r in range(self.rows):
            for c in range(self.cols):
                if (r, c) in protected:
                    continue
                roll = random.random()
                if roll < OBSTACLE_CHANCE * 0.55:          # ~10 % rocks
                    self.cells[r][c].set_rock()
                elif roll < OBSTACLE_CHANCE:               # ~8 % craters
                    self.cells[r][c].set_crater()

    # ── Accessors ───────────────────────────────────────────────────────────
    def get(self, row: int, col: int) -> Cell:
        """Return the Cell at (row, col) or None if out-of-bounds."""
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.cells[row][col]
        return None

    def neighbors(self, row: int, col: int) -> list[tuple[int, int]]:
        """Return walkable 4-directional neighbours of a cell."""
        candidates = [(row - 1, col), (row + 1, col),
                      (row, col - 1), (row, col + 1)]
        return [(r, c) for r, c in candidates
                if self.get(r, c) is not None and self.get(r, c).walkable]

    def pixel_to_cell(self, px: int, py: int,
                      offset_x: int = 0, offset_y: int = 0) -> tuple[int, int] | None:
        """Convert a pixel coordinate to (row, col).  Returns None if outside grid."""
        col = (px - offset_x) // CELL_SIZE
        row = (py - offset_y) // CELL_SIZE
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return row, col
        return None
