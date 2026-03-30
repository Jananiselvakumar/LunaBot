"""
astar.py - A* Pathfinding Algorithm
Finds the shortest walkable path between two grid cells.

How A* works (plain English):
  1. Keep an "open list" of cells to explore, starting with the start cell.
  2. Each cell tracks three costs:
       g  – actual distance travelled from the start
       h  – heuristic (estimated distance to the goal; we use Manhattan distance)
       f  – total cost  =  g + h
  3. Always expand the cell with the lowest f-score next.
  4. When the goal is reached, trace back the path via parent pointers.
"""

import heapq
from grid import Grid


def heuristic(a: tuple[int, int], b: tuple[int, int]) -> int:
    """Manhattan distance – perfect for 4-directional grid movement."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar(grid: Grid,
          start: tuple[int, int],
          goal:  tuple[int, int]) -> tuple[list[tuple[int, int]], set[tuple[int, int]]]:
    """
    Run A* on the given Grid from start to goal.

    Returns
    -------
    path    : list of (row, col) tuples from start → goal  (empty if no path)
    visited : set of all (row, col) nodes that were popped from the open list
              (used to visualise the search frontier in the UI)
    """
    # ── Priority queue: (f_score, tie_breaker, node) ────────────────────────
    # We add a tie-breaker counter so Python never tries to compare tuples
    # when two f-scores are equal.
    open_heap: list[tuple[int, int, tuple[int, int]]] = []
    counter   = 0   # tie-breaker

    # g_score[node] = cheapest known cost from start to node
    g_score: dict[tuple[int, int], int] = {start: 0}

    # came_from[node] = the node we arrived from (for path reconstruction)
    came_from: dict[tuple[int, int], tuple[int, int]] = {}

    # Closed set – nodes already fully explored
    closed: set[tuple[int, int]] = set()

    # Tracking all visited nodes for the visualisation
    visited: set[tuple[int, int]] = set()

    # Push the start node
    f_start = heuristic(start, goal)
    heapq.heappush(open_heap, (f_start, counter, start))

    while open_heap:
        _, _, current = heapq.heappop(open_heap)

        if current in closed:
            continue   # already processed with a better cost

        closed.add(current)
        visited.add(current)

        # ── Goal reached → reconstruct path ─────────────────────────────────
        if current == goal:
            path = []
            node = goal
            while node in came_from:
                path.append(node)
                node = came_from[node]
            path.append(start)
            path.reverse()
            return path, visited

        # ── Explore neighbours ───────────────────────────────────────────────
        row, col = current
        for neighbor in grid.neighbors(row, col):
            if neighbor in closed:
                continue

            tentative_g = g_score[current] + 1   # each step costs 1

            if tentative_g < g_score.get(neighbor, float("inf")):
                # Found a better route to this neighbour
                came_from[neighbor] = current
                g_score[neighbor]   = tentative_g
                f                   = tentative_g + heuristic(neighbor, goal)
                counter            += 1
                heapq.heappush(open_heap, (f, counter, neighbor))

    # No path found
    return [], visited
