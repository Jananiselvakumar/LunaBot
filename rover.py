"""
rover.py - Rover Controller
Manages the rover's position, movement along a path, and animation state.
"""

from grid import CELL_SIZE


# How many pixels the rover travels per animation frame at speed 1.
# Higher BASE_STEP_PX = faster visual movement.
BASE_STEP_PX = 4


class Rover:
    """
    Represents the lunar rover.

    The rover moves smoothly in pixel space rather than snapping between cells,
    which gives a nicer animation. Internally it follows a list of (row, col)
    waypoints produced by the A* algorithm.
    """

    def __init__(self, start_row: int, start_col: int):
        # Grid position (integers)
        self.row = start_row
        self.col = start_col

        # Pixel position (floats, used for smooth animation)
        self.px = float(start_col * CELL_SIZE + CELL_SIZE // 2)
        self.py = float(start_row * CELL_SIZE + CELL_SIZE // 2)

        # Path returned by A* (list of (row, col) tuples, excluding start)
        self.path:        list[tuple[int, int]] = []
        self.path_index:  int  = 0     # index of the next waypoint to reach
        self.moving:      bool = False  # True while travelling along the path

        # Speed multiplier (1–5).  Controlled by the UI slider.
        self.speed: int = 2

    # ── Path loading ─────────────────────────────────────────────────────────
    def set_path(self, path: list[tuple[int, int]]):
        """Give the rover a new path to follow.  Path includes the start cell."""
        if len(path) < 2:
            return   # nothing to do (already at goal, or no path)
        self.path       = path
        self.path_index = 1   # skip index 0 (that's the current position)
        self.moving     = True

    def stop(self):
        """Halt movement and clear the path."""
        self.path    = []
        self.path_index = 0
        self.moving  = False

    # ── Per-frame update ─────────────────────────────────────────────────────
    def update(self, offset_x: int = 0, offset_y: int = 0):
        """
        Move the rover one tick towards the next waypoint.
        Call this once per game-loop frame.
        offset_x / offset_y account for the grid's pixel origin on screen.
        """
        if not self.moving or self.path_index >= len(self.path):
            self.moving = False
            return

        # Target pixel for the next waypoint
        target_row, target_col = self.path[self.path_index]
        target_px = float(target_col * CELL_SIZE + CELL_SIZE // 2 + offset_x)
        target_py = float(target_row * CELL_SIZE + CELL_SIZE // 2 + offset_y)

        # Step size in pixels this frame
        step = BASE_STEP_PX * self.speed

        # Move towards target
        dx = target_px - self.px
        dy = target_py - self.py
        dist = (dx ** 2 + dy ** 2) ** 0.5

        if dist <= step:
            # Snap to the waypoint and advance the index
            self.px  = target_px
            self.py  = target_py
            self.row = target_row
            self.col = target_col
            self.path_index += 1

            if self.path_index >= len(self.path):
                self.moving = False   # reached the goal
        else:
            # Move in the direction of target
            self.px += step * dx / dist
            self.py += step * dy / dist

    # ── Draw-time helpers ────────────────────────────────────────────────────
    @property
    def screen_pos(self) -> tuple[int, int]:
        """Centre of the rover in screen pixels."""
        return int(self.px), int(self.py)

    def reset(self, row: int, col: int, offset_x: int = 0, offset_y: int = 0):
        """Teleport the rover to a new grid cell instantly."""
        self.row = row
        self.col = col
        self.px  = float(col * CELL_SIZE + CELL_SIZE // 2 + offset_x)
        self.py  = float(row * CELL_SIZE + CELL_SIZE // 2 + offset_y)
        self.stop()
