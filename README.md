# 🌙 LunaBot – Autonomous Navigation of Robot for Lunar Habitats

A 2-D Pygame simulation of a lunar rover that autonomously navigates moon-like
terrain using the **A\* (A-star)** pathfinding algorithm.

---

## Project Structure

```
LunaBot/
├── main.py          ← Simulation loop, rendering, UI
├── grid.py          ← Lunar surface grid and obstacle generation
├── astar.py         ← A* pathfinding algorithm
├── rover.py         ← Rover movement and animation
├── requirements.txt ← Python dependencies
└── README.md
```

---

## How to Run

### 1 – Install Python 3.10+
Download from https://www.python.org/downloads/ if needed.

### 2 – Create a virtual environment (recommended)
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate
```

### 3 – Install dependencies
```bash
pip install -r requirements.txt
```

### 4 – Launch the simulation
```bash
python main.py
```

---

## Controls

| Action                        | How                          |
|-------------------------------|------------------------------|
| Set destination               | Left-click any open cell     |
| Reset terrain & rover         | Press **R** or click Reset   |
| Change rover speed            | Drag the Speed slider        |

---

## Features

- Moon-style dark-space background with star field
- Randomly generated rocks and craters on each reset
- A\* algorithm finds the shortest walkable path
- Visited cells highlighted in blue during search
- Path drawn as a cyan overlay before the rover moves
- Smooth pixel-level rover animation
- Speed control (1–5×)
- Control panel with legend, rover stats, and status messages

---

## Algorithm: A\*

A\* is a best-first search that combines:
- **g** – actual cost from start to current cell
- **h** – heuristic estimate to goal (Manhattan distance)
- **f = g + h** – priority score (lowest explored first)

It guarantees the shortest path on a uniform-cost grid.
