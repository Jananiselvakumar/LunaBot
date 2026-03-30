"""
main.py - LunaBot: Autonomous Navigation of Robot for Lunar Habitats
=====================================================================
Entry point.  Runs the Pygame window, handles input, and calls the
grid renderer, A* pathfinder, and rover controller.

Controls
--------
  Left-click on any empty cell  →  set destination; rover moves there
  R key  or  [Reset] button     →  regenerate terrain and reset rover
  Speed slider                  →  change rover animation speed (1–5)
"""

import sys
import random
import pygame

from grid  import Grid, CELL_SIZE, GRID_COLS, GRID_ROWS
from astar import astar
from rover import Rover

# ── Window / layout constants ────────────────────────────────────────────────
PANEL_W    = 220          # right-hand control panel width
GRID_PX_W  = GRID_COLS * CELL_SIZE
GRID_PX_H  = GRID_ROWS * CELL_SIZE
WIN_W      = GRID_PX_W + PANEL_W
WIN_H      = GRID_PX_H
GRID_OX    = 0            # grid pixel origin X
GRID_OY    = 0            # grid pixel origin Y

# ── Colour palette (moon theme) ──────────────────────────────────────────────
C_SKY        = (10,  12,  30)    # deep space background
C_MOON_LIGHT = (200, 200, 185)   # open terrain
C_MOON_MID   = (170, 170, 155)   # cell border
C_ROCK       = (90,  85,  75)    # rock obstacle
C_CRATER     = (55,  50,  65)    # crater obstacle
C_CRATER_RIM = (110, 105, 120)   # crater rim highlight
C_PATH       = (80,  200, 255)   # planned path
C_VISITED    = (40,  80,  120)   # A*-visited cells (dimly shown)
C_START      = (50,  220, 100)   # rover start marker
C_GOAL       = (255, 180,  30)   # goal marker
C_PANEL_BG   = (18,  20,  40)    # panel background
C_PANEL_LINE = (40,  44,  80)    # panel separator
C_TEXT       = (210, 215, 240)   # general UI text
C_BTN_FACE   = (50,  60, 110)    # button fill
C_BTN_HOV    = (70,  85, 150)    # button hover
C_BTN_TEXT   = (230, 235, 255)   # button label
C_SLIDER_TRK = (40,  45,  85)    # slider track
C_SLIDER_THB = (100, 160, 255)   # slider thumb
C_ROVER_BODY = (200, 210, 60)    # rover body
C_ROVER_WIN  = (140, 220, 255)   # rover window
C_STAR       = (255, 255, 255)   # stars in background
C_NO_PATH    = (255,  80,  80)   # warning colour

FPS = 60


# ── Star field (static decoration) ──────────────────────────────────────────
random.seed(42)
STARS = [(random.randint(0, WIN_W), random.randint(0, WIN_H),
          random.randint(1, 2), random.random() * 0.6 + 0.4)
         for _ in range(180)]
random.seed()   # restore randomness for terrain generation


# ─────────────────────────────────────────────────────────────────────────────
# Drawing helpers
# ─────────────────────────────────────────────────────────────────────────────

def draw_stars(surface: pygame.Surface):
    """Render a static star field on the background."""
    for sx, sy, radius, brightness in STARS:
        alpha = int(brightness * 255)
        col   = (alpha, alpha, alpha)
        pygame.draw.circle(surface, col, (sx, sy), radius)


def cell_rect(row: int, col: int) -> pygame.Rect:
    """Return the pygame.Rect for a grid cell on screen."""
    return pygame.Rect(
        GRID_OX + col * CELL_SIZE,
        GRID_OY + row * CELL_SIZE,
        CELL_SIZE,
        CELL_SIZE,
    )


def draw_grid(surface: pygame.Surface, grid: Grid,
              path: list, visited: set,
              start: tuple, goal: tuple | None):
    """Draw all grid cells: terrain, visited overlay, path, start, goal."""

    for r in range(grid.rows):
        for c in range(grid.cols):
            cell  = grid.get(r, c)
            rect  = cell_rect(r, c)
            pos   = (r, c)

            # ── Base terrain colour ──────────────────────────────────────────
            if not cell.walkable:
                if cell.kind == 1:   # rock
                    pygame.draw.rect(surface, C_ROCK, rect)
                    # Draw a few lighter facets for a 3-D look
                    inner = rect.inflate(-6, -6)
                    pygame.draw.rect(surface, (115, 110, 95), inner)
                else:                # crater
                    pygame.draw.rect(surface, C_CRATER, rect)
                    # Crater rim (slightly lighter ring)
                    pygame.draw.rect(surface, C_CRATER_RIM, rect, 2)
                    pygame.draw.ellipse(surface, C_CRATER,
                                        rect.inflate(-8, -8))
            else:
                pygame.draw.rect(surface, C_MOON_LIGHT, rect)

            # ── A*-visited overlay (translucent blue tint) ───────────────────
            if pos in visited and pos not in (start, goal):
                s = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                s.fill((*C_VISITED, 90))
                surface.blit(s, rect.topleft)

            # ── Path overlay ─────────────────────────────────────────────────
            if pos in path and pos not in (start, goal):
                s = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                s.fill((*C_PATH, 140))
                surface.blit(s, rect.topleft)
                # Small dot in the centre of path cells
                cx = rect.centerx
                cy = rect.centery
                pygame.draw.circle(surface, C_PATH, (cx, cy), 3)

            # ── Start marker ─────────────────────────────────────────────────
            if pos == start:
                pygame.draw.rect(surface, C_START, rect)
                font = pygame.font.SysFont("monospace", 11, bold=True)
                lbl  = font.render("S", True, (10, 10, 10))
                surface.blit(lbl, lbl.get_rect(center=rect.center))

            # ── Goal marker ──────────────────────────────────────────────────
            if goal and pos == goal:
                pygame.draw.rect(surface, C_GOAL, rect)
                font = pygame.font.SysFont("monospace", 11, bold=True)
                lbl  = font.render("G", True, (10, 10, 10))
                surface.blit(lbl, lbl.get_rect(center=rect.center))

            # ── Grid lines ───────────────────────────────────────────────────
            pygame.draw.rect(surface, C_MOON_MID, rect, 1)


def draw_rover(surface: pygame.Surface, rover: Rover):
    """Draw the rover as a small lander-style icon."""
    cx, cy = rover.screen_pos
    r      = CELL_SIZE // 2 - 2

    # Body
    body = pygame.Rect(cx - r, cy - r + 2, r * 2, r * 2 - 2)
    pygame.draw.rect(surface, C_ROVER_BODY, body, border_radius=3)

    # Window
    win_r = r // 2
    pygame.draw.circle(surface, C_ROVER_WIN, (cx, cy), win_r)
    pygame.draw.circle(surface, (20, 30, 60), (cx, cy), win_r, 1)

    # Legs
    leg_y = cy + r - 2
    pygame.draw.line(surface, C_ROVER_BODY, (cx - r + 2, leg_y),
                     (cx - r - 2, leg_y + 4), 2)
    pygame.draw.line(surface, C_ROVER_BODY, (cx + r - 2, leg_y),
                     (cx + r + 2, leg_y + 4), 2)

    # Antenna
    pygame.draw.line(surface, C_ROVER_BODY, (cx, cy - r + 2),
                     (cx + 4, cy - r - 5), 2)
    pygame.draw.circle(surface, C_NO_PATH, (cx + 4, cy - r - 5), 2)


# ─────────────────────────────────────────────────────────────────────────────
# UI – control panel
# ─────────────────────────────────────────────────────────────────────────────

class Button:
    """A simple clickable button."""

    def __init__(self, rect: pygame.Rect, label: str):
        self.rect    = rect
        self.label   = label
        self.hovered = False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font):
        colour = C_BTN_HOV if self.hovered else C_BTN_FACE
        pygame.draw.rect(surface, colour, self.rect, border_radius=6)
        pygame.draw.rect(surface, C_SLIDER_THB, self.rect, 1, border_radius=6)
        txt = font.render(self.label, True, C_BTN_TEXT)
        surface.blit(txt, txt.get_rect(center=self.rect.center))

    def check_hover(self, pos: tuple[int, int]):
        self.hovered = self.rect.collidepoint(pos)

    def is_clicked(self, pos: tuple[int, int], event: pygame.event.Event) -> bool:
        return (event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self.rect.collidepoint(pos))


class Slider:
    """A horizontal slider that returns an integer value in [min_val, max_val]."""

    def __init__(self, rect: pygame.Rect, min_val: int, max_val: int,
                 initial: int, label: str):
        self.rect     = rect
        self.min_val  = min_val
        self.max_val  = max_val
        self.value    = initial
        self.label    = label
        self.dragging = False

    # Map value → thumb x-pixel
    def _thumb_x(self) -> int:
        ratio = (self.value - self.min_val) / (self.max_val - self.min_val)
        return int(self.rect.x + ratio * self.rect.width)

    def handle_event(self, event: pygame.event.Event, mouse_pos: tuple[int, int]):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.inflate(0, 16).collidepoint(mouse_pos):
                self.dragging = True
        if event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        if self.dragging and event.type == pygame.MOUSEMOTION:
            rel  = mouse_pos[0] - self.rect.x
            rel  = max(0, min(rel, self.rect.width))
            self.value = round(self.min_val
                               + rel / self.rect.width
                               * (self.max_val - self.min_val))

    def draw(self, surface: pygame.Surface, font: pygame.font.Font):
        # Track
        pygame.draw.rect(surface, C_SLIDER_TRK, self.rect, border_radius=4)
        # Filled portion
        filled = pygame.Rect(self.rect.x, self.rect.y,
                             self._thumb_x() - self.rect.x, self.rect.height)
        pygame.draw.rect(surface, C_SLIDER_THB, filled, border_radius=4)
        # Thumb
        tx = self._thumb_x()
        ty = self.rect.centery
        pygame.draw.circle(surface, C_SLIDER_THB, (tx, ty), 8)
        pygame.draw.circle(surface, C_BTN_TEXT,   (tx, ty), 8, 1)
        # Labels
        lbl  = font.render(self.label, True, C_TEXT)
        surface.blit(lbl, (self.rect.x, self.rect.y - 20))
        val  = font.render(str(self.value), True, C_SLIDER_THB)
        surface.blit(val, (self.rect.right - val.get_width(),
                           self.rect.y - 20))


def draw_panel(surface: pygame.Surface, fonts: dict,
               btn_reset: Button, slider_speed: Slider,
               status_msg: str, no_path: bool, rover: Rover,
               goal: tuple | None):
    """Render the right-hand control panel."""
    px = GRID_PX_W   # panel left edge

    # Background
    panel_rect = pygame.Rect(px, 0, PANEL_W, WIN_H)
    pygame.draw.rect(surface, C_PANEL_BG, panel_rect)
    pygame.draw.line(surface, C_PANEL_LINE, (px, 0), (px, WIN_H), 1)

    y = 20
    # ── Title ────────────────────────────────────────────────────────────────
    title = fonts["lg"].render("🌙 LunaBot", True, C_TEXT)
    surface.blit(title, (px + 14, y));  y += 32
    sub   = fonts["sm"].render("Lunar Rover Nav", True, (140, 145, 180))
    surface.blit(sub,   (px + 14, y));  y += 30

    pygame.draw.line(surface, C_PANEL_LINE, (px + 10, y), (px + PANEL_W - 10, y));  y += 16

    # ── Status message ────────────────────────────────────────────────────────
    col = C_NO_PATH if no_path else C_TEXT
    for line in status_msg.split("\n"):
        lbl = fonts["sm"].render(line, True, col)
        surface.blit(lbl, (px + 14, y));  y += 20
    y += 6

    pygame.draw.line(surface, C_PANEL_LINE, (px + 10, y), (px + PANEL_W - 10, y));  y += 16

    # ── Legend ────────────────────────────────────────────────────────────────
    def legend_row(colour, text, yy):
        pygame.draw.rect(surface, colour,
                         pygame.Rect(px + 14, yy + 2, 14, 14), border_radius=2)
        lbl = fonts["sm"].render(text, True, C_TEXT)
        surface.blit(lbl, (px + 34, yy))
        return yy + 22

    y = legend_row(C_START,   "Start",          y)
    y = legend_row(C_GOAL,    "Destination",     y)
    y = legend_row(C_PATH,    "Planned path",    y)
    y = legend_row(C_VISITED, "Explored cells",  y)
    y = legend_row(C_ROCK,    "Rock obstacle",   y)
    y = legend_row(C_CRATER,  "Crater obstacle", y)
    y += 4

    pygame.draw.line(surface, C_PANEL_LINE, (px + 10, y), (px + PANEL_W - 10, y));  y += 18

    # ── Rover stats ───────────────────────────────────────────────────────────
    info_lbl = fonts["sm"].render("Rover position:", True, (140, 145, 180))
    surface.blit(info_lbl, (px + 14, y));  y += 18
    pos_lbl  = fonts["sm"].render(f"  Row {rover.row}  Col {rover.col}", True, C_TEXT)
    surface.blit(pos_lbl, (px + 14, y));  y += 20
    if goal:
        gl = fonts["sm"].render(f"Goal: Row {goal[0]}  Col {goal[1]}", True, C_TEXT)
        surface.blit(gl, (px + 14, y))
    y += 24

    pygame.draw.line(surface, C_PANEL_LINE, (px + 10, y), (px + PANEL_W - 10, y));  y += 18

    # ── Speed slider ──────────────────────────────────────────────────────────
    slider_speed.rect.y = y + 22
    slider_speed.rect.x = px + 14
    slider_speed.draw(surface, fonts["sm"]);  y += 60

    pygame.draw.line(surface, C_PANEL_LINE, (px + 10, y), (px + PANEL_W - 10, y));  y += 18

    # ── Reset button ──────────────────────────────────────────────────────────
    btn_reset.rect.y = y
    btn_reset.rect.x = px + 14
    btn_reset.draw(surface, fonts["sm"]);  y += 50

    # ── Footer ────────────────────────────────────────────────────────────────
    foot = fonts["xs"].render("Click grid to set goal", True, (80, 85, 120))
    surface.blit(foot, (px + 14, WIN_H - 24))


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("LunaBot – Autonomous Lunar Rover Navigation")
    clock  = pygame.time.Clock()

    # ── Fonts ─────────────────────────────────────────────────────────────────
    fonts = {
        "lg": pygame.font.SysFont("segoeui",  17, bold=True),
        "sm": pygame.font.SysFont("segoeui",  13),
        "xs": pygame.font.SysFont("segoeui",  11),
    }

    # ── Initial state ─────────────────────────────────────────────────────────
    start_pos = (GRID_ROWS // 2, 2)          # fixed start near left edge
    grid      = Grid()
    grid.generate(start_pos, start_pos)       # no goal yet

    rover     = Rover(*start_pos)
    rover.reset(*start_pos, GRID_OX, GRID_OY)

    path: list[tuple[int, int]] = []
    visited: set[tuple[int, int]] = set()
    path_set: set[tuple[int, int]] = set()
    goal: tuple[int, int] | None = None

    status_msg = "Click the grid to\nset a destination."
    no_path    = False

    # ── UI widgets ────────────────────────────────────────────────────────────
    panel_x  = GRID_PX_W
    btn_reset = Button(
        pygame.Rect(panel_x + 14, 0, PANEL_W - 28, 38),
        "⟳  Reset Terrain"
    )
    slider_speed = Slider(
        pygame.Rect(panel_x + 14, 0, PANEL_W - 28, 6),
        min_val=1, max_val=5, initial=2,
        label="Speed"
    )

    # ── Helper: run A* and update state ───────────────────────────────────────
    def navigate_to(target: tuple[int, int]):
        nonlocal path, visited, path_set, goal, status_msg, no_path

        # Don't navigate to an obstacle or the current position
        if not grid.get(*target).walkable:
            status_msg = "Can't navigate to\nan obstacle!"
            no_path    = True
            return
        if target == (rover.row, rover.col):
            return

        goal    = target
        no_path = False

        path, visited = astar(grid, (rover.row, rover.col), goal)
        grid.visited  = visited
        path_set      = set(path)

        if not path:
            status_msg = "No path found!\nObstacles block\nthe route."
            no_path    = True
        else:
            rover.set_path(path)
            steps      = len(path) - 1
            status_msg = f"Path found!\n{steps} steps to goal."

    # ── Helper: full reset ────────────────────────────────────────────────────
    def do_reset():
        nonlocal path, visited, path_set, goal, status_msg, no_path
        path       = []
        visited    = set()
        path_set   = set()
        goal       = None
        no_path    = False
        status_msg = "Click the grid to\nset a destination."
        grid.generate(start_pos, start_pos)
        rover.reset(*start_pos, GRID_OX, GRID_OY)

    # ─────────────────────────────────────────────────────────────────────────
    # Main loop
    # ─────────────────────────────────────────────────────────────────────────
    while True:
        mouse_pos = pygame.mouse.get_pos()
        clock.tick(FPS)

        # ── Events ────────────────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                do_reset()

            # Button / slider
            btn_reset.check_hover(mouse_pos)
            if btn_reset.is_clicked(mouse_pos, event):
                do_reset()

            slider_speed.handle_event(event, mouse_pos)

            # Grid click → set new goal
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                cell = grid.pixel_to_cell(mouse_pos[0] - GRID_OX,
                                          mouse_pos[1] - GRID_OY)
                if cell:
                    navigate_to(cell)

        # ── Update rover ──────────────────────────────────────────────────────
        rover.speed = slider_speed.value
        rover.update(GRID_OX, GRID_OY)

        # If rover finished moving, re-run A* from new position if goal is set
        if not rover.moving and goal and (rover.row, rover.col) != goal:
            navigate_to(goal)

        # ── Render ────────────────────────────────────────────────────────────
        screen.fill(C_SKY)
        draw_stars(screen)
        draw_grid(screen, grid, path_set, visited, start_pos, goal)
        draw_rover(screen, rover)
        draw_panel(screen, fonts, btn_reset, slider_speed,
                   status_msg, no_path, rover, goal)

        pygame.display.flip()


if __name__ == "__main__":
    main()
